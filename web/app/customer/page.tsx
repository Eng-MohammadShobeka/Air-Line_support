"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import Chat from "../../components/Chat";

export default function Page() {
  const [c, setC] = useState<number | null | undefined>(undefined);
  useEffect(() => setC(Number(new URLSearchParams(location.search).get("c")) || null), []);
  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">مركز مساعدة المسافرين</span>
        <h1>كيف نساعدك في رحلتك؟</h1>
        <p>اسأل عن خدمات السفر، وسنرشدك إلى الخطوة المناسبة.</p>
      </div>
      <Link className="button-link" href="/customer/history">عرض محادثاتي السابقة</Link>
    </header>
    {c !== undefined && <Chat initial={c} />}
  </div>;
}
