"use client";
import Link from "next/link";
import { useData } from "../../lib/api";

type Summary = Record<string, number> & { top?: [string, number][] };

function Metric({ label, value, suffix = "" }: { label: string; value: number | undefined; suffix?: string }) {
  return <article className="metric-card">
    <span className="metric-label">{label}</span>
    <strong className="metric-value">{value === undefined ? "—" : `${value.toLocaleString("ar")}${suffix}`}</strong>
  </article>;
}

export default function Page() {
  const { data, error } = useData<Summary>("/reports/summary", {});

  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">نظرة عامة</span>
        <h1>لوحة المتابعة</h1>
        <p>ملخص نشاط خدمة المسافرين وأهم ما يحتاج إلى متابعة.</p>
      </div>
      <Link className="button-link" href="/admin/documents">إدارة التعاميم</Link>
    </header>

    {error && <p className="status-message is-error" role="alert">{error}</p>}

    <section className="metric-grid" aria-label="مؤشرات خدمة العملاء">
      <Metric label="الحل الآلي" value={data.auto_rate} suffix="٪" />
      <Metric label="بانتظار موظف" value={data.escalated} />
      <Metric label="محادثات آلية" value={data.bot} />
      <Metric label="مغلقة بعد رد موظف" value={data.closed} />
    </section>

    <div className="dashboard-columns">
      <section className="panel dashboard-panel">
        <h2>أكثر الأسئلة تكراراً</h2>
        {data.top?.length
          ? <ol className="dashboard-list">{data.top.map(([question, count]) =>
            <li key={question}><span>{question}</span><strong>{count.toLocaleString("ar")}</strong></li>)}</ol>
          : <p className="empty-state">ستظهر الأسئلة هنا بعد بدء المحادثات.</p>}
      </section>

      <section className="panel dashboard-panel">
        <h2>جودة الخدمة</h2>
        <ul className="dashboard-list">
          <li><span>تقييمات مفيدة</span><strong>{data.helpful?.toLocaleString("ar") ?? "—"}</strong></li>
          <li><span>تقييمات غير مفيدة</span><strong>{data.unhelpful?.toLocaleString("ar") ?? "—"}</strong></li>
          <li><span>متوسط الرد البشري</span><strong>{data.reply_minutes === undefined ? "—" : `${data.reply_minutes.toLocaleString("ar")} دقيقة`}</strong></li>
        </ul>
      </section>
    </div>

    <section className="quick-links" aria-label="إجراءات سريعة">
      <Link className="button-link" href="/admin/unanswered">مراجعة الأسئلة بلا إجابة</Link>
      <Link className="button-link" href="/admin/suggestions">اقتراحات المسافرين</Link>
      <Link className="button-link" href="/admin/audit">سجل التدقيق</Link>
    </section>
  </div>;
}
