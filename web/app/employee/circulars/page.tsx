"use client";
import Link from "next/link";
import { useData } from "../../../lib/api";

export default function Page() {
  const { data, error } = useData<{ id: number; title: string; read: boolean }[]>("/circulars", []);
  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">مرجع فريق الدعم</span>
        <h1>التعاميم السارية</h1>
        <p>المعلومات التشغيلية المعتمدة والنافذة حالياً.</p>
      </div>
    </header>
    {error && <p className="status-message is-error" role="alert">{error}</p>}
    {!data.length && !error && <div className="empty-state"><strong>لا توجد تعاميم سارية</strong><span>ستظهر هنا التعاميم التي تنطبق على الفترة الحالية.</span></div>}
    <div className="record-list">
      {data.map(d => <article key={d.id} className="record-card">
        <div>
          <Link className="record-title" href={`/employee/circulars/${d.id}`}>{d.title}</Link>
          <span className="record-meta">تعميم تشغيلي معتمد</span>
        </div>
        <span className={`status-pill ${d.read ? "status-read" : "status-new"}`}>{d.read ? "مقروء" : "جديد"}</span>
        <Link className="record-open" href={`/employee/circulars/${d.id}`}>عرض التعميم ←</Link>
      </article>)}
    </div>
  </div>;
}
