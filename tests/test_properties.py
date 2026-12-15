"""Property-based tests: the analyzer must survive any input."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from nowsaz.analyzer.lexer import lex
from nowsaz.analyzer.scanner import decode

from .helpers import findings_for

# Characters that drive the lexer's state machine, mixed with Persian text.
_DELPHI_ALPHABET = st.sampled_from(list("'#${}()*/\n\r $0123456789abcAZ;:=") + list("سلامیكي۰۹"))
_delphi_text = st.text(_DELPHI_ALPHABET, max_size=300) | st.text(max_size=300)


@given(_delphi_text)
@settings(max_examples=300)
def test_lexer_keeps_positions(text: str) -> None:
    result = lex(text)
    assert len(result.code) == len(text)
    assert result.code.count("\n") == text.count("\n")
    for literal in result.strings:
        assert literal.raw in text
        assert 1 <= literal.line <= text.count("\n") + 1


@given(st.binary(max_size=500))
def test_decode_never_fails(data: bytes) -> None:
    text, encoding = decode(data)
    assert isinstance(text, str)
    assert encoding in {"ascii", "utf-8", "utf-8-sig", "utf-16", "cp1256"}


@given(_delphi_text)
@settings(max_examples=200)
def test_rules_never_crash_and_lines_are_valid(text: str) -> None:
    line_count = text.count("\n") + 1
    for finding in findings_for(text):
        assert 1 <= finding.line <= line_count
