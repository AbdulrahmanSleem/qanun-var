"""Thin FastAPI layer: exposes the Orchestrator as endpoints for the React UI.
Also owns document conversion/OCR confirmation endpoints."""
import os
from pathlib import Path
from typing import TypedDict
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import graph
from agents.contract_generation import GENERATED_DIR, SPECIFIC, get_questions
from agents.contract_review import run_agent as review_contract_agent
from shared import document_service
from shared.document_service import OCRProcessingError
from shared.schemas import AgentRequest, AgentResponse, Intent

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "data/uploads"))
ALLOWED_FILES = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}


class UploadedDocument(TypedDict):
    text: str
    confirmed: bool


DOCS: dict[str, UploadedDocument] = {}

load_dotenv()
app = FastAPI(title="QANUN-VAR API")


class ConfirmBody(BaseModel):
    corrected_text: str


class ContractReviewBody(BaseModel):
    text: str
    contract_type: str | None = None
    party_role: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/agent/run", response_model=AgentResponse)
def run_agent(request: AgentRequest):
    if request.file_id:
        uploaded = DOCS.get(request.file_id)
        if uploaded is None:
            raise HTTPException(404, "الملف غير موجود")
        confirmed_text = document_service.get_confirmed_text(request.file_id)
        if not uploaded["confirmed"] or confirmed_text is None:
            raise HTTPException(409, "يجب تأكيد النص المستخرج قبل التحليل")
        request = request.model_copy(update={"text": confirmed_text})
    return graph.run(request)


@app.post("/documents/upload")
def upload(file: UploadFile):
    """Extract text from the file and say whether the user must confirm it (OCR guardrail)."""
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_FILES:
        raise HTTPException(415, "نوع الملف غير مدعوم. المتاح: PDF, DOCX, TXT, PNG, JPG")
    doc_id = uuid4().hex
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / f"{doc_id}{suffix}"
    path.write_bytes(file.file.read())
    try:
        doc = document_service.extract(str(path))
    except OCRProcessingError as e:
        raise HTTPException(503, str(e)) from e
    except (OSError, ValueError, RuntimeError) as e:
        raise HTTPException(422, str(e)) from e
    DOCS[doc_id] = {"text": doc.text, "confirmed": False}
    return {"doc_id": doc_id, "text": doc.text, "source_format": doc.source_format,
            "ocr_used": doc.ocr_used, "needs_human_confirmation": doc.needs_human_confirmation,
            "ocr_confidence": doc.ocr_confidence}


@app.post("/documents/{doc_id}/confirm")
def confirm(doc_id: str, body: ConfirmBody):
    if doc_id not in DOCS:
        raise HTTPException(404, "الملف غير موجود")
    try:
        document_service.confirm_text(doc_id, body.corrected_text)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    DOCS[doc_id] = {"text": body.corrected_text, "confirmed": True}
    return {"status": "confirmed"}


@app.post("/contracts/review", response_model=AgentResponse)
def review_contract(body: ContractReviewBody):
    request = AgentRequest(
        intent=Intent.CONTRACT_REVIEW,
        text=body.text,
        contract_type=body.contract_type,
        party_role=body.party_role,
    )
    return review_contract_agent(request)


@app.get("/contracts/{contract_type}/questions")
def contract_questions(contract_type: str):
    if contract_type not in SPECIFIC:
        raise HTTPException(404, "نوع العقد غير مدعوم")
    return get_questions(contract_type)


@app.get("/files/{name}")
def download(name: str):
    path = GENERATED_DIR / Path(name).name
    if not path.is_file():
        raise HTTPException(404, "الملف غير موجود")
    return FileResponse(path, filename=path.name)


UI_DIR = Path(__file__).parent / "frontend" / "dist"
if UI_DIR.is_dir():
    app.mount("/", StaticFiles(directory=UI_DIR, html=True), name="ui")
