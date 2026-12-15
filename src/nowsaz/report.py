"""Render scan results as text or JSON."""

from __future__ import annotations

import json
from typing import Any

from . import __version__
from .analyzer import RULES_BY_ID, ScanResult


def to_dict(result: ScanResult) -> dict[str, Any]:
    return {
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
    return json.dumps(to_dict(result), ensure_ascii=False, indent=2)


def to_text(result: ScanResult, lang: str = "en") -> str:
    out: list[str] = []
    for f in result.findings:
        message = RULES_BY_ID[f.rule].title_fa if lang == "fa" else f.message
        out.append(f"{f.path}:{f.line}: {f.severity.value.upper():<6} {f.rule:<7} {message}")
        if f.snippet:
            out.append(f"    {f.snippet}")
    for s in result.skipped:
        out.append(f"{s.rel}: skipped ({s.reason})")
    c = result.counts()
    if out:
        out.append("")
    out.append(
        f"Scanned {len(result.files)} file(s): {c['total']} finding(s) "
        f"(high: {c['high']}, medium: {c['medium']}, low: {c['low']})"
    )
    return "\n".join(out)
