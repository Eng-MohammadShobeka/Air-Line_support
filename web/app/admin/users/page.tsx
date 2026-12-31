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
  const run = (p: Promise<unknown>) => p.then(() => { setNote("تم"); reload(); }).catch(e => setNote((e as Error).message));
  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">إدارة الوصول</span>
        <h1>المستخدمون</h1>
        <p>أضف حسابات الفريق، حدّث كلمات المرور، أو أوقف الوصول عند الحاجة.</p>
      </div>
      <span className="status-pill">{data.length.toLocaleString("ar")} حساب</span>
    </header>
    <form onSubmit={e => { e.preventDefault(); const form = e.currentTarget;
      run(post("/users", Object.fromEntries(new FormData(form))).then(() => form.reset())); }}>
      <input name="username" placeholder="اسم المستخدم" minLength={3} required />
      <input name="password" type="password" placeholder="كلمة المرور" minLength={8} required />
      <select name="role"><option value="employee">موظف</option><option value="admin">أدمن</option><option value="customer">مسافر</option></select>
      <button>أضف المستخدم</button>
    </form>
    {(note || error) && <p className={`status-message ${error && !note ? "is-error" : ""}`} role="status">{note || error}</p>}
    {!data.length && !error && <div className="empty-state"><strong>لا توجد حسابات إضافية</strong><span>أنشئ حساباً للفريق باستخدام النموذج أعلاه.</span></div>}
    <div className="record-list">
      {data.map(u => <article key={u.id} className="record-card">
        <div>
          <strong className="record-title">{u.username}</strong>
          <span className="record-meta">{ROLE[u.role] ?? u.role}</span>
        </div>
        <span className={`status-pill ${u.active ? "status-ready" : "status-failed"}`}>{u.active ? "نشط" : "معطّل"}</span>
        <div className="inline-actions">
          <button className="button-secondary" disabled={u.username === currentUser} onClick={() => {
            if (u.username !== currentUser && confirm(`${u.active ? "تعطيل" : "تفعيل"} حساب ${u.username}؟`))
              run(post(`/users/${u.id}/toggle`));
          }}>{u.active ? "عطّل" : "فعّل"}</button>
          <button onClick={() => { const p = prompt("كلمة مرور جديدة (8 أحرف على الأقل)"); if (p) run(post(`/users/${u.id}/password`, { password: p })); }}>كلمة مرور جديدة</button>
        </div>
      </article>)}
    </div>
  </div>;
}
