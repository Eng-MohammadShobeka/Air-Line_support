"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import Attachment from "../../components/Attachment";
import { post, session, useData } from "../../lib/api";

function Ticket({ id, done }: { id: number; done: () => void }) {
  const { data, error } = useData<{ id: number; sender: string; text: string; attachment: string | null }[]>(`/conversations/${id}/messages`, [], 5000);
  const [reply, setReply] = useState("");
  const [summary, setSummary] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const draft = async () => {
    setBusy(true);
    setNote("");
    try { const r = await post(`/tickets/${id}/draft`); setSummary(r.summary); setReply(r.draft); }
    catch (e) { setNote((e as Error).message); }
    finally { setBusy(false); }
  };
  const canned = useData<{ id: number; answer: string; status: string; visibility: string }[]>("/answers", []).data
    .filter(a => a.status === "published" && a.visibility === "public").slice(0, 5);
  const keys = (e: React.KeyboardEvent) => {
    const c = e.altKey && canned[Number(e.code.replace("Digit", "")) - 1];
    if (c) { e.preventDefault(); setReply(c.answer); }
  };
  const send = async () => {
    setBusy(true);
    setNote("");
    try { await post(`/tickets/${id}/reply`, { text: reply }); done(); }
    catch (e) { setNote((e as Error).message); }
    finally { setBusy(false); }
  };
  return <div>
    <p role="status">{note || error}</p>
    {data.map(m => <p key={m.id} className={m.sender === "user" ? "me" : "bot"}>{m.text} {m.attachment && <Attachment id={m.id} name={m.attachment} />}</p>)}
    <button disabled={busy} onClick={draft}>لخّص واقترح رداً</button>
    {summary && <p className="card">{summary}</p>}
    {canned.map((c, i) => <button key={c.id} onClick={() => setReply(c.answer)}>Alt+{i + 1}: {c.answer.slice(0, 30)}</button>)}
    <textarea onKeyDown={keys} value={reply} onChange={e => setReply(e.target.value)} placeholder="ردك" />
    <button disabled={busy || reply.trim().length < 2} onClick={send}>أرسل الرد</button>
  </div>;
}

export default function Page() {
  const { data, error, reload } = useData<{ id: number; user_id: string; assigned_to: string | null; category: string | null; priority: number | null }[]>("/tickets", [], 10000);
  const [open, setOpen] = useState<number | null>(null);
  const [currentUser, setCurrentUser] = useState<string | null>(null);
  useEffect(() => { setCurrentUser(session()?.user ?? null); }, []);
  return <>
    <h1>التذاكر المحولة</h1><p>{error}</p>
    <Link href="/employee/assistant">اسأل المساعد قبل الرد</Link>
    {!data.length && <p>لا توجد تذاكر مفتوحة.</p>}
    <div>{data.map(t => <button key={t.id} onClick={() => setOpen(t.id)}>{t.priority === 1 && "عاجل، "}{t.category} — تذكرة {t.id} ({t.user_id}){currentUser && t.assigned_to === currentUser && " — مسندة إليك"}</button>)}</div>
    {open && <Ticket key={open} id={open} done={() => { setOpen(null); reload(); }} />}
  </>;
}
