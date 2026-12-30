import "./globals.css";
import Shell from "../components/Shell";
export const metadata = { title: "خدمة عملاء الطيران" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="ar" dir="rtl"><body><Shell>{children}</Shell></body></html>;
}
