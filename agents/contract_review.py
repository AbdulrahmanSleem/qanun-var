"""Feature 2: clause segmentation and draft contract-review heuristics."""
import re
import unicodedata
from dataclasses import asdict, dataclass

from agents.review_rules import legal_flags
from shared.schemas import AgentRequest, AgentResponse, VerifiedAnswer

_CLAUSE_HEADER = re.compile(
    r"^\s*(?:#{1,3}\s*)?(?P<label>(?:(?:المادة|مادة|البند|بند)\s+"
    r"(?:[0-9٠-٩]+|[^\s:：]+)|[0-9٠-٩]+[.)\-:]))\s*(?P<rest>.*)$"
)
_PLACEHOLDER = re.compile(r"(?:\.{3,}|_{3,}|…{2,}|\[\s*(?:املأ|يستكمل|مطلوب).*?\])")
_ARABIC_MARKS = re.compile(r"[\u064b-\u065f\u0670]")
_CHAR_TRANSLATION = str.maketrans(
    {"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ـ": ""}
)

_TYPE_MARKERS = {
    "employment": ("عقد عمل", "عقد العمل", "صاحب العمل", "العامل", "فترة الاختبار", "الأجر"),
    "nda": ("اتفاقية عدم إفصاح", "معلومات سرية", "الطرف المفصح", "الطرف المستلم", "الإفصاح"),
    "service": ("عقد خدمات", "نطاق الخدمات", "مقدم الخدمة", "الأتعاب", "التسليم"),
}

_DRAFT_REQUIREMENTS = {
    "employment": (
        ("الأطراف وصفاتهم", ("الطرف الأول", "الطرف الثاني", "صاحب العمل")),
        ("طبيعة العمل", ("العمل", "الوظيفة", "المهام")),
        ("الأجر", ("الأجر", "الراتب")),
        ("الوقت والإجازات", ("ساعات", "إجازات", "الدوام")),
        ("الإنهاء والإخطار", ("إنهاء", "إخطار")),
    ),
    "nda": (
        ("الأطراف وصفاتهم", ("الطرف المفصح", "الطرف المستلم")),
        ("الغرض من تبادل المعلومات", ("الغرض",)),
        ("تعريف المعلومات السرية", ("المعلومات السرية",)),
        ("الاستثناءات", ("الاستثناءات", "استثناء")),
        ("المدة", ("المدة", "سنوات")),
        ("رد المعلومات أو إتلافها", ("إعادة", "إتلاف")),
    ),
    "service": (
        ("الأطراف وصفاتهم", ("العميل", "مقدم الخدمة")),
        ("نطاق الخدمات", ("نطاق الخدمات", "الخدمات")),
        ("مدة التنفيذ والتسليم", ("التسليم", "مدة التنفيذ")),
        ("الأتعاب والسداد", ("الأتعاب", "السداد")),
        ("المسؤولية", ("المسؤولية",)),
        ("الملكية الفكرية", ("الملكية الفكرية",)),
        ("الإنهاء", ("إنهاء",)),
    ),
}

_LEGAL_REVIEW_DISCLAIMER = (
    "قائمة التحقق ومسارات التقييم مسودة غير معتمدة؛ "
    "هذه النتائج مؤشرات هيكلية وليست رأياً أو نتيجة قانونية."
)


@dataclass(frozen=True)
class ContractClause:
    number: int
    label: str
    heading: str
    text: str


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).translate(_CHAR_TRANSLATION)
    return _ARABIC_MARKS.sub("", normalized).casefold()


def segment_clauses(text: str) -> list[ContractClause]:
    """Split Arabic article/clause headings and numbered clauses from contract text."""
    preamble: list[str] = []
    clauses: list[ContractClause] = []
    label: str | None = None
    heading = ""
    body: list[str] = []

    def finish_clause() -> None:
        if label is not None:
            clauses.append(
                ContractClause(
                    number=sum(clause.label != "مقدمة" for clause in clauses) + 1,
                    label=label,
                    heading=heading,
                    text="\n".join(body).strip(),
                )
            )

    for line in text.splitlines():
        match = _CLAUSE_HEADER.match(line)
        if match is None:
            if label is None:
                preamble.append(line)
            else:
                body.append(line)
            continue

        finish_clause()
        if not clauses and any(part.strip() for part in preamble):
            clauses.append(
                ContractClause(
                    number=0,
                    label="مقدمة",
                    heading="مقدمة",
                    text="\n".join(preamble).strip(),
                )
            )

        label = match.group("label").strip()
        rest = match.group("rest").strip()
        rest = rest.lstrip(":：-–").strip()
        is_heading = (
            line.lstrip().startswith("#")
            or label.startswith(("البند", "بند"))
            or re.match(r"[0-9٠-٩]+[.)\-:]", label) is not None
        )
        heading = rest if is_heading else ""
        body = [] if is_heading or not rest else [rest]

    finish_clause()

    if not clauses:
        whole_text = text.strip()
        if whole_text:
            return [ContractClause(1, "1", "نص العقد", whole_text)]
        return []
    return clauses


def detect_contract_type(text: str) -> tuple[str | None, dict[str, int]]:
    """Return a unique MVP-type match and marker counts; counts are not probabilities."""
    normalized = _normalize(text)
    scores = {
        contract_type: sum(_normalize(marker) in normalized for marker in markers)
        for contract_type, markers in _TYPE_MARKERS.items()
    }
    best_score = max(scores.values(), default=0)
    winners = [contract_type for contract_type, score in scores.items() if score == best_score]
    if best_score == 0 or len(winners) != 1:
        return None, scores
    return winners[0], scores


def _build_report(
    text: str,
    contract_type: str,
    party_role: str | None,
    type_scores: dict[str, int],
) -> dict:
    clauses = segment_clauses(text)
    normalized_text = _normalize(text)
    missing_clauses = []
    for label, markers in _DRAFT_REQUIREMENTS[contract_type]:
        if not any(_normalize(marker) in normalized_text for marker in markers):
            missing_clauses.append(
                {
                    "item": label,
                    "reason": "لم يُعثر على هذا العنصر في قائمة التحقق الأولية غير المعتمدة.",
                    "alternative_wording": (
                        f"يُقترح تحديد {label} وفق اتفاق الطرفين وبعد مراجعة محامٍ مختص."
                    ),
                }
            )

    clause_findings = []
    for clause in clauses:
        clause_text = "\n".join(part for part in (clause.heading, clause.text) if part)
        if _PLACEHOLDER.search(clause_text):
            risk_level = "high"
            reason = "يتضمن البند خانة فارغة غير مستكملة."
            alternative = "استكمل البيانات المتفق عليها بين الطرفين واطلب مراجعتها قانونياً."
        elif not clause_text.strip():
            risk_level = "medium"
            reason = "لا يوجد نص كافٍ لفحص البند هيكلياً."
            alternative = "أضف النص المتفق عليه بعد مراجعته مع محامٍ مختص."
        else:
            risk_level = "low"
            reason = "لم تظهر خانة فارغة ظاهرة؛ هذا لا يثبت سلامة البند قانونياً."
            alternative = None

        clause_findings.append(
            {
                **asdict(clause),
                "risk_level": risk_level,
                "reason": reason,
                "alternative_wording": alternative,
            }
        )

    return {
        "contract_type": contract_type,
        "contract_type_marker_counts": type_scores,
        "party_role": party_role,
        "checklist_status": "draft_unsigned",
        "role_review_note": (
            "المعايير الخاصة بكل طرف غير معتمدة؛ لا تستنتج هذه المسودة أفضلية قانونية "
            "للطرف الأول أو الثاني."
        ),
        "clauses": clause_findings,
        "legal_flags": legal_flags(contract_type, text)[0],
        "missing_clauses": missing_clauses,
        "disclaimer": _LEGAL_REVIEW_DISCLAIMER,
    }


def _render_report(report: dict) -> str:
    lines = [
        "# مراجعة أولية للعقد",
        f"## الحالة: {report['checklist_status']}",
        _LEGAL_REVIEW_DISCLAIMER,
        f"نوع العقد المكتشف: {report['contract_type']}",
        f"دور المستخدم: {report['party_role'] or 'غير محدد'}",
        "## البنود",
    ]
    for clause in report["clauses"]:
        title = clause["heading"] or clause["label"]
        number = "مقدمة" if clause["label"] == "مقدمة" else f"البند {clause['number']}"
        lines.append(
            f"{number} — {title}: {clause['risk_level']} — {clause['reason']}"
        )
        if clause["alternative_wording"]:
            lines.append(f"صياغة أولية مقترحة: {clause['alternative_wording']}")
    lines.append("## ملاحظات مرتبطة بنصوص قانونية")
    for flag in report["legal_flags"]:
        lines.append(f"{flag['risk_level']} — المادة {flag['article']}: {flag['reason']}")
    if not report["legal_flags"]:
        lines.append("لم تُرصد مخالفات ظاهرة للنصوص المتاحة في قاعدة المعرفة.")
    lines.append("## عناصر قائمة التحقق غير الموجودة")
    if report["missing_clauses"]:
        for item in report["missing_clauses"]:
            lines.append(f"{item['item']}: {item['reason']}")
            lines.append(f"صياغة أولية مقترحة: {item['alternative_wording']}")
    else:
        lines.append("لم تُرصد عناصر ناقصة وفق القائمة الأولية غير المعتمدة.")
    return "\n".join(lines)


def run_agent(request: AgentRequest) -> AgentResponse:
    text = (request.text or "").strip()
    if not text:
        return AgentResponse(
            agent_name="contract_review",
            status="error",
            error="أدخل نص العقد قبل المراجعة.",
        )
    if request.party_role not in (None, "first", "second"):
        return AgentResponse(
            agent_name="contract_review",
            status="error",
            error="دور الطرف يجب أن يكون first أو second.",
        )

    detected_type, type_scores = detect_contract_type(text)
    contract_type = request.contract_type or detected_type
    if contract_type not in _DRAFT_REQUIREMENTS:
        return AgentResponse(
            agent_name="contract_review",
            status="error",
            error="تعذر تحديد نوع العقد؛ الأنواع المدعومة: employment, nda, service.",
        )

    report = _build_report(text, contract_type, request.party_role, type_scores)
    return AgentResponse(
        agent_name="contract_review",
        status="degraded",
        result=VerifiedAnswer(
            answer_text=_render_report(report),
            citations=legal_flags(contract_type, text)[1],
            verifier_passed=False,
            verifier_notes=[_LEGAL_REVIEW_DISCLAIMER],
        ),
        artifacts={"review_report": report},
    )
