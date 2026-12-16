"""Feature 3: Case Analysis.

The implementation is intentionally deterministic: it extracts the main case facts,
identifies issues, retrieves supporting law articles, and never claims an outcome
when the evidence is insufficient.
"""
from __future__ import annotations

import asyncio
import re

from shared.schemas import AgentRequest, AgentResponse, Citation, VerifiedAnswer

DISCLAIMER = (
    "تنبيه قانوني: هذا التحليل مقدم لأغراض استرشادية وبحثية ولا يعد رأياً قانونياً "
    "ملزماً أو بديلاً عن استشارة محامٍ."
)


def _extract_facts(text: str) -> str:
    """Return a concise fact summary without inventing missing details."""
    sentences = [part for part in re.split(r"[.\n،؟?؛;]+", text) if part.strip()]
    if not sentences:
        return "لا تتوفر وقائع كافية لتحليل القضية."
    return " ".join(sentences[:4])


def _extract_parties(text: str) -> list[str]:
    """Extract explicitly mentioned common party labels."""
    labels = ("مدعي", "مدعى عليه", "عامل", "صاحب عمل", "مؤجر", "مستأجر", "بائع", "مشتري")
    found = [label for label in labels if label in text]
    return found


def _extract_issues(text: str) -> list[str]:
    """Map common Arabic fact patterns to a short list of legal issues."""
    patterns: dict[str, tuple[str, ...]] = {
        "الفصل من العمل": ("فصل", "إنهاء", "عزل"),
        "مدة الاختبار": ("اختبار",),
        "عقد العمل المكتوب": ("بدون عقد", "عقد مكتوب", "شفه"),
        "الغياب": ("غياب", "غيابه", "غياب العامل"),
        "التزامات العقد": ("عقد", "التزام", "نقض", "تعديل"),
        "المسؤولية عن الضرر": ("ضرر", "خطأ", "تعويض"),
        "الشيكات": ("شيك", "سند لأمر"),
        "الإيجار": ("إيجار", "مستأجر", "مؤجر"),
    }
    return [issue for issue, words in patterns.items() if any(word in text for word in words)] or [
        "تحديد الأساس القانوني للقضية وتوافر الأدلة"
    ]


def _build_answer(facts: str, parties: list[str], issues: list[str], citations: list[Citation]) -> str:
    party_text = "، ".join(parties) if parties else "غير محددة صراحةً"
    issue_text = "، ".join(issues)
    source_text = "؛ ".join(
        f"المادة {citation.article_number} من {citation.law_name}" for citation in citations
    )

    if not citations:
        outcome = "نتيجة غير محددة"
        reasons = ["لا تتوفر مواد قانونية كافية من قاعدة المعرفة لدعم نتيجة معيّنة."]
        strength = "الوقائع المذكورة ليست مرتبطة بنص قانوني مسترجع يمكن التحقق منه."
        weakness = "غياب التفاصيل والأدلة والنصوص الداعمة يمنع تقديراً يعتمد على مصادر موثقة."
    else:
        outcome = "نتيجة محتملة — بقدر ما تدعمها المصادر المسترجعة"
        reasons = [
            f"تتعلق الوقائع بالقضايا التالية: {issue_text}.",
            f"تم ربطها بالمصادر التالية: {source_text}.",
            "الأدلة الإجرائية والمحكمة المختصة والظروف الواقعية قد تغيّر التقدير.",
        ]
        strength = "توافر ارتباط واضح نسبياً بين الوقائع والمسائل القانونية والنصوص المسترجعة."
        weakness = "لا يتم تثبيت وقوع الضرر أو اكتمال العناصر الواقعية أو حجية الأدلة من النص وحده."

    return (
        f"ملخص الوقائع: {facts}\n"
        f"الأطراف: {party_text}\n"
        f"قضايا القانون: {issue_text}\n"
        f"نقاط القوة: {strength}\n"
        f"نقاط الضعف: {weakness}\n"
        f"مدى احتمال النتيجة: {outcome}\n"
        f"أسباب التقدير: {' '.join(reasons)}\n"
        f"{DISCLAIMER}"
    )


def run_agent(request: AgentRequest) -> AgentResponse:
    """Analyze a synthetic or real case summary and link it to retrieved articles."""
    text = (request.text or "").strip()
    if not text:
        return AgentResponse(
            agent_name="case_analysis",
            status="refused",
            result=VerifiedAnswer(
                answer_text=f"يرجى إدخال وصف للوقائع قبل التحليل.\n{DISCLAIMER}",
                verifier_passed=False,
                verifier_notes=["لا توجد وقائع أو نصوص محققة"],
            ),
        )

    try:
        from legal_knowledge.retrieval.retrieval_service import search_legal_sources

        issues = _extract_issues(text)
        query = f"{text} {' '.join(issues)}"
        chunks = asyncio.run(search_legal_sources(query=query, top_k=5))

    except (ImportError, RuntimeError, OSError, ValueError):
        issues = _extract_issues(text)
        chunks = []

    citations: list[Citation] = []
    if not chunks:
        from agents.legal_qa import _fallback_qa

        found = _fallback_qa(text)
        citations = list(found.result.citations) if found.result else []
    seen: set[tuple[str, str, str]] = set()
    for chunk in chunks:
        if not chunk.article_number:
            continue
        key = (chunk.law_number or "", chunk.article_number, chunk.text)
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            Citation(
                law_name=chunk.law_name,
                law_number=chunk.law_number or "",
                article_number=chunk.article_number,
                article_text=chunk.text,
                chapter=chunk.chapter,
                last_amendment=None,
            )
        )

    facts = _extract_facts(text)
    parties = _extract_parties(text)
    answer = _build_answer(facts, parties, issues, citations)

    return AgentResponse(
        agent_name="case_analysis",
        status="ok" if citations else "refused",
        result=VerifiedAnswer(
            answer_text=answer,
            citations=citations,
            verifier_passed=bool(citations),
            verifier_notes=["تمت المطابقة على أساس وجود رقم المادة والنص المسترجع"] if citations else [
                "لم يتم العثور على نص قانوني داعم"
            ],
        ),
    )
