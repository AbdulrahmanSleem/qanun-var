import json
import urllib.request

URL = "http://localhost:8000"


def call(path, body=None):
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(URL + path, data, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=180))


def run(name, body):
    try:
        r = call("/agent/run", body)
        text = (r.get("result") or {}).get("answer_text", "")
        print(f"[{r['status']}] {name}: {text[:90]!r}")
    except (OSError, ValueError, KeyError) as e:
        print(f"[FAIL] {name}: {e}")


print("health:", call("/health"))
run("qa in scope", {"intent": "legal_qa", "text": "ما هي أقصى مدة اختبار في عقد العمل؟"})
run("qa out of scope", {"intent": "legal_qa", "text": "ما عقوبة السرقة؟"})
run("review", {"intent": "contract_review", "contract_type": "employment", "party_role": "second",
               "text": "عقد عمل. مدة الاختبار ستة أشهر. يحق للطرف الأول إنهاء العقد دون إخطار."})
run("case", {"intent": "case_analysis", "text": "فصلت الشركة عاملاً بعد ثلاثة أيام دون سبب والعقد شفهي."})
for t in ("employment", "nda", "service"):
    try:
        qs = call(f"/contracts/{t}/questions")
        print(f"[ok] questions {t}: {len(qs)}")
    except (OSError, ValueError, KeyError) as e:
        print(f"[FAIL] questions {t}: {e}")
