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


@dataclass(frozen=True)
class Comment:
    line: int
    text: str


@dataclass
class LexResult:
    code: str
    strings: list[StringLiteral] = field(default_factory=list)
    comments: list[Comment] = field(default_factory=list)

    def code_lines(self) -> list[str]:
        """Code view split into lines; index 0 is line 1."""
        return self.code.split("\n")


def _is_char_code_start(text: str, i: int) -> bool:
    return (
        text[i] == "#" and i + 1 < len(text) and (text[i + 1] in "0123456789" or text[i + 1] == "$")
    )


def lex(text: str) -> LexResult:
    """Split Delphi source into code, string literals and comments."""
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
            continue

        # Line comment.
        if text.startswith("//", i):
            end = text.find("\n", i)
            end = n if end == -1 else end
            comments.append(Comment(line, text[i:end]))
            blank(i, end)
            i = end
            continue

        # Block comments and compiler directives: { ... } and (* ... *).
        if c == "{" or text.startswith("(*", i):
            closer = "}" if c == "{" else "*)"
            opener_len = 1 if c == "{" else 2
            end = text.find(closer, i + opener_len)
            end = n if end == -1 else end + len(closer)
            is_directive = text.startswith("$", i + opener_len)
            if not is_directive:
                comments.append(Comment(line, text[i:end]))
                blank(i, end)
            line += text.count("\n", i, end)
            i = end
            continue

        # String literal group: quoted parts and #NNN character codes.
        if c == "'" or _is_char_code_start(text, i):
            start = i
            start_line = line
            parts: list[str] = []
            codes: list[int] = []
            while i < n:
                if text[i] == "'":
                    j = i + 1
                    buf: list[str] = []
                    while j < n:
                        ch = text[j]
                        if ch == "'":
                            if j + 1 < n and text[j + 1] == "'":
                                buf.append("'")
                                j += 2
                                continue
                            j += 1
                            break
                        if ch in "\r\n":  # unterminated literal
                            break
                        buf.append(ch)
                        j += 1
                    parts.append("".join(buf))
                    i = j
                elif _is_char_code_start(text, i):
                    m = _CHAR_CODE_RE.match(text, i)
                    if m is None:  # "#$" with no hex digits
                        i += 1
                        break
                    token = m.group(1)
                    value = int(token[1:], 16) if token.startswith("$") else int(token)
                    codes.append(value)
                    if value <= 0x10FFFF:
                        parts.append(chr(value))
                    i = m.end()
                else:
                    break
            strings.append(
                StringLiteral(
                    line=start_line,
                    raw=text[start:i],
                    value="".join(parts),
                    char_codes=tuple(codes),
                )
            )
            blank(start, i)
            continue

        i += 1

    return LexResult(code="".join(masked), strings=strings, comments=comments)
