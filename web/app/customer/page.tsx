"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import Chat from "../../components/Chat";

export default function Page() {
  const [c, setC] = useState<number | null | undefined>(undefined);
  useEffect(() => setC(Number(new URLSearchParams(location.search).get("c")) || null), []);
  return <>
    <h1>كيف نساعدك في رحلتك؟</h1>
    <Link href="/customer/history">عرض محادثاتي السابقة</Link>
    {c !== undefined && <Chat initial={c} />}
  </>;
}
