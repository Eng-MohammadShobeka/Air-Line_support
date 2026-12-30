"use client";
import { useState } from "react";
import { download } from "../lib/api";
export default function Attachment({ id, name }: { id: number; name: string }) {
  const [error, setError] = useState("");
  const save = async () => {
    setError("");
    try { await download(`/conversations/messages/${id}/attachment`, name); }
    catch (e) { setError((e as Error).message); }
  };
  return <>
    <button onClick={save}>تنزيل المرفق</button>
    {error && <span role="alert">{error}</span>}
  </>;
}
