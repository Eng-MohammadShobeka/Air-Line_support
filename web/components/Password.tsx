"use client";
import { useState } from "react";
import { post } from "../lib/api";
export default function Password() {
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  return <form onSubmit={async e => {
    e.preventDefault();
    const form = e.currentTarget;
    setBusy(true);
    setNote("");
    try {
      await post("/auth/password", Object.fromEntries(new FormData(form)));
      form.reset();
      setNote("تم التغيير");
    } catch (x) {
      setNote((x as Error).message);
    } finally {
      setBusy(false);
    }
  }}>
    <h1>تغيير كلمة المرور</h1>
    <input name="old" type="password" placeholder="الحالية" autoComplete="current-password" required />
    <input name="password" type="password" placeholder="الجديدة" autoComplete="new-password" minLength={8} required />
    <button disabled={busy}>{busy ? "جارٍ الحفظ…" : "غيّر كلمة المرور"}</button><p role="status">{note}</p>
  </form>;
}
