import { useState } from "react";
import { downloadFile } from "./api.js";
import Icon from "./Icon.jsx";

const VERDICT = {
  ok: ["موثّق", "good"],
  degraded: ["مراجعة جزئية", "warn"],
  refused: ["غير موثّق", "bad"],
};

function Lines({ text }) {
  return text.split("\n").filter((l) => l.trim()).map((line, i) => {
    const m = line.match(/^(#{1,3})\s+(.*)/);
    const parts = (m ? m[2] : line).split(/\*\*(.+?)\*\*/g).map((s, j) => (j % 2 ? <b key={j}>{s}</b> : s));
    if (!m) return <p key={i}>{parts}</p>;
    const Tag = `h${m[1].length + 1}`;
    return <Tag key={i}>{parts}</Tag>;
  });
}

export default function Result({ data }) {
  const [error, setError] = useState("");
  if (data.status === "error") return <div className="alert">{data.error || "حدث خطأ"}</div>;

  const result = data.result || {};
  const [label, tone] = VERDICT[data.status] || [data.status, "warn"];
  const docx = data.artifacts?.docx_path;
  const report = data.artifacts?.review_report;

  const download = () => downloadFile(docx).catch((e) => setError(e.message));

  return (
    <div className="result">
      <article className="paper">
        <div className={`verdict ${tone}`}><Icon name="check" size={22} width={3} />قرار ڤار: {label}</div>
        <div className="paper-body">
          <span className="stamp">{data.status === "degraded" ? "مراجعة جزئية" : "مسودة للمراجعة"}</span>
          <Lines text={result.answer_text || ""} />
          {result.verifier_notes?.map((n, i) => <p key={i} className="note">{n}</p>)}
          {docx && <button className="btn gold" onClick={download}>تحميل العقد (Word)</button>}
          {error && <div className="alert">{error}</div>}
        </div>
      </article>

      {result.citations?.length > 0 && (
        <div className="sources">
          <h3>المصادر</h3>
          {result.citations.map((c, i) => (
            <details key={i} className="source" open={i === 0}>
              <summary>{c.law_name} رقم {c.law_number}، مادة {c.article_number}</summary>
              <blockquote>{c.article_text}</blockquote>
            </details>
          ))}
        </div>
      )}

      {report && (
        <details className="source"><summary>تفاصيل مراجعة البنود</summary><pre>{JSON.stringify(report, null, 2)}</pre></details>
      )}
    </div>
  );
}
