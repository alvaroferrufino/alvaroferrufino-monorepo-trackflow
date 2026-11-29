"use client";

import Link from "next/link";
import { FormEvent, Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { saveToken } from "../lib/auth";

function apiUrl(path: string): string {
  const base = process.env.NEXT_PUBLIC_API_URL;
  if (!base) throw new Error("Falta configurar NEXT_PUBLIC_API_URL.");
  return `${base.replace(/\/$/, "")}${path}`;
}

export default function LoginPage() {
  return <Suspense fallback={<p role="status">Cargando inicio de sesión…</p>}><LoginForm /></Suspense>;
}

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setBusy(true);
    try {
      const response = await fetch(apiUrl("/auth/login"), {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok || typeof payload?.access_token !== "string") {
        throw new Error(response.status === 401 ? "El email o la contraseña no son correctos." : payload?.detail ?? "No se pudo iniciar sesión.");
      }
      saveToken(payload.access_token);
      const next = searchParams.get("next");
      router.replace(next?.startsWith("/") && !next.startsWith("//") ? next : "/");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo conectar con el servidor.");
    } finally { setBusy(false); }
  }

  return <main className="mx-auto w-full max-w-md px-6 py-16"><h1 className="mb-6 text-3xl font-semibold">Iniciar sesión</h1>
    <form onSubmit={submit} className="space-y-4">
      <label className="block">Email<input className="mt-1 w-full rounded border p-2" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
      <label className="block">Contraseña<input className="mt-1 w-full rounded border p-2" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /></label>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <button className="w-full rounded bg-blue-700 p-2 text-white disabled:opacity-60" disabled={busy}>{busy ? "Accediendo…" : "Entrar"}</button>
    </form><p className="mt-5">¿No tienes cuenta? <Link className="underline" href="/register">Regístrate</Link></p>
  </main>;
}
