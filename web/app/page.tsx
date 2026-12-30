"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { login } from "../lib/api";

export default function Home() {
  const router = useRouter();
  const [user, setUser] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const enter = async (register: boolean) => {
    try { router.push(`/${await login(user.trim(), password, register)}`); }
    catch (e) { setError((e as Error).message); }
  };
  return <>
    <h1>منصة خدمة عملاء الطيران</h1>
    <form onSubmit={e => { e.preventDefault(); enter(false); }}>
      <input value={user} onChange={e => setUser(e.target.value)} placeholder="اسم المستخدم" autoComplete="username" required />
      <input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="كلمة المرور" autoComplete="current-password" required />
      <button>دخول</button>
      <button type="button" onClick={() => enter(true)}>حساب مسافر جديد</button>
    </form>
    <p role="alert">{error}</p>
  </>;
}
