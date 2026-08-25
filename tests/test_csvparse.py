"""Pytest suite for ``csvparse.parse_csv`` (AC-23).

Every functional acceptance criterion has at least one asserting test: quoting/
escaping, delimiter- and newline-in-quotes, field/row counts, CRLF vs LF, lone
CR as data, unicode fidelity, keyword-only param validation, purity, malformed
consistency, and the three deliberate ambiguity resolutions.

The parametrized ``CASES`` table is adapted from the slot_2 spike's shared
input->expected data (``.ai/hard_parts/slot_2/cases.py``); only the data was
reused, not the bespoke runner.
"""

# ``pytest`` resolves via the test virtualenv and ``csvparse`` via conftest's
# ``sys.path`` injection of ``solution/``; both are environment-resolved at
# runtime, so silence pyright's static missing-import reports for this file.
# pyright: reportMissingImports=false

import pytest
from csvparse import parse_csv

BOM = "\ufeff"


# --- Case table adapted from slot_2/cases.py (input -> expected data only) ---
# Each entry: (label, input_text, kwargs, expected_output).
CASES = [
    # A. empty / minimal
    ("A1 empty", "", {}, []),
    ("A2 lone-LF", "\n", {}, [[""]]),
    ("A3 lone-CRLF", "\r\n", {}, [[""]]),
    ("A4 lone-CR-eof", "\r", {}, [["\r"]]),
    ("A5 single-noeol", "a", {}, [["a"]]),
    ("A6 single-trailing-LF", "a\n", {}, [["a"]]),
    # B. field-count invariant (AC-8)
    ("B1 a,,b", "a,,b", {}, [["a", "", "b"]]),
    ("B2 z,,", "z,,", {}, [["z", "", ""]]),
    ("B3 ,,", ",,", {}, [["", "", ""]]),
    ("B4 ,", ",", {}, [["", ""]]),
    ("B5 abc-LF", "a,b,c\n", {}, [["a", "b", "c"]]),
    # C. blank line vs trailing separator (AC-9/AC-10)
    ("C1 a-b-LF", "a\nb\n", {}, [["a"], ["b"]]),
    ("C2 blank-interior", "a\n\nb", {}, [["a"], [""], ["b"]]),
    ("C3 blank-then-trailing", "a\n\n", {}, [["a"], [""]]),
    ("C4 two-blank", "\n\n", {}, [[""], [""]]),
    ("C5 a-b-noeol", "a\nb", {}, [["a"], ["b"]]),
    # D. line endings + mixing (AC-12/AC-13)
    ("D1 CRLF", "a\r\nb", {}, [["a"], ["b"]]),
    ("D2 lone-CR-data", "a\rb", {}, [["a\rb"]]),
    ("D3 mixed", "a\r\nb\nc\rd", {}, [["a"], ["b"], ["c\rd"]]),
    ("D4 CRLF-eof", "a\r\n", {}, [["a"]]),
    ("D5 blank-CRLF-interior", "a\r\n\r\nb", {}, [["a"], [""], ["b"]]),
    ("D6 LF-then-lone-CR", "a\n\r", {}, [["a"], ["\r"]]),
    ("D7 trailing-lone-CR", "a\r", {}, [["a\r"]]),
    ("D8 CR-then-CRLF", "\r\r\n", {}, [["\r"]]),
    # E. BOM (AC-22)
    ("E1 bom-plain", BOM + "a,b", {}, [["a", "b"]]),
    ("E2 bom-quoted", BOM + '"a",b', {}, [["a", "b"]]),
    ("E3 bom-only", BOM, {}, [[""]]),
    ("E4 bom-then-delim", BOM + ",b", {}, [["", "b"]]),
    ("E5 bom-then-sep", BOM + "\n", {}, [[""]]),
    ("E6 interior-bom-data", "a" + BOM + "b", {}, [["a" + BOM + "b"]]),
    ("E7 bom-not-second-field", "a," + BOM + "b", {}, [["a", BOM + "b"]]),
    # F. custom delimiter x line endings (AC-15 happy path)
    ("F1 tab", "a\tb\tc", {"delimiter": "\t"}, [["a", "b", "c"]]),
    ("F2 semi-CRLF", "a;b\r\nc;d", {"delimiter": ";"}, [["a", "b"], ["c", "d"]]),
    ("F3 pipe-trailing", "a|b|\n", {"delimiter": "|"}, [["a", "b", ""]]),
    ("F4 comma-is-data", "a,b", {"delimiter": ";"}, [["a,b"]]),
    # G. quoting interaction (segmenter must not fire inside quotes) (AC-5/AC-6)
    ("G1 LF-in-quotes", '"a\nb"', {}, [["a\nb"]]),
    ("G2 CRLF-in-quotes", '"a\r\nb"', {}, [["a\r\nb"]]),
    ("G3 delim-in-quotes", '"a,b"', {}, [["a,b"]]),
    ("G4 record-not-end-in-quotes", 'a,"b\nc",d', {}, [["a", "b\nc", "d"]]),
    # H. unicode fidelity (AC-14)
    ("H1 accents", "café,x", {}, [["café", "x"]]),
    ("H2 astral", "\U0001f600,b", {}, [["\U0001f600", "b"]]),
    ("H3 rtl-mark", "a\u200fb,c", {}, [["a\u200fb", "c"]]),
]


@pytest.mark.parametrize(
    "text,kwargs,expected",
    [(text, kwargs, expected) for _label, text, kwargs, expected in CASES],
    ids=[label for label, _t, _k, _e in CASES],
)
def test_case_table(text, kwargs, expected):
    assert parse_csv(text, **kwargs) == expected


# --- Quoting / escaping (AC-4, AC-21) ---


def test_doubled_quote_collapse():
    assert parse_csv('"say ""hi"""') == [['say "hi"']]


def test_empty_quoted_field():
    assert parse_csv('""') == [[""]]


def test_quoted_whitespace_preserved():
    assert parse_csv('" a "') == [[" a "]]


# --- Delimiter / newline in quotes (AC-5, AC-6) ---


def test_delimiter_in_quotes():
    assert parse_csv('a,"b,c",d') == [["a", "b,c", "d"]]


def test_crlf_in_quotes_preserved():
    assert parse_csv('"a\r\nb"') == [["a\r\nb"]]


# --- Quote significant only at field start (AC-7) ---


def test_quote_is_literal_when_not_at_field_start():
    assert parse_csv('a"b') == [['a"b']]
    assert parse_csv('a"b"c') == [['a"b"c']]


# --- Field / row counts (AC-8) ---


def test_field_counts():
    assert len(parse_csv("a,,b")[0]) == 3
    assert parse_csv("z,,") == [["z", "", ""]]


# --- Blank interior line kept (AC-9) ---


def test_blank_interior_line_kept():
    assert parse_csv("a\n\nb") == [["a"], [""], ["b"]]


# --- Trailing separator vs no trailing; no phantom row (AC-10) ---


def test_trailing_newline_no_phantom_row():
    assert parse_csv("a\n") == parse_csv("a") == [["a"]]


# --- Empty input (AC-11) ---


def test_empty_input():
    assert parse_csv("") == []


# --- CRLF vs LF (AC-12) ---


def test_crlf_and_lf_equivalent_as_separator():
    assert parse_csv("a\r\nb") == parse_csv("a\nb") == [["a"], ["b"]]


# --- Lone CR is data + mixed endings (AC-13) ---


def test_lone_cr_is_data():
    assert parse_csv("a\rb") == [["a\rb"]]


def test_mixed_endings_parse_correctly():
    assert parse_csv("a\r\nb\nc\rd") == [["a"], ["b"], ["c\rd"]]


# --- Unicode fidelity (AC-14) ---


def test_unicode_non_bmp_combining_and_rtl():
    # Astral / non-BMP, combining mark, and RTL mark all returned unchanged.
    combining = "e\u0301"  # e + COMBINING ACUTE ACCENT
    text = "\U0001f600," + combining + ",a\u200fb"
    assert parse_csv(text) == [["\U0001f600", combining, "a\u200fb"]]


# --- Param validation (AC-15) ---


@pytest.mark.parametrize(
    "kwargs",
    [
        {"delimiter": ",,"},  # multi-char delimiter
        {"quotechar": '""'},  # multi-char quotechar
        {"delimiter": ""},  # empty-string delimiter
        {"quotechar": ""},  # empty-string quotechar
        {"delimiter": '"'},  # delimiter == default quotechar
        {"delimiter": "#", "quotechar": "#"},  # delimiter == quotechar
    ],
)
def test_param_validation_raises_valueerror(kwargs):
    with pytest.raises(ValueError):
        parse_csv("a,b", **kwargs)


@pytest.mark.parametrize(
    "delimiter,text,expected",
    [
        ("\t", "a\tb", [["a", "b"]]),
        (";", "a;b", [["a", "b"]]),
        ("|", "a|b", [["a", "b"]]),
        ("'", "a'b", [["a", "b"]]),
    ],
)
def test_custom_single_char_delimiter_happy(delimiter, text, expected):
    assert parse_csv(text, delimiter=delimiter) == expected


# --- Keyword-only enforcement (AC-2) ---


def test_delimiter_is_keyword_only():
    with pytest.raises(TypeError):
        parse_csv("a", ",")  # type: ignore[misc]


# --- Purity smoke (AC-16) ---


def test_purity_repeatable_and_input_unchanged():
    text = 'a,"b,c",d\ne,f'
    first = parse_csv(text)
    second = parse_csv(text)
    assert first == second
    assert text == 'a,"b,c",d\ne,f'  # input str object unchanged


# --- Malformed consistency (AC-19 / AC-20) ---


@pytest.mark.parametrize("bad", ['a,"bcd', '"ab"cd'])
def test_malformed_both_raise_valueerror(bad):
    with pytest.raises(ValueError):
        parse_csv(bad)


# --- BOM (AC-22) ---


def test_leading_bom_stripped_once():
    assert parse_csv(BOM + "a,b") == [["a", "b"]]


def test_interior_bom_is_data():
    assert parse_csv("a" + BOM + "b") == [["a" + BOM + "b"]]


def test_bom_only_is_single_empty_field():
    assert parse_csv(BOM) == [[""]]
