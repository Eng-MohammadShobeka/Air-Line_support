"use client";
import { useData } from "../../../lib/api";

export default function Page() {
  const { data, error } = useData<{ id: number; user_id: string; action: string; target: string; created_at: string }[]>("/audit", []);
  return <>
    <h1>سجل التدقيق</h1><p>{error}</p>
    {data.map(a => <p key={a.id} className="card">{a.user_id}: {a.action} {a.target} ({new Date(a.created_at).toLocaleString("ar")})</p>)}
  </>;
}
