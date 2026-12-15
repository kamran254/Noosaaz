"""Phase 1: the Persian risk analyzer for Delphi code."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .lexer import lex
from .rules import RULES, RULES_BY_ID, Finding, Rule, Severity, run_rules
from .scanner import Skipped, SourceFile, iter_source_paths, read_source, relative_name

__all__ = [
    "RULES",
    "RULES_BY_ID",
    "Finding",
    "Rule",
    "ScanResult",
    "Severity",
    "Skipped",
    "SourceFile",
    "scan",
    "scan_source",
]


@dataclass
class ScanResult:
    """Everything one scan found."""

    root: Path
    files: list[SourceFile] = field(default_factory=list)
    skipped: list[Skipped] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        """Number of findings per severity, plus ``total``."""
        counts = {s.value: 0 for s in sorted(Severity, key=lambda s: -s.rank)}
        for f in self.findings:
            counts[f.severity.value] += 1
        counts["total"] = len(self.findings)
        return counts


def scan_source(src: SourceFile, rules: list[Rule] | None = None) -> list[Finding]:
    """Run the rules (all of them by default) on one decoded file."""
    return run_rules(src, lex(src.text), RULES if rules is None else rules)


def scan(root: Path | str, rules: list[Rule] | None = None) -> ScanResult:
    """Scan a Delphi file or folder and return every finding."""
    root = Path(root)
    if not root.exists():
        raise FileNotFoundError(root)
    result = ScanResult(root=root)
    for path in iter_source_paths(root):
        item = read_source(path, relative_name(path, root))
        if isinstance(item, Skipped):
            result.skipped.append(item)
            continue
        result.files.append(item)
        result.findings.extend(scan_source(item, rules))
    return result
