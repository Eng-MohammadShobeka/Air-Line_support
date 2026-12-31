"use client";
import { useState } from "react";
import { post } from "../lib/api";
export default function Password() {
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">أمان الحساب</span>
        <h1>تغيير كلمة المرور</h1>
        <p>استخدم كلمة مرور جديدة لا تقل عن 8 أحرف.</p>
      </div>
    </header>
    <form className="password-form" onSubmit={async e => {
      e.preventDefault();
      const form = e.currentTarget;
      setBusy(true);
      setNote("");
      try {
        await post("/auth/password", Object.fromEntries(new FormData(form)));
        form.reset();
        setNote("تم تغيير كلمة المرور.");
      } catch (x) {
        setNote((x as Error).message);
      } finally {
        setBusy(false);
      }
    }}>
      <label>كلمة المرور الحالية
        <input name="old" type="password" autoComplete="current-password" required />
      </label>
      <label>كلمة المرور الجديدة
        <input name="password" type="password" autoComplete="new-password" minLength={8} required />
      </label>
      <button disabled={busy}>{busy ? "جارٍ الحفظ…" : "غيّر كلمة المرور"}</button>
      <p className="status-message" role="status">{note}</p>
    </form>
  </div>;
}
