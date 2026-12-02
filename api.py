"""Thin FastAPI layer: exposes the Orchestrator as endpoints for Streamlit.
Also owns document conversion/OCR confirmation endpoints."""
import os
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

import graph
from agents.contract_generation import GENERATED_DIR, SPECIFIC, get_questions
from shared import document_service
from shared.schemas import AgentRequest, AgentResponse

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "data/uploads"))
ALLOWED_FILES = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}
DOCS: dict[str, dict] = {}

app = FastAPI(title="QANUN-VAR API")


class ConfirmBody(BaseModel):
    corrected_text: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/agent/run", response_model=AgentResponse)
def run_agent(request: AgentRequest):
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
    except NotImplementedError:
        raise HTTPException(501, "استخراج النص من هذا الملف غير متاح بعد")
    except (OSError, ValueError, RuntimeError) as e:
        raise HTTPException(422, str(e))
    DOCS[doc_id] = {"text": doc.text, "confirmed": False}
    return {"doc_id": doc_id, "text": doc.text, "source_format": doc.source_format,
            "ocr_used": doc.ocr_used, "needs_human_confirmation": doc.needs_human_confirmation}


@app.post("/documents/{doc_id}/confirm")
def confirm(doc_id: str, body: ConfirmBody):
    if doc_id not in DOCS:
        raise HTTPException(404, "الملف غير موجود")
    DOCS[doc_id] = {"text": body.corrected_text, "confirmed": True}
    try:
        document_service.confirm_text(doc_id, body.corrected_text)
    except NotImplementedError:
        pass
    return {"status": "confirmed"}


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
