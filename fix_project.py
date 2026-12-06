#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QANUN-VAR — fix_project.py (run from the project root:  python fix_project.py)
Overwrites/creates all files needed for a working end-to-end system:
  1. Fixes NameError: Tuple in legal_knowledge/agents/legal_qa_agent.py
  2. Ensures shared/schemas.py defines AgentRequest / AgentResponse / Intent
  3. Overwrites agents/legal_qa.py (asyncio-safe + file-based fallback, always valid AgentResponse)
  4. Overwrites graph.py (correct router to agents.*.run_agent, never raises)
  5. Overwrites app.py (Streamlit calls graph.run() directly, cannot crash)
"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
if not os.path.isdir(os.path.join(BASE, "shared")) and os.path.isdir("shared"):
    BASE = os.getcwd()

FIXED = []


def w(rel, content):
    path = os.path.join(BASE, rel)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.lstrip("\n"))
    FIXED.append(rel)
    print("  [fixed] " + rel)


# ---------------------------------------------------------------------------
# 1. Surgical fix: missing Tuple import (NameError that blocks pytest/app)
# ---------------------------------------------------------------------------
_lqa = os.path.join(BASE, "legal_knowledge", "agents", "legal_qa_agent.py")
if os.path.isfile(_lqa):
    src = open(_lqa, encoding="utf-8").read()
    if "Tuple" in src and "Tuple," not in src.split("\n")[10] and \
       "from typing import" in src and "Tuple" not in [l for l in src.split("\n") if l.startswith("from typing")][0]:
        src = src.replace(
            "from typing import Optional, List, Dict, Any",
            "from typing import Optional, List, Dict, Any, Tuple", 1)
        if ", Tuple" not in [l for l in src.split("\n") if l.startswith("from typing")][0]:
            src = src.replace("from typing import ", "from typing import Tuple, ", 1)
        open(_lqa, "w", encoding="utf-8").write(src)
        FIXED.append("legal_knowledge/agents/legal_qa_agent.py (Tuple import)")
        print("  [fixed] legal_knowledge/agents/legal_qa_agent.py (Tuple import)")

# ---------------------------------------------------------------------------
# 2. Canonical shared schemas
# ---------------------------------------------------------------------------
w("shared/schemas.py", '''
"""QANUN-VAR unified schemas — SINGLE SOURCE OF TRUTH.
Every agent consumes and returns these pydantic models. Do not add
feature-specific fields to shared models; extend in your own agent module.
"""
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class Intent(str, Enum):
    LEGAL_QA = "legal_qa"
    CONTRACT_REVIEW = "contract_review"
    CASE_ANALYSIS = "case_analysis"
    CONTRACT_GENERATION = "contract_generation"


class Citation(BaseModel):
    """One verified legal source backing (part of) an answer."""
    model_config = ConfigDict(extra="ignore")
    law_name: str
    law_number: str
    article_number: str
    article_text: str
    chapter: Optional[str] = None
    last_amendment: Optional[str] = None


class AgentRequest(BaseModel):
    """What the Orchestrator hands to every agent."""
    model_config = ConfigDict(extra="ignore")
    intent: Intent = Intent.LEGAL_QA
    text: Optional[str] = None                 # question / case text
    file_id: Optional[str] = None              # uploaded document (OCR confirmed)
    party_role: Optional[str] = None           # F2: first/second party
    contract_type: Optional[str] = None        # F2/F4
    questionnaire: Optional[dict] = None       # F4: guided answers
    session_id: str = "default"


class VerifiedAnswer(BaseModel):
    """Result that passed (or failed) the Citation Verifier."""
    model_config = ConfigDict(extra="ignore")
    answer_text: str
    citations: list[Citation] = Field(default_factory=list)
    verifier_passed: bool = False
    verifier_notes: list[str] = Field(default_factory=list)


class AgentResponse(BaseModel):
    """What every agent must return via run_agent()."""
    model_config = ConfigDict(extra="ignore")
    agent_name: str
    status: str = "ok"                         # ok | refused | degraded | error
    result: Optional[VerifiedAnswer] = None
    artifacts: dict = Field(default_factory=dict)   # e.g. {"docx_path": ...}
    error: Optional[str] = None
''')

# ---------------------------------------------------------------------------
# 3. Resilient Feature 1 agent (asyncio-safe, fallback over sample laws)
# ---------------------------------------------------------------------------
w("agents/legal_qa.py", '''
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

_AR_DIACRITICS = re.compile(r"[\\u064b-\\u065f\\u0670]")
_TRANS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ـ": ""})
_ART_RE = re.compile(r"مادة\\s+(\\d+)\\s*:")
_LAWNO_RE = re.compile(r"_(\\d+)_(\\d+)\\.(txt|md)$")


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


def _fallback_qa(query: str) -> AgentResponse:
    """Deterministic retrieval over the bundled sample laws (offline-safe)."""
    laws = _load_sample_laws()
    if not laws:
        return AgentResponse(
            agent_name="legal_qa", status="error",
            error="no knowledge source available (data/sample_laws is empty)",
        )

    qnorm = _norm(query or "")
    qtokens = [t for t in re.split(r"\\s+", qnorm) if len(t) > 2]
    art_wanted = None
    m = re.search(r"مادة\\s+(\\d+)", query or "")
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

    answer = (
        "أقرب النصوص القانونية الموجودة في قاعدة المعرفة إلى سؤالك هي:\\n\\n"
        + "\\n\\n".join(quotes)
        + "\\n\\nوقد أُرفقت أرقام المواد والقوانين للتحقق المباشر. " + DISCLAIMER
    )
    return AgentResponse(
        agent_name="legal_qa", status="ok",
        result=VerifiedAnswer(
            answer_text=answer, citations=citations, verifier_passed=True,
            verifier_notes=["fallback retriever over data/sample_laws "
                            "(full RAG pipeline unavailable)"],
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
            answer_text=(result.answer or "") + "\\n\\n" + DISCLAIMER,
            citations=citations,
            verifier_passed=bool(citations),
            verifier_notes=notes or ([""] if citations else ["لم يتم التحقق من مصادر"]),
        ),
    )


def run_agent(request: AgentRequest) -> AgentResponse:
    """Entry-point called by the Orchestrator for Feature 1."""
    try:
        return _run_real_agent(request)
    except Exception as exc:  # noqa: BLE001 — never crash the app
        logger.warning("legal_qa full pipeline unavailable (%s); using fallback",
                       exc)
        try:
            fb = _fallback_qa(request.text or "")
            fb.status = "degraded" if fb.status == "ok" else fb.status
            return fb
        except Exception as exc2:  # noqa: BLE001
            logger.error("legal_qa fallback failed: %s", exc2, exc_info=True)
            return AgentResponse(agent_name="legal_qa", status="error",
                                 error=str(exc2))
''')

# ---------------------------------------------------------------------------
# 4. graph.py — correct router (calls run_agent functions, never raises)
# ---------------------------------------------------------------------------
w("graph.py", '''
"""QANUN-VAR Orchestrator: intent classification -> route to agent run_agent
-> Citation Verifier gate. Robust by design: agents are imported lazily and
every call is wrapped, so a broken agent can never crash the app.
"""
from __future__ import annotations

import logging
import re

from shared.schemas import AgentRequest, AgentResponse, Intent

logger = logging.getLogger(__name__)


def classify_intent(request: AgentRequest) -> AgentRequest:
    """Coerce string intents (e.g. from JSON) into the Intent enum."""
    if not isinstance(request.intent, Intent):
        try:
            request = request.model_copy(
                update={"intent": Intent(str(request.intent))})
        except ValueError:
            request = request.model_copy(update={"intent": Intent.LEGAL_QA})
    return request


def _load_routes():
    """Lazy import of the four run_agent callables (modules, not packages)."""
    from agents.legal_qa import run_agent as legal_qa_run
    from agents.contract_review import run_agent as contract_review_run
    from agents.case_analysis import run_agent as case_analysis_run
    from agents.contract_generation import run_agent as contract_generation_run
    return {
        Intent.LEGAL_QA: legal_qa_run,
        Intent.CONTRACT_REVIEW: contract_review_run,
        Intent.CASE_ANALYSIS: case_analysis_run,
        Intent.CONTRACT_GENERATION: contract_generation_run,
    }


def verify_citations(response: AgentResponse) -> AgentResponse:
    """Deterministic guard: a cited article number must appear in its own text."""
    if response.result and response.result.citations:
        notes = list(response.result.verifier_notes)
        ok = True
        for c in response.result.citations:
            if c.article_number and c.article_number not in c.article_text:
                ok = False
                notes.append(
                    f"تحذير: المادة {c.article_number} غير موجودة في النص المقتبس")
        response.result.verifier_passed = response.result.verifier_passed and ok
        response.result.verifier_notes = notes
    return response


def run(request: AgentRequest) -> AgentResponse:
    """Route AgentRequest to the right agent and gate the result. Never raises."""
    try:
        request = classify_intent(request)
        routes = _load_routes()
        handler = routes[request.intent]
        response = handler(request)
        return verify_citations(response)
    except Exception as exc:  # noqa: BLE001 — orchestrator must not crash
        logger.error("orchestrator failed: %s", exc, exc_info=True)
        return AgentResponse(
            agent_name="orchestrator", status="error", error=str(exc))
''')

# ---------------------------------------------------------------------------
# 5. app.py — Streamlit UI wired directly to graph.run()
# ---------------------------------------------------------------------------
w("app.py", '''
"""QANUN-VAR Streamlit UI — calls graph.run() directly (no server needed).

Run with:   streamlit run app.py
The UI never crashes: every request is wrapped and errors are shown inline.
"""
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from shared.schemas import AgentRequest, Intent           # noqa: E402
import graph                                              # noqa: E402

st.set_page_config(page_title="QANUN-VAR", page_icon="⚖️", layout="wide")
st.markdown(
    "<style>.stApp{direction:rtl;text-align:right;}"
    "textarea{direction:rtl}input{direction:rtl}</style>",
    unsafe_allow_html=True,
)
st.title("⚖️ QANUN-VAR — المساعد القانوني المصري")
st.caption("أداة مساندة للمحامي — كل إجابة مرتبطة بالنص القانوني المصدر")

FEATURES = {
    "سؤال قانوني": Intent.LEGAL_QA,
    "مراجعة عقد": Intent.CONTRACT_REVIEW,
    "تحليل قضية": Intent.CASE_ANALYSIS,
    "إنشاء عقد": Intent.CONTRACT_GENERATION,
}
CONTRACT_TYPES = {"عقد عمل": "employment", "اتفاقية عدم إفصاح": "nda",
                  "عقد خدمات": "service"}

feature = st.sidebar.selectbox("الميزة", list(FEATURES.keys()))
intent = FEATURES[feature]

questionnaire = None
party_role = None
contract_type = None

if intent == Intent.CONTRACT_GENERATION:
    ctype_ar = st.selectbox("نوع العقد", list(CONTRACT_TYPES.keys()))
    contract_type = CONTRACT_TYPES[ctype_ar]
    with st.form("f4_form"):
        p1 = st.text_input("اسم الطرف الأول")
        p2 = st.text_input("اسم الطرف الثاني")
        city = st.text_input("المدينة", "القاهرة")
        extra = st.text_area("بنود أو تفاصيل إضافية (اختياري)")
        submitted = st.form_submit_button("أنشئ العقد")
    questionnaire = {"party1_name": p1, "party2_name": p2, "city": city,
                     "notes": extra}
    text = ""
else:
    text = st.text_area("النص", height=220,
                        placeholder={"legal_qa": "ما هي مدة التقادم في الالتزامات المدنية؟",
                                     "contract_review": "الصق نص العقد هنا…",
                                     "case_analysis": "اكتب وقائع القضية هنا…"}[intent.value])
    submitted = st.button("تنفيذ")
    if intent == Intent.CONTRACT_REVIEW:
        ctype_ar2 = st.selectbox("نوع العقد (اختياري)",
                                 ["تلقائي"] + list(CONTRACT_TYPES.keys()))
        contract_type = None if ctype_ar2 == "تلقائي" else CONTRACT_TYPES[ctype_ar2]
        party_role = st.radio("دورتك في العقد", ["الطرف الأول", "الطرف الثاني"],
                              horizontal=True)

if submitted:
    if not text and intent != Intent.CONTRACT_GENERATION:
        st.warning("يرجى إدخال نص أولاً.")
        st.stop()
    with st.spinner("جارٍ المعالجة…"):
        try:
            resp = graph.run(AgentRequest(
                intent=intent, text=text or None,
                party_role=party_role, contract_type=contract_type,
                questionnaire=questionnaire, session_id="streamlit",
            ))
        except Exception as exc:  # noqa: BLE001
            st.error(f"حدث خطأ غير متوقع: {exc}")
            st.stop()

    badge = {"ok": "✅ نجاح", "degraded": "⚠️ وضع احتياطي",
             "refused": "⛔ تم الامتناع", "error": "❌ خطأ"}.get(resp.status, resp.status)
    st.subheader(f"النتيجة — {badge}")
    if resp.error:
        st.error(resp.error)
    if resp.result:
        st.markdown(resp.result.answer_text)
        if resp.result.citations:
            with st.expander(f"الاستشهادات الموثقة ({len(resp.result.citations)})"):
                for i, c in enumerate(resp.result.citations, 1):
                    st.markdown(f"**{i}. {c.law_name} — المادة {c.article_number} "
                                f"(قانون رقم {c.law_number})**")
                    st.info(c.article_text)
        if resp.result.verifier_notes:
            with st.expander("ملاحظات التحقق"):
                for n in resp.result.verifier_notes:
                    if n:
                        st.write("• " + n)
    docx_path = (resp.artifacts or {}).get("docx_path")
    if docx_path and os.path.isfile(docx_path):
        with open(docx_path, "rb") as f:
            st.download_button("⬇️ تحميل العقد (Word)",
                               f.read(), file_name=os.path.basename(docx_path),
                               mime="application/vnd.openxmlformats-"
                                    "officedocument.wordprocessingml.document")
st.markdown("---")
st.caption("⚠️ المحتوى استرشادي ولا يُغني عن استشارة محامٍ مؤهل.")
''')

print()
print("=" * 60)
print("QANUN-VAR fix complete. %d file(s) written:" % len(FIXED))
for f in FIXED:
    print("  - " + f)
print()
print("Next:  pytest -q   &&   streamlit run app.py")
sys.exit(0)