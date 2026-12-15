"""Command line interface: ``nowsaz scan <folder>`` and ``nowsaz rules``."""

from __future__ import annotations

import argparse
import contextlib
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from . import __version__
from .analyzer import RULES, Severity, scan
from .report import to_json, to_text

if TYPE_CHECKING:
    from collections.abc import Sequence

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_ERROR = 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nowsaz",
        description="Find Persian-specific migration risks in legacy Delphi code.",
    )
    parser.add_argument("--version", action="version", version=f"nowsaz {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="scan .pas, .dpr and .dfm files under a folder")
    p_scan.add_argument("path", type=Path, help="folder or single file to scan")
    p_scan.add_argument("--json", action="store_true", help="print the report as JSON")
    p_scan.add_argument(
        "--lang", choices=("en", "fa"), default="en", help="language of text messages"
    )
    p_scan.add_argument(
        "--min-severity",
        choices=[s.value for s in Severity],
        default="low",
        help="hide findings below this severity",
    )
    p_scan.add_argument(
        "--fail-on",
        choices=[*(s.value for s in Severity), "never"],
        default="never",
        help="exit with status 1 when a finding of this severity or higher exists",
    )

    sub.add_parser("rules", help="list the rules")
    return parser


def _use_utf8_stdout() -> None:
    # Windows consoles default to a legacy code page and would crash on Persian text.
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        with contextlib.suppress(OSError, ValueError):
            reconfigure(encoding="utf-8")


def _cmd_rules() -> int:
    for rule in RULES:
        print(f"{rule.id:<8}{rule.severity.value:<8}{rule.title}")
    return EXIT_OK


def _cmd_scan(args: argparse.Namespace) -> int:
    try:
        result = scan(args.path)
    except FileNotFoundError:
        print(f"nowsaz: no such file or folder: {args.path}", file=sys.stderr)
        return EXIT_ERROR

    floor = Severity(args.min_severity).rank
    result.findings = [f for f in result.findings if f.severity.rank >= floor]

    print(to_json(result) if args.json else to_text(result, args.lang))

    if args.fail_on != "never":
        threshold = Severity(args.fail_on).rank
        if any(f.severity.rank >= threshold for f in result.findings):
            return EXIT_FINDINGS
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    """Run the ``nowsaz`` command and return its exit status."""
    _use_utf8_stdout()
    args = _build_parser().parse_args(argv)
    if args.command == "rules":
        return _cmd_rules()
    return _cmd_scan(args)


if __name__ == "__main__":
    raise SystemExit(main())
