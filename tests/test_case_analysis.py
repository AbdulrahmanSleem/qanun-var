"""Tests for Mowafy Feature 3 case-analysis behavior."""

from agents.case_analysis import DISCLAIMER, run_agent
from shared.schemas import AgentRequest, Intent


def test_case_analysis_missing_text_refuses_safely():
    response = run_agent(AgentRequest(intent=Intent.CASE_ANALYSIS, text=""))

    assert response.status == "refused"
    assert response.result is not None
    assert DISCLAIMER in response.result.answer_text


def test_case_analysis_disclaimer_in_every_output():
    response = run_agent(
        AgentRequest(
            intent=Intent.CASE_ANALYSIS,
            text="غاب عامل دون إذن وفصل صاحب العمل العامل دون إخطار.",
        )
    )

    assert response.result is not None
    assert DISCLAIMER in response.result.answer_text
    assert "النتيجة" in response.result.answer_text or "نتيجة" in response.result.answer_text


def test_case_analysis_empty_result_has_refusal_notes():
    response = run_agent(
        AgentRequest(
            intent=Intent.CASE_ANALYSIS,
            text="وصف واقعة خارج المواد القانونية المتاحة بالكامل.",
        )
    )

    assert response.result is not None
    assert response.result.verifier_notes
