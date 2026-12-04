"""Streamlit demo UI: talks to the API only."""
import os
from html import escape
from pathlib import Path

import requests
import streamlit as st

API = os.getenv("API_BASE", "http://localhost:8000")
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

FEATURES = {
    "سؤال قانوني": {
        "intent": "legal_qa", "busy": "نبحث في المواد ونراجع الاستشهادات…", "label": "اكتب سؤالك القانوني بالعربية", "action": "اسأل",
        "desc": "اسأل عن مادة أو حكم في القانون المدني أو قانون العمل، وستجد الإجابة مع رقم المادة ونصها.",
    },
    "مراجعة عقد": {
        "intent": "contract_review", "busy": "نقرأ البنود ونقيّم المخاطر…", "label": "الصق نص العقد", "action": "حلّل العقد",
        "desc": "ارفع عقدًا أو الصقه لتعرف البنود الخطرة والناقصة مع صياغة بديلة.",
    },
    "تحليل قضية": {
        "intent": "case_analysis", "busy": "نحلل الوقائع ونقارن بالأحكام…", "label": "اكتب وقائع القضية", "action": "حلّل القضية",
        "desc": "اكتب وقائع القضية لتحصل على نقاط القوة والضعف وتقدير مبدئي غير ملزم.",
    },
    "إنشاء عقد": {
        "intent": "contract_generation", "busy": "نصيغ العقد ونراجعه…", "label": "", "action": "أنشئ العقد",
        "desc": "اختر نوع العقد وأجب عن الأسئلة لتحصل على عقد جاهز بصيغة Word.",
    },
}
EXAMPLES = ["ما مدة التقادم في الالتزامات المدنية؟", "ما الحد الأقصى لفترة الاختبار في عقد العمل؟",
            "متى يجوز إنهاء عقد العمل؟"]
SCALES = ('<g fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
          '<path d="M32 14v34M21 49h22"/><g class="beam"><path d="M13 22h38"/>'
          '<path d="M13 22l-7 13M13 22l7 13M51 22l-7 13M51 22l7 13"/>'
          '<path d="M5 35h16a8 7 0 0 1-16 0zM43 35h16a8 7 0 0 1-16 0z"/></g></g>'
          '<circle cx="32" cy="22" r="3.2" fill="#7FC4BA"/>')
LOGO = f'<svg viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#1F5C66"/>{SCALES}</svg>'
LOADER = f'<div class="weighing"><svg viewBox="0 0 64 64">{SCALES}</svg><span>%s</span></div>'
CONTRACT_TYPES = {"عقد عمل": "employment", "اتفاقية سرية": "nda", "عقد خدمات": "service"}
PARTY_ROLES = {"الطرف الأول": "first", "الطرف الثاني": "second"}

st.set_page_config(page_title="QANUN-VAR", page_icon=str(Path(__file__).parent / "assets" / "logo.png"),
                   layout="centered")
st.markdown(f"<style>{(Path(__file__).parent / 'style.css').read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True)


def call(method, path, **kwargs):
    """Call the API; show an Arabic error and return None on failure."""
    try:
        r = requests.request(method, API + path, timeout=60, **kwargs)
    except requests.RequestException:
        st.error("تعذر الاتصال بالـ API")
        return None
    if not r.ok:
        try:
            st.error(r.json()["detail"])
        except (ValueError, KeyError):
            st.error(f"حدث خطأ ({r.status_code})")
        return None
    return r


def send(payload, busy):
    """Call the agent while the scales animation shows what is happening."""
    loader = st.empty()
    loader.markdown(LOADER % busy, unsafe_allow_html=True)
    r = call("POST", "/agent/run", json=payload)
    loader.empty()
    if r:
        st.session_state.setdefault("results", {})[payload["intent"]] = r.json()


def to_html(text):
    """Turn the plain/markdown-ish answer text into escaped HTML for the result sheet."""
    tags = (("### ", "h3"), ("## ", "h2"), ("# ", "h1"))
    out = []
    for line in filter(str.strip, escape(text).splitlines()):
        tag = next((t for prefix, t in tags if line.startswith(prefix)), "p")
        out.append(f"<{tag}>{line.split(' ', 1)[1] if tag != 'p' else line}</{tag}>")
    return "".join(out)


def show(data):
    if data["status"] == "error":
        st.error(data.get("error") or "حدث خطأ")
        return
    result = data.get("result") or {}
    stamp = "مراجعة جزئية" if data["status"] == "degraded" else "مسودة للمراجعة"
    st.markdown(f'<div class="paper"><span class="stamp">{stamp}</span>'
                f'{to_html(result.get("answer_text", ""))}</div>', unsafe_allow_html=True)
    for note in result.get("verifier_notes", []):
        st.caption(note)
    review_report = data.get("artifacts", {}).get("review_report")
    if review_report:
        with st.expander("تفاصيل مراجعة البنود"):
            st.json(review_report)
    docx = data.get("artifacts", {}).get("docx_path")
    if docx:
        name = Path(docx).name
        file = call("GET", f"/files/{name}")
        if file:
            st.download_button("تحميل العقد (Word)", file.content, name, DOCX_MIME)
    with st.expander("الرد الكامل"):
        st.json(data)


def upload_flow():
    """Upload a file, let the user edit the extracted text. Returns (text, doc_id) or (None, None)."""
    file = st.file_uploader("أو ارفع ملف", type=["pdf", "docx", "txt", "png", "jpg"])
    if not file:
        return None, None
    key = f"{file.name}-{file.size}"
    docs = st.session_state.setdefault("docs", {})
    if key not in docs:
        r = call("POST", "/documents/upload", files={"file": (file.name, file.getvalue())})
        if not r:
            return None, None
        docs[key] = r.json()
    doc = docs[key]
    text = st.text_area("النص المستخرج (يمكنك تعديله)", doc["text"], height=300, key=f"text-{key}")
    confidence = doc.get("ocr_confidence")
    if confidence is not None:
        st.caption(
            f"متوسط ثقة محرك OCR: {confidence:.1f}% "
            "(مؤشر تقريبي وليس احتمالاً لدقة النص)"
        )
    if doc["needs_human_confirmation"]:
        st.warning("تم استخراج النص بالتعرف الضوئي وقد يحتوي أخطاء. راجعه وصحّحه قبل التحليل.")
        if not st.checkbox("أؤكد أن النص صحيح", key=f"ok-{key}"):
            return None, None
    return text, doc["doc_id"]


with st.sidebar:
    st.markdown(f'<div class="logo">{LOGO}<div><div class="brand">قانون</div>'
                '<div class="brand-sub">المساعد القانوني المصري</div></div></div>', unsafe_allow_html=True)
    feature = st.radio("الميزة", list(FEATURES), label_visibility="collapsed")
    st.markdown('<div class="side-note">أداة مساندة للمحامي، وكل إجابة مرتبطة بالنص القانوني المصدر.</div>',
                unsafe_allow_html=True)

page = FEATURES[feature]
intent = page["intent"]
st.markdown(f'<h1 class="page-title">{feature}</h1><div class="page-desc">{page["desc"]}</div>',
            unsafe_allow_html=True)

if intent == "contract_generation":
    ctype = CONTRACT_TYPES[st.selectbox("نوع العقد", list(CONTRACT_TYPES))]
    questions = call("GET", f"/contracts/{ctype}/questions")
    if questions:
        with st.form(f"form-{ctype}"):
            answers = {}
            for q in questions.json():
                key = f"{ctype}-{q['key']}"
                if q["options"]:
                    answers[q["key"]] = st.selectbox(q["label"], q["options"], key=key)
                else:
                    answers[q["key"]] = st.text_input(q["label"], q["default"], key=key)
            submitted = st.form_submit_button(page["action"])
        if submitted:
            send({"intent": intent, "contract_type": ctype, "questionnaire": answers, "session_id": "demo"}, page["busy"])
else:
    if intent == "legal_qa":
        st.caption("جرّب سؤالًا من هذه الأمثلة")
        for i, example in enumerate(EXAMPLES):
            st.button(example, key=f"chip-{i}", on_click=st.session_state.__setitem__,
                      args=(f"q-{intent}", example))
    text = st.text_area(page["label"], key=f"q-{intent}")
    file_id = None
    if intent in ("contract_review", "case_analysis"):
        file_text, file_id = upload_flow()
        text = file_text or text
    payload = {"intent": intent, "text": text, "file_id": file_id, "session_id": "demo"}
    if intent == "contract_review":
        payload["party_role"] = PARTY_ROLES[st.selectbox("دورك في العقد", list(PARTY_ROLES))]
    if st.button(page["action"]):
        if file_id:
            call("POST", f"/documents/{file_id}/confirm", json={"corrected_text": text})
        send(payload, page["busy"])

if intent in st.session_state.get("results", {}):
    show(st.session_state["results"][intent])

st.markdown('<div class="disclaimer">هذه الأداة للمساعدة فقط وتتطلب مراجعة محامٍ مختص.</div>',
            unsafe_allow_html=True)
