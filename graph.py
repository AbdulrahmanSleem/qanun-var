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
            if c.article_number and response.status != "degraded" and c.article_number not in c.article_text:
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
