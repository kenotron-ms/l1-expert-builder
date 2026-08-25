# csvparse — a small RFC 4180-subset CSV parser

`solution/csvparse.py` is a pure, single-pass, standard-library-only CSV parser
exposing `parse_csv(text, *, delimiter=",", quotechar='"') -> list[list[str]]`.
It scans the input one character at a time through an explicit four-state
machine (no regex, no split-then-repair) and collapses doubled quotes during the
scan. The stdlib `csv` module is deliberately **not** used. Requires Python
>= 3.11.

## Usage

```python
import sys
sys.path.insert(0, "solution")  # no package __init__.py by design

from csvparse import parse_csv

parse_csv('a,b,c\nd,e,f')          # -> [['a', 'b', 'c'], ['d', 'e', 'f']]
parse_csv('"x,y","a""b"')          # -> [['x,y', 'a"b']]
parse_csv('field,"line\nbreak"')   # -> [['field', 'line\nbreak']]
parse_csv('a,b', delimiter=',')    # delimiter/quotechar are keyword-only
```

## Documented ambiguity choices

Three deliberate ambiguities are resolved exactly as documented in the
`parse_csv` docstring:

- **Malformed input → strict `ValueError`.** The two malformed siblings are the
  same category and are handled identically: an unterminated quoted field at EOF
  (e.g. `a,"bcd`) and characters after a closing quote (e.g. `"ab"cd`) both raise
  `ValueError`. Nothing is silently dropped or recovered.
- **Unquoted-field whitespace → preserved verbatim.** Surrounding spaces/tabs are
  kept exactly as written for both unquoted and quoted fields; no trimming is ever
  performed, e.g. `parse_csv(' a , b ')` → `[[' a ', ' b ']]` and
  `parse_csv('" a "')` → `[[' a ']]`.
- **Leading BOM → single U+FEFF stripped once.** One leading byte-order mark is
  removed before scanning so it never shifts field/record counts; interior U+FEFF
  is ordinary data. BOM-only input (`"\ufeff"`) → `[['']]`, whereas truly empty
  input (`""`) → `[]`.

## Tests & quality

The pytest suite lives under `tests/` and runs from the repo root with
`python3 -m pytest tests/`. The code is `ruff`- and `pyright`-clean, and every
public function carries a docstring.
