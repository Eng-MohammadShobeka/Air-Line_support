"use client";
import Link from "next/link";
import { useData } from "../../../lib/api";

export default function Page() {
  const { data, error } = useData<{ id: number; status: string; created_at: string }[]>("/conversations", []);
  const status = (value: string) => value === "escalated" ? "بانتظار فريق الدعم" : value === "closed" ? "تم الرد" : "مساعدة آلية";

  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">سجل الدعم</span>
        <h1>محادثاتي</h1>
        <p>افتح أي محادثة للعودة إلى تفاصيلها ومتابعة الردود.</p>
      </div>
      <Link className="button-link" href="/customer">ابدأ محادثة جديدة</Link>
    </header>
    {error && <p className="status-message is-error" role="alert">{error}</p>}
    {!data.length && !error && <div className="empty-state"><strong>لا توجد محادثات بعد</strong><span>ابدأ محادثة جديدة وسنساعدك في استفسارك.</span></div>}
    <div className="record-list">
      {data.map(c => <article key={c.id} className="record-card">
        <div>
          <Link className="record-title" href={`/customer?c=${c.id}`}>محادثة رقم {c.id}</Link>
          <span className="record-meta">{new Date(c.created_at).toLocaleDateString("ar")}</span>
        </div>
        <span className={`status-pill status-${c.status}`}>{status(c.status)}</span>
        <Link className="record-open" href={`/customer?c=${c.id}`} aria-label={`فتح المحادثة ${c.id}`}>فتح المحادثة ←</Link>
      </article>)}
    </div>
  </div>;
}
