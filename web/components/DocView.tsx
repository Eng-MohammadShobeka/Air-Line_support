"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { api, post, useData } from "../lib/api";

export default function DocView({ admin = false }: { admin?: boolean }) {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data, error } = useData(`/documents/${id}`, { title: "", status: "", text: "" });
  const overlaps = useData<{ id: number; title: string; excerpt: string }[]>(admin ? `/documents/${id}/overlaps` : "/circulars", []).data;
  const [q, setQ] = useState("");
  const [out, setOut] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const back = admin ? "/admin/documents" : "/employee/circulars";

  const call = (request: Promise<{ text?: string; summary?: string }>) =>
    request.then(r => { setOut(r.text ?? r.summary ?? ""); setNote(""); })
      .catch(e => setNote((e as Error).message));

  const act = async (action: string) => {
    setBusy(true);
    setNote("");
    try {
      await post(`/documents/${id}/${action}`);
      router.push(back);
    } catch (e) {
      setNote((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <Link className="back-link" href={back}>← العودة إلى القائمة</Link>
        <span className="eyebrow">{admin ? "مراجعة المحتوى" : "مرجع فريق الدعم"}</span>
        <h1>{data.title || "تفاصيل التعميم"}</h1>
      </div>
      {data.status && <span className={`status-pill status-${data.status}`}>
        {data.status === "published" ? "منشور" : data.status === "draft" ? "مسودة" : "مؤرشف"}
      </span>}
    </header>

    {error && <p className="status-message is-error" role="alert">{error}</p>}
    <section className="panel document-panel">
      <h2>محتوى التعميم</h2>
      <pre className="extracted-text">{data.text || "لم يتم استخراج نص من المستند بعد."}</pre>
    </section>

    {admin && overlaps.length > 0 && <section className="panel">
      <h2>تعاميم متداخلة — راجعها قبل النشر</h2>
      <div className="record-list">
        {overlaps.map(o => <article key={o.id} className="record-card overlap-card">
          <div><strong className="record-title">{o.title}</strong><span className="record-meta">{o.excerpt}</span></div>
        </article>)}
      </div>
    </section>}

    <section className="panel document-actions">
      <h2>أدوات التعميم</h2>
      <div className="inline-actions">
        <button type="button" className="button-secondary" onClick={() =>
          void call(api(`/documents/${id}/changes`).then(r => ({ summary: r.summary || "لا يلغي تعميماً سابقاً" })))}>
          ما الذي تغير؟
        </button>
        {admin && <>
          <label className="document-question">جرّب سؤالاً على هذا التعميم
            <input value={q} onChange={e => setQ(e.target.value)} placeholder="اكتب سؤالاً…" />
          </label>
          <button type="button" disabled={q.trim().length < 2}
            onClick={() => void call(post(`/documents/${id}/try`, { text: q }))}>جرّب السؤال</button>
        </>}
        {admin && data.status === "draft" && <button type="button" disabled={busy} onClick={() => void act("publish")}>انشر بعد المراجعة</button>}
        {admin && data.status === "published" && <button type="button" className="button-secondary" disabled={busy} onClick={() => void act("archive")}>أرشف</button>}
        {!admin && <button type="button" disabled={busy} onClick={() => void act("read")}>قرأت التعميم</button>}
      </div>
      {(out || note) && <p className={`status-message ${note ? "is-error" : ""}`} role="status">{note || out}</p>}
    </section>
  </div>;
}
