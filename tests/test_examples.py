"""The example project is the analyzer's acceptance test: every file states
the rules it must trigger, and nothing else may fire."""

from __future__ import annotations

import pytest

from nowsaz.analyzer import ScanResult, scan

from .helpers import EXAMPLES

EXPECTED: dict[str, set[str]] = {
    "Clean.pas": set(),
    "Customers.pas": {"CHR001", "CHR002", "ENC002", "STR001", "CMP001", "SQL001"},
    "IranSystem.pas": {"ENC002", "ENC003"},
    "Legacy1256.pas": {"ENC001", "CHR001", "DATE001"},
    "MainForm.dfm": {"RTL001", "ENC002", "CHR001", "CMP001", "SQL001"},
    "Project1.dpr": {"DATE001", "ENC003", "RTL001"},
    "ShamsiDate.pas": {"DATE001", "DATE002", "NUM001"},
}


@pytest.fixture(scope="module")
def result() -> ScanResult:
    return scan(EXAMPLES)


def test_every_example_is_listed(result: ScanResult) -> None:
    assert sorted(f.rel for f in result.files) == sorted(EXPECTED)
    assert result.skipped == []


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_example_rules(result: ScanResult, name: str) -> None:
    found = {f.rule for f in result.findings if f.path == name}
    assert found == EXPECTED[name]


def test_all_twelve_rules_are_exercised(result: ScanResult) -> None:
    assert len({f.rule for f in result.findings}) == 12


@pytest.mark.parametrize(
    ("name", "line", "rule"),
    [
        ("Legacy1256.pas", 14, "ENC001"),
        ("ShamsiDate.pas", 26, "DATE002"),
        ("ShamsiDate.pas", 34, "DATE002"),
        ("Customers.pas", 17, "CHR001"),
        ("Customers.pas", 41, "STR001"),
        ("MainForm.dfm", 13, "CHR001"),
        ("MainForm.dfm", 21, "SQL001"),
    ],
)
def test_example_finding_lines(result: ScanResult, name: str, line: int, rule: str) -> None:
    assert any(f.path == name and f.line == line and f.rule == rule for f in result.findings)
