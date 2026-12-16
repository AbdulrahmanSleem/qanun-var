import { useEffect, useState } from "react";

export default function Loading({ steps }) {
  const [done, setDone] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setDone((d) => Math.min(d + 1, steps.length - 1)), 1000);
    return () => clearInterval(timer);
  }, [steps]);

  return (
    <div className="monitor" role="status">
      <div className="sweep" />
      <div className="mon-head"><span>بثّ مباشر</span><i className="live" /></div>
      <div className="mon-title"><b>ڤار</b><span>جارٍ الفحص</span></div>
      <ul>
        {steps.map((s, i) => (
          <li key={s} className={i < done ? "ok" : i === done ? "now" : ""}>{i < done ? "✓" : "•"} {s}</li>
        ))}
      </ul>
    </div>
  );
}
