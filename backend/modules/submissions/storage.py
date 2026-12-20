"""Content-addressed storage port and local filesystem implementation."""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
import stat
from collections.abc import Iterator
from pathlib import Path
from typing import BinaryIO, Protocol

from backend.shared.ids import new_uuid7_str

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_STORAGE_KEY_RE = re.compile(r"^objects/sha256/([0-9a-f]{2})/([0-9a-f]{62})$")
_CHUNK_SIZE = 1024 * 1024


class StorageError(RuntimeError):
    """Base storage port failure."""


class StorageUnavailableError(StorageError):
    """Storage could not complete an operation due to an I/O or layout failure."""


class StorageIntegrityError(StorageError):
    """A stored object is missing, unsafe, or does not match recorded metadata."""


class StoragePort(Protocol):
    """Storage boundary used by submissions and operational tooling."""

    def create_temp_path(self) -> Path: ...

    def reserve_temp_path(self) -> Path: ...

    def finalize(self, temp_path: Path, *, sha256: str, size_bytes: int) -> str: ...

    def open_read(self, storage_key: str) -> BinaryIO: ...

    def check_object(self, storage_key: str, *, expected_size: int) -> None: ...

    def verify_object(
        self,
        storage_key: str,
        *,
        expected_size: int,
        expected_sha256: str,
    ) -> bool: ...

    def reference_problem(
        self,
        storage_key: str,
        *,
        expected_size: int,
        expected_sha256: str,
    ) -> str | None: ...

    def remove_temp(self, temp_path: Path) -> None: ...

    def iter_temp_files(self) -> Iterator[Path]: ...

    def iter_objects(self) -> Iterator[tuple[str, Path]]: ...

    def delete_object(self, storage_key: str) -> bool: ...

    def storage_key_for(self, sha256: str) -> str: ...

    @property
    def root(self) -> Path: ...

    @property
    def tmp_dir(self) -> Path: ...

    @property
    def objects_dir(self) -> Path: ...


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


class LocalContentAddressedStorage:
    """Local content-addressed volume under ``settings.files_root``."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser()
        self.tmp_dir = self.root / "tmp"
        self.objects_dir = self.root / "objects" / "sha256"

    def _ensure_dir(self, path: Path) -> None:
        current = path
        chain: list[Path] = []
        while True:
            chain.append(current)
            if current == self.root or current.parent == current:
                break
            current = current.parent
        for directory in reversed(chain):
            if directory.is_symlink():
                raise StorageUnavailableError("Storage directories cannot be symbolic links.")
            try:
                directory.mkdir(mode=0o700, exist_ok=True)
            except OSError as exc:
                raise StorageUnavailableError("Storage directory is unavailable.") from exc
            try:
                info = directory.lstat()
            except OSError as exc:
                raise StorageUnavailableError("Storage directory is unavailable.") from exc
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise StorageUnavailableError("Storage directory is unsafe.")
            with contextlib.suppress(OSError):
                directory.chmod(0o700)

    def _ensure_layout(self) -> None:
        self._ensure_dir(self.root)
        self._ensure_dir(self.root / "objects")
        self._ensure_dir(self.objects_dir)
        self._ensure_dir(self.tmp_dir)

    def storage_key_for(self, sha256: str) -> str:
        value = sha256.lower()
        if not _SHA256_RE.fullmatch(value):
            raise StorageError("Invalid content checksum.")
        return f"objects/sha256/{value[:2]}/{value[2:]}"

    def _path_for_key(self, storage_key: str) -> Path:
        match = _STORAGE_KEY_RE.fullmatch(storage_key)
        if match is None:
            raise StorageError("Invalid storage key.")
        return self.objects_dir / match.group(1) / match.group(2)

    @staticmethod
    def _require_regular(path: Path, *, missing_code: str = "MISSING") -> os.stat_result:
        try:
            info = path.lstat()
        except FileNotFoundError:
            if missing_code == "MISSING":
                raise StorageIntegrityError("The stored object is missing.") from None
            raise StorageUnavailableError("The storage path is missing.") from None
        except OSError as exc:
            raise StorageUnavailableError("The storage path is unavailable.") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            raise StorageIntegrityError("The storage path is not a regular file.")
        return info

    def create_temp_path(self) -> Path:
        self._ensure_layout()
        path = self.tmp_dir / f"{new_uuid7_str()}.part"
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        try:
            descriptor = os.open(path, flags, 0o600)
        except OSError as exc:
            raise StorageUnavailableError("Storage temporary file could not be created.") from exc
        try:
            with contextlib.suppress(OSError):
                os.fchmod(descriptor, 0o600)
        finally:
            os.close(descriptor)
        return path

    def reserve_temp_path(self) -> Path:
        return self.create_temp_path()

    def create_temp_file(self) -> Path:
        return self.create_temp_path()

    def finalize(self, temp_path: Path, *, sha256: str, size_bytes: int) -> str:
        self._ensure_layout()
        expected_sha = sha256.lower()
        if not _SHA256_RE.fullmatch(expected_sha):
            raise StorageError("Invalid content checksum.")
        if size_bytes < 1:
            raise StorageIntegrityError("The temporary file is empty.")
        try:
            raw_info = temp_path.lstat()
        except FileNotFoundError as exc:
            raise StorageUnavailableError("The temporary file is unavailable.") from exc
        except OSError as exc:
            raise StorageUnavailableError("The temporary file is unavailable.") from exc
        if stat.S_ISLNK(raw_info.st_mode) or not stat.S_ISREG(raw_info.st_mode):
            raise StorageIntegrityError("The temporary path is not a regular file.")
        try:
            temp_resolved = temp_path.resolve(strict=True)
        except (FileNotFoundError, OSError) as exc:
            raise StorageUnavailableError("The temporary file is unavailable.") from exc
        if temp_resolved.parent != self.tmp_dir.resolve():
            raise StorageUnavailableError("The temporary file is outside the staging area.")
        info = self._require_regular(temp_resolved, missing_code="TEMP")
        if info.st_size != size_bytes:
            raise StorageIntegrityError("The temporary file size does not match the upload.")
        try:
            actual_sha = _sha256_file(temp_resolved)
        except OSError as exc:
            raise StorageUnavailableError("The temporary file could not be read.") from exc
        if actual_sha != expected_sha:
            raise StorageIntegrityError("The temporary file checksum does not match the upload.")
        storage_key = self.storage_key_for(expected_sha)
        target = self._path_for_key(storage_key)
        self._ensure_dir(target.parent)
        if target.exists() or target.is_symlink():
            self._require_regular(target)
        try:
            with temp_resolved.open("rb") as handle:
                os.fsync(handle.fileno())
            temp_resolved.replace(target)
            target.chmod(0o600)
            dir_flags = os.O_RDONLY
            if hasattr(os, "O_DIRECTORY"):
                dir_flags |= os.O_DIRECTORY
            try:
                dir_fd = os.open(target.parent, dir_flags)
            except OSError as exc:
                raise StorageUnavailableError("The storage directory could not be opened.") from exc
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except StorageError:
            raise
        except OSError as exc:
            raise StorageUnavailableError("The stored object could not be finalized.") from exc
        return storage_key

    def open_read(self, storage_key: str) -> BinaryIO:
        path = self._path_for_key(storage_key)
        self._require_regular(path)
        try:
            return path.open("rb")
        except OSError as exc:
            raise StorageUnavailableError("The stored object could not be opened.") from exc

    def open(self, storage_key: str) -> BinaryIO:
        return self.open_read(storage_key)

    def check_object(self, storage_key: str, *, expected_size: int) -> None:
        path = self._path_for_key(storage_key)
        info = self._require_regular(path)
        if info.st_size != expected_size:
            raise StorageIntegrityError("The stored object size does not match its metadata.")

    def reference_problem(
        self,
        storage_key: str,
        *,
        expected_size: int,
        expected_sha256: str,
    ) -> str | None:
        try:
            path = self._path_for_key(storage_key)
        except StorageError:
            return "INVALID_KEY"
        try:
            info = path.lstat()
        except FileNotFoundError:
            return "MISSING"
        except OSError as exc:
            raise StorageUnavailableError("The storage path is unavailable.") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            return "NOT_REGULAR"
        if info.st_size != expected_size:
            return "SIZE_MISMATCH"
        try:
            actual = _sha256_file(path)
        except OSError as exc:
            raise StorageUnavailableError("The stored object could not be read.") from exc
        if actual != expected_sha256:
            return "CHECKSUM_MISMATCH"
        return None

    def verify_object(
        self,
        storage_key: str,
        *,
        expected_size: int,
        expected_sha256: str,
    ) -> bool:
        return (
            self.reference_problem(
                storage_key,
                expected_size=expected_size,
                expected_sha256=expected_sha256,
            )
            is None
        )

    def verify(
        self,
        storage_key: str,
        *,
        expected_size: int,
        expected_sha256: str,
    ) -> bool:
        return self.verify_object(
            storage_key,
            expected_size=expected_size,
            expected_sha256=expected_sha256,
        )

    def remove_temp(self, temp_path: Path) -> None:
        try:
            resolved_parent = temp_path.parent.resolve(strict=False)
        except OSError:
            return
        if resolved_parent != self.tmp_dir.resolve(strict=False):
            raise StorageError("Refusing to remove a file outside the temporary area.")
        try:
            info = temp_path.lstat()
        except FileNotFoundError:
            return
        except OSError as exc:
            raise StorageUnavailableError("The temporary file is unavailable.") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            raise StorageError("Refusing to remove an unsafe temporary path.")
        try:
            temp_path.unlink()
        except FileNotFoundError:
            return
        except OSError as exc:
            raise StorageUnavailableError("The temporary file could not be removed.") from exc

    def iter_temp_files(self) -> Iterator[Path]:
        if not self.tmp_dir.exists():
            return
        if self.tmp_dir.is_symlink() or not self.tmp_dir.is_dir():
            raise StorageUnavailableError("The temporary storage directory is unsafe.")
        for path in sorted(self.tmp_dir.iterdir(), key=lambda item: item.name):
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                raise StorageError("Storage temporary paths cannot be symbolic links.")
            if stat.S_ISREG(info.st_mode):
                yield path

    def iter_objects(self) -> Iterator[tuple[str, Path]]:
        objects_root = self.root / "objects"
        if not objects_root.exists():
            return
        if objects_root.is_symlink() or not objects_root.is_dir():
            raise StorageUnavailableError("The object storage directory is unsafe.")
        sha_root = self.objects_dir
        if not sha_root.exists():
            return
        if sha_root.is_symlink() or not sha_root.is_dir():
            raise StorageUnavailableError("The object storage directory is unsafe.")
        for directory, dirnames, filenames in os.walk(sha_root, followlinks=False):
            dir_path = Path(directory)
            for dirname in list(dirnames):
                child = dir_path / dirname
                if child.is_symlink():
                    raise StorageError("Storage object directories cannot be symbolic links.")
            for filename in sorted(filenames):
                path = dir_path / filename
                info = path.lstat()
                if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
                    raise StorageError("Storage objects must be regular files.")
                key = path.relative_to(self.root).as_posix()
                yield key, path

    def delete_object(self, storage_key: str) -> bool:
        match = _STORAGE_KEY_RE.fullmatch(storage_key)
        if match is None:
            raise StorageError("Invalid storage key.")
        target = self.objects_dir / match.group(1) / match.group(2)
        parent = target.parent
        if parent.exists() and (parent.is_symlink() or not parent.is_dir()):
            raise StorageError("Refusing to delete from an unsafe storage directory.")
        try:
            info = target.lstat()
        except FileNotFoundError:
            return False
        except OSError as exc:
            raise StorageUnavailableError("The stored object is unavailable.") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            raise StorageError("Refusing to delete an unsafe storage path.")
        try:
            target.unlink()
        except FileNotFoundError:
            return False
        except OSError as exc:
            raise StorageUnavailableError("The stored object could not be deleted.") from exc
        return True


__all__ = [
    "LocalContentAddressedStorage",
    "StorageError",
    "StorageIntegrityError",
    "StoragePort",
    "StorageUnavailableError",
]
