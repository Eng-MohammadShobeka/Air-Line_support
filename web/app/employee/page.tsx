"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import Attachment from "../../components/Attachment";
import { api, post, session, useData } from "../../lib/api";

function Ticket({ id, done }: { id: number; done: () => void }) {
  const { data, error } = useData<{ id: number; sender: string; text: string; attachment: string | null }[]>(`/conversations/${id}/messages`, [], 5000);
  const [reply, setReply] = useState("");
  const [summary, setSummary] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const canned = useData<{ id: number; answer: string; status: string; visibility: string }[]>("/answers", []).data
    .filter(a => a.status === "published" && a.visibility === "public").slice(0, 5);

  useEffect(() => {
    let active = true;
    api(`/tickets/${id}/draft`)
      .then(saved => { if (active && saved.draft) { setSummary(saved.summary); setReply(saved.draft); } })
      .catch(e => { if (active) setNote((e as Error).message); });
    return () => { active = false; };
  }, [id]);

  const saveDraft = async () => {
    setBusy(true);
    setNote("");
    try {
      await api(`/tickets/${id}/draft`, { method: "PUT", body: JSON.stringify({ text: reply }) });
      setNote("تم حفظ المسودة");
    } catch (e) {
      setNote((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const draft = async () => {
    setBusy(true);
    setNote("");
    try {
      const r = await post(`/tickets/${id}/draft`);
      setSummary(r.summary);
      setReply(r.draft);
    } catch (e) {
      setNote((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const keys = (e: React.KeyboardEvent) => {
    const cannedAnswer = e.altKey && canned[Number(e.code.replace("Digit", "")) - 1];
    if (cannedAnswer) {
      e.preventDefault();
      setReply(cannedAnswer.answer);
    }
  };

  const send = async () => {
    setBusy(true);
    setNote("");
    try {
      await post(`/tickets/${id}/reply`, { text: reply });
      done();
    } catch (e) {
      setNote((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return <div className="ticket-conversation">
    {(note || error) && <p className="status-message is-error" role="status">{note || error}</p>}
    <div className="ticket-message-list">
      {data.map(m => <p key={m.id} className={`chat-message ${m.sender === "user" ? "me" : "bot"}`}>
        {m.text} {m.attachment && <Attachment id={m.id} name={m.attachment} />}
      </p>)}
    </div>
    <div className="inline-actions">
      <button className="button-secondary" disabled={busy} onClick={draft}>لخّص واقترح رداً</button>
      {canned.map((c, i) => <button className="button-secondary" type="button" key={c.id}
        onClick={() => setReply(c.answer)} title={`اختصار Alt+${i + 1}`}>رد جاهز {i + 1}</button>)}
    </div>
    {summary && <p className="panel ticket-summary">{summary}</p>}
    <label>الرد على المسافر
      <textarea onKeyDown={keys} value={reply} onChange={e => setReply(e.target.value)}
        placeholder="اكتب رداً واضحاً ومفيداً…" />
    </label>
    <div className="inline-actions">
      <button type="button" className="button-secondary" disabled={busy || reply.trim().length < 2}
        onClick={saveDraft}>حفظ المسودة</button>
      <button disabled={busy || reply.trim().length < 2} onClick={send}>{busy ? "جارٍ الإرسال…" : "أرسل الرد"}</button>
    </div>
  </div>;
}

export default function Page() {
  const { data, error, reload } = useData<{ id: number; user_id: string; assigned_to: string | null; category: string | null; priority: number | null }[]>("/tickets", [], 10000);
  const [open, setOpen] = useState<number | null>(null);
  const [currentUser, setCurrentUser] = useState<string | null>(null);
  useEffect(() => { setCurrentUser(session()?.user ?? null); }, []);

  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">فريق خدمة العملاء</span>
        <h1>صندوق التذاكر</h1>
        <p>تابع المحادثات المحوّلة، راجع السياق، وأرسل رداً مناسباً.</p>
      </div>
      <div className="inline-actions">
        <span className="status-pill">{data.length.toLocaleString("ar")} مفتوحة</span>
        <Link className="button-link" href="/employee/assistant">اسأل المساعد</Link>
      </div>
    </header>

    {error && <p className="status-message is-error" role="alert">{error}</p>}

    <div className="ticket-workspace">
      <section className="panel ticket-list" aria-label="قائمة التذاكر">
        <h2>المحادثات الواردة</h2>
        {!data.length && !error && <div className="empty-state"><strong>لا توجد تذاكر مفتوحة</strong><span>ستظهر هنا المحادثات التي تحتاج إلى متابعة بشرية.</span></div>}
        {data.map(t => <button type="button" key={t.id} className={`ticket-row ${open === t.id ? "is-selected" : ""}`}
          aria-pressed={open === t.id} onClick={() => setOpen(t.id)}>
          <span className="ticket-row-main">
            <strong>تذكرة {t.id}{t.priority === 1 ? " · عاجلة" : ""}</strong>
            <span>{t.category || "غير مصنّفة"} · {t.user_id}</span>
          </span>
          <span className={`status-pill ${t.assigned_to === currentUser ? "status-ready" : "status-pending"}`}>
            {t.assigned_to === currentUser ? "مسندة إليك" : "بانتظار المتابعة"}
          </span>
        </button>)}
      </section>

      {open
        ? <section className="panel ticket-detail">
          <header className="ticket-detail-heading">
            <h2>محادثة التذكرة {open}</h2>
            <button type="button" className="button-secondary" onClick={() => setOpen(null)}>إغلاق</button>
          </header>
          <Ticket key={open} id={open} done={() => { setOpen(null); reload(); }} />
        </section>
        : <div className="empty-state ticket-placeholder"><strong>اختر تذكرة للمتابعة</strong><span>ستظهر المحادثة هنا مع أدوات الرد والمساعدة.</span></div>}
    </div>
  </div>;
}
