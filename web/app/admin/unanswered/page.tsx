"use client";
import Link from "next/link";
import { post, useData } from "../../../lib/api";

export default function Page() {
  const { data, error } = useData<string[]>("/reports/unanswered", []);
  return <>
    <h1>أسئلة بلا إجابة</h1><p>{error}</p>
    <Link href="/admin/answers">أضف رداً معتمداً</Link>
    {!data.length && <p>لا توجد أسئلة بلا إجابة.</p>}
    {data.map((t, i) => <p key={i} className="card">{t} <button onClick={() => post("/answers/from-question", { text: t }).then(() => alert("أُنشئت مسودة")).catch(e => alert(e.message))}>أنشئ مسودة رد</button></p>)}
  </>;
}
