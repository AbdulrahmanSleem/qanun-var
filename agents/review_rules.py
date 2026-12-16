"""Source-grounded flags for contract review: each flag cites an article from data/sample_laws."""
import re

from shared.schemas import Citation

NUMBERS = {"شهر": 1, "شهرين": 2, "ثلاثة": 3, "أربعة": 4, "اربعة": 4, "خمسة": 5, "ستة": 6,
           "سبعة": 7, "ثمانية": 8, "تسعة": 9, "عشرة": 10}
PROBATION = re.compile(r"اختبار[^\n.]{0,30}?([0-9٠-٩]+|" + "|".join(NUMBERS) + r")\s*(?:أشهر|اشهر|شهور|شهر)")


def _article(law_number: str, number: str) -> Citation | None:
    from agents.legal_qa import _load_sample_laws

    for law in _load_sample_laws():
        if law["law_number"] == law_number:
            for art_no, body in law["articles"]:
                if art_no == number:
                    return Citation(law_name=law["law_name"], law_number=law_number,
                                    article_number=number, article_text=" ".join(body.split())[:500])
    return None


def _months(word: str) -> int:
    if word in NUMBERS:
        return NUMBERS[word]
    return int(word.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")))


def employment_flags(text: str) -> list[dict]:
    flags = []
    m = PROBATION.search(text)
    if m and _months(m.group(1)) > 3:
        flags.append({"risk_level": "high", "law": "12/2003", "article": "31",
                      "reason": "مدة الاختبار تزيد على ثلاثة أشهر، والمادة 31 تمنع ذلك."})
    if re.search(r"(في أي وقت|فى اى وقت).{0,40}(دون|بدون|من غير)\s*(إخطار|اخطار|تعويض)", text):
        flags.append({"risk_level": "high", "law": "12/2003", "article": "69",
                      "reason": "إنهاء العقد في أي وقت دون سبب يخالف المادة 69، فلا يُفصل العامل إلا لخطأ جسيم."})
    if re.search(r"شفه|شفو|غير مكتوب|دون كتابة|بدون كتابة|لا يلتزم.{0,30}كتابة", text):
        flags.append({"risk_level": "high", "law": "12/2003", "article": "32",
                      "reason": "المادة 32 تلزم صاحب العمل بتحرير العقد كتابة بالعربية في ثلاث نسخ."})
    return flags


def legal_flags(contract_type: str, text: str) -> tuple[list[dict], list[Citation]]:
    flags = employment_flags(text) if contract_type == "employment" else []
    citations = [c for f in flags if (c := _article(f["law"], f["article"]))]
    return flags, citations
