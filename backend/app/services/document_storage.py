import os
import re
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.exceptions import AppError

ALLOWED_UPLOADS = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}
_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


class DocumentStorageService:
    def __init__(self, root: Path, max_size_bytes: int) -> None:
        self.root = root.resolve()
        self.uploads_dir = self.root / "uploads"
        self.extracted_dir = self.root / "extracted"
        self.max_size_bytes = max_size_bytes
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.extracted_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        name = filename.replace("\\", "/").split("/")[-1].strip()
        name = _SAFE_NAME.sub("_", name).strip("._")
        if not name:
            raise AppError(400, "Filename is invalid")
        return name[:255]

    def validate_upload(self, filename: str, content_type: str | None) -> tuple[str, str]:
        safe_name = self.sanitize_filename(filename)
        extension = Path(safe_name).suffix.lower()
        expected_type = ALLOWED_UPLOADS.get(extension)
        if not expected_type:
            raise AppError(415, "Only PDF, DOCX, PNG, JPG, and JPEG files are supported")
        if content_type and content_type.lower() != expected_type:
            raise AppError(415, "File MIME type does not match its extension")
        return safe_name, expected_type

    async def save_upload(self, upload: UploadFile) -> tuple[str, str, str, int]:
        if not upload.filename:
            raise AppError(400, "A file is required")
        original_filename, mime_type = self.validate_upload(upload.filename, upload.content_type)
        extension = Path(original_filename).suffix.lower()
        stored_name = f"{uuid4().hex}{extension}"
        target = self.uploads_dir / stored_name
        temporary = self.uploads_dir / f".{stored_name}.part"
        size = 0
        try:
            with temporary.open("xb") as output:
                while chunk := await upload.read(1024 * 1024):
                    size += len(chunk)
                    if size > self.max_size_bytes:
                        raise AppError(413, "File exceeds the 20 MB upload limit")
                    output.write(chunk)
            self._validate_signature(temporary, extension)
            os.replace(temporary, target)
        except Exception:
            temporary.unlink(missing_ok=True)
            target.unlink(missing_ok=True)
            raise
        finally:
            await upload.close()
        return original_filename, stored_name, f"uploads/{stored_name}", size

    def _validate_signature(self, path: Path, extension: str) -> None:
        with path.open("rb") as handle:
            header = handle.read(16)
        valid = {
            ".pdf": header.startswith(b"%PDF-"),
            ".png": header.startswith(b"\x89PNG\r\n\x1a\n"),
            ".jpg": header.startswith(b"\xff\xd8\xff"),
            ".jpeg": header.startswith(b"\xff\xd8\xff"),
            ".docx": header.startswith(b"PK\x03\x04"),
        }
        if not valid.get(extension, False):
            raise AppError(415, "File contents do not match the declared format")

    def resolve_relative_path(self, relative_path: str) -> Path:
        candidate = (self.root / relative_path).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise AppError(400, "Invalid storage path")
        return candidate

    def write_text(self, document_id: int, text: str) -> str:
        relative_path = f"extracted/{document_id}-{uuid4().hex}.txt"
        target = self.resolve_relative_path(relative_path)
        temporary = target.with_suffix(".tmp")
        temporary.write_text(text, encoding="utf-8")
        os.replace(temporary, target)
        return relative_path

    def read_text(self, relative_path: str) -> str:
        path = self.resolve_relative_path(relative_path)
        if not path.is_file():
            raise AppError(404, "Extracted text is unavailable")
        return path.read_text(encoding="utf-8")

    def delete(self, relative_path: str | None) -> None:
        if relative_path:
            self.resolve_relative_path(relative_path).unlink(missing_ok=True)
