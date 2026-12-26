"""Optional export for engines requiring 16 kHz PCM. No Edge connection or model is needed."""

import sys
import tempfile
from pathlib import Path as P

ROOT = P(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from check_audio import decode
from library import h, it


def restore():
    for zname, pack in [("zh-audio", "portable-audio"), ("zh-yunxi", "portable-yunxi")]:
        clips = {r["clip"]: r for r in it("catalog/" + pack + ".jsonl")}
        n = 0
        for wav in it("catalog/" + zname + ".jsonl"):
            source = clips[wav["clip"]]
            path = (ROOT / wav["file"]).resolve()
            if (ROOT / "media").resolve() not in path.parents:
                raise ValueError(path)
            if path.exists():
                if h(path.read_bytes()) != wav["sha256"]:
                    raise ValueError("existing PCM differs, use a clean checkout")
            else:
                raw = (ROOT / source["file"]).read_bytes()
                if h(raw) != source["sha256"]:
                    raise ValueError("MP3 checksum mismatch")
                content, peak, _ = decode(raw)
                if h(content) != wav["sha256"]:
                    raise ValueError("platform conversion differs; check pinned dependencies")
                path.parent.mkdir(exist_ok=True, parents=True)
                with tempfile.TemporaryDirectory(dir=path.parent) as td:
                    f = P(td) / "pcm.wav"
                    f.write_bytes(content)
                    f.replace(path)
            n += 1
        print(pack, n, "verified WAV")


if __name__ == "__main__":
    restore()
