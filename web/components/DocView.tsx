"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { api, post, useData } from "../lib/api";

export default function DocView({ admin = false }) {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data, error } = useData(`/documents/${id}`, { title: "", status: "", text: "" });
  const overlaps = useData<{ id: number; title: string; excerpt: string }[]>(admin ? `/documents/${id}/overlaps` : "/circulars", []).data;
  const [q, setQ] = useState("");
  const [out, setOut] = useState("");
  const call = (p: Promise<{ text?: string; summary?: string }>) =>
    p.then(r => setOut(r.text ?? r.summary ?? "")).catch(e => setOut(e.message));
  const back = admin ? "/admin/documents" : "/employee/circulars";
  const act = (a: string) => post(`/documents/${id}/${a}`).then(() => router.push(back)).catch(e => alert(e.message));
  return <>
    <Link href={back}>رجوع</Link>
    <h1>{data.title}</h1><p>{error}</p>
    <div className="card" style={{ whiteSpace: "pre-wrap" }}>{data.text || "لا يوجد نص مستخرج بعد."}</div>
    {admin && overlaps.length > 0 && <><h2>تعاميم متداخلة، راجعها قبل النشر</h2>
      {overlaps.map(o => <p key={o.id} className="card"><b>{o.title}</b>: {o.excerpt}</p>)}</>}
    <button onClick={() => call(api(`/documents/${id}/changes`).then(r => ({ summary: r.summary || "لا يلغي تعميماً سابقاً" })))}>ما الذي تغير؟</button>
    {admin && <><input value={q} onChange={e => setQ(e.target.value)} placeholder="جرّب سؤالاً على هذا التعميم" />
      <button disabled={q.trim().length < 2} onClick={() => call(post(`/documents/${id}/try`, { text: q }))}>جرّب</button></>}
    {out && <p className="card">{out}</p>}
    {admin && data.status === "draft" && <button onClick={() => act("publish")}>انشر بعد المراجعة</button>}
    {admin && data.status === "published" && <button onClick={() => act("archive")}>أرشف</button>}
    {!admin && <button onClick={() => act("read")}>قرأت التعميم</button>}
  </>;
}
