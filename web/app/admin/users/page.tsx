"use client";
import { useEffect, useState } from "react";
import { post, session, useData } from "../../../lib/api";

type U = { id: number; username: string; role: string; active: boolean };
const ROLE: Record<string, string> = { admin: "أدمن", employee: "موظف", customer: "مسافر" };

export default function Page() {
  const { data, error, reload } = useData<U[]>("/users", []);
  const [note, setNote] = useState("");
  const [currentUser, setCurrentUser] = useState<string | null>(null);
  useEffect(() => { setCurrentUser(session()?.user ?? null); }, []);
  const run = (p: Promise<unknown>) => p.then(() => { setNote("تم"); reload(); }).catch(e => setNote(e.message));
  return <>
    <h1>المستخدمون</h1>
    <form onSubmit={e => { e.preventDefault(); const form = e.currentTarget;
      run(post("/users", Object.fromEntries(new FormData(form))).then(() => form.reset())); }}>
      <input name="username" placeholder="اسم المستخدم" minLength={3} required />
      <input name="password" type="password" placeholder="كلمة المرور" minLength={8} required />
      <select name="role"><option value="employee">موظف</option><option value="admin">أدمن</option><option value="customer">مسافر</option></select>
      <button>أضف المستخدم</button>
    </form>
    <p role="status">{note || error}</p>
    {data.map(u => <p key={u.id} className="card">{u.username} ({ROLE[u.role]}){!u.active && " معطّل"}
      <button disabled={u.username === currentUser} onClick={() => {
        if (u.username !== currentUser && confirm(`${u.active ? "تعطيل" : "تفعيل"} حساب ${u.username}؟`))
          run(post(`/users/${u.id}/toggle`));
      }}>{u.active ? "عطّل" : "فعّل"}</button>
      <button onClick={() => { const p = prompt("كلمة مرور جديدة (8 أحرف على الأقل)"); if (p) run(post(`/users/${u.id}/password`, { password: p })); }}>كلمة مرور جديدة</button></p>)}
  </>;
}
