import Icon, { Logo } from "./Icon.jsx";
import { NAV, TOOLS, CONTRACT } from "./data.js";

export const jump = (id) => setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }), 60);

export function Header({ path }) {
  return (
    <header className="header">
      <a className="brand" href="#/">
        <Logo />
        <span><b>قانون</b><small>مساعدك القانوني المصري</small></span>
      </a>
      <nav className="nav">
        {NAV.map((item) => (
          <a key={item.path} href={`#${item.path}`} className={item.path === path ? "on" : ""}>{item.name}</a>
        ))}
        <a href="#/" onClick={() => jump("faq")}>الأسئلة الشائعة</a>
      </nav>
      <a className="btn gold sm" href={`#${TOOLS.ask.path}`}><Icon name="cal" size={20} width={2} />ابدأ مشورتك</a>
    </header>
  );
}

export function Footer({ full }) {
  const legal = (
    <div className="foot-bar">
      <span>© ٢٠٢٦ قانون. جميع الحقوق محفوظة.{!full && " أداة مساندة ولا تغني عن الاستشارة القانونية."}</span>
      <span className="foot-links"><a href="#/">الشروط والأحكام</a><a href="#/">سياسة الخصوصية</a></span>
    </div>
  );
  if (!full) return <footer className="footer slim">{legal}</footer>;
  return (
    <footer className="footer">
      <div className="wrap foot-grid">
        <div className="foot-about">
          <div className="foot-brand"><Logo size={40} /><b>قانون</b></div>
          <p>مساعد قانوني مصري يربط كل إجابة بنصها، ويراجعها قبل أن تصل إليك.</p>
        </div>
        <div><h4>الأدوات</h4>
          {[TOOLS.ask, TOOLS.review, TOOLS.case, CONTRACT].map((t) => <a key={t.path} href={`#${t.path}`}>{t.name}</a>)}
        </div>
        <div><h4>عن قانون</h4>
          <a href="#/" onClick={() => jump("how")}>كيف يعمل ڤار</a>
          <a href="#/" onClick={() => jump("journey")}>رحلة السؤال</a>
          <a href="#/" onClick={() => jump("faq")}>الأسئلة الشائعة</a>
        </div>
        <div className="foot-note"><h4>تنبيه قانوني</h4>
          <p>المحتوى مساعدة معلوماتية ولا يُعدّ استشارة قانونية. راجع محاميًا مختصًا قبل أي قرار.</p>
        </div>
      </div>
      <div className="wrap">{legal}</div>
    </footer>
  );
}

export function PageBand({ crumb, title, lead }) {
  return (
    <section className="band">
      <Header path={location.hash.slice(1) || "/"} />
      <div className="wrap band-body">
        <div className="crumb"><a href="#/">الرئيسية</a><span>/</span><span>{crumb}</span></div>
        <h1>{title}</h1>
        <p>{lead}</p>
      </div>
    </section>
  );
}
