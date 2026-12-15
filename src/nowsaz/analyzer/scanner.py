"""Find Delphi source files, read them and detect their encoding."""

from __future__ import annotations

import codecs
import os
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

SOURCE_SUFFIXES = frozenset({".pas", ".dpr", ".dfm"})

# Folders Delphi and version control create that never hold real sources.
SKIPPED_DIRS = frozenset({"__history", "__recovery", "node_modules"})

# Real Delphi units are far smaller; anything bigger is generated data, not code.
MAX_FILE_BYTES = 10 * 1024 * 1024

_ASCII_LIMIT = 0x80


@dataclass(frozen=True)
class SourceFile:
    """A decoded Delphi source file."""

    path: Path
    rel: str
    text: str
    encoding: str
    """One of ``ascii``, ``utf-8``, ``utf-8-sig``, ``utf-16`` or ``cp1256``."""
    first_non_ascii_line: int | None

    @property
    def suffix(self) -> str:
        """Lower-case file extension, such as ``.pas``."""
        return self.path.suffix.lower()

    @property
    def is_form(self) -> bool:
        """Whether this is a ``.dfm`` form file."""
        return self.suffix == ".dfm"

    @property
    def lines(self) -> list[str]:
        """Source lines; index 0 is line 1."""
        return self.text.split("\n")


@dataclass(frozen=True)
class Skipped:
    """A file that was found but could not be analyzed, and why."""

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
        if byte >= _ASCII_LIMIT:
            return data.count(b"\n", 0, idx) + 1
    return None


def read_source(path: Path, rel: str) -> SourceFile | Skipped:
    """Read and decode one file, or say why it was skipped."""
    try:
        size = path.stat().st_size
        if size > MAX_FILE_BYTES:
            return Skipped(rel, f"larger than {MAX_FILE_BYTES // (1024 * 1024)} MB")
        data = path.read_bytes()
    except OSError as exc:
        return Skipped(rel, f"cannot read: {exc.strerror or exc.__class__.__name__}")
    if path.suffix.lower() == ".dfm" and data.startswith(b"TPF0"):
        return Skipped(rel, "binary DFM; convert it to text with Delphi's convert.exe")
    text, encoding = decode(data)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    first = None if encoding in ("ascii", "utf-16") else _first_non_ascii_line(data)
    return SourceFile(path, rel, text, encoding, first)


def iter_source_paths(root: Path) -> Iterator[Path]:
    """Yield Delphi source files under ``root`` in a stable order.

    Symbolic links are not followed, so a scan never reads outside ``root``.
    """
    if root.is_file():
        yield root
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d not in SKIPPED_DIRS)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if path.suffix.lower() in SOURCE_SUFFIXES and not path.is_symlink():
                yield path


def relative_name(path: Path, root: Path) -> str:
    """Name ``path`` relative to the scan root, with forward slashes."""
    if root.is_file():
        return path.name
    return path.relative_to(root).as_posix()
