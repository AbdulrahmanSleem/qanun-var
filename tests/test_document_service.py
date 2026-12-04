from pathlib import Path

import pymupdf
import pytest
from docx import Document
from PIL import Image

from shared import document_service
from shared.document_service import extract


def test_extract_txt_contract(tmp_path: Path) -> None:
    contract = tmp_path / "employment.txt"
    contract.write_text(
        "عقد عمل\nالمادة الأولى: يلتزم العامل بتنفيذ العمل.",
        encoding="utf-8",
    )

    result = extract(str(contract))

    assert result.source_format == "txt"
    assert "عقد عمل" in result.text
    assert result.ocr_used is False
    assert result.needs_human_confirmation is False


def test_extract_docx_contract_with_table(tmp_path: Path) -> None:
    contract = tmp_path / "service.docx"
    document = Document()
    document.add_paragraph("عقد خدمات")
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "الطرف الأول"
    table.rows[0].cells[1].text = "شركة الاختبار"
    document.save(contract)

    result = extract(str(contract))

    assert result.source_format == "docx"
    assert "عقد خدمات" in result.text
    assert "الطرف الأول | شركة الاختبار" in result.text


def test_extract_pdf_contract(tmp_path: Path) -> None:
    contract = tmp_path / "nda.pdf"
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "TEST NDA contract")
    document.save(contract)
    document.close()

    result = extract(str(contract))

    assert result.source_format == "pdf"
    assert "TEST NDA" in result.text


def test_extract_scanned_pdf_uses_ocr_and_requires_confirmation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    contract = tmp_path / "scan.pdf"
    document = pymupdf.open()
    document.new_page()
    document.save(contract)
    document.close()

    def fake_ocr(image: Image.Image) -> tuple[str, list[float]]:
        assert image.width > 0 and image.height > 0
        return "نص ممسوح", [72.0, 88.0]

    monkeypatch.setattr(document_service, "_ocr_image", fake_ocr)

    result = extract(str(contract))

    assert result.text == "نص ممسوح"
    assert result.ocr_used is True
    assert result.needs_human_confirmation is True
    assert result.ocr_confidence == 80.0


def test_extract_image_reports_mean_ocr_confidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    image_path = tmp_path / "scan.png"
    Image.new("RGB", (20, 20), color="white").save(image_path)
    monkeypatch.setattr(
        document_service.pytesseract,
        "image_to_data",
        lambda *_args, **_kwargs: {
            "text": ["عقد", "عمل", ""],
            "conf": ["80", "90", "-1"],
            "block_num": ["1", "1", "1"],
            "par_num": ["1", "1", "1"],
            "line_num": ["1", "1", "1"],
        },
    )

    result = extract(str(image_path))

    assert result.text == "عقد عمل"
    assert result.source_format == "image"
    assert result.ocr_used is True
    assert result.needs_human_confirmation is True
    assert result.ocr_confidence == 85.0


def test_extract_rejects_image_when_ocr_finds_no_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    image_path = tmp_path / "blank.png"
    Image.new("RGB", (20, 20), color="white").save(image_path)
    monkeypatch.setattr(
        document_service,
        "_ocr_image",
        lambda _: ("", []),
    )

    with pytest.raises(ValueError, match="did not recognize"):
        extract(str(image_path))


def test_extract_ocr_errors_are_explicit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    image_path = tmp_path / "scan.png"
    Image.new("RGB", (20, 20), color="white").save(image_path)

    def missing_tesseract(*_args: object, **_kwargs: object) -> None:
        raise document_service.pytesseract.TesseractNotFoundError()

    monkeypatch.setattr(document_service.pytesseract, "image_to_data", missing_tesseract)

    with pytest.raises(document_service.OCRProcessingError, match="Tesseract is not installed"):
        extract(str(image_path))


def test_extract_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Document not found"):
        extract(str(tmp_path / "missing.pdf"))


def test_extract_rejects_directory(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not a file"):
        extract(str(tmp_path))


def test_extract_rejects_unsupported_format(tmp_path: Path) -> None:
    contract = tmp_path / "contract.rtf"
    contract.write_text("test", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported format"):
        extract(str(contract))
