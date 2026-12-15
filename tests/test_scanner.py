from __future__ import annotations

import codecs
from pathlib import Path

import pytest

from nowsaz.analyzer import scan
from nowsaz.analyzer.scanner import Skipped, SourceFile, decode, iter_source_paths, read_source


def test_decode_ascii() -> None:
    assert decode(b"unit A;") == ("unit A;", "ascii")


def test_decode_utf8() -> None:
    assert decode("سلام".encode()) == ("سلام", "utf-8")


def test_decode_utf8_bom() -> None:
    assert decode(codecs.BOM_UTF8 + "سلام".encode()) == ("سلام", "utf-8-sig")


def test_decode_utf16() -> None:
    assert decode("سلام".encode("utf-16")) == ("سلام", "utf-16")


def test_decode_falls_back_to_cp1256() -> None:
    assert decode("تاريخ".encode("cp1256")) == ("تاريخ", "cp1256")


def test_read_source_normalizes_newlines_and_finds_first_non_ascii_line(tmp_path: Path) -> None:
    path = tmp_path / "A.pas"
    path.write_bytes("unit A;\r\n\r\nS := 'تاريخ';\r\n".encode("cp1256"))
    src = read_source(path, "A.pas")
    assert isinstance(src, SourceFile)
    assert "\r" not in src.text
    assert src.encoding == "cp1256"
    assert src.first_non_ascii_line == 3


def test_binary_dfm_is_skipped(tmp_path: Path) -> None:
    path = tmp_path / "Form.dfm"
    path.write_bytes(b"TPF0\x06TForm1\x05Form1")
    assert isinstance(read_source(path, "Form.dfm"), Skipped)


def test_iter_source_paths_filters_and_skips_backup_dirs(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "__history").mkdir()
    (tmp_path / ".git").mkdir()
    for rel in (
        "src/B.pas",
        "src/A.PAS",
        "src/Form.dfm",
        "P.dpr",
        "readme.txt",
        "__history/B.pas.~1~",
        "__history/Old.pas",
        ".git/X.pas",
    ):
        (tmp_path / rel).write_text("x")
    found = [p.relative_to(tmp_path).as_posix() for p in iter_source_paths(tmp_path)]
    assert found == ["P.dpr", "src/A.PAS", "src/B.pas", "src/Form.dfm"]


def test_scan_single_file(examples_dir: Path) -> None:
    result = scan(examples_dir / "Clean.pas")
    assert [f.rel for f in result.files] == ["Clean.pas"]
    assert result.findings == []


def test_scan_missing_path_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        scan(tmp_path / "missing")


def test_oversized_file_is_skipped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("nowsaz.analyzer.scanner.MAX_FILE_BYTES", 10)
    big = tmp_path / "Big.pas"
    big.write_text("unit Big; interface implementation end.", encoding="ascii")
    item = read_source(big, "Big.pas")
    assert isinstance(item, Skipped)
    assert "larger than" in item.reason


def test_unreadable_file_is_skipped(tmp_path: Path) -> None:
    item = read_source(tmp_path / "Gone.pas", "Gone.pas")
    assert isinstance(item, Skipped)
    assert item.reason.startswith("cannot read")


def test_symlinks_are_not_followed(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "Secret.pas").write_text("unit Secret;", encoding="ascii")
    root = tmp_path / "root"
    root.mkdir()
    (root / "Real.pas").write_text("unit Real;", encoding="ascii")
    try:
        (root / "Link.pas").symlink_to(outside / "Secret.pas")
        (root / "linkdir").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("this platform cannot create symlinks")
    assert [p.name for p in iter_source_paths(root)] == ["Real.pas"]
