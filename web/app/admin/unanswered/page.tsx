"use client";
import Link from "next/link";
import { useState } from "react";
import { post, useData } from "../../../lib/api";

export default function Page() {
  const { data, error } = useData<string[]>("/reports/unanswered", []);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState<string | null>(null);

  async function createDraft(question: string) {
    setBusy(question);
    setNote("");
    try {
      await post("/answers/from-question", { text: question });
      setNote("أُنشئت مسودة رد. يمكنك مراجعتها من صفحة الردود.");
    } catch (e) {
      setNote((e as Error).message);
    } finally {
      setBusy(null);
    }
  }

  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">تحسين قاعدة المعرفة</span>
        <h1>أسئلة بلا إجابة</h1>
        <p>راجع المواضيع التي لم تجد لها إجابة معتمدة وأنشئ مسودات لمراجعتها.</p>
      </div>
      <Link className="button-link" href="/admin/answers">إدارة الردود المعتمدة</Link>
    </header>
    {(note || error) && <p className={`status-message ${error && !note ? "is-error" : ""}`} role="status">{note || error}</p>}
    {!data.length && !error && <div className="empty-state"><strong>لا توجد أسئلة معلّقة</strong><span>ستظهر هنا الأسئلة التي تحتاج إلى تغطية جديدة.</span></div>}
    <div className="record-list">
      {data.map((question, i) => <article key={`${question}-${i}`} className="record-card">
        <strong className="record-title">{question}</strong>
        <button disabled={busy !== null} onClick={() => void createDraft(question)}>
          {busy === question ? "جارٍ إنشاء المسودة…" : "أنشئ مسودة رد"}
        </button>
      </article>)}
    </div>
  </div>;
}
