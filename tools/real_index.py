"""Build or validate offline views from the sealed public suite."""

import argparse
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from realbench.catalog import Catalog  # noqa: E402
from realbench.encoding import require  # noqa: E402
from realbench.render import check_player, portal  # noqa: E402


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("--check", action="store_true")
    args = arg.parse_args()
    c = Catalog()
    text = portal(c)
    index = root / "index.html"
    if args.check:
        require(index.read_text(encoding="utf-8") == text, "stale portal; run make index")
    else:
        index.write_text(text, encoding="utf-8")
    print("Catalogue", len(c.jobs), "replay", check_player(root / "replay.html"))


if __name__ == "__main__":
    main()
