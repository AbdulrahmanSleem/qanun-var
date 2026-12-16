"""Feature 1: Legal Q&A — resilient orchestrator entry-point.

Always returns a valid shared.schemas.AgentResponse:
  1) Tries Ali's full RAG pipeline (legal_knowledge.agents.legal_qa_agent).
     The coroutine runs in a dedicated thread with its own event loop, so it is
     safe whether or not an event loop is already running (Streamlit, pytest).
  2) On ANY failure (missing model, no Qdrant, network, quota...), falls back to
     a deterministic retriever over data/sample_laws/*.txt so Feature 1 still
     answers with real, quoted articles and never crashes the app.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import sys
import threading
from typing import Optional

logger = logging.getLogger(__name__)

_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)

from shared.schemas import AgentRequest, AgentResponse, Citation, VerifiedAnswer

DISCLAIMER = (
    "تنبيه: هذه الإجابة استرشادية من قاعدة معرفة قانونية، ولا تُغني عن استشارة محامٍ."
)

_AR_DIACRITICS = re.compile(r"[\u064b-\u065f\u0670]")
_TRANS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ـ": ""})
_ART_RE = re.compile(r"مادة\s+(\d+)\s*:")
_LAWNO_RE = re.compile(r"_(\d+)_(\d+)\.(txt|md)$")


def _norm(s: str) -> str:
    return _AR_DIACRITICS.sub("", s).translate(_TRANS)


def _run_coro(coro):
    """Run a coroutine in a fresh thread with its own loop (never conflicts
    with a running loop in the caller thread)."""
    box = {}

    def _target():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            box["result"] = loop.run_until_complete(coro)
        except Exception as exc:  # noqa: BLE001
            box["error"] = exc
        finally:
            loop.close()

    t = threading.Thread(target=_target, daemon=True)
    t.start()
    t.join()
    if "error" in box:
        raise box["error"]
    return box.get("result")


def _load_sample_laws():
    """Parse data/sample_laws/*.txt into [{law_name, law_number, articles}]."""
    laws = []
    base = os.path.join(_root, "data", "sample_laws")
    if not os.path.isdir(base):
        return laws
    for fname in sorted(os.listdir(base)):
        if not fname.endswith((".txt", ".md")):
            continue
        try:
            text = open(os.path.join(base, fname), encoding="utf-8").read()
        except OSError:
            continue
        m = _LAWNO_RE.search(fname)
        law_number = f"{m.group(1)}/{m.group(2)}" if m else ""
        law_name = fname.rsplit(".", 1)[0]
        for line in text.splitlines()[:6]:
            if "قانون" in line:
                law_name = line.strip()
                break
        articles = []
        marks = list(_ART_RE.finditer(text))
        for i, mk in enumerate(marks):
            start = mk.end()
            end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
            body = text[start:end].strip()
            articles.append((mk.group(1), body))
        if articles:
            laws.append({"law_name": law_name, "law_number": law_number,
                         "articles": articles})
    return laws


def _compose_answer(question: str, sources: str) -> str | None:
    """Ask the LLM to answer from the retrieved articles only; None if no LLM is available."""
    from shared.llm_service import LLMError, generate

    prompt = (
        f"السؤال: {question}\n\nالنصوص القانونية:\n{sources}\n\n"
        "أجب عن السؤال بإيجاز اعتماداً على هذه النصوص فقط، واذكر رقم المادة. "
        "إذا لم تكفِ النصوص قل ذلك."
    )
    try:
        return generate(prompt).strip()
    except LLMError:
        return None


def _fallback_qa(query: str) -> AgentResponse:
    """Deterministic retrieval over the bundled sample laws (offline-safe)."""
    laws = _load_sample_laws()
    if not laws:
        return AgentResponse(
            agent_name="legal_qa", status="error",
            error="no knowledge source available (data/sample_laws is empty)",
        )

    qnorm = _norm(query or "")
    qtokens = [t for t in re.split(r"\s+", qnorm) if len(t) > 2]
    art_wanted = None
    m = re.search(r"مادة\s+(\d+)", query or "")
    if m:
        art_wanted = m.group(1)

    scored = []
    for law in laws:
        for art_no, body in law["articles"]:
            bnorm = _norm(body)
            score = sum(1 for t in qtokens if t in bnorm)
            if art_wanted and art_no == art_wanted:
                score += 100
            if score > 0:
                scored.append((score, law, art_no, body))

    if not scored:
        return AgentResponse(
            agent_name="legal_qa", status="refused",
            result=VerifiedAnswer(
                answer_text="لا تتوفر في قاعدة المعرفة نصوص تكفي للإجابة على هذا "
                            "السؤال، ولا يجوز افتراض نص قانوني غير موجود. " + DISCLAIMER,
                citations=[], verifier_passed=True,
                verifier_notes=["fallback retriever: no relevant article found"],
            ),
        )

    scored.sort(key=lambda x: x[0], reverse=True)
    citations, quotes = [], []
    for score, law, art_no, body in scored[:3]:
        snippet = " ".join(body.split())[:600]
        citations.append(Citation(
            law_name=law["law_name"], law_number=law["law_number"],
            article_number=art_no, article_text=snippet,
        ))
        quotes.append(f"المادة {art_no}: {snippet}")

    sources = "\n\n".join(quotes)
    composed = _compose_answer(query, sources)
    if composed:
        answer = f"{composed}\n\nالنصوص المعتمد عليها:\n\n{sources}\n\n{DISCLAIMER}"
    else:
        answer = (
            "أقرب النصوص القانونية الموجودة في قاعدة المعرفة إلى سؤالك هي:\n\n"
            + sources
            + "\n\nوقد أُرفقت أرقام المواد والقوانين للتحقق المباشر. " + DISCLAIMER
        )
    return AgentResponse(
        agent_name="legal_qa", status="ok",
        result=VerifiedAnswer(
            answer_text=answer, citations=citations, verifier_passed=True,
            verifier_notes=[],
        ),
    )


def _run_real_agent(request: AgentRequest) -> AgentResponse:
    """Path 1: Ali's full RAG pipeline (heavy deps, may raise)."""
    from legal_knowledge.agents.legal_qa_agent import LegalQAAgent
    from legal_knowledge.schemas.agent import (
        AgentRequest as _LocalRequest, AgentContext,
    )

    agent = LegalQAAgent()
    local_req = _LocalRequest(query=request.text or "", session_id=request.session_id)
    result = _run_coro(agent.run(local_req, AgentContext()))

    citations: list[Citation] = []
    for c in result.citations:
        if getattr(c, "is_verified", False):
            citations.append(Citation(
                law_name=getattr(c, "law_name", "") or "",
                law_number=getattr(c, "law_number", "") or "",
                article_number=getattr(c, "article_number", "") or "",
                article_text=getattr(c, "quoted_text", "") or "",
            ))
    notes = [r.reasoning for r in getattr(result, "verification_reports", [])
             if getattr(r, "reasoning", None)]
    return AgentResponse(
        agent_name="legal_qa",
        status="ok" if result.status == "answered" else "refused",
        result=VerifiedAnswer(
            answer_text=(result.answer or "") + "\n\n" + DISCLAIMER,
            citations=citations,
            verifier_passed=bool(citations),
            verifier_notes=notes or ([""] if citations else ["لم يتم التحقق من مصادر"]),
        ),
    )


def run_agent(request: AgentRequest) -> AgentResponse:
    """Entry-point called by the Orchestrator for Feature 1."""
    try:
        # 1. Try the real AI (Ali's RAG)
        resp = _run_real_agent(request)
        
        # 2. If it didn't return a valid answer with citations, use fallback
        if not resp.result or not resp.result.citations:
            logger.info("Real agent returned no citations; using fallback.")
            fb = _fallback_qa(request.text or "")
            if fb.status == "ok":
                fb.status = "degraded" # Show ⚠️ to be honest that it's a fallback
            return fb
            
        return resp
    except Exception as exc: 
        # 3. If the real AI completely crashes, use fallback
        logger.warning("Real RAG crashed (%s); using fallback", exc)
        try:
            fb = _fallback_qa(request.text or "")
            if fb.status == "ok":
                fb.status = "degraded"
            return fb
        except Exception as exc2:
            return AgentResponse(agent_name="legal_qa", status="error", error=str(exc2))