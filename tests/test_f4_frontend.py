"""Tests for Feature 4 (contract generation) and the upload/download API."""
import pytest
from docx import Document
from fastapi.testclient import TestClient

import agents.contract_generation as f4
import api
from shared import document_service
from shared.schemas import AgentRequest, AgentResponse

client = TestClient(api.app)


@pytest.fixture(autouse=True)
def tmp_dirs(tmp_path, monkeypatch):
    monkeypatch.setattr(f4, "GENERATED_DIR", tmp_path / "generated")
    monkeypatch.setattr(api, "GENERATED_DIR", tmp_path / "generated")
    monkeypatch.setattr(api, "UPLOAD_DIR", tmp_path / "uploads")


@pytest.mark.parametrize("contract_type", list(f4.SPECIFIC))
def test_render_fills_answers_and_blanks(contract_type):
    text = f4.render_contract(contract_type, {"party1_name": "شركة ألفا"})
    assert "شركة ألفا" in text
    assert f4.BLANK in text
    assert "## البند الأول" in text


def test_non_compete_clause_is_conditional():
    base = {"non_compete": "لا"}
    assert "عدم المنافسة" not in f4.render_contract("employment", base)
    assert "عدم المنافسة" in f4.render_contract("employment", {"non_compete": "نعم"})


def test_run_agent_builds_rtl_docx_and_reviews():
    request = AgentRequest(intent="contract_generation", contract_type="nda",
                           questionnaire={"party1_name": "شركة ألفا"})
    response = f4.run_agent(request)
    assert response.status == "degraded"
    assert response.artifacts["review_report"]["checklist_status"] == "draft_unsigned"
    document = Document(response.artifacts["docx_path"])
    assert any("شركة ألفا" in p.text for p in document.paragraphs)
    assert all(p._p.pPr.find(
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}bidi") is not None
        for p in document.paragraphs)


def test_unknown_contract_type_is_error():
    response = f4.run_agent(AgentRequest(intent="contract_generation", contract_type="lease"))
    assert response.status == "error"


def test_degraded_when_review_fails(monkeypatch):
    def broken(_):
        raise RuntimeError("F2 down")
    monkeypatch.setattr(f4, "review_agent", broken)
    response = f4.run_agent(AgentRequest(intent="contract_generation", contract_type="service"))
    assert response.status == "degraded"
    assert response.artifacts["docx_path"]


def test_degraded_when_review_not_ok(monkeypatch):
    monkeypatch.setattr(f4, "review_agent", lambda _: AgentResponse(agent_name="x", status="error"))
    assert f4.run_agent(AgentRequest(intent="contract_generation", contract_type="nda")).status == "degraded"


def test_questions_endpoint():
    fields = client.get("/contracts/employment/questions").json()
    assert {"key", "label", "options", "default"} <= set(fields[0])
    assert client.get("/contracts/lease/questions").status_code == 404


def test_generate_then_download():
    body = {"intent": "contract_generation", "contract_type": "nda", "questionnaire": {}}
    data = client.post("/agent/run", json=body).json()
    name = data["artifacts"]["docx_path"].split("/")[-1]
    assert client.get(f"/files/{name}").status_code == 200
    assert client.get("/files/missing.docx").status_code == 404
    assert client.get("/files/..%2Fapi.py").status_code == 404


def test_upload_and_confirm(monkeypatch):
    monkeypatch.setattr(document_service, "extract", lambda path: document_service.ExtractedDocument(
        text="نص العقد", source_format="txt"))
    r = client.post("/documents/upload", files={"file": ("a.txt", b"x")})
    assert r.status_code == 200 and r.json()["text"] == "نص العقد"
    doc_id = r.json()["doc_id"]
    assert client.post(f"/documents/{doc_id}/confirm", json={"corrected_text": "نص مصحح"}).json() == {"status": "confirmed"}
    assert api.DOCS[doc_id]["text"] == "نص مصحح"
    assert client.post("/documents/nope/confirm", json={"corrected_text": "x"}).status_code == 404


def test_agent_cannot_use_unconfirmed_file_and_receives_confirmed_text(monkeypatch):
    monkeypatch.setattr(document_service, "extract", lambda path: document_service.ExtractedDocument(
        text="OCR raw text", source_format="image", ocr_used=True,
        needs_human_confirmation=True, ocr_confidence=64.5))
    uploaded = client.post("/documents/upload", files={"file": ("scan.png", b"image")})
    assert uploaded.status_code == 200
    data = uploaded.json()
    assert data["needs_human_confirmation"] is True
    assert data["ocr_confidence"] == 64.5

    doc_id = data["doc_id"]
    payload = {"intent": "contract_review", "file_id": doc_id, "text": "unconfirmed text"}
    assert client.post("/agent/run", json=payload).status_code == 409

    assert client.post(
        f"/documents/{doc_id}/confirm",
        json={"corrected_text": "تصحيح المستخدم"},
    ).status_code == 200
    received = {}
    monkeypatch.setattr(
        api.graph,
        "run",
        lambda request: received.update(text=request.text) or AgentResponse(agent_name="test"),
    )
    response = client.post("/agent/run", json=payload)

    assert response.status_code == 200
    assert received["text"] == "تصحيح المستخدم"


def test_confirm_rejects_blank_text():
    uploaded = client.post("/documents/upload", files={"file": ("a.txt", b"x")})
    doc_id = uploaded.json()["doc_id"]
    response = client.post(f"/documents/{doc_id}/confirm", json={"corrected_text": "  "})
    assert response.status_code == 422


def test_upload_reports_missing_ocr_engine(monkeypatch):
    def unavailable(_path):
        raise document_service.OCRProcessingError("Tesseract is unavailable")

    monkeypatch.setattr(document_service, "extract", unavailable)
    response = client.post("/documents/upload", files={"file": ("scan.png", b"image")})
    assert response.status_code == 503
    assert response.json()["detail"] == "Tesseract is unavailable"


def test_upload_rejects_bad_type_and_accepts_text_extraction():
    assert client.post("/documents/upload", files={"file": ("a.exe", b"x")}).status_code == 415
    response = client.post("/documents/upload", files={"file": ("a.txt", b"x")})
    assert response.status_code == 200
    assert response.json()["needs_human_confirmation"] is False
