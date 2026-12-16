import { useState } from "react";
import { TOOLS, ROLES } from "./data.js";
import { runAgent, uploadDoc, confirmDoc } from "./api.js";
import Icon from "./Icon.jsx";
import { PageBand } from "./Layout.jsx";
import Loading from "./Loading.jsx";
import Result from "./Result.jsx";

const saved = {};

function Tabs({ active }) {
  return (
    <div className="tabs">
      {Object.values(TOOLS).map((t) => (
        <a key={t.path} href={`#${t.path}`} className={t.path === active ? "on" : ""}>{t.name}</a>
      ))}
    </div>
  );
}

export default function Tool({ tool }) {
  const [text, setText] = useState("");
  const [role, setRole] = useState("first");
  const [doc, setDoc] = useState(null);
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [data, setData] = useState(saved[tool.intent]);

  const pick = async (file) => {
    if (!file) return;
    setError("");
    try {
      const uploaded = await uploadDoc(file);
      setDoc(uploaded);
      setText(uploaded.text);
      setConfirmed(!uploaded.needs_human_confirmation);
    } catch (e) {
      setError(e.message);
    }
  };

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      if (doc) await confirmDoc(doc.doc_id, text);
      const payload = { intent: tool.intent, text, file_id: doc?.doc_id };
      if (tool.role) payload.party_role = role;
      const result = await runAgent(payload);
      saved[tool.intent] = result;
      setData(result);
    } catch (e) {
      setError(e.message);
    }
    setBusy(false);
  };

  const blocked = busy || !text.trim() || (doc && !confirmed);

  return (
    <>
      <PageBand crumb={tool.name} title={tool.title} lead={tool.lead} />
      <main className="wrap page">
        <Tabs active={tool.path} />
        <div className="two-col">
          <section className="col-form">
            <div className="panel">
              <label htmlFor="q" className="panel-title">{tool.label}</label>
              <textarea id="q" className="field" rows={doc ? 12 : 5} value={text} onChange={(e) => setText(e.target.value)} />
              {tool.examples && (
                <div className="chips">
                  {tool.examples.map((ex) => <button key={ex} className="chip" onClick={() => setText(ex)}>{ex}</button>)}
                </div>
              )}
              {tool.upload && (
                <label className="file">أو ارفع ملفًا (PDF, DOCX, TXT, صورة)
                  <input type="file" accept=".pdf,.docx,.txt,.png,.jpg,.jpeg" onChange={(e) => pick(e.target.files[0])} />
                </label>
              )}
              {doc?.ocr_confidence != null && (
                <p className="hint">متوسط ثقة محرك OCR: {doc.ocr_confidence.toFixed(1)}% (مؤشر تقريبي وليس احتمالاً لدقة النص)</p>
              )}
              {doc?.needs_human_confirmation && (
                <label className="confirm">
                  <input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />
                  استخرجنا النص بالتعرف الضوئي وقد يحتوي أخطاء. راجعته وأؤكد أنه صحيح.
                </label>
              )}
              {tool.role && (
                <label className="lbl">دورك في العقد
                  <select className="field" value={role} onChange={(e) => setRole(e.target.value)}>
                    {Object.entries(ROLES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                  </select>
                </label>
              )}
              {error && <div className="alert">{error}</div>}
              <div className="actions">
                <button className="btn gold" disabled={blocked} onClick={submit}>{tool.action}<Icon name="arrow" size={20} width={2.2} /></button>
                <span className="hint">{tool.note}</span>
              </div>
            </div>
          </section>
          <section className="col-result">
            {busy ? <Loading steps={tool.steps} /> : data ? <Result data={data} /> : <div className="empty">ستظهر إجابتك هنا بعد فحص ڤار.</div>}
          </section>
        </div>
      </main>
    </>
  );
}
