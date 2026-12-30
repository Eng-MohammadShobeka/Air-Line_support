"use client";
import Link from "next/link";
import { useData } from "../../lib/api";

export default function Page() {
  const { data, error } = useData<Record<string, number> & { top?: [string, number][] }>("/reports/summary", {});
  return <>
    <h1>لوحة المتابعة</h1><p>{error}</p>
    <p className="card">الحل الآلي: {data.auto_rate ?? 0}% — متوسط الرد البشري: {data.reply_minutes ?? 0} دقيقة</p>
    <div className="card">أكثر الأسئلة{data.top?.map(([t, n]) => <p key={t}>{t} ({n})</p>)}</div>
    <p className="card">محادثات آلية: {data.bot ?? 0}</p>
    <p className="card">تقييمات: {data.helpful ?? 0} مفيد، {data.unhelpful ?? 0} غير مفيد</p>
    <p className="card"><Link href="/admin/unanswered">أسئلة بلا إجابة</Link></p>
    <p className="card"><Link href="/admin/audit">سجل التدقيق</Link></p>
    <p className="card">بانتظار موظف: {data.escalated ?? 0}</p>
    <p className="card">مغلقة بعد رد موظف: {data.closed ?? 0}</p>
    <p><Link href="/admin/documents">ارفع تعميماً</Link> أو <Link href="/admin/suggestions">راجع اقتراحات المسافرين</Link></p>
  </>;
}
