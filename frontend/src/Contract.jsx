import { useEffect, useState } from "react";
import { CONTRACT } from "./data.js";
import { runAgent, getQuestions } from "./api.js";
import Icon from "./Icon.jsx";
import { PageBand } from "./Layout.jsx";
import Loading from "./Loading.jsx";
import Result from "./Result.jsx";

let saved;

const BENEFITS = [
  ["doc", "ملف جاهز للتحميل", "بنود مرقمة بصياغة عربية تُقرأ من اليمين لليسار."],
  ["shield", "مراجعة ڤار", "نفحص العقد ذاتيًا ونُعلمك إن كانت المراجعة جزئية."],
  ["pen", "مسودة للمراجعة", "اعرضها على محاميك قبل التوقيع."],
];

export default function Contract() {
  const [type, setType] = useState("employment");
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [data, setData] = useState(saved);

  useEffect(() => {
    setError("");
    getQuestions(type)
      .then((qs) => {
        setQuestions(qs);
        setAnswers(Object.fromEntries(qs.map((q) => [q.key, q.options?.length ? q.options[0] : q.default || ""])));
      })
      .catch((e) => setError(e.message));
  }, [type]);

  const set = (key, value) => setAnswers((a) => ({ ...a, [key]: value }));

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      saved = await runAgent({ intent: CONTRACT.intent, contract_type: type, questionnaire: answers });
      setData(saved);
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  };

  return (
    <>
      <PageBand crumb={CONTRACT.name} title="عقدك جاهز في دقائق"
        lead="اختر نوع العقد وأجب عن أسئلة بسيطة، فنُنشئ لك ملفًا جاهزًا للتحميل ويراجعه ڤار قبل التسليم." />
      <main className="wrap page">
        <div className="two-col contract">
          <section className="col-form">
            <div className="panel-title">نوع العقد</div>
            <div className="types">
              {CONTRACT.types.map((t) => (
                <button key={t.key} className={`type ${t.key === type ? "on" : ""}`} onClick={() => setType(t.key)}>
                  <b>{t.name}</b><small>{t.hint}</small>
                </button>
              ))}
            </div>
            <form className="panel" onSubmit={submit}>
              <div className="panel-title">بيانات العقد</div>
              <div className="fields">
                {questions.map((q) => (
                  <label key={q.key} className="lbl">{q.label}
                    {q.options?.length ? (
                      <select className="field" value={answers[q.key] ?? ""} onChange={(e) => set(q.key, e.target.value)}>
                        {q.options.map((o) => <option key={o}>{o}</option>)}
                      </select>
                    ) : (
                      <input className="field" value={answers[q.key] ?? ""} onChange={(e) => set(q.key, e.target.value)} />
                    )}
                  </label>
                ))}
              </div>
              {error && <div className="alert">{error}</div>}
              <div className="actions">
                <button className="btn gold" disabled={busy || !questions.length}>أنشئ العقد<Icon name="arrow" size={20} width={2.2} /></button>
                <span className="hint">الحقول الفارغة تُترك نقاطًا لتكملها بخط اليد</span>
              </div>
            </form>
          </section>
          <aside className="col-result">
            {busy && <Loading steps={CONTRACT.steps} />}
            {!busy && data && <Result data={data} />}
            {!busy && !data && (
              <div className="benefits">
                <h3>ماذا ستحصل عليه</h3>
                {BENEFITS.map(([icon, title, text]) => (
                  <div key={title} className="benefit"><Icon name={icon} size={32} width={1.5} /><div><b>{title}</b><p>{text}</p></div></div>
                ))}
              </div>
            )}
          </aside>
        </div>
      </main>
    </>
  );
}
