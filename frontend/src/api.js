async function call(path, options) {
  let res;
  try {
    res = await fetch(path, options);
  } catch {
    throw new Error("تعذر الاتصال بالـ API");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : `حدث خطأ (${res.status})`);
  }
  return res;
}

const post = (body) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const runAgent = async (payload) =>
  (await call("/agent/run", post({ session_id: "demo", ...payload }))).json();

export const getQuestions = async (type) => (await call(`/contracts/${type}/questions`)).json();

export const confirmDoc = (id, corrected_text) => call(`/documents/${id}/confirm`, post({ corrected_text }));

export async function uploadDoc(file) {
  const form = new FormData();
  form.append("file", file);
  return (await call("/documents/upload", { method: "POST", body: form })).json();
}

export async function downloadFile(path) {
  const name = path.split(/[\\/]/).pop();
  const blob = await (await call(`/files/${name}`)).blob();
  const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: name });
  link.click();
  URL.revokeObjectURL(link.href);
}
