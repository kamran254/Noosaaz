"""A small Delphi lexer that separates string literals, comments and code.

The phase-1 rules are text rules, so we do not need a syntax tree. What we do
need is to know, for every character, whether it is inside a string literal,
inside a comment, or plain code. The lexer returns:

* ``code``: the source text with strings and comments blanked out (replaced by
  spaces, newlines kept), so line and column positions still match the
  original. Compiler directives such as ``{$CODEPAGE 1256}`` are kept, because
  they carry encoding information the rules want to see.
* ``strings``: every string literal, with its decoded value. Delphi joins
  quoted parts and character codes without an operator (``'Ali'#1740``), so
  each such group becomes one literal.
* ``comments``: every comment with its starting line.

The same lexer handles text ``.dfm`` form files, which use the same string
syntax. Binary DFM blocks such as ``Picture.Data = { ... }`` look like
comments to the lexer, which is what we want: they are ignored.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_CHAR_CODE_RE = re.compile(r"#(\$[0-9A-Fa-f]+|[0-9]+)")


@dataclass(frozen=True)
class StringLiteral:
    """A string literal group such as ``'abc'#13#10'def'``."""

    line: int
    raw: str
    value: str
    char_codes: tuple[int, ...] = ()
    quoted: str = ""
    """Only the text between quotes, without characters built from ``#NNN`` codes."""


@dataclass(frozen=True)
class Comment:
    """A ``//``, ``{ }`` or ``(* *)`` comment; compiler directives are not comments."""

    line: int
    text: str


@dataclass
class LexResult:
    """The lexer's view of one file."""

    code: str
    strings: list[StringLiteral] = field(default_factory=list)
    comments: list[Comment] = field(default_factory=list)

    def code_lines(self) -> list[str]:
        """Code view split into lines; index 0 is line 1."""
        return self.code.split("\n")


_MAX_CODE_POINT = 0x10FFFF


def _is_char_code_start(text: str, i: int) -> bool:
    return text[i] == "#" and i + 1 < len(text) and (text[i + 1].isdigit() or text[i + 1] == "$")


def _read_quoted(text: str, i: int) -> tuple[str, int]:
    """Read one ``'...'`` part starting at the quote at ``i``.

    Returns the decoded text and the index just past the part. An unterminated
    literal stops at the end of the line, as the Delphi compiler does.
    """
    n = len(text)
    j = i + 1
    buf: list[str] = []
    while j < n:
        ch = text[j]
        if ch == "'":
            if j + 1 < n and text[j + 1] == "'":
                buf.append("'")
                j += 2
                continue
            return "".join(buf), j + 1
        if ch in "\r\n":
            break
        buf.append(ch)
        j += 1
    return "".join(buf), j


def _read_string_group(text: str, start: int, line: int) -> StringLiteral:
    """Read a string literal group, such as ``'Ali'#1740'Reza'``, starting at ``start``."""
    n = len(text)
    i = start
    parts: list[str] = []
    quoted: list[str] = []
    codes: list[int] = []
    while i < n:
        if text[i] == "'":
            part, i = _read_quoted(text, i)
            parts.append(part)
            quoted.append(part)
        elif _is_char_code_start(text, i):
            m = _CHAR_CODE_RE.match(text, i)
            if m is None:  # "#$" with no hex digits
                i += 1
                break
            token = m.group(1)
            value = int(token[1:], 16) if token.startswith("$") else int(token)
            codes.append(value)
            if value <= _MAX_CODE_POINT:
                parts.append(chr(value))
            i = m.end()
        else:
            break
    return StringLiteral(
        line=line,
        raw=text[start:i],
        value="".join(parts),
        char_codes=tuple(codes),
        quoted="".join(quoted),
    )


def _comment_end(text: str, i: int) -> tuple[int, bool]:
    """Return where the comment starting at ``i`` ends, and whether it is a directive."""
    if text.startswith("//", i):
        end = text.find("\n", i)
        return (len(text) if end == -1 else end), False
    closer, opener_len = ("}", 1) if text[i] == "{" else ("*)", 2)
    end = text.find(closer, i + opener_len)
    end = len(text) if end == -1 else end + len(closer)
    return end, text.startswith("$", i + opener_len)


def lex(text: str) -> LexResult:
    """Split Delphi source into code, string literals and comments.

    Args:
        text: Decoded source text with LF line endings.

    Returns:
        The masked code view plus every string literal and comment.
    """
    n = len(text)
    masked = list(text)
    strings: list[StringLiteral] = []
    comments: list[Comment] = []

    def blank(start: int, end: int) -> None:
        for k in range(start, end):
            if masked[k] not in "\r\n":
                masked[k] = " "

    i = 0
    line = 1
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
            i += 1
        elif c == "{" or text.startswith(("//", "(*"), i):
            end, is_directive = _comment_end(text, i)
            if not is_directive:
                comments.append(Comment(line, text[i:end]))
                blank(i, end)
            line += text.count("\n", i, end)
            i = end
        elif c == "'" or _is_char_code_start(text, i):
            literal = _read_string_group(text, i, line)
            strings.append(literal)
            end = i + len(literal.raw)
            blank(i, end)
            i = end
        else:
            i += 1

    return LexResult(code="".join(masked), strings=strings, comments=comments)
