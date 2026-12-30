"use client";
import Link from "next/link";
import { useData } from "../../../lib/api";

export default function Page() {
  const { data, error } = useData<{ id: number; title: string; read: boolean }[]>("/circulars", []);
  return <>
    <h1>التعاميم السارية</h1><p>{error}</p>
    {!data.length && <p>لا توجد تعاميم سارية.</p>}
    {data.map(d => <p key={d.id} className="card">
      <Link href={`/employee/circulars/${d.id}`}>{d.title}</Link> {d.read ? "(مقروء)" : <b>(جديد)</b>}</p>)}
  </>;
}
