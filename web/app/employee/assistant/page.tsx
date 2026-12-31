import Chat from "../../../components/Chat";
export default function Page() {
  return <div className="page-stack">
    <header className="page-heading">
      <div>
        <span className="eyebrow">أداة فريق الدعم</span>
        <h1>المساعد الداخلي</h1>
        <p>ابحث في التعاميم والردود المعتمدة قبل الرد على المسافر.</p>
      </div>
    </header>
    <Chat />
  </div>;
}
