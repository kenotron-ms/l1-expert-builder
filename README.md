# csvparse — a small RFC 4180-subset CSV parser

A pure, single-pass, standard-library-only CSV parser.

## What this is

`solution/csvparse.py` exposes one function,
`parse_csv(text, *, delimiter=",", quotechar='"') -> list[list[str]]`, that
parses an RFC 4180-subset CSV string into rows of string fields. It scans the
input one character at a time through an explicit four-state machine (no regex,
no split-then-repair) and collapses doubled quotes during the scan. It handles
quoting/escaping, delimiters and newlines inside quotes, LF/CRLF line endings,
and full Unicode code-point fidelity. The stdlib `csv` module is deliberately
**not** used. Requires Python >= 3.11.

Three deliberate ambiguities are resolved (and documented in the `parse_csv`
docstring): malformed input raises a strict `ValueError`; whitespace is
preserved verbatim; and a single leading BOM (U+FEFF) is stripped once.

## Install

No installation is needed to use the parser — it is standard-library only. Just
put `solution/` on your import path (see Usage).

To run the test suite, create the virtual environment with pytest that was used
to validate it:

```bash
uv venv .venv
uv pip install --python .venv/bin/python pytest
```

## Usage

Import and call the parser (standard `python3`, no install required):

```python
import sys
sys.path.insert(0, "solution")  # no package __init__.py by design

from csvparse import parse_csv

parse_csv('a,b,c\nd,e,f')          # -> [['a', 'b', 'c'], ['d', 'e', 'f']]
parse_csv('"x,y","a""b"')          # -> [['x,y', 'a"b']]
parse_csv('field,"line\nbreak"')   # -> [['field', 'line\nbreak']]
```

Run the tests (uses the `.venv` created above):

```bash
.venv/bin/python -m pytest tests/ -q
```

Expected output:

```
73 passed
```
