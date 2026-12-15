from __future__ import annotations

from nowsaz.analyzer.lexer import lex


def test_line_comment_is_blanked_and_recorded() -> None:
    result = lex("X := 1; // Shamsi\nY := 2;")
    assert "Shamsi" not in result.code
    assert result.comments[0].line == 1
    assert result.comments[0].text == "// Shamsi"
    assert result.code_lines()[1] == "Y := 2;"


def test_block_comments_both_styles_span_lines() -> None:
    result = lex("{ one\ntwo }\n(* three\nfour *)\nZ;")
    assert [c.line for c in result.comments] == [1, 3]
    assert result.code_lines()[4] == "Z;"
    assert len(result.code_lines()) == 5


def test_directive_stays_in_code() -> None:
    result = lex("{$CODEPAGE 1256}\n(*$R *.res*)")
    assert "{$CODEPAGE 1256}" in result.code
    assert "(*$R *.res*)" in result.code
    assert result.comments == []


def test_string_with_escaped_quote() -> None:
    result = lex("S := 'it''s';")
    assert result.strings[0].value == "it's"
    assert "it" not in result.code


def test_string_group_joins_quotes_and_char_codes() -> None:
    result = lex("S := 'Ali'#1740#$06A9'x';")
    lit = result.strings[0]
    assert lit.value == "Aliیکx"
    assert lit.char_codes == (1740, 0x06A9)
    assert lit.raw == "'Ali'#1740#$06A9'x'"


def test_bare_char_code_literal() -> None:
    result = lex("C := #13#10;")
    assert result.strings[0].value == "\r\n"


def test_unterminated_string_stops_at_end_of_line() -> None:
    result = lex("S := 'open\nX := 1;")
    assert result.strings[0].value == "open"
    assert result.code_lines()[1] == "X := 1;"


def test_comment_markers_inside_strings_are_text() -> None:
    result = lex("S := '// not { a comment }';")
    assert result.comments == []
    assert result.strings[0].value == "// not { a comment }"


def test_code_keeps_positions() -> None:
    text = "A := 'xyz'; B"
    result = lex(text)
    assert len(result.code) == len(text)
    assert result.code.index("B") == text.index("B")


def test_hash_without_digits_is_code() -> None:
    result = lex("X := #$;")
    assert result.strings[0].value == ""


def test_unterminated_block_comment_runs_to_end() -> None:
    result = lex("A;\n{ never closed\nB;")
    assert result.comments[0].line == 2
    assert "B" not in result.code
