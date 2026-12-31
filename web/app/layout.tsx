import "./globals.css";
import Shell from "../components/Shell";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: { default: "مساندة الرحلات", template: "%s | مساندة الرحلات" },
  description: "مركز خدمة المسافرين: إجابات موثوقة ومتابعة واضحة لطلبات الدعم.",
  icons: { icon: "/airline-support-mark.svg" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="ar" dir="rtl"><body><Shell>{children}</Shell></body></html>;
}
