"""One positive and at least one negative case per rule."""

from __future__ import annotations

import pytest

from nowsaz.analyzer import RULES, RULES_BY_ID, Severity
from nowsaz.analyzer.rules import is_persian_code

from .helpers import findings_for, rules_for


def test_registry_has_the_twelve_rules_from_the_design_doc() -> None:
    assert [r.id for r in RULES] == [
        "ENC001",
        "ENC002",
        "ENC003",
        "CHR001",
        "CHR002",
        "DATE001",
        "DATE002",
        "NUM001",
        "STR001",
        "CMP001",
        "RTL001",
        "SQL001",
    ]
    assert all(r.title and r.title_fa for r in RULES)


@pytest.mark.parametrize(
    ("rule", "severity"),
    [
        ("ENC001", "high"),
        ("ENC002", "medium"),
        ("ENC003", "high"),
        ("CHR001", "high"),
        ("CHR002", "medium"),
        ("DATE001", "high"),
        ("DATE002", "high"),
        ("NUM001", "medium"),
        ("STR001", "medium"),
        ("CMP001", "low"),
        ("RTL001", "low"),
        ("SQL001", "medium"),
    ],
)
def test_severities_match_the_design_doc(rule: str, severity: str) -> None:
    assert RULES_BY_ID[rule].severity is Severity(severity)


# ENC001 ------------------------------------------------------------------


def test_enc001_flags_cp1256_files() -> None:
    assert "ENC001" in rules_for("S := 'x';", encoding="cp1256")


@pytest.mark.parametrize("encoding", ["ascii", "utf-8", "utf-8-sig", "utf-16"])
def test_enc001_ignores_unicode_files(encoding: str) -> None:
    assert "ENC001" not in rules_for("S := 'x';", encoding=encoding)


# ENC002 ------------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        "var S: AnsiString;",
        "CP := CP_ACP;",
        "SetCodePage(S, 1256, False);",
        "{$CODEPAGE 1256}",
        "Enc := TEncoding.GetEncoding('windows-1256');",
    ],
)
def test_enc002_positive(code: str) -> None:
    assert "ENC002" in rules_for(code)


@pytest.mark.parametrize("code", ["var S: string;", "X := 12560;", "// AnsiString in a comment"])
def test_enc002_negative(code: str) -> None:
    assert "ENC002" not in rules_for(code)


# ENC003 ------------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        "T := IranSystemTable[C];",
        "S := Iran_Sys2Win(S);",
        "Fmt := 'Iran System';",
        "{ converts from ایران سیستم }",
    ],
)
def test_enc003_positive(code: str) -> None:
    assert "ENC003" in rules_for(code)


def test_enc003_negative() -> None:
    assert "ENC003" not in rules_for("Iran := 'Tehran'; System.Exit;")


# CHR001 ------------------------------------------------------------------


@pytest.mark.parametrize("code", ["S := 'علي';", "S := 'كتاب';", "S := 'x'#1610;"])
def test_chr001_positive(code: str) -> None:
    assert "CHR001" in rules_for(code)


@pytest.mark.parametrize("code", ["S := 'علی کتاب';", "// علي in a comment", "X := 1610;"])
def test_chr001_negative(code: str) -> None:
    assert "CHR001" not in rules_for(code)


def test_chr001_message_names_both_letters() -> None:
    [finding] = [f for f in findings_for("S := 'كي';") if f.rule == "CHR001"]
    assert "Yeh" in finding.message
    assert "Kaf" in finding.message


# CHR002 ------------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    ["C := #1740;", "C := #$06CC;", "C := Chr(1705);", "C := WideChar($06A9);", "Z := #8204;"],
)
def test_chr002_positive(code: str) -> None:
    assert "CHR002" in rules_for(code)


@pytest.mark.parametrize("code", ["S := #13#10;", "C := Chr(65);", "C := Chr(Ord(X) + 1);"])
def test_chr002_negative(code: str) -> None:
    assert "CHR002" not in rules_for(code)


def test_chr002_is_off_in_dfm_files() -> None:
    assert "CHR002" not in rules_for("Caption = #1593#1604#1740", name="Form.dfm")


@pytest.mark.parametrize(
    ("value", "expected"),
    [(0x0627, True), (0x06CC, True), (0x200C, True), (0xFEF5, True), (65, False), (0x0590, False)],
)
def test_is_persian_code(value: int, expected: bool) -> None:
    assert is_persian_code(value) is expected


# DATE001 -----------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    ["D := MiladiToShamsi(Now);", "var JalaliDate: string;", "X := HijriYear;"],
)
def test_date001_positive(code: str) -> None:
    assert "DATE001" in rules_for(code)


@pytest.mark.parametrize("code", ["D := Now;", "S := 'Shamsi';", "// MiladiToShamsi"])
def test_date001_negative(code: str) -> None:
    assert "DATE001" not in rules_for(code)


# DATE002 -----------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        "Leap := Y mod 33 in [1, 5];",
        "if Year mod 4 = 0 then",
        "if IsKabise(Y) then",
        "M := Esfand;",
        "S := 'اول فروردین';",
        "S := 'مهر و دی';",
        "S := 'Farvardin';",
    ],
)
def test_date002_positive(code: str) -> None:
    assert "DATE002" in rules_for(code)


@pytest.mark.parametrize(
    "code",
    ["Page := Index mod 4;", "S := 'تیر چراغ برق';", "S := 'mehr';", "X := Y mod 330;"],
)
def test_date002_negative(code: str) -> None:
    assert "DATE002" not in rules_for(code)


def test_date002_mod4_uses_nearby_lines() -> None:
    code = "S := Sal;\nX := 1;\nif S mod 4 = 0 then"
    assert any(f.rule == "DATE002" and f.line == 3 for f in findings_for(code))


# NUM001 ------------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        "S := '۱۴۰۳';",
        "S := '٢٠٢٤';",
        "C := Chr(Ord(C) + 1728);",
        "if Ord(C) >= 1776 then",
        "Base := $06F0;",
    ],
)
def test_num001_positive(code: str) -> None:
    assert "NUM001" in rules_for(code)


@pytest.mark.parametrize("code", ["S := '1403';", "X := 17760;", "Y := A1776;"])
def test_num001_negative(code: str) -> None:
    assert "NUM001" not in rules_for(code)


# STR001 ------------------------------------------------------------------

STR_UNIT = """
var
  Name, City: AnsiString;
  Wide: string;
begin
  Caption := 'نام';
  N := Length(Name);
  P := Pos('-', City);
  W := Length(Wide);
end;
"""


def test_str001_flags_only_ansistring_variables() -> None:
    lines = {f.line for f in findings_for(STR_UNIT) if f.rule == "STR001"}
    assert lines == {7, 8}


def test_str001_needs_persian_text_in_the_file() -> None:
    assert "STR001" not in rules_for(STR_UNIT.replace("'نام'", "'Name'"))


def test_str001_counts_cp1256_files_as_persian() -> None:
    code = STR_UNIT.replace("'نام'", "'Name'")
    assert "STR001" in rules_for(code, encoding="cp1256")


# CMP001 ------------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        "if CompareStr(A, B) = 0 then",
        "if AnsiCompareText(A, B) < 0 then",
        "if SameText(A, B)",
        "List.Sort;",
        "Sorted = True",
        "R := StrIComp(P, Q);",
    ],
)
def test_cmp001_positive(code: str) -> None:
    assert "CMP001" in rules_for(code)


@pytest.mark.parametrize("code", ["Sorted := False;", "if A = B then", "Sorter := nil;"])
def test_cmp001_negative(code: str) -> None:
    assert "CMP001" not in rules_for(code)


# RTL001 ------------------------------------------------------------------


@pytest.mark.parametrize("code", ["BiDiMode = bdRightToLeft", "Mode := bdRightToLeftReadingOnly;"])
def test_rtl001_positive(code: str) -> None:
    assert "RTL001" in rules_for(code)


@pytest.mark.parametrize("code", ["ParentBiDiMode = False", "S := 'BiDiMode';"])
def test_rtl001_negative(code: str) -> None:
    assert "RTL001" not in rules_for(code)


# SQL001 ------------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        "Q := 'SELECT * FROM T ORDER BY N COLLATE Arabic_CI_AS';",
        "Q := 'CREATE TABLE T (N NVARCHAR(50) COLLATE Persian_100_CI_AI)';",
    ],
)
def test_sql001_positive(code: str) -> None:
    assert "SQL001" in rules_for(code)


@pytest.mark.parametrize(
    "code",
    ["Font.Charset = ARABIC_CHARSET", "Q := 'SELECT * FROM Arabic';", "X := Arabic_CI_AS;"],
)
def test_sql001_negative(code: str) -> None:
    assert "SQL001" not in rules_for(code)


# Cross-cutting -----------------------------------------------------------


def test_one_finding_per_rule_per_line() -> None:
    found = findings_for("S := 'علي' + 'كي' + 'ي';")
    assert len([f for f in found if f.rule == "CHR001"]) == 1


def test_findings_are_sorted_and_carry_snippets() -> None:
    found = findings_for("A := CompareStr(X, Y);\nS := 'علي';")
    assert [(f.line, f.rule) for f in found] == [(1, "CMP001"), (2, "CHR001")]
    assert found[1].snippet == "S := 'علي';"


def test_long_snippets_are_truncated() -> None:
    [finding] = findings_for("S := 'علي" + "x" * 300 + "';")
    assert len(finding.snippet) == 160
    assert finding.snippet.endswith("...")
