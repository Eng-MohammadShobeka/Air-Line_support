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
  return <>
    <h1>اقتراحات المسافرين</h1><p role="status">{note || error}</p>
    <Link href="/admin/answers">أضف رداً معتمداً</Link>
    {!data.length && <p>لا توجد اقتراحات بانتظار المراجعة.</p>}
    {data.map(s => <p key={s.id} className="card">{s.text}
      <button disabled={busy} onClick={() => act(s.id, "approve")}>اعتمد</button>
      <button disabled={busy} onClick={() => act(s.id, "reject")}>ارفض</button></p>)}
  </>;
}
