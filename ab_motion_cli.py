"""Console script entrypoint for AB Motion Studio (`ab-motion`)."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent
    py_dir = root / "python"
    eng_dir = py_dir / "engines"
    for p in (str(py_dir), str(eng_dir)):
        if p not in sys.path:
            sys.path.insert(0, p)

    from ab_studio import main as studio_main

    studio_main()


if __name__ == "__main__":
    main()
