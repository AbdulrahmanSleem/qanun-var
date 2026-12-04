"""Streamlit demo UI: talks to the API only."""
import os
from base64 import b64encode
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
          '<circle cx="32" cy="22" r="3.2" fill="#D8B77A"/>')
LOGO = f'<svg viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#3B2418"/>{SCALES}</svg>'
def photo(name):
    """Return an inline CSS url() for assets/<name>, or '' when the file is not there."""
    f = Path(__file__).parent / "assets" / name
    return f"url(data:image/jpeg;base64,{b64encode(f.read_bytes()).decode()})" if f.exists() else ""


def bg(name, shade):
    img = photo(name)
    return f' photo" style="background-image:linear-gradient({shade}),{img}' if img else ""


MAN = ('<path d="M24 86 8 60" fill="none" stroke="#D8B77A" stroke-width="12" stroke-linecap="round"/>'
       '<path d="M8 110c0-26 14-40 42-40s40 14 40 40z" fill="#D8B77A"/>'
       '<path d="M38 72l12 14 12-14" fill="none" stroke="#3B2418" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
       '<circle cx="50" cy="46" r="17" fill="#E8C9A0"/><circle cx="33" cy="50" r="3.5" fill="#E8C9A0"/>'
       '<path d="M33 44c0-13 8-19 18-19s17 7 17 19c-4-6-9-8-16-8s-14 3-19 8z" fill="#3B2418"/>'
       '<circle cx="42" cy="46" r="1.8" fill="#3B2418"/><circle cx="8" cy="56" r="6.5" fill="#E8C9A0"/>')
MAN_SVG = f'<svg class="ref" viewBox="0 0 100 110">{MAN}</svg>'
SCREEN = ('<svg class="ref" viewBox="0 0 220 150"><rect x="4" y="4" width="212" height="122" rx="10" fill="#22140D" stroke="#D8B77A" stroke-width="4"/>'
          '<text x="110" y="68" text-anchor="middle" font-family="Arial, sans-serif" font-size="46" font-weight="800" fill="#fff" letter-spacing="6">VAR</text>'
          '<text x="110" y="100" text-anchor="middle" font-family="Arial, sans-serif" font-size="20" font-weight="700" fill="#D8B77A" letter-spacing="4">CHECKING</text>'
          '<rect class="scanline" x="10" y="8" width="200" height="2" fill="#D8B77A"/><circle class="live" cx="198" cy="20" r="4" fill="#D8343A"/>'
          '<path d="M110 126v16M80 142h60" stroke="#D8B77A" stroke-width="5" stroke-linecap="round"/></svg>')
LOADER = (f'<div class="room{bg("var.jpg", "rgba(34,20,13,.55),rgba(34,20,13,.55)")}">' + MAN_SVG + '<div class="bubble"><span>CHECKING</span><b>VAR</b></div>'
          '<div class="monitor"><div class="sweep"></div><b>%s</b></div></div>')
CONTRACT_TYPES = {"عقد عمل": "employment", "اتفاقية سرية": "nda", "عقد خدمات": "service"}
PARTY_ROLES = {"الطرف الأول": "first", "الطرف الثاني": "second"}

st.set_page_config(page_title="QANUN-VAR", page_icon=str(Path(__file__).parent / "assets" / "logo.png"),
                   layout="wide")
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
    verdict = "مراجعة جزئية" if data["status"] == "degraded" else "موثّق"
    cls = "warn" if data["status"] == "degraded" else "good"
    st.markdown(f'<div class="paper"><div class="verdict {cls}">قرار VAR: {verdict}</div><span class="stamp">{stamp}</span>'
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


names = list(FEATURES)
feature = st.session_state.setdefault("feature", names[0])
with st.sidebar:
    st.markdown(f'<div class="logo">{LOGO}<div><div class="brand">قانون</div>'
                '<div class="brand-sub">المساعد القانوني المصري</div></div></div>', unsafe_allow_html=True)
    for i, name in enumerate(names):
        st.button(name, key=f"{'navon' if name == feature else 'nav'}-{i}", use_container_width=True,
                  on_click=st.session_state.__setitem__, args=("feature", name))
    st.markdown('<div class="side-note">أداة مساندة للمحامي، وكل إجابة مرتبطة بالنص القانوني المصدر.</div>',
                unsafe_allow_html=True)

page = FEATURES[feature]
intent = page["intent"]
st.markdown(f'<div class="hero">{SCREEN}<div class="hero-tag">VAR</div><h1>{feature}</h1><p>{page["desc"]}</p>'
            '<small>كل إجابة تمرّ على فحص VAR قبل أن تصل إليك</small></div>', unsafe_allow_html=True)

if intent == "contract_generation":
    ctype = CONTRACT_TYPES[st.selectbox("نوع العقد", list(CONTRACT_TYPES))]
    questions = call("GET", f"/contracts/{ctype}/questions")
    if questions:
        with st.form(f"form-{ctype}"):
            answers = {}
            cols = st.columns(2)
            for i, q in enumerate(questions.json()):
                key = f"{ctype}-{q['key']}"
                with cols[i % 2]:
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
