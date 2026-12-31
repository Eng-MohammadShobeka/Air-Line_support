"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { login } from "../lib/api";
import BrandMark from "../components/BrandMark";

export default function Home() {
  const router = useRouter();
  const [user, setUser] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const enter = async (register: boolean) => {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      router.push(`/${await login(user.trim(), password, register)}`);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return <div className="auth-page">
    <section className="landing-copy" aria-labelledby="landing-title">
      <span className="landing-kicker">معك من أول سؤال حتى الوصول</span>
      <h1 id="landing-title">رحلتك أسهل، <span>ومساعدتك أقرب.</span></h1>
      <p className="landing-description">
        مركز واحد لإجابات السفر، متابعة المحادثات، والتواصل مع فريق الدعم — باللغة العربية وبخطوات واضحة.
      </p>
      <div className="feature-list" aria-label="خدمات المنصة">
        <div className="feature-card"><strong>إجابات موثوقة</strong><span>معلومات السفر المعتمدة في مكان واحد.</span></div>
        <div className="feature-card"><strong>محادثات منظمة</strong><span>ارجع إلى محادثاتك وتابع حالة طلبك.</span></div>
        <div className="feature-card"><strong>مساندة بشرية</strong><span>تصعيد واضح عندما تحتاج إلى فريق الدعم.</span></div>
      </div>
    </section>

    <section className="auth-card" aria-labelledby="auth-title">
      <BrandMark className="auth-card-mark" />
      <h2 id="auth-title">أهلاً بك</h2>
      <p>سجّل الدخول للمتابعة أو أنشئ حساب مسافر جديد.</p>
      <form className="auth-form" onSubmit={e => { e.preventDefault(); void enter(false); }}>
        <label>
          اسم المستخدم
          <input value={user} onChange={e => setUser(e.target.value)} autoComplete="username" minLength={3} required />
        </label>
        <label>
          كلمة المرور
          <input type="password" value={password} onChange={e => setPassword(e.target.value)}
            autoComplete="current-password" minLength={8} required />
        </label>
        <div className="auth-actions">
          <button type="submit" disabled={busy}>{busy ? "جارٍ الدخول…" : "دخول"}</button>
          <button type="button" className="button-secondary" disabled={busy} onClick={() => void enter(true)}>
            حساب مسافر جديد
          </button>
        </div>
        <p className="auth-message" role="alert">{error}</p>
      </form>
      <div className="auth-footnote">مساندة واضحة في كل مرحلة من رحلتك.</div>
    </section>
  </div>;
}
