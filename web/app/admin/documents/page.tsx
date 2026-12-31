"use client";
import Link from "next/link";
import { useState } from "react";
import { api, post, useData } from "../../../lib/api";

type Doc = { id: number; title: string; status: string; ingest_status: string; ingest_error: string | null };
const STATUS: Record<string, string> = { draft: "مسودة", published: "منشور", archived: "مؤرشف" };

function today() {
  const date = new Date();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

export default function Page() {
  const { data, error, reload } = useData<Doc[]>("/documents", [], 5000);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const fail = (e: Error) => setNote(e.message);
  async function upload(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget, f = new FormData(form), q = new URLSearchParams();
    for (const k of ["title", "valid_from", "valid_to", "visibility", "supersedes_id"])
      if (f.get(k)) q.set(k, String(f.get(k)));
    const body = new FormData();
    body.append("file", f.get("file") as File);
    setBusy(true);
    try { await api(`/documents?${q}`, { method: "POST", body }); form.reset(); setNote("تم الرفع، والمعالجة جارية"); reload(); }
    catch (err) { fail(err as Error); }
    finally { setBusy(false); }
  }
  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">قاعدة المعرفة</span>
        <h1>إدارة التعاميم</h1>
        <p>ارفع المستندات وراجع معالجتها قبل نشرها للمسافرين أو فريق الدعم.</p>
      </div>
      <span className="status-pill">{data.length.toLocaleString("ar")} تعميم</span>
    </header>
    <form onSubmit={upload}>
      <input name="title" required placeholder="العنوان" />
      <label>يسري من <input name="valid_from" type="date" required /></label>
      <label>حتى <input name="valid_to" type="date" /></label>
      <select name="visibility"><option value="internal">داخلي</option><option value="public">عام</option></select>
      <select name="supersedes_id"><option value="">لا يلغي تعميماً</option>
        {data.filter(d => d.status === "published").map(d => <option key={d.id} value={d.id}>يلغي: {d.title}</option>)}</select>
      <input name="file" type="file" accept=".pdf,.docx,.txt" required />
      <button disabled={busy}>{busy ? "جارٍ الرفع…" : "ارفع التعميم"}</button>
    </form>
    <label className="bulk-upload">رفع جماعي (داخلي، يسري من اليوم) <input type="file" multiple accept=".pdf,.docx,.txt" disabled={busy} onChange={async e => {
      const input = e.currentTarget;
      let uploaded = 0;
      let failed = false;
      setBusy(true);
      for (const file of Array.from(input.files ?? [])) {
        const body = new FormData(); body.append("file", file);
        const q = new URLSearchParams({ title: file.name, valid_from: today() });
        try {
          await api(`/documents?${q}`, { method: "POST", body });
          uploaded++;
        } catch (err) {
          setNote(`رُفع ${uploaded} من الملفات. ${file.name}: ${(err as Error).message}`);
          failed = true;
          break;
        }
      }
      if (uploaded && !failed) setNote(`تم رفع ${uploaded} ملفاً، والمعالجة جارية`);
      input.value = "";
      reload();
      setBusy(false);
    }} /></label>
    {(note || error) && <p className={`status-message ${error && !note ? "is-error" : ""}`} role="status">{note || error}</p>}
    {!data.length && !error && <div className="empty-state"><strong>لا توجد تعاميم بعد</strong><span>ابدأ برفع أول مستند لإنشاء قاعدة معرفة قابلة للبحث.</span></div>}
    <div className="record-list">
      {data.map(d => <article key={d.id} className="record-card">
        <div className="record-main">
          <Link className="record-title" href={`/admin/documents/${d.id}`}>{d.title}</Link>
          <span className="record-meta">{STATUS[d.status] ?? d.status}</span>
          {d.ingest_status === "failed" && <span className="record-error">فشلت المعالجة: {d.ingest_error}</span>}
        </div>
        <span className={`status-pill status-${d.ingest_status}`}>{d.ingest_status === "ready" ? "جاهز للنشر" : d.ingest_status === "failed" ? "تعذرت المعالجة" : "قيد المعالجة"}</span>
        {d.status === "draft" && d.ingest_status === "ready" && <button disabled={busy}
          onClick={() => { setBusy(true); post(`/documents/${d.id}/publish`).then(reload).catch(fail).finally(() => setBusy(false)); }}>انشر</button>}
      </article>)}
    </div>
  </div>;
}
