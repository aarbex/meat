import os
import sys

# Ensure this directory is on sys.path so that package sqlgen/ is importable
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from sqlgen import main  # type: ignore

if __name__ == "__main__":
    raise SystemExit(main())