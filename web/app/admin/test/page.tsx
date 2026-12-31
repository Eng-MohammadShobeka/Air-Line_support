import Chat from "../../../components/Chat";
export default function Page() {
  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">اختبار قاعدة المعرفة</span>
        <h1>تجربة المساعد</h1>
        <p>اختبر الإجابات كما ستظهر للمسافرين، باستخدام المحتوى المنشور فقط.</p>
      </div>
    </header>
    <Chat />
  </div>;
}
