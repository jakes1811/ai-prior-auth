from dataclasses import dataclass
from pathlib import Path

import fitz
import pdfplumber
from docx import Document as DocxDocument

from app.core.exceptions import AppError
from app.services.ocr import OCRService


@dataclass(frozen=True)
class ExtractionResult:
    text: str
    page_count: int
    word_count: int
    confidence: float | None = None


class DocumentExtractionService:
    def __init__(self, ocr_service: OCRService) -> None:
        self.ocr_service = ocr_service

    def extract(self, path: Path, mime_type: str) -> ExtractionResult:
        if mime_type == "application/pdf":
            text, page_count = self._extract_pdf(path)
            return self._result(text, page_count)
        if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            document = DocxDocument(path)
            text = "\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text.strip())
            return self._result(text, 1)
        if mime_type in {"image/png", "image/jpeg"}:
            text, confidence = self.ocr_service.extract(path)
            return self._result(text, 1, confidence)
        raise AppError(415, "Unsupported document type")

    def _extract_pdf(self, path: Path) -> tuple[str, int]:
        try:
            with fitz.open(path) as document:
                return "\n".join(page.get_text() for page in document), len(document)
        except Exception:
            try:
                with pdfplumber.open(path) as document:
                    return "\n".join(page.extract_text() or "" for page in document.pages), len(document.pages)
            except Exception as exc:
                raise AppError(422, "Unable to extract text from PDF") from exc

    @staticmethod
    def _result(text: str, page_count: int, confidence: float | None = None) -> ExtractionResult:
        normalized = text.strip()
        return ExtractionResult(text=normalized, page_count=page_count, word_count=len(normalized.split()), confidence=confidence)
