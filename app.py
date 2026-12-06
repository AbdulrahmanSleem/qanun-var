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
        party_role_ar = st.radio("دورتك في العقد", ["الطرف الأول", "الطرف الثاني"],
                              horizontal=True)
        party_role = "first" if party_role_ar == "الطرف الأول" else "second"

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
