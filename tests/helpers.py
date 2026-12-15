"""Helpers shared by the tests."""

from __future__ import annotations

from pathlib import Path

from nowsaz.analyzer import Finding, scan_source
from nowsaz.analyzer.scanner import SourceFile

EXAMPLES = Path(__file__).resolve().parent.parent / "examples" / "delphi"


def source(text: str, name: str = "Unit1.pas", encoding: str = "utf-8") -> SourceFile:
    """Build an in-memory SourceFile for rule tests."""
    return SourceFile(Path(name), name, text, encoding, None)


def findings_for(text: str, name: str = "Unit1.pas", encoding: str = "utf-8") -> list[Finding]:
    return scan_source(source(text, name, encoding))


def rules_for(text: str, name: str = "Unit1.pas", encoding: str = "utf-8") -> set[str]:
    return {f.rule for f in findings_for(text, name, encoding)}
