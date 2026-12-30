"use client";
import { useCallback, useEffect, useState } from "react";
import Attachment from "./Attachment";
import { api, post, useData } from "../lib/api";

type Msg = { id: number; sender: string; text: string; rating: number | null; attachment: string | null };

export default function Chat({ initial = null }: { initial?: number | null }) {
  const [cid, setCid] = useState(initial);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [next, setNext] = useState<string[]>([]);
  const chips = useData<string[]>("/suggested-questions", []).data;

  useEffect(() => {
    setCid(initial);
    setMsgs([]);
    setNext([]);
    setNote("");
  }, [initial]);
  const load = useCallback(() => {
    if (!cid) {
      setMsgs([]);
      return;
    }
    api(`/conversations/${cid}/messages`).then(setMsgs).catch(e => setNote(e.message));
  }, [cid]);
  useEffect(() => { load(); const t = setInterval(load, 5000); return () => clearInterval(t); }, [load]);

  async function send(q: string, alsoSuggest = false) {
    if (q.trim().length < 2 || busy) return;
    setBusy(true); setNote("");
    try {
      if (alsoSuggest) await post("/suggested-questions", { text: q });
      const r = await post("/conversations/ask", { text: q, conversation_id: cid });
      setText("");
      setNext(r.followups);
      if (r.conversation_id === cid) load(); else setCid(r.conversation_id);
    } catch (e) { setNote((e as Error).message); }
    finally { setBusy(false); }
  }
  async function attach(file?: File) {
    if (!file || !cid) return;
    const body = new FormData(); body.append("file", file);
    try { await api(`/conversations/${cid}/attachments`, { method: "POST", body }); load(); }
    catch (e) { setNote((e as Error).message); }
  }
  function listen() {
    const w = window as any, SR = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!SR) return setNote("المتصفح لا يدعم الإدخال الصوتي");
    const rec = new SR(); rec.lang = "ar";
    rec.onresult = (e: any) => setText(e.results[0][0].transcript);
    rec.onerror = () => setNote("تعذر الإدخال الصوتي");
    rec.start();
  }
  const rate = async (id: number, v: number) => {
    try { await post(`/conversations/messages/${id}/rate?value=${v}`); load(); }
    catch (e) { setNote((e as Error).message); }
  };

  return <section>
    {msgs.map(m => <div key={m.id}>
      <p className={m.sender === "user" ? "me" : "bot"}>{m.sender === "employee" && <b>موظف: </b>}{m.text} {m.attachment && <Attachment id={m.id} name={m.attachment} />}</p>
      {m.sender === "bot" && !m.rating && <><button onClick={() => rate(m.id, 1)}>مفيد</button><button onClick={() => rate(m.id, -1)}>غير مفيد</button></>}
    </div>)}
    <div>{next.map(q => <button key={q} onClick={() => send(q)}>{q}</button>)}</div>
    <div>{["وزن الأمتعة المسموح", "تغيير موعد الحجز", "تأخرت رحلتي"].map(q => <button key={q} onClick={() => send(q)}>{q}</button>)}</div>
    <div>{chips.map(c => <button key={c} onClick={() => send(c)}>{c}</button>)}</div>
    <input value={text} onChange={e => setText(e.target.value)} onKeyDown={e => e.key === "Enter" && send(text)} placeholder="اكتب سؤالك" list="suggestions" />
    <datalist id="suggestions">{chips.map(c => <option key={c} value={c} />)}</datalist>
    <button onClick={listen}>تحدث</button>
    {cid && <label>إرفاق ملف <input type="file" accept=".png,.jpg,.jpeg,.pdf" onChange={e => {
      const input = e.currentTarget;
      void attach(input.files?.[0]);
      input.value = "";
    }} /></label>}
    <button disabled={busy || text.trim().length < 2} onClick={() => send(text)}>اسأل</button>
    <button disabled={busy || text.trim().length < 2} onClick={() => send(text, true)}>اقترح هذا السؤال واسأل</button>
    <p role="status">{busy ? "جارٍ البحث…" : note}</p>
  </section>;
}
