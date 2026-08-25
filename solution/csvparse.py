"""Single-pass, dependency-free CSV parser (RFC 4180 subset).

The scanner is an explicit four-state machine driven by one character-at-a-time
loop, adapted verbatim from the recommended slot_1 spike and grafted with a
leading-BOM strip from the slot_2 spike. It uses no regex, no split-then-repair,
and never imports the stdlib ``csv`` module (AC-17/AC-18).

Doubled-quote collapse happens DURING the scan (append a single quotechar),
never by post-hoc string replacement.
"""

from __future__ import annotations

from enum import Enum, auto

BOM = "\ufeff"


class _State(Enum):
    FIELD_START = auto()  # at first char of a field: a quotechar here opens quoting
    UNQUOTED = auto()  # inside an unquoted field: quotechar is literal data
    IN_QUOTED = auto()  # inside quoted field body
    AFTER_QUOTE = auto()  # just saw a closing quotechar; next char decides meaning


def _validate(delimiter: str, quotechar: str) -> None:
    """Validate the parser parameters.

    Raises ``ValueError`` when ``delimiter`` or ``quotechar`` is not exactly one
    character, or when the two are equal (AC-15).
    """
    if len(delimiter) != 1:
        raise ValueError("delimiter must be exactly one character")
    if len(quotechar) != 1:
        raise ValueError("quotechar must be exactly one character")
    if delimiter == quotechar:
        raise ValueError("delimiter and quotechar must differ")


def parse_csv(
    text: str, *, delimiter: str = ",", quotechar: str = '"'
) -> list[list[str]]:
    """Parse an RFC 4180-subset CSV string into a list of records.

    Each record is a list of string fields. ``delimiter`` and ``quotechar`` are
    keyword-only (AC-2) and each must be exactly one character, and differ from
    one another (AC-15).

    Three deliberate ambiguities are resolved as follows:

    * **Malformed input = STRICT.** The two malformed siblings are treated as
      the SAME category and handled identically: an unterminated quoted field
      at EOF (e.g. ``a,"bcd``) and characters after a closing quote (e.g.
      ``"ab"cd``) BOTH raise ``ValueError``. The message names the fault
      position (0-based char index) and lists the fields parsed so far in the
      current record; nothing is silently dropped or recovered, so the two
      cases behave consistently (AC-20).
    * **Whitespace = preserved verbatim (uniform, no trimming).** Surrounding
      whitespace (leading and trailing spaces/tabs) is kept exactly as written
      for BOTH unquoted and quoted fields; no stripping is ever performed. For
      example
      ``parse_csv(' a , b ')`` -> ``[[' a ', ' b ']]`` and
      ``parse_csv('" a "')`` -> ``[[' a ']]`` (AC-21).
    * **Leading BOM = stripped once.** A single leading U+FEFF (byte-order
      mark) is removed before scanning so it never shifts field/record counts
      or touches any field other than the first field of the first record
      (AC-22). Any interior U+FEFF is ordinary data. BOM-only input
      (``"\\ufeff"``) resolves to ``[[""]]`` (the BOM strips to one empty
      field), whereas truly empty input (``""``) resolves to ``[]``.
    """
    _validate(delimiter, quotechar)
    if text == "":
        return []

    # Strip a single leading BOM (only if it is the very first code point).
    # Interior U+FEFF stays ordinary data so counts never shift (AC-22).
    if text[:1] == BOM:
        text = text[1:]
        if text == "":
            # BOM-only input. Documented choice: BOM strips to one empty field.
            return [[""]]

    rows: list[list[str]] = []
    field: list[str] = []
    record: list[str] = []
    state = _State.FIELD_START
    i = 0
    n = len(text)
    # `pending` marks that the current record has consumed content or an explicit
    # field separator, so a bare record terminator does not leave a phantom
    # trailing record at EOF (grafted from slot_2's field_open invariant).
    pending = False

    def end_field() -> None:
        record.append("".join(field))
        field.clear()

    def end_record() -> None:
        nonlocal pending
        end_field()
        rows.append(record.copy())
        record.clear()
        pending = False

    while i < n:
        c = text[i]
        if state is _State.FIELD_START:
            if c == quotechar:
                state = _State.IN_QUOTED
                pending = True
                i += 1
            elif c == delimiter:
                end_field()
                pending = True
                i += 1  # stay FIELD_START
            elif c == "\r" and i + 1 < n and text[i + 1] == "\n":
                end_record()
                i += 2
            elif c == "\n":
                end_record()
                i += 1
            else:
                field.append(c)
                state = _State.UNQUOTED
                pending = True
                i += 1
        elif state is _State.UNQUOTED:
            if c == delimiter:
                end_field()
                state = _State.FIELD_START
                pending = True
                i += 1
            elif c == "\r" and i + 1 < n and text[i + 1] == "\n":
                end_record()
                state = _State.FIELD_START
                i += 2
            elif c == "\n":
                end_record()
                state = _State.FIELD_START
                i += 1
            else:
                field.append(c)
                i += 1  # quotechar here is literal
        elif state is _State.IN_QUOTED:
            if c == quotechar:
                state = _State.AFTER_QUOTE
                i += 1
            else:
                field.append(c)
                i += 1  # delimiter, \n, \r, \r\n all literal here
        else:  # AFTER_QUOTE
            if c == quotechar:
                field.append(
                    quotechar
                )  # doubled quote -> one literal, collapse during scan
                state = _State.IN_QUOTED
                i += 1
            elif c == delimiter:
                end_field()
                state = _State.FIELD_START
                pending = True
                i += 1
            elif c == "\r" and i + 1 < n and text[i + 1] == "\n":
                end_record()
                state = _State.FIELD_START
                i += 2
            elif c == "\n":
                end_record()
                state = _State.FIELD_START
                i += 1
            else:
                raise ValueError(
                    f"malformed CSV: unexpected {c!r} after closing quote at position {i}; "
                    f"fields parsed so far in record: {record + [''.join(field)]!r}"
                )

    # EOF handling
    if state is _State.IN_QUOTED:
        raise ValueError(
            f"malformed CSV: unterminated quoted field starting before EOF at position {n}; "
            f"fields parsed so far in record: {record!r}"
        )
    # Emit the final record only if content/separator is pending, so a trailing
    # record terminator does not create a phantom empty row (AC-10). A trailing
    # delimiter still leaves `pending` True, so its empty final field is emitted.
    if pending:
        end_record()
    return rows
