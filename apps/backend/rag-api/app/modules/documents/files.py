"""Validation of uploaded files: size, SHA-256 and real type (from the content, not
from the name or the type sent by the browser)."""

import codecs
import hashlib
from dataclasses import dataclass
from pathlib import PurePath
from typing import BinaryIO

import filetype

READ_CHUNK_SIZE = 1024 * 1024
# Bytes read to detect the type from the signature
HEAD_SIZE = 8192
MAX_FILENAME_LENGTH = 255

# Extensions accepted for each type (the name must agree with the content)
EXTENSIONS: dict[str, frozenset[str]] = {
    "application/pdf": frozenset({".pdf"}),
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": frozenset({".docx"}),
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": frozenset({".xlsx"}),
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": frozenset(
        {".pptx"}
    ),
    "text/markdown": frozenset({".md", ".markdown"}),
    "text/plain": frozenset({".txt"}),
    "text/csv": frozenset({".csv"}),
}
# Formats without signature: recognized by the extension if the content is UTF-8 text
TEXT_TYPES_BY_EXTENSION = {
    extension: mime_type
    for mime_type in ("text/markdown", "text/plain", "text/csv")
    for extension in EXTENSIONS[mime_type]
}


class FileTooLarge(Exception):
    def __init__(self, max_bytes: int):
        super().__init__(f"The file exceeds {max_bytes} bytes")
        self.max_bytes = max_bytes


class EmptyFile(Exception):
    pass


class UnsupportedFileType(Exception):
    pass


@dataclass(frozen=True, slots=True)
class InspectedFile:
    filename: str
    mime_type: str
    size_bytes: int
    checksum_sha256: str


def clean_filename(filename: str | None) -> str:
    """Only the last component of the name (browsers may send a path), trimmed and
    limited in length keeping the extension."""
    name = PurePath((filename or "").replace("\\", "/")).name.strip()
    name = "".join(char for char in name if char.isprintable()) or "file"
    if len(name) > MAX_FILENAME_LENGTH:
        suffix = PurePath(name).suffix[:20]
        name = name[: MAX_FILENAME_LENGTH - len(suffix)] + suffix
    return name


def inspect_file(
    file: BinaryIO, filename: str | None, *, max_bytes: int, allowed_types: list[str]
) -> InspectedFile:
    """Read the whole file once (blocking: run it in a thread). Leaves it at the start."""
    name = clean_filename(filename)
    file.seek(0)
    hasher = hashlib.sha256()
    decoder = codecs.getincrementaldecoder("utf-8")()
    size, head, is_utf8 = 0, b"", True
    while chunk := file.read(READ_CHUNK_SIZE):
        size += len(chunk)
        if size > max_bytes:
            raise FileTooLarge(max_bytes)
        if len(head) < HEAD_SIZE:
            head += chunk[: HEAD_SIZE - len(head)]
        hasher.update(chunk)
        if is_utf8:
            try:
                decoder.decode(chunk)
            except UnicodeDecodeError:
                is_utf8 = False
    if is_utf8:
        try:
            decoder.decode(b"", final=True)
        except UnicodeDecodeError:
            is_utf8 = False
    file.seek(0)

    if size == 0:
        raise EmptyFile()

    extension = PurePath(name).suffix.lower()
    kind = filetype.guess(head)
    if kind is not None:
        mime_type = kind.mime
    elif is_utf8 and b"\x00" not in head:
        mime_type = TEXT_TYPES_BY_EXTENSION.get(extension)
    else:
        mime_type = None

    if (
        mime_type is None
        or mime_type not in allowed_types
        or extension not in EXTENSIONS.get(mime_type, ())
    ):
        raise UnsupportedFileType()
    return InspectedFile(
        filename=name,
        mime_type=mime_type,
        size_bytes=size,
        checksum_sha256=hasher.hexdigest(),
    )
