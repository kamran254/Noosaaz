"""The phase-1 Persian risk rules for Delphi code.

Each rule looks at one source file (its decoded text plus the lexer's split
into code, strings and comments) and yields findings. Rules report at most one
finding per line, so a noisy line does not drown out the rest of the report.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from enum import StrEnum

from .lexer import LexResult
from .scanner import SourceFile


class Severity(StrEnum):
    """How likely a finding is to break Persian behavior during migration."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

    @property
    def rank(self) -> int:
        """Numeric order for comparisons: low=1, medium=2, high=3."""
        return {"low": 1, "medium": 2, "high": 3}[self.value]


@dataclass(frozen=True)
class Finding:
    """One risk found at one line of one file."""

    path: str
    line: int
    rule: str
    severity: Severity
    message: str
    snippet: str = ""


RawFinding = tuple[int, str]  # (line, message)
Check = Callable[[SourceFile, LexResult], Iterable[RawFinding]]


@dataclass(frozen=True)
class Rule:
    """A risk rule: its ID, severity, English and Persian titles and its check."""

    id: str
    severity: Severity
    title: str
    title_fa: str
    check: Check


# ---------------------------------------------------------------- helpers

ARABIC_SCRIPT_RE = re.compile("[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")

# Unicode ranges whose character codes mean "Persian/Arabic text built by hand".
_PERSIAN_CODE_RANGES = (
    (0x0600, 0x06FF),
    (0x0750, 0x077F),
    (0xFB50, 0xFDFF),
    (0xFE70, 0xFEFF),
    (0x200C, 0x200D),  # zero-width non-joiner / joiner (نیم‌فاصله)
)


def is_persian_code(value: int) -> bool:
    """Return whether a character code is in a Persian/Arabic Unicode block or is ZWNJ/ZWJ."""
    return any(lo <= value <= hi for lo, hi in _PERSIAN_CODE_RANGES)


def _code_line_matches(
    lx: LexResult, pattern: re.Pattern[str]
) -> Iterator[tuple[int, re.Match[str]]]:
    for number, text in enumerate(lx.code_lines(), start=1):
        m = pattern.search(text)
        if m:
            yield number, m


def _has_persian_text(src: SourceFile, lx: LexResult) -> bool:
    if src.encoding == "cp1256":
        return True
    return any(ARABIC_SCRIPT_RE.search(s.value) for s in lx.strings) or any(
        ARABIC_SCRIPT_RE.search(c.text) for c in lx.comments
    )


def _parse_int(token: str) -> int:
    return int(token[1:], 16) if token.startswith("$") else int(token)


# ---------------------------------------------------------------- ENC


def check_enc001(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag a file that is not UTF-8 and was decoded as Windows-1256."""
    if src.encoding == "cp1256":
        yield (
            src.first_non_ascii_line or 1,
            "File is not UTF-8; it was decoded as Windows-1256. Convert it before migrating.",
        )


_ENC002_CODE = re.compile(
    r"\b(CP_ACP|AnsiString|SetCodePage|ARABIC_CHARSET|CP1256|1256)\b", re.IGNORECASE
)
_ENC002_STR = re.compile(r"\b(windows-1256|cp-?1256|arabic_charset)\b", re.IGNORECASE)


def check_enc002(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag references to legacy code pages and ANSI strings."""
    for line, m in _code_line_matches(lx, _ENC002_CODE):
        yield line, f"Legacy code page or ANSI string reference: {m.group(1)}"
    for s in lx.strings:
        sm = _ENC002_STR.search(s.value)
        if sm:
            yield s.line, f"Legacy code page name in string: {sm.group(1)}"


_ENC003_CODE = re.compile(r"\b\w*(?:iran_?sys(?:tem)?|irsys)\w*\b", re.IGNORECASE)
_ENC003_TEXT = re.compile(r"iran\s*system|ایران\s*سیستم", re.IGNORECASE)


def check_enc003(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag Iran System conversion tables, functions and mentions."""
    for line, m in _code_line_matches(lx, _ENC003_CODE):
        yield line, f"Iran System conversion table or function: {m.group(0)}"
    texts = [(s.line, s.value) for s in lx.strings] + [(c.line, c.text) for c in lx.comments]
    for line, text in texts:
        if _ENC003_TEXT.search(text):
            yield line, "Mentions the Iran System encoding"


# ---------------------------------------------------------------- CHR

_ARABIC_LETTERS = {"ي": "Arabic Yeh 'ي' (U+064A)", "ك": "Arabic Kaf 'ك' (U+0643)"}


def check_chr001(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag Arabic Yeh and Kaf typed into string literals."""
    for s in lx.strings:
        found = [name for ch, name in _ARABIC_LETTERS.items() if ch in s.value]
        if found:
            yield s.line, f"{' and '.join(found)} in string; Persian uses ی and ک"


_CHR_FUNC = re.compile(
    r"\b(?:Chr|WideChar|Char)\s*\(\s*(\$[0-9A-Fa-f]+|[0-9]+)\s*\)", re.IGNORECASE
)


def check_chr002(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag Persian/Arabic characters built from ``#NNNN`` or ``Chr(NNNN)``."""
    # In .dfm files every non-ASCII character is stored as #NNNN; that is
    # the file format, not a risk in the code.
    if src.is_form:
        return
    for s in lx.strings:
        codes = [c for c in s.char_codes if is_persian_code(c)]
        if codes:
            shown = ", ".join(f"#{c}" for c in codes[:4])
            yield s.line, f"Persian/Arabic character built from its code: {shown}"
    for number, text in enumerate(lx.code_lines(), start=1):
        for m in _CHR_FUNC.finditer(text):
            if is_persian_code(_parse_int(m.group(1))):
                yield number, f"Persian/Arabic character built from its code: {m.group(0)}"
                break


# ---------------------------------------------------------------- DATE

_DATE001 = re.compile(
    r"\b\w*(?:shamsi|jalali|miladi|hijri|hejri|khorshidi|persiandate|solardate)\w*\b",
    re.IGNORECASE,
)


def check_date001(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag hand-written Shamsi date functions and variables."""
    for line, m in _code_line_matches(lx, _DATE001):
        yield line, f"Shamsi date function or variable: {m.group(0)}"


_MOD33 = re.compile(r"\bmod\s+33\b", re.IGNORECASE)
_MOD4 = re.compile(r"\bmod\s+4\b", re.IGNORECASE)
_DATE_WORDS = re.compile(
    r"year|sal|date|tarikh|kabis|leap|month|mah|day|rooz|shamsi|jalali", re.IGNORECASE
)
_LEAP_NAMES = re.compile(r"\b\w*(?:kabise|kabiseh|kabisa|isleap)\w*\b", re.IGNORECASE)
_FINGLISH_MONTHS = re.compile(
    r"\b(farvardin|ordibehesht|khordad|mordad|shahrivar|aban|azar|bahman|esfand)\b",
    re.IGNORECASE,
)
# تیر، مهر and دی are also everyday words, so alone they are not enough.
_MONTHS_CLEAR = ("فروردین", "اردیبهشت", "خرداد", "مرداد", "شهریور", "آبان", "آذر", "بهمن", "اسفند")
_MONTHS_AMBIGUOUS = ("تیر", "مهر", "دی")
_MIN_AMBIGUOUS_MONTHS = 2


def _persian_month_names(text: str) -> list[str]:
    words = set(re.findall(r"[؀-ۿ]+", text.replace("ي", "ی")))
    clear = [m for m in _MONTHS_CLEAR if m in words]
    ambiguous = [m for m in _MONTHS_AMBIGUOUS if m in words]
    if clear or len(ambiguous) >= _MIN_AMBIGUOUS_MONTHS:
        return clear + ambiguous
    return []


def check_date002(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag leap-year logic and Shamsi month names."""
    lines = lx.code_lines()
    for number, text in enumerate(lines, start=1):
        if _MOD33.search(text):
            yield number, "Shamsi leap-year logic: mod 33"
            continue
        if _MOD4.search(text):
            window = "\n".join(lines[max(0, number - 3) : number + 2])
            if _DATE_WORDS.search(window):
                yield number, "Leap-year logic next to date code: mod 4"
                continue
        m = _LEAP_NAMES.search(text) or _FINGLISH_MONTHS.search(text)
        if m:
            yield number, f"Leap-year or Shamsi month logic: {m.group(0)}"
    for s in lx.strings:
        months = _persian_month_names(s.value)
        if months:
            yield s.line, f"Shamsi month names in string: {'، '.join(months)}"
        else:
            m = _FINGLISH_MONTHS.search(s.value)
            if m:
                yield s.line, f"Shamsi month name in string: {m.group(0)}"


# ---------------------------------------------------------------- NUM

_PERSIAN_DIGITS = re.compile("[۰-۹٠-٩]")
_DIGIT_CONSTANTS = re.compile(r"(?<![\w$])(1776|1785|1632|1641|1728|1584|\$0?6[Ff]0|\$0?660)\b")


def check_num001(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag Persian/Arabic-Indic digits and digit-conversion constants."""
    for s in lx.strings:
        if _PERSIAN_DIGITS.search(s.value):
            yield s.line, "Persian or Arabic-Indic digits in string"
    if src.is_form:
        return
    for line, m in _code_line_matches(lx, _DIGIT_CONSTANTS):
        yield line, f"Digit conversion constant: {m.group(1)}"


# ---------------------------------------------------------------- STR

_ANSI_DECL = re.compile(
    r"\b([A-Za-z_]\w*(?:\s*,\s*[A-Za-z_]\w*)*)\s*:\s*AnsiString\b", re.IGNORECASE
)
_STR_CALL = re.compile(
    r"\b(Length|Copy|Pos|Delete|Insert|LeftStr|RightStr|MidStr)\s*\(([^;]*)", re.IGNORECASE
)


def check_str001(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag byte-based string functions on AnsiString in files with Persian text."""
    if src.is_form or not _has_persian_text(src, lx):
        return
    names: set[str] = set()
    for m in _ANSI_DECL.finditer(lx.code):
        names.update(n.strip().lower() for n in m.group(1).split(","))
    if not names:
        return
    for number, text in enumerate(lx.code_lines(), start=1):
        for m in _STR_CALL.finditer(text):
            args = {a.lower() for a in re.findall(r"[A-Za-z_]\w*", m.group(2))}
            hit = sorted(args & names)
            if hit:
                yield (
                    number,
                    (
                        f"{m.group(1)}() on AnsiString '{hit[0]}' works on bytes; it only "
                        "matches Persian letters while the text stays in Windows-1256"
                    ),
                )
                break


# ---------------------------------------------------------------- CMP / RTL / SQL

_CMP001 = re.compile(
    r"\b(?:Ansi)?(?:CompareStr|CompareText|SameText|SameStr)\b"
    r"|\b(?:Ansi)?StrL?I?Comp\b"
    r"|\bSorted\s*(?::=|=)\s*True\b"
    r"|\.(?:Custom)?Sort\b",
    re.IGNORECASE,
)


def check_cmp001(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag text comparison and sorting, which depend on collation."""
    for line, m in _code_line_matches(lx, _CMP001):
        yield line, f"Text comparison or sorting: {m.group(0).lstrip('.')}"


_RTL001 = re.compile(r"\bBiDiMode\b|\bbdRightToLeft\w*", re.IGNORECASE)


def check_rtl001(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag right-to-left layout settings."""
    for line, m in _code_line_matches(lx, _RTL001):
        yield line, f"Right-to-left layout setting: {m.group(0)}"


# SQL lives in string literals (and in the SQL.Strings of .dfm forms).
_SQL001 = re.compile(r"\b(?:Arabic|Persian)_(?!CHARSET\b)\w+", re.IGNORECASE)


def check_sql001(src: SourceFile, lx: LexResult) -> Iterator[RawFinding]:
    """Flag Arabic or Persian collations in SQL strings."""
    for s in lx.strings:
        m = _SQL001.search(s.value)
        if m:
            yield s.line, f"Arabic/Persian SQL collation: {m.group(0)}"


# ---------------------------------------------------------------- registry

RULES: tuple[Rule, ...] = (
    Rule(
        "ENC001",
        Severity.HIGH,
        "File is not UTF-8 (read as Windows-1256)",
        "فایل UTF-8 نیست و با Windows-1256 خوانده می‌شود",
        check_enc001,
    ),
    Rule(
        "ENC002",
        Severity.MEDIUM,
        "Reference to a legacy code page or encoding",
        "ارجاع به codepage یا encoding قدیمی",
        check_enc002,
    ),
    Rule(
        "ENC003",
        Severity.HIGH,
        "Iran System conversion table or function",
        "جدول یا تابع تبدیل Iran System",
        check_enc003,
    ),
    Rule(
        "CHR001",
        Severity.HIGH,
        "Arabic Yeh or Kaf in strings",
        "«ي» یا «ك» عربی در رشته‌ها",
        check_chr001,
    ),
    Rule(
        "CHR002",
        Severity.MEDIUM,
        "Persian/Arabic character built from #NNNN or Chr()",
        "کد کاراکتر عربی/فارسی با #NNNN یا Chr()",
        check_chr002,
    ),
    Rule(
        "DATE001",
        Severity.HIGH,
        "Shamsi date function or variable",
        "تابع یا متغیر تاریخ شمسی",
        check_date001,
    ),
    Rule(
        "DATE002",
        Severity.HIGH,
        "Leap-year logic or Shamsi month names",
        "منطق کبیسه یا نام ماه‌های شمسی",
        check_date002,
    ),
    Rule(
        "NUM001",
        Severity.MEDIUM,
        "Persian/Arabic digits or digit conversion",
        "ارقام فارسی یا عربی و تبدیل ارقام",
        check_num001,
    ),
    Rule(
        "STR001",
        Severity.MEDIUM,
        "Length/Copy/Pos on AnsiString in a file with Persian text",
        "Length/Copy/Pos روی AnsiString در فایلی که متن فارسی دارد",
        check_str001,
    ),
    Rule(
        "CMP001", Severity.LOW, "Text comparison or sorting", "مقایسه یا مرتب‌سازی متن", check_cmp001
    ),
    Rule(
        "RTL001",
        Severity.LOW,
        "BiDiMode / right-to-left form settings",
        "تنظیمات BiDiMode و bdRightToLeft در فرم‌ها",
        check_rtl001,
    ),
    Rule(
        "SQL001",
        Severity.MEDIUM,
        "Arabic/Persian collation in SQL",
        "collation عربی یا فارسی در کوئری‌ها",
        check_sql001,
    ),
)

RULES_BY_ID = {rule.id: rule for rule in RULES}

_MAX_SNIPPET = 160


def run_rules(src: SourceFile, lx: LexResult, rules: Iterable[Rule] = RULES) -> list[Finding]:
    """Run ``rules`` on one file, keep one finding per rule and line, and sort them."""
    findings: list[Finding] = []
    lines = src.lines
    for rule in rules:
        seen: set[int] = set()
        for line, message in rule.check(src, lx):
            if line in seen:
                continue
            seen.add(line)
            snippet = lines[line - 1].strip() if 0 < line <= len(lines) else ""
            if len(snippet) > _MAX_SNIPPET:
                snippet = snippet[: _MAX_SNIPPET - 3] + "..."
            findings.append(Finding(src.rel, line, rule.id, rule.severity, message, snippet))
    findings.sort(key=lambda f: (f.path, f.line, f.rule))
    return findings
