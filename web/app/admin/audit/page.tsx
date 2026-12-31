"use client";
import { useData } from "../../../lib/api";

export default function Page() {
  const { data, error } = useData<{ id: number; user_id: string; action: string; target: string; created_at: string }[]>("/audit", []);
  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">شفافية العمليات</span>
        <h1>سجل التدقيق</h1>
        <p>أحدث تغييرات الإدارة المسجلة على المنصة.</p>
      </div>
    </header>
    {error && <p className="status-message is-error" role="alert">{error}</p>}
    {!data.length && !error && <div className="empty-state"><strong>لا توجد أحداث مسجلة</strong><span>ستظهر هنا التغييرات الإدارية عند حدوثها.</span></div>}
    <div className="record-list">
      {data.map(a => <article key={a.id} className="audit-row">
        <span className="audit-marker" aria-hidden="true" />
        <div>
          <strong>{a.action}</strong>
          <span className="record-meta">{a.user_id} · {a.target}</span>
        </div>
        <time className="record-meta" dateTime={a.created_at}>{new Date(a.created_at).toLocaleString("ar")}</time>
      </article>)}
    </div>
  </div>;
}
