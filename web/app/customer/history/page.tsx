"use client";
import Link from "next/link";
import { useData } from "../../../lib/api";

export default function Page() {
  const { data, error } = useData<{ id: number; status: string; created_at: string }[]>("/conversations", []);
  return <>
    <h1>محادثاتي</h1><p>{error}</p>
    {!data.length && <p>لا توجد محادثات بعد. <Link href="/customer">ابدأ محادثة</Link></p>}
    {data.map(c => <p key={c.id} className="card">
      <Link href={`/customer?c=${c.id}`}>محادثة {c.id}</Link> — {c.status === "escalated" ? "بانتظار موظف" : c.status === "closed" ? "تم الرد" : "آلية"} — {new Date(c.created_at).toLocaleDateString("ar")}
    </p>)}
  </>;
}
