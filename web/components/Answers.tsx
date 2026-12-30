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
  return <>
    <h1>الردود المعتمدة</h1><p role="status">{note || error}</p>
    <textarea value={q} onChange={e => setQ(e.target.value)} placeholder="صيغ السؤال، كل صيغة في سطر" />
    <textarea value={a} onChange={e => setA(e.target.value)} placeholder="الرد" />
    <select value={vis} onChange={e => setVis(e.target.value)}><option value="internal">داخلي</option><option value="public">عام</option></select>
    <button disabled={busy || !q.trim() || !a.trim()} onClick={save}>{edit ? "احفظ التعديلات" : "احفظ كمسودة"}</button>
    {edit !== null && <button disabled={busy} onClick={() => { setEdit(null); setQ(""); setA(""); }}>إلغاء التعديل</button>}
    {data.map(x => <div key={x.id} className="card">
      <b>{x.questions.join(" / ")}</b><p>{x.answer}</p>
      <small>{x.status === "published" ? "منشور" : "مسودة"}، {x.visibility === "public" ? "عام" : "داخلي"}</small>
      {(canPublish || x.status === "draft") && <button disabled={busy} onClick={() => { setEdit(x.id); setQ(x.questions.join("\n")); setA(x.answer); setVis(x.visibility); scrollTo(0, 0); }}>عدّل</button>}
      {canPublish && <button disabled={busy} onClick={() => confirm("حذف الرد؟") && run(() => api(`/answers/${x.id}`, { method: "DELETE" }))}>احذف</button>}
      {canPublish && x.status === "draft" && <button disabled={busy} onClick={() => run(() => post(`/answers/${x.id}/publish`))}>انشر</button>}
    </div>)}
  </>;
}
