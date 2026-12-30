"use client";
import { useCallback, useEffect, useState } from "react";

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export type Role = "admin" | "employee" | "customer";
export type Session = { user: string; role: Role; token: string };

export const session = (): Session | null => JSON.parse(localStorage.getItem("session") || "null");
export const logout = () => { localStorage.removeItem("session"); location.href = "/"; };

async function responseError(res: Response, fallback: string): Promise<Error> {
  const raw = await res.text();
  if (raw) {
    try {
      const body: { detail?: unknown; message?: unknown } = JSON.parse(raw);
      if (res.status < 500 && typeof body.detail === "string") return new Error(body.detail);
      if (Array.isArray(body.detail)) {
        const messages = body.detail
          .map(item => item && typeof item === "object" && "msg" in item ? item.msg : null)
          .filter((message): message is string => typeof message === "string");
        if (res.status < 500 && messages.length) return new Error(messages.join("؛ "));
      }
      if (res.status < 500 && typeof body.message === "string") return new Error(body.message);
    } catch {
      if (res.status < 500) return new Error(raw);
    }
  }
  return new Error(res.status >= 500 ? "حدث خطأ داخلي. حاول مرة أخرى لاحقاً." : `${fallback} (${res.status})`);
}

export async function login(user: string, password: string, register = false): Promise<Role> {
  const call = (path: string) => fetch(BASE + path, { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: user, password }) });
  if (register) {
    const registration = await call("/auth/register");
    if (!registration.ok) throw await responseError(registration, "تعذر إنشاء الحساب");
  }
  const res = await call("/auth/login");
  if (!res.ok) throw await responseError(res, "بيانات الدخول غير صحيحة");
  const { token, role } = await res.json();
  localStorage.setItem("session", JSON.stringify({ user, role, token }));
  return role;
}

export async function api(path: string, init: RequestInit = {}) {
  const headers: Record<string, string> = { Authorization: `Bearer ${session()?.token}` };
  if (typeof init.body === "string") headers["Content-Type"] = "application/json";
  const res = await fetch(BASE + path, { ...init, headers });
  if (res.status === 401) logout();
  if (!res.ok) throw await responseError(res, "تعذر تنفيذ الطلب");
  return res.json();
}
export async function download(path: string, name: string) {
  const res = await fetch(BASE + path, { headers: { Authorization: `Bearer ${session()?.token}` } });
  if (res.status === 401) logout();
  if (!res.ok) throw await responseError(res, "تعذر تنزيل المرفق");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(await res.blob());
  a.download = name; a.click();
  URL.revokeObjectURL(a.href);
}
export const post = (path: string, body?: object) =>
  api(path, { method: "POST", body: body && JSON.stringify(body) });

export function useData<T>(path: string, initial: T, every = 0) {
  const [data, setData] = useState<T>(initial);
  const [error, setError] = useState("");
  const reload = useCallback(() => {
    api(path).then(d => { setData(d); setError(""); }).catch(e => setError(e.message));
  }, [path]);
  useEffect(() => {
    reload();
    if (!every) return;
    const t = setInterval(reload, every);
    return () => clearInterval(t);
  }, [reload, every]);
  return { data, error, reload };
}
