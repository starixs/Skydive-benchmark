"""A pixel-only diagnostic over real StarDive frames. No model, no native locator, no live clicks."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .native import need
from .run_display import digest, dump


def checked(path, sha):
    need(
        path.is_file() and not path.is_symlink() and digest(path.read_bytes()) == sha,
        "changed image " + path.name,
    )
    return path


def templates(folder, session, goal):
    import cv2

    out = []
    for i, entry in enumerate(session["templates"][goal]):
        path = checked(folder / f"example-{goal}-{i}.png", entry["sha"])
        crop = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        need(
            crop is not None and list(crop.shape[::-1]) == entry["size"] and crop.std() > 2,
            "invalid clean exemplar",
        )
        out.append(crop)
    return out


def component(root, revision):
    import cv2
    import numpy
    import PIL

    need((root / "stardive.sha").read_text().strip() == revision, "wrong revision")
    src = root / "src"
    lib = checked(
        src / "freefall/stardive/vision.py",
        "cf2dbdddf4e04ed127750d45d04133fb49106339169ffb515f4f6b4715ad3c31",
    )
    sys.path.insert(0, str(src))
    from freefall.stardive import vision

    need(Path(vision.__file__).resolve() == lib.resolve(), "mixed versions")
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    return vision, {"opencv": cv2.__version__, "pillow": PIL.__version__, "numpy": numpy.__version__}


def match(frame, bank):
    """Scale clean templates using only advertised frame geometry. Keep the best correlation."""
    import cv2
    import numpy as np

    gray = cv2.imdecode(np.frombuffer(frame.jpeg, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    src = (frame.src_width, frame.src_height)
    if frame.crop_box:
        left, t, r, b = frame.crop_box
        src = (r - left, b - t)
    best = None
    for i, item in enumerate(bank):
        w = max(3, round(item.shape[1] * frame.width / src[0]))
        h = max(3, round(item.shape[0] * frame.height / src[1]))
        if h >= frame.height or w >= frame.width:
            continue
        q = cv2.resize(item, (w, h), interpolation=cv2.INTER_AREA)
        if q.std() <= 1:
            continue
        output = cv2.matchTemplate(gray, q, cv2.TM_CCOEFF_NORMED)
        _, peak, _, (x, y) = cv2.minMaxLoc(output)
        if not best or peak > best[0]:
            best = (peak, i, x + w / 2, y + h / 2)
    return need(best, "no candidate")


def predict(vision, image, bank, stamp):
    """Four fixed observations. No ground truth, DOM, accessibility or stack passed to this function."""
    candidates = []
    region = None
    frame = point = None
    for seq, stage in enumerate(("cruise", "inspect", "region", "drill")):
        if seq == 2:
            region = vision.compute_funnel_l1_region_norm(*image.size, point)
        elif seq == 3:
            region = vision.compute_funnel_drill_region_norm(*image.size, point, frame.crop_region)
        frame = vision.scale_frame(
            image,
            frame_ts=stamp,
            seq=seq,
            tier="cruise" if seq == 0 else "inspect",
            crop_region_norm=region,
            budget_tokens=vision.INSPECT_REALTIME_TOKEN_BUDGET if seq == 1 else None,
            max_bytes=vision.REALTIME_MAX_IMAGE_BYTES,
        )
        confidence, i, x, y = match(frame, bank)
        local = vision.logical_to_norm(x, y, frame.width, frame.height)
        point = vision.map_crop_region_norm_to_global_norm(*local, frame.crop_region) if region else local
        candidates.append(
            dict(
                stage=stage,
                norm=list(point),
                tile=[frame.width, frame.height],
                size=len(frame.jpeg),
                local=list(local),
                crop=list(frame.crop_region) if region else None,
                template=i,
                correlation=round(confidence, 5),
            )
        )
    return candidates


def score(folder, root, output, only=None):
    from datetime import datetime

    from PIL import Image

    session = json.loads((folder / "session.json").read_bytes())
    plan = json.loads((Path(__file__).resolve().parents[1] / "data/displays.json").read_bytes())
    need(
        session["revision"] == plan["revision"] and session["profile"] in plan["profiles"],
        "wrong screen session",
    )
    vision, packages = component(root, session["revision"])
    out = []
    banks = {g: templates(folder, session, g) for g in session["templates"]}
    for key in session["cases"]:
        if only and only != key:
            continue
        data = json.loads((folder / (key + ".json")).read_bytes())
        need(data["id"] == key, "wrong capture")
        goal = key.split(".")[-1]
        bank = banks[goal]
        checked(folder / f"{key}-after.png", data["receipt"])
        stamp = datetime.fromisoformat(data["started"]).timestamp()
        for item in data["frames"]:
            stage = item["kind"]
            path = checked(folder / f"{key}-{stage}.png", item["sha"])
            with Image.open(path) as image:
                need(
                    image.format == "PNG" and list(image.size) == session["profile"]["raster"],
                    "not a full-size native capture",
                )
                item["proposals"] = predict(vision, image, bank, stamp)
        # Calibrate the actual point transform separately after every prediction has been frozen.
        width, height = session["profile"]["raster"]
        ratio = data["dpr"]
        from .native import centre

        x, y = centre(data["frames"][-1]["box"])
        point = vision.logical_to_norm(x / ratio, y / ratio, width / ratio, height / ratio)
        data["roundtrip"] = [
            round(z * ratio, 4) for z in vision.norm_to_logical(*point, width / ratio, height / ratio)
        ]
        out.append(data)
        if len(out) % 16 == 0:
            print("scored", key, len(out), flush=True)
    need(out, "no captured cases")
    if only:
        goal = only.split(".")[-1]
        session = dict(session, cases=[only], templates={goal: session["templates"][goal]})
    dump(output, dict(session=session, software=packages, records=out))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("captures", type=Path)
    p.add_argument("--resources", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--case")
    o = p.parse_args()
    score(o.captures, o.resources.resolve(), o.out, o.case)


if __name__ == "__main__":
    main()
