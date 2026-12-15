from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from nowsaz import __version__
from nowsaz.cli import EXIT_ERROR, EXIT_FINDINGS, EXIT_OK, main

from .helpers import EXAMPLES


def test_scan_text_report(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["scan", str(EXAMPLES)]) == EXIT_OK
    out = capsys.readouterr().out
    assert "Customers.pas:17: HIGH   CHR001" in out
    assert out.rstrip().splitlines()[-1].startswith("Scanned 7 file(s):")


def test_scan_text_report_in_persian(capsys: pytest.CaptureFixture[str]) -> None:
    main(["scan", str(EXAMPLES / "Customers.pas"), "--lang", "fa"])
    assert "«ي» یا «ك» عربی در رشته‌ها" in capsys.readouterr().out


def test_scan_json_report(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["scan", str(EXAMPLES), "--json"]) == EXIT_OK
    data = json.loads(capsys.readouterr().out)
    assert data["tool"] == "nowsaz"
    assert data["schema_version"] == 1
    assert data["version"] == __version__
    assert data["files_scanned"] == 7
    assert data["summary"]["total"] == len(data["findings"])
    first = data["findings"][0]
    assert set(first) == {"path", "line", "rule", "severity", "message", "title_fa", "snippet"}


def test_min_severity_filters(capsys: pytest.CaptureFixture[str]) -> None:
    main(["scan", str(EXAMPLES), "--json", "--min-severity", "high"])
    data = json.loads(capsys.readouterr().out)
    assert {f["severity"] for f in data["findings"]} == {"high"}
    assert data["summary"]["low"] == data["summary"]["medium"] == 0


@pytest.mark.parametrize(
    ("target", "fail_on", "code"),
    [
        ("Clean.pas", "low", EXIT_OK),
        ("Customers.pas", "high", EXIT_FINDINGS),
        ("IranSystem.pas", "never", EXIT_OK),
        ("Project1.dpr", "low", EXIT_FINDINGS),
    ],
)
def test_fail_on_exit_codes(
    target: str, fail_on: str, code: int, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["scan", str(EXAMPLES / target), "--fail-on", fail_on]) == code


def test_missing_path(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    assert main(["scan", str(tmp_path / "nope")]) == EXIT_ERROR
    assert "no such file or folder" in capsys.readouterr().err


def test_skipped_files_are_reported(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    (tmp_path / "Form.dfm").write_bytes(b"TPF0\x00")
    main(["scan", str(tmp_path)])
    assert "Form.dfm: skipped (binary DFM" in capsys.readouterr().out


def test_rules_command(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["rules"]) == EXIT_OK
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 12
    assert lines[0].startswith("ENC001  high")


def test_command_is_required() -> None:
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == EXIT_ERROR


def test_python_dash_m_entry_point() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "nowsaz", "--version"], capture_output=True, text=True, check=True
    )
    assert proc.stdout.strip() == f"nowsaz {__version__}"
