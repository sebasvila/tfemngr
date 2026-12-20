"""Deterministic synthetic fixture files for P3.2–P3.6 tests and fixtures."""

from __future__ import annotations

import hashlib
import io
import zipfile
from dataclasses import dataclass


@dataclass(frozen=True)
class SyntheticFile:
    filename: str
    media_type: str
    content: bytes
    sha256: str
    size_bytes: int


def _key_text(key: str) -> str:
    return " ".join(str(key).split())[:160] or "fixture"


def _build_pdf(key: str, padding: int = 0) -> bytes:
    clean = _key_text(key)
    chunks: list[bytes] = [b"%PDF-1.4\n"]
    if padding < 0:
        raise ValueError("padding must be non-negative")
    if padding == 1:
        chunks.append(b"\n")
    elif padding == 2:
        chunks.append(b"%\n")
    elif padding > 2:
        chunks.append(b"%" + b" " * (padding - 2) + b"\n")
    body_start = sum(len(item) for item in chunks)
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] "
            b"/Contents 4 0 R >>\nendobj\n"
        ),
        (
            b"4 0 obj\n<< /Length "
            + str(len(f"{clean}\n".encode("ascii", "replace"))).encode("ascii")
            + b" >>\nstream\n"
            + f"{clean}\n".encode("ascii", "replace")
            + b"endstream\nendobj\n"
        ),
    ]
    offsets: list[int] = []
    cursor = body_start
    for obj in objects:
        offsets.append(cursor)
        chunks.append(obj)
        cursor += len(obj)
    xref_offset = cursor
    xref = b"xref\n0 5\n0000000000 65535 f \n"
    for offset in offsets:
        xref += f"{offset:010d} 00000 n \n".encode("ascii")
    chunks.append(xref)
    chunks.append(
        b"trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n"
        + str(xref_offset).encode("ascii")
        + b"\n%%EOF\n"
    )
    return b"".join(chunks)


def synthetic_pdf(key: str, *, exact_size: int | None = None) -> SyntheticFile:
    """Return a deterministic minimal valid PDF, optionally padded to exact bytes."""

    if exact_size is not None:
        if exact_size < 64:
            raise ValueError("exact_size must be at least 64 bytes")
        base = _build_pdf(key)
        if exact_size < len(base):
            raise ValueError("exact_size is smaller than the minimal PDF")
        padding = exact_size - len(base)
        content = _build_pdf(key, padding=padding)
        for _ in range(4):
            if len(content) == exact_size:
                break
            padding += exact_size - len(content)
            if padding < 0:
                break
            content = _build_pdf(key, padding=padding)
        if len(content) != exact_size:
            raise ValueError(f"Could not build exact PDF size {exact_size} (got {len(content)})")
    else:
        clean = _key_text(key)
        # Include a short deterministic comment with the key; keep PDF minimal.
        content = _build_pdf(clean)
    return SyntheticFile(
        filename=f"{_filename_key(key)}-manuscript.pdf",
        media_type="application/pdf",
        content=content,
        sha256=hashlib.sha256(content).hexdigest(),
        size_bytes=len(content),
    )


def _filename_key(key: str) -> str:
    safe = "".join(char if char.isalnum() or char in {"-", "_"} else "-" for char in key)
    return (safe.strip("-_") or "fixture")[:80]


def _zip_archive(key: str, padding_bytes: int = 0) -> bytes:
    clean = _key_text(key)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        info = zipfile.ZipInfo("manifest.txt", date_time=(1980, 1, 1, 0, 0, 0))
        info.external_attr = 0o600 << 16
        info.create_system = 0
        archive.writestr(info, f"OficinaTFE fixture auxiliary archive\nkey={clean}\n")
        if padding_bytes > 0:
            pad_info = zipfile.ZipInfo("padding.bin", date_time=(1980, 1, 1, 0, 0, 0))
            pad_info.external_attr = 0o600 << 16
            pad_info.create_system = 0
            archive.writestr(pad_info, b"p" * padding_bytes)
    return buffer.getvalue()


def synthetic_auxiliary_zip(key: str, *, exact_size: int | None = None) -> SyntheticFile:
    """Return a deterministic valid ZIP archive, optionally exact-sized."""

    if exact_size is not None:
        if exact_size < 64:
            raise ValueError("exact_size must be at least 64 bytes")
        base = _zip_archive(key)
        if exact_size < len(base):
            raise ValueError("exact_size is smaller than the minimal ZIP")
        padding = exact_size - len(base)
        content = _zip_archive(key, padding_bytes=padding)
        for _ in range(4):
            if len(content) == exact_size:
                break
            padding += exact_size - len(content)
            if padding < 0:
                break
            content = _zip_archive(key, padding_bytes=padding)
        if len(content) != exact_size:
            raise ValueError(f"Could not build exact ZIP size {exact_size} (got {len(content)})")
    else:
        content = _zip_archive(key)
    return SyntheticFile(
        filename=f"{_filename_key(key)}-auxiliary.zip",
        media_type="application/zip",
        content=content,
        sha256=hashlib.sha256(content).hexdigest(),
        size_bytes=len(content),
    )


__all__ = ["SyntheticFile", "synthetic_auxiliary_zip", "synthetic_pdf"]
