"""Make ``solution/csvparse.py`` importable as ``csvparse`` regardless of CWD.

The parser is intentionally shipped without a package ``__init__.py`` (AC-1), so
we prepend the repo's ``solution/`` directory to ``sys.path`` here. This keeps
the suite runnable from the repo root (``python3 -m pytest tests/ -q``).
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "solution"))
