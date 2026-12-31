"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { logout, session, Session, useData } from "../lib/api";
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
  const { data, error } = useData<{ text: string; href: string }[]>("/notifications", [], 15000);
  return <details>
    <summary>الإشعارات · {data.length}</summary>
    <div className="notice-popover">
      {error && <p className="notice-error" role="status">{error}</p>}
      {!data.length && !error && <p>لا توجد إشعارات جديدة.</p>}
      {data.map(n => <p key={n.href} className="card"><Link href={n.href}>{n.text}</Link></p>)}
    </div>
  </details>;
}
