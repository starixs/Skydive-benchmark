#!/usr/bin/env python3
"""Public entrypoint. Archived synthetic seeds are not imported into the real benchmark."""

import sys

if sys.version_info < (3, 11):
    raise SystemExit("请使用 Python 3.11 或以上版本，完整原产品复跑推荐 Python 3.12。")

from realbench.cli import main

if __name__ == "__main__":
    sys.exit(main())
