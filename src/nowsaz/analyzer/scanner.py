"""Find Delphi source files, read them and detect their encoding."""

from __future__ import annotations

import codecs
import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

SOURCE_SUFFIXES = frozenset({".pas", ".dpr", ".dfm"})

# Folders Delphi and version control create that never hold real sources.
SKIPPED_DIRS = frozenset({"__history", "__recovery", "node_modules"})


@dataclass(frozen=True)
class SourceFile:
    path: Path
    rel: str
    text: str
    encoding: str
    """One of ``ascii``, ``utf-8``, ``utf-8-sig``, ``utf-16`` or ``cp1256``."""
    first_non_ascii_line: int | None

    @property
    def suffix(self) -> str:
        return self.path.suffix.lower()

    @property
    def is_form(self) -> bool:
        return self.suffix == ".dfm"

    @property
    def lines(self) -> list[str]:
        return self.text.split("\n")


@dataclass(frozen=True)
class Skipped:
    rel: str
    reason: str


def decode(data: bytes) -> tuple[str, str]:
    """Decode source bytes and return ``(text, encoding)``.

    Old Delphi code (before Delphi 2009) is usually stored in the Windows ANSI
    code page, which for Persian systems is Windows-1256. Anything that is not
    valid UTF-8 is therefore decoded as Windows-1256.
    """
    if data.startswith(codecs.BOM_UTF8):
        return data[len(codecs.BOM_UTF8) :].decode("utf-8", errors="replace"), "utf-8-sig"
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16", errors="replace"), "utf-16"
    if data.isascii():
        return data.decode("ascii"), "ascii"
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return data.decode("cp1256", errors="replace"), "cp1256"


def _first_non_ascii_line(data: bytes) -> int | None:
    for idx, byte in enumerate(data):
        if byte >= 0x80:
            return data.count(b"\n", 0, idx) + 1
    return None


def read_source(path: Path, rel: str) -> SourceFile | Skipped:
    data = path.read_bytes()
    if path.suffix.lower() == ".dfm" and data.startswith(b"TPF0"):
        return Skipped(rel, "binary DFM; convert it to text with Delphi's convert.exe")
    text, encoding = decode(data)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    first = None if encoding in ("ascii", "utf-16") else _first_non_ascii_line(data)
    return SourceFile(path, rel, text, encoding, first)


def iter_source_paths(root: Path) -> Iterator[Path]:
    """Yield Delphi source files under ``root`` in a stable order."""
    if root.is_file():
        yield root
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d not in SKIPPED_DIRS)
        for name in sorted(filenames):
            if Path(name).suffix.lower() in SOURCE_SUFFIXES:
                yield Path(dirpath) / name


def relative_name(path: Path, root: Path) -> str:
    if root.is_file():
        return path.name
    return path.relative_to(root).as_posix()
