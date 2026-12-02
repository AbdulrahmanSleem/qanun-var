"""Shared document ingestion for PDF, DOCX, TXT, and image files.

Scanned documents require human confirmation before an agent can use their text.
"""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from statistics import fmean
from typing import Optional

import pymupdf
import pytesseract
from PIL import Image
from pytesseract import Output
from docx import Document


class OCRProcessingError(RuntimeError):
    """Raised when OCR cannot run because Tesseract or Arabic data is unavailable."""


@dataclass
class ExtractedDocument:
    text: str
    source_format: str
    ocr_used: bool = False
    needs_human_confirmation: bool = False
    ocr_confidence: Optional[float] = None


_CONFIRMED_TEXTS: dict[str, str] = {}


def _ocr_image(image: Image.Image) -> tuple[str, list[float]]:
    try:
        data = pytesseract.image_to_data(image, lang="ara", output_type=Output.DICT)
    except pytesseract.TesseractNotFoundError as exc:
        raise OCRProcessingError(
            "Tesseract is not installed or is not available on PATH."
        ) from exc
    except pytesseract.TesseractError as exc:
        raise OCRProcessingError(
            "Arabic OCR failed. Check that Tesseract's ara.traineddata is installed."
        ) from exc

    lines: list[str] = []
    confidences: list[float] = []
    current_line: tuple[str, str, str] | None = None
    words: list[str] = []

    for index, value in enumerate(data["text"]):
        word = value.strip()
        try:
            confidence = float(data["conf"][index])
        except (TypeError, ValueError):
            confidence = -1
        if confidence >= 0:
            confidences.append(confidence)
        if not word:
            continue

        line_id = (
            str(data["block_num"][index]),
            str(data["par_num"][index]),
            str(data["line_num"][index]),
        )
        if current_line is not None and line_id != current_line:
            lines.append(" ".join(words))
            words = []
        current_line = line_id
        words.append(word)

    if words:
        lines.append(" ".join(words))
    return "\n".join(lines).strip(), confidences


def extract(path: str) -> ExtractedDocument:
    """Extract digital text or OCR scanned PDF/image content."""
    file_path = Path(path)

    if not file_path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")
    if not file_path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")

    extension = file_path.suffix.lower()
    ocr_used = False
    confidences: list[float] = []

    if extension == ".pdf":
        source_format = "pdf"
        parts: list[str] = []
        try:
            with pymupdf.open(file_path) as pdf:
                for page in pdf:
                    text = page.get_text("text").strip()
                    if text:
                        parts.append(text)
                        continue

                    pixmap = page.get_pixmap(dpi=300, alpha=False)
                    with Image.open(BytesIO(pixmap.tobytes("png"))) as image:
                        ocr_text, page_confidences = _ocr_image(image)
                    ocr_used = True
                    parts.append(ocr_text)
                    confidences.extend(page_confidences)
        except OCRProcessingError:
            raise
        except (pymupdf.FileDataError, pymupdf.EmptyFileError, RuntimeError) as exc:
            raise RuntimeError(f"Could not read PDF document: {exc}") from exc
        text = "\n".join(part for part in parts if part).strip()
        if not text:
            raise ValueError("No text could be extracted or recognized from the PDF.")

    elif extension == ".docx":
        source_format = "docx"
        try:
            document = Document(file_path)
            parts = [paragraph.text for paragraph in document.paragraphs]
            for table in document.tables:
                for row in table.rows:
                    parts.append(" | ".join(cell.text for cell in row.cells))
            text = "\n".join(part for part in parts if part.strip()).strip()
        except (OSError, ValueError, KeyError) as exc:
            raise RuntimeError(f"Could not read DOCX document: {exc}") from exc
        if not text:
            raise ValueError("The DOCX document contains no extractable text.")

    elif extension == ".txt":
        source_format = "txt"
        try:
            try:
                text = file_path.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError:
                text = file_path.read_text(encoding="cp1256")
        except OSError as exc:
            raise RuntimeError(f"Could not read TXT document: {exc}") from exc
        text = text.strip()
        if not text:
            raise ValueError("The TXT document is empty.")

    elif extension in {".png", ".jpg", ".jpeg"}:
        source_format = "image"
        try:
            with Image.open(file_path) as image:
                text, confidences = _ocr_image(image)
        except OSError as exc:
            raise RuntimeError(f"Could not read image document: {exc}") from exc
        ocr_used = True
        if not text:
            raise ValueError("OCR did not recognize any text in the image.")

    else:
        raise ValueError(
            f"Unsupported format '{extension}'. "
            "Supported formats: PDF, DOCX, TXT, PNG, JPG."
        )

    return ExtractedDocument(
        text=text,
        source_format=source_format,
        ocr_used=ocr_used,
        needs_human_confirmation=ocr_used,
        ocr_confidence=fmean(confidences) if confidences else None,
    )


def confirm_text(doc_id: str, corrected_text: str) -> None:
    """Store corrected text in memory until the uploaded document is reviewed."""
    if not doc_id:
        raise ValueError("Document ID is required.")
    if not corrected_text.strip():
        raise ValueError("Confirmed text cannot be empty.")
    _CONFIRMED_TEXTS[doc_id] = corrected_text


def get_confirmed_text(doc_id: str) -> Optional[str]:
    """Return user-confirmed text, or None while confirmation is pending."""
    return _CONFIRMED_TEXTS.get(doc_id)
