"use client";
import { useState } from "react";
import { api, post, useData } from "../lib/api";

type A = { id: number; answer: string; status: string; visibility: string; questions: string[] };

export default function Answers({ canPublish = false }: { canPublish?: boolean }) {
  const { data, error, reload } = useData<A[]>("/answers", []);
  const [q, setQ] = useState("");
  const [a, setA] = useState("");
  const [vis, setVis] = useState("internal");
  const [edit, setEdit] = useState<number | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const run = async (action: () => Promise<unknown>) => {
    setBusy(true);
    setNote("");
    try {
      await action();
      setNote("تم");
      reload();
    } catch (e) {
      setNote((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const save = () => run(async () => {
    const body = JSON.stringify({ questions: q.split("\n").map(x => x.trim()).filter(Boolean), answer: a, visibility: vis });
    await api(edit ? `/answers/${edit}` : "/answers", { method: edit ? "PUT" : "POST", body });
    setEdit(null); setQ(""); setA("");
  });
  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">معرفة موثوقة</span>
        <h1>الردود المعتمدة</h1>
        <p>اكتب الرد مرة واحدة واربطه بصيغ الأسئلة التي قد يستخدمها المسافرون.</p>
      </div>
      <span className="status-pill">{data.length.toLocaleString("ar")} رد</span>
    </header>
    <form className="answers-form" onSubmit={e => { e.preventDefault(); void save(); }}>
      <label>صيغ السؤال، كل صيغة في سطر
        <textarea value={q} onChange={e => setQ(e.target.value)} placeholder={"مثال:\nما وزن الأمتعة؟\nكم الوزن المسموح؟"} />
      </label>
      <label>الإجابة المعتمدة
        <textarea value={a} onChange={e => setA(e.target.value)} placeholder="اكتب إجابة واضحة ومباشرة…" />
      </label>
      <label>إتاحة الإجابة
        <select value={vis} onChange={e => setVis(e.target.value)}>
          <option value="internal">للفريق الداخلي</option><option value="public">للمسافرين</option>
        </select>
      </label>
      <div className="inline-actions">
        <button type="submit" disabled={busy || !q.trim() || !a.trim()}>{busy ? "جارٍ الحفظ…" : edit ? "احفظ التعديلات" : "احفظ كمسودة"}</button>
        {edit !== null && <button type="button" className="button-secondary" disabled={busy}
          onClick={() => { setEdit(null); setQ(""); setA(""); }}>إلغاء التعديل</button>}
      </div>
    </form>
    {(note || error) && <p className={`status-message ${error && !note ? "is-error" : ""}`} role="status">{note || error}</p>}
    {!data.length && !error && <div className="empty-state"><strong>لا توجد ردود محفوظة</strong><span>أنشئ أول مسودة باستخدام النموذج أعلاه.</span></div>}
    <div className="answer-list">
      {data.map(x => <article key={x.id} className="panel answer-card">
        <div className="answer-card-heading">
          <div>
            <strong className="record-title">{x.questions.join(" / ")}</strong>
            <span className="record-meta">{x.status === "published" ? "منشور" : "مسودة"} · {x.visibility === "public" ? "للمسافرين" : "داخلي"}</span>
          </div>
          <span className={`status-pill ${x.status === "published" ? "status-ready" : "status-pending"}`}>
            {x.status === "published" ? "منشور" : "مسودة"}
          </span>
        </div>
        <p className="answer-text">{x.answer}</p>
        <div className="inline-actions">
          {(canPublish || x.status === "draft") && <button type="button" className="button-secondary" disabled={busy}
            onClick={() => { setEdit(x.id); setQ(x.questions.join("\n")); setA(x.answer); setVis(x.visibility); scrollTo({ top: 0, behavior: "smooth" }); }}>عدّل</button>}
          {canPublish && <button type="button" className="button-secondary" disabled={busy}
            onClick={() => confirm("حذف الرد؟") && run(() => api(`/answers/${x.id}`, { method: "DELETE" }))}>احذف</button>}
          {canPublish && x.status === "draft" && <button type="button" disabled={busy}
            onClick={() => run(() => post(`/answers/${x.id}/publish`))}>انشر</button>}
        </div>
      </article>)}
    </div>
  </div>;
}
