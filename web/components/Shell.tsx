"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { logout, session, Session, useData } from "../lib/api";

const LINKS = {
  customer: [["/customer", "المحادثة"], ["/customer/history", "محادثاتي"]],
  employee: [["/employee", "التذاكر"], ["/employee/assistant", "المساعد"], ["/employee/answers", "الردود"], ["/employee/circulars", "التعاميم"]],
  admin: [["/admin", "لوحة المتابعة"], ["/admin/documents", "التعاميم"], ["/admin/answers", "الردود"],
    ["/admin/suggestions", "الاقتراحات"], ["/admin/audit", "سجل التدقيق"], ["/admin/users", "المستخدمون"], ["/admin/unanswered", "بلا إجابة"], ["/admin/test", "تجربة المساعد"]],
};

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
    {s && path !== "/" && <nav>
      {LINKS[s.role].map(([href, label]) => <Link key={href} href={href} aria-current={path === href ? "page" : undefined}>{label}</Link>)}
      <Notices />
      <Link href={`/${s.role}/password`}>كلمة المرور</Link>
      <button onClick={logout}>خروج ({s.user})</button>
    </nav>}
    <main>{allowed ? children : null}</main>
  </>;
}

function Notices() {
  const { data } = useData<{ text: string; href: string }[]>("/notifications", [], 15000);
  return <details><summary>إشعارات ({data.length})</summary>
    {data.map(n => <p key={n.href} className="card"><a href={n.href}>{n.text}</a></p>)}</details>;
}
