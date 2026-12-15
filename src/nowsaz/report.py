"""Render scan results as text or JSON."""

from __future__ import annotations

import json
from typing import Any

from . import __version__
from .analyzer import RULES_BY_ID, ScanResult

# Bump on any breaking change to the JSON report; see docs/json-format.md.
SCHEMA_VERSION = 1


def to_dict(result: ScanResult) -> dict[str, Any]:
    """Build the JSON report structure (schema documented in docs/json-format.md)."""
    return {
        "schema_version": SCHEMA_VERSION,
        "tool": "nowsaz",
        "version": __version__,
        "root": result.root.as_posix(),
        "files_scanned": len(result.files),
        "skipped": [{"path": s.rel, "reason": s.reason} for s in result.skipped],
        "summary": result.counts(),
        "findings": [
            {
                "path": f.path,
                "line": f.line,
                "rule": f.rule,
                "severity": f.severity.value,
                "message": f.message,
                "title_fa": RULES_BY_ID[f.rule].title_fa,
                "snippet": f.snippet,
            }
            for f in result.findings
        ],
    }


def to_json(result: ScanResult) -> str:
    """Render the report as UTF-8-friendly, indented JSON."""
    return json.dumps(to_dict(result), ensure_ascii=False, indent=2)


def to_text(result: ScanResult, lang: str = "en") -> str:
    """Render the report for a terminal; ``lang="fa"`` shows Persian rule titles."""
    out: list[str] = []
    for f in result.findings:
        message = RULES_BY_ID[f.rule].title_fa if lang == "fa" else f.message
        out.append(f"{f.path}:{f.line}: {f.severity.value.upper():<6} {f.rule:<7} {message}")
        if f.snippet:
            out.append(f"    {f.snippet}")
    out.extend(f"{s.rel}: skipped ({s.reason})" for s in result.skipped)
    c = result.counts()
    if out:
        out.append("")
    out.append(
        f"Scanned {len(result.files)} file(s): {c['total']} finding(s) "
        f"(high: {c['high']}, medium: {c['medium']}, low: {c['low']})"
    )
    return "\n".join(out)
