import Icon from "./Icon.jsx";
import Scales from "./Scales.jsx";
import { Header, jump } from "./Layout.jsx";
import { TOOLS, CONTRACT } from "./data.js";

const SERVICES = [
  ["q", TOOLS.ask, "إجابة بنص المادة ورقمها."],
  ["doc", TOOLS.review, "نكشف البنود الخطرة والناقصة."],
  ["scale", TOOLS.case, "نقاط القوة والضعف بتقدير أوّلي."],
  ["pen", CONTRACT, "ملف جاهز للتحميل بصياغة عربية."],
];

const TRUST = [
  ["shield", "موثّق بالمصدر"],
  ["book", "مراجعة قبل الإجابة"],
  ["user", "بإشراف محامٍ مختص"],
];

const STEPS = [
  ["q", "اسأل بلغتك", "اكتب سؤالك كما تقوله، أو ارفع العقد أو أوراق القضية، ونستخرج النص ونؤكده معك."],
  ["scan", "يفحص ڤار", "نبحث في المواد، ونطابق كل استشهاد بنصه، ونراجع الإجابة قبل أن تُعرض عليك."],
  ["shield", "تستلم القرار", "إجابة مع رقم المادة ونصها، وختم يوضح إن كانت موثّقة أو مراجعتها جزئية."],
];

const FEATURES = [
  ["book", "إجابات بسند", "كل إجابة مرتبطة برقم المادة ونصها، لتتحقق منها بنفسك."],
  ["eye", "فحص قبل العرض", "يراجع ڤار الإجابة على النص القانوني قبل أن تراها."],
  ["shield", "نقول «لا نعرف»", "إن لم نجد سندًا كافيًا، نعلن ذلك بدل أن نخمّن."],
  ["pen", "عقود بصياغة عربية", "عقد عمل أو اتفاقية سرية أو عقد خدمات، بملف جاهز يُقرأ من اليمين لليسار."],
  ["scan", "قراءة المستندات", "ارفع عقدك أو أوراق قضيتك، ونؤكد معك النص المستخرج قبل التحليل."],
  ["user", "مسودة بإشراف محامٍ", "كل مخرجاتنا مسودة للمراجعة، والقرار النهائي لمحاميك."],
];

const FAQ = [
  ["هل يغني قانون عن المحامي؟", "لا. قانون أداة مساندة تختصر البحث وتوثّق المصدر، وكل مخرجاتنا مسودة للمراجعة. القرار والتوقيع لمحاميك المختص."],
  ["ما الذي يحدث إذا لم تجد مادة تدعم الإجابة؟", "نعلن ذلك صراحة ولا نخمّن. يظهر قرار ڤار بأن الإجابة غير موثّقة، أو أن مراجعتها جزئية، لتعرف أين تتوقف الثقة."],
  ["أي أنواع العقود أستطيع إنشاءها؟", "ثلاثة أنواع في هذه المرحلة: عقد العمل، واتفاقية السرية، وعقد الخدمات. تجيب عن أسئلة بسيطة، فنُنشئ لك ملفًا جاهزًا للتحميل."],
  ["هل يمكنني رفع مستند ممسوح ضوئيًا؟", "نعم. إن كان النص مستخرجًا بالتعرف الضوئي نعرضه عليك أولًا لتصحّح أي خطأ وتؤكده، ثم نبدأ التحليل."],
];

const Eyebrow = ({ children, center }) => (
  <div className={`eyebrow ${center ? "center" : ""}`}>{center && <i />}<span>{children}</span><i /></div>
);

export default function Home() {
  return (
    <>
      <section className="hero">
        <div className="hero-art">
          <div className="halo" />
          <span className="col c1" /><span className="col c2" /><span className="col c3" /><span className="col c4" />
          <Scales />
        </div>
        <div className="hero-fade" />
        <Header path="/" />
        <div className="hero-body">
          <Eyebrow>شريكك القانوني الذكي</Eyebrow>
          <h1>العدالة لا تقبل التخمين.</h1>
          <div className="hero-sub">كل إجابة تمرّ على <span>ڤار</span> أولًا.</div>
          <p>نطابق كل إجابة بنص المادة القانونية قبل أن تصل إليك، ثم يعلن ڤار إن كانت موثّقة أو تحتاج مراجعة.</p>
          <div className="hero-cta">
            <a className="btn gold lg" href={`#${TOOLS.ask.path}`}>اسأل الآن<Icon name="arrow" size={20} width={2.2} /></a>
            <a className="btn ghost lg" href="#/" onClick={() => jump("how")}>كيف نراجع؟</a>
          </div>
          <div className="scroll-hint"><i />مرّر للأسفل</div>
        </div>
        <div className="hero-index"><span /><b>٠١</b><em>٠٢</em><em>٠٣</em><span /></div>
      </section>

      <section id="services" className="sec cream">
        <div className="wrap">
          <div className="sec-head">
            <div><Eyebrow>خدماتنا</Eyebrow><h2>أربع أدوات، وقرار واحد موثّق</h2></div>
            <a className="more" href={`#${TOOLS.ask.path}`}>ابدأ من هنا<Icon name="arrow" size={18} width={2.2} /></a>
          </div>
          <div className="cards">
            {SERVICES.map(([icon, tool, text]) => (
              <a key={tool.path} className="card service" href={`#${tool.path}`}>
                <Icon name={icon} size={52} width={1.4} />
                <h3>{tool.name}</h3>
                <p>{text}</p>
              </a>
            ))}
          </div>
        </div>
      </section>

      <section id="how" className="sec dark">
        <div className="wrap how">
          <div className="how-text">
            <Eyebrow>كيف يعمل ڤار</Eyebrow>
            <h2>أكثر من إجابة سريعة</h2>
            <p>نؤمن أن الإجابة القانونية بلا مصدر مجرد رأي. لذلك نربط كل إجابة بالمادة التي بُنيت عليها، ونُعيد فحصها قبل أن تراها، لتعمل على أرضٍ ثابتة.</p>
            <a className="btn gold" href="#/" onClick={() => jump("journey")}>تعرّف على آلية الفحص<Icon name="arrow" size={18} width={2.2} /></a>
          </div>
          <div className="monitor demo">
            <div className="sweep" />
            <div className="mon-head"><span>بثّ مباشر</span><i className="live" /></div>
            <div className="mon-title"><b>ڤار</b><span>جارٍ الفحص</span></div>
            <ul>
              <li className="ok">✓ البحث في المواد</li>
              <li className="ok">✓ مطابقة الاستشهادات</li>
              <li className="now">• قرار ڤار</li>
            </ul>
          </div>
          <div className="trust">
            {TRUST.map(([icon, label]) => (
              <div key={label}><Icon name={icon} size={52} width={1.4} /><span>{label}</span></div>
            ))}
          </div>
        </div>
      </section>

      <section id="journey" className="sec cream">
        <div className="wrap">
          <div className="sec-head center"><div><Eyebrow center>رحلة السؤال</Eyebrow><h2>من سؤالك إلى قرار موثّق في ثلاث خطوات</h2></div></div>
          <div className="cards">
            {STEPS.map(([icon, title, text], i) => (
              <div key={title} className="card step">
                <em>{["١", "٢", "٣"][i]}</em>
                <Icon name={icon} size={44} width={1.4} />
                <h3>{title}</h3>
                <p>{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="sec dark alt">
        <div className="wrap example">
          <div className="example-text">
            <Eyebrow>مثال حيّ</Eyebrow>
            <h2>هكذا يبدو قرار ڤار</h2>
            <p>إجابة واضحة، ومصدر مفتوح أمامك، وشريط قرار يخبرك فورًا بحالة الفحص، دون أن تبحث بنفسك عن المادة.</p>
            <a className="btn ghost" href={`#${TOOLS.ask.path}`}>جرّب سؤالك<Icon name="arrow" size={18} width={2.2} /></a>
          </div>
          <article className="paper sample">
            <div className="verdict good"><Icon name="check" size={22} width={3} />قرار ڤار: موثّق</div>
            <div className="paper-body">
              <span className="stamp">مسودة للمراجعة</span>
              <small>السؤال</small>
              <strong>ما مدة التقادم العادية للالتزامات المدنية؟</strong>
              <p>تتقادم الالتزامات المدنية بانقضاء <b>خمس عشرة سنة</b>، ما لم يرد نص خاص بمدة أخرى.</p>
              <blockquote><b>القانون المدني، مادة ٣٧٤</b><br />يتقادم الالتزام بانقضاء خمس عشرة سنة فيما عدا الحالات التي ورد عنها نص خاص.</blockquote>
            </div>
          </article>
        </div>
      </section>

      <section className="sec cream">
        <div className="wrap">
          <div className="sec-head"><div><Eyebrow>لماذا قانون</Eyebrow><h2>ما يميّزنا عن أي إجابة عابرة</h2></div></div>
          <div className="cards feats">
            {FEATURES.map(([icon, title, text]) => (
              <div key={title} className="feat"><Icon name={icon} size={40} width={1.5} /><h3>{title}</h3><p>{text}</p></div>
            ))}
          </div>
        </div>
      </section>

      <section id="faq" className="sec tan">
        <div className="wrap narrow">
          <div className="sec-head center"><div><div className="eyebrow plain">الأسئلة الشائعة</div><h2>قبل أن تبدأ</h2></div></div>
          {FAQ.map(([q, a], i) => (
            <details key={q} className="faq" open={i === 0}>
              <summary>{q}<Icon name="chev" size={22} width={2} /></summary>
              <p>{a}</p>
            </details>
          ))}
        </div>
      </section>

      <section className="cta">
        <h2>ابدأ بسؤالك الأول</h2>
        <p>اكتب سؤالك الآن، ودع ڤار يراجع الإجابة قبل أن تعتمد عليها.</p>
        <a className="btn gold lg" href={`#${TOOLS.ask.path}`}>اسأل الآن<Icon name="arrow" size={20} width={2.2} /></a>
      </section>
    </>
  );
}
