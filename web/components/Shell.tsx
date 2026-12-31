"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { API_BASE, logout, session, Session, useData } from "../lib/api";
import BrandMark from "./BrandMark";

const LINKS = {
  customer: [["/customer", "المحادثة"], ["/customer/history", "محادثاتي"]],
  employee: [["/employee", "التذاكر"], ["/employee/assistant", "المساعد"], ["/employee/answers", "الردود"], ["/employee/circulars", "التعاميم"]],
  admin: [["/admin", "لوحة المتابعة"], ["/admin/documents", "التعاميم"], ["/admin/answers", "الردود"],
    ["/admin/suggestions", "الاقتراحات"], ["/admin/audit", "سجل التدقيق"], ["/admin/users", "المستخدمون"], ["/admin/unanswered", "بلا إجابة"], ["/admin/test", "تجربة المساعد"]],
};

const ROLE_LABELS: Record<Session["role"], string> = { customer: "مسافر", employee: "موظف", admin: "إدارة" };

export default function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [s, setS] = useState<Session | null>(null);
  const allowed = path === "/" || (s && path.split("/")[1] === s.role);

  useEffect(() => {
    const cur = session();
    setS(cur);
    if (path !== "/" && path.split("/")[1] !== cur?.role) router.replace("/");
  }, [path, router]);

  return <>
    {s && path !== "/" && <header className="app-header">
      <div className="header-inner">
        <Link className="brand" href={`/${s.role}`} aria-label="العودة إلى الرئيسية">
          <BrandMark className="brand-mark" />
          <span className="brand-copy">مساندة الرحلات<small>منصة خدمة عملاء الطيران</small></span>
        </Link>
        <nav className="primary-nav" aria-label="التنقل الرئيسي">
          {LINKS[s.role].map(([href, label]) => <Link key={href} href={href}
            aria-current={path === href || path.startsWith(`${href}/`) ? "page" : undefined}>{label}</Link>)}
        </nav>
        <div className="header-actions">
          <Notices />
          <Link className="header-password" href={`/${s.role}/password`}>كلمة المرور</Link>
          <span className="header-user" title={s.user}>{ROLE_LABELS[s.role]} · {s.user}</span>
          <button className="header-logout" onClick={logout}>خروج</button>
        </div>
      </div>
    </header>}
    <main className={`app-main${path === "/" ? " app-main-public" : ""}`}>
      {allowed ? children : <div className="session-loading" role="status">جارٍ التحقق من الحساب…</div>}
    </main>
  </>;
}

function Notices() {
  const { data, error, reload } = useData<{ text: string; href: string }[]>("/notifications", [], 15000);
  const [liveError, setLiveError] = useState("");
  useEffect(() => {
    const token = session()?.token;
    if (!token) return;
    const controller = new AbortController();
    const stream = async () => {
      try {
        const response = await fetch(`${API_BASE}/events`, {
          headers: { Authorization: `Bearer ${token}` },
          signal: controller.signal,
        });
        if (!response.ok) throw new Error(`Live updates unavailable (${response.status})`);
        if (!response.body) throw new Error("Live updates are not supported by this browser.");
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        while (true) {
          const { value, done } = await reader.read();
          buffer += decoder.decode(value, { stream: !done });
          const frames = buffer.split("\n\n");
          buffer = frames.pop() ?? "";
          for (const frame of frames) {
            if (frame.split("\n").some(line => line.startsWith("data: "))) {
              setLiveError("");
              reload();
            }
          }
          if (done) break;
        }
      } catch (e) {
        if (!controller.signal.aborted) setLiveError((e as Error).message);
      }
    };
    void stream();
    return () => controller.abort();
  }, [reload]);
  return <details>
    <summary>الإشعارات · {data.length}</summary>
    <div className="notice-popover">
      {(error || liveError) && <p className="notice-error" role="status">{error || liveError}</p>}
      {!data.length && !error && <p>لا توجد إشعارات جديدة.</p>}
      {data.map(n => <p key={n.href} className="card"><Link href={n.href}>{n.text}</Link></p>)}
    </div>
  </details>;
}
