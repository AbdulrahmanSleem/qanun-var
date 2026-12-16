export const TOOLS = {
  ask: {
    intent: "legal_qa", path: "/ask", name: "سؤال قانوني",
    title: "اسأل، ويراجع ڤار إجابتك",
    lead: "اكتب سؤالك القانوني بالعربية، ونعيد لك الإجابة مع رقم المادة ونصها بعد أن يفحصها ڤار.",
    label: "اكتب سؤالك القانوني", action: "اسأل الآن", note: "تُراجَع الإجابة قبل أن تظهر",
    steps: ["البحث في المواد", "مطابقة الاستشهادات", "قرار ڤار"],
    examples: ["ما مدة التقادم في الالتزامات المدنية؟", "ما الحد الأقصى لفترة الاختبار في عقد العمل؟", "متى يجوز إنهاء عقد العمل؟"],
  },
  review: {
    intent: "contract_review", path: "/review", name: "مراجعة عقد", upload: true, role: true,
    title: "اعرف البنود الخطرة قبل أن توقّع",
    lead: "الصق نص العقد أو ارفع ملفه، ونكشف البنود الخطرة والناقصة مع صياغة بديلة مقترحة.",
    label: "الصق نص العقد", action: "حلّل العقد", note: "يُراجَع كل بند على حدة",
    steps: ["قراءة البنود", "تقييم المخاطر", "قرار ڤار"],
  },
  case: {
    intent: "case_analysis", path: "/case", name: "تحليل قضية", upload: true,
    title: "وقائع قضيتك أمام ڤار",
    lead: "اكتب وقائع القضية أو ارفع أوراقها، لتحصل على نقاط القوة والضعف وتقدير أوّلي غير ملزم.",
    label: "اكتب وقائع القضية", action: "حلّل القضية", note: "التقدير أوّلي ولا يغني عن المحامي",
    steps: ["تحليل الوقائع", "مقارنة بالأحكام", "قرار ڤار"],
  },
};

export const CONTRACT = {
  intent: "contract_generation", path: "/contract", name: "إنشاء عقد",
  steps: ["صياغة البنود", "مراجعة العقد", "قرار ڤار"],
  types: [
    { key: "employment", name: "عقد عمل", hint: "بين صاحب عمل وموظف" },
    { key: "nda", name: "اتفاقية سرية", hint: "حماية المعلومات" },
    { key: "service", name: "عقد خدمات", hint: "بين مقدّم خدمة وعميل" },
  ],
};

export const ROLES = { first: "الطرف الأول", second: "الطرف الثاني" };

export const NAV = [
  { name: "الرئيسية", path: "/" },
  { name: TOOLS.ask.name, path: TOOLS.ask.path },
  { name: TOOLS.review.name, path: TOOLS.review.path },
  { name: TOOLS.case.name, path: TOOLS.case.path },
  { name: CONTRACT.name, path: CONTRACT.path },
];
