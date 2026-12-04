"""Feature 4: Contract Generation — questionnaire -> Jinja2 template -> Arabic DOCX -> F2 self-review."""
import os
from pathlib import Path
from uuid import uuid4

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from jinja2 import Environment, FileSystemLoader

from shared.schemas import AgentRequest, AgentResponse, Intent, VerifiedAnswer

from .contract_review import run_agent as review_agent

ROOT = Path(__file__).resolve().parent.parent
GENERATED_DIR = Path(os.getenv("GENERATED_DIR", ROOT / "data" / "generated"))
BLANK = "................"
ORDINALS = ["الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن",
            "التاسع", "العاشر", "الحادي عشر", "الثاني عشر", "الثالث عشر", "الرابع عشر",
            "الخامس عشر", "السادس عشر"]

# (key, Arabic label, default text or list of options)
COMMON = [
    ("date", "تاريخ العقد (مثال: 02/12/2026)", ""),
    ("city", "المدينة", "القاهرة"),
    ("party1_name", "اسم الطرف الأول", ""),
    ("party1_address", "عنوان الطرف الأول", ""),
    ("party2_name", "اسم الطرف الثاني", ""),
    ("party2_address", "عنوان الطرف الثاني", ""),
]
SPECIFIC = {
    "employment": [
        ("job_title", "المسمى الوظيفي", ""),
        ("start_date", "تاريخ بدء العمل (مثال: 15/12/2026)", ""),
        ("duration_months", "مدة العقد (بالشهور)", "12"),
        ("salary", "الأجر الشهري (جنيه)", ""),
        ("probation_months", "فترة الاختبار (بالشهور)", "3"),
        ("working_hours", "ساعات العمل اليومية", "8"),
        ("notice_days", "مدة الإخطار بالإنهاء (يوم)", "30"),
        ("non_compete", "بند عدم المنافسة", ["لا", "نعم"]),
        ("non_compete_months", "مدة عدم المنافسة (بالشهور)", "6"),
    ],
    "nda": [
        ("purpose", "الغرض من تبادل المعلومات", ""),
        ("duration_years", "مدة السرية بعد الانتهاء (بالسنوات)", "3"),
        ("penalty", "التعويض الاتفاقي (جنيه)", ""),
    ],
    "service": [
        ("service_description", "وصف الخدمات", ""),
        ("delivery_days", "مدة التسليم (بالأيام)", "30"),
        ("fee", "الأتعاب (جنيه)", ""),
        ("payment_terms", "طريقة السداد", "50% مقدماً والباقي عند التسليم"),
        ("late_penalty", "غرامة التأخير (% عن كل أسبوع)", "1"),
    ],
}

env = Environment(loader=FileSystemLoader(ROOT / "templates"))


def get_questions(contract_type: str) -> list[dict]:
    """Questionnaire fields for a contract type, ready for the UI to render."""
    return [
        {"key": key, "label": label,
         "options": default if isinstance(default, list) else None,
         "default": default[0] if isinstance(default, list) else default}
        for key, label, default in COMMON + SPECIFIC[contract_type]
    ]


def render_contract(contract_type: str, answers: dict) -> str:
    """Fill the Jinja2 template; missing answers become blank lines to fill by hand."""
    values = {q["key"]: answers.get(q["key"]) or BLANK for q in get_questions(contract_type)}
    lines = [line for line in env.get_template(f"{contract_type}.j2").render(**values).splitlines() if line.strip()]
    out, n = [], 0
    for line in lines:
        if line.startswith("## "):
            line = f"## البند {ORDINALS[n]}: {line[3:]}"
            n += 1
        out.append(line)
    return "\n".join(out)


def add_paragraph(doc, text, bold=False, size=12, center=False):
    p = doc.add_paragraph()
    p._p.get_or_add_pPr().append(OxmlElement("w:bidi"))
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.name, run.font.size = "Arial", Pt(size)
    run.bold = run.font.cs_bold = bold
    rpr = run._r.get_or_add_rPr()
    rpr.rFonts.set(qn("w:cs"), "Arial")
    rpr.sz.addnext(OxmlElement("w:szCs"))
    rpr.find(qn("w:szCs")).set(qn("w:val"), str(size * 2))
    run.font.rtl = True


def build_docx(text: str) -> Path:
    """Write the contract text as a right-to-left Arabic DOCX and return its path."""
    doc = Document()
    for line in text.splitlines():
        if line.startswith("# "):
            add_paragraph(doc, line[2:], bold=True, size=18, center=True)
        elif line.startswith("## "):
            add_paragraph(doc, line[3:], bold=True, size=13)
        elif line.startswith("### "):
            add_paragraph(doc, line[4:], bold=True, size=13)
        else:
            add_paragraph(doc, line)
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    path = GENERATED_DIR / f"contract_{uuid4().hex[:8]}.docx"
    doc.save(path)
    return path


def self_review(text: str, contract_type: str) -> tuple[str, bool, dict | None]:
    """Run the contract through Feature 2 and return its structured report."""
    try:
        review = review_agent(AgentRequest(intent=Intent.CONTRACT_REVIEW, text=text, contract_type=contract_type))
    except (OSError, ValueError, TypeError, RuntimeError):
        return "", True, None
    summary = review.result.answer_text if review.result else ""
    report = review.artifacts.get("review_report")
    return summary, review.status != "ok", report


def run_agent(request: AgentRequest) -> AgentResponse:
    contract_type = request.contract_type
    if contract_type not in SPECIFIC:
        return AgentResponse(agent_name="contract_generation", status="error",
                             error="نوع العقد غير مدعوم. المتاح: employment, nda, service")
    text = render_contract(contract_type, request.questionnaire or {})
    path = build_docx(text)
    summary, degraded, review_report = self_review(text, contract_type)
    notes = ["تعذرت المراجعة الآلية للعقد، راجعه يدوياً"] if degraded else [f"مراجعة آلية: {summary}"]
    artifacts = {"docx_path": str(path), "contract_type": contract_type}
    if review_report is not None:
        artifacts["review_report"] = review_report
    return AgentResponse(
        agent_name="contract_generation",
        status="degraded" if degraded else "ok",
        result=VerifiedAnswer(answer_text=text, verifier_passed=not degraded, verifier_notes=notes),
        artifacts=artifacts,
    )
