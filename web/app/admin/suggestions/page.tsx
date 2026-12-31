"use client";
import Link from "next/link";
import { useState } from "react";
import { post, useData } from "../../../lib/api";

export default function Page() {
  const { data, error, reload } = useData<{ id: number; text: string }[]>("/suggested-questions/pending", []);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const act = async (id: number, action: string) => {
    setBusy(true);
    setNote("");
    try { await post(`/suggested-questions/${id}/${action}`); reload(); }
    catch (e) { setNote((e as Error).message); }
    finally { setBusy(false); }
  };
  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">مراجعة المحتوى</span>
        <h1>اقتراحات المسافرين</h1>
        <p>اعتمد الأسئلة المفيدة لتظهر ضمن مصادر المساعدة أو ارفض غير المناسب منها.</p>
      </div>
      <Link className="button-link" href="/admin/answers">إدارة الردود المعتمدة</Link>
    </header>
    {(note || error) && <p className={`status-message ${error && !note ? "is-error" : ""}`} role="status">{note || error}</p>}
    {!data.length && !error && <div className="empty-state"><strong>لا توجد اقتراحات بانتظار المراجعة</strong><span>ستظهر هنا اقتراحات المسافرين الجديدة.</span></div>}
    <div className="record-list">
      {data.map(s => <article key={s.id} className="record-card">
        <strong className="record-title">{s.text}</strong>
        <div className="inline-actions">
          <button disabled={busy} onClick={() => act(s.id, "approve")}>اعتمد</button>
          <button className="button-secondary" disabled={busy} onClick={() => act(s.id, "reject")}>ارفض</button>
        </div>
      </article>)}
    </div>
  </div>;
}
