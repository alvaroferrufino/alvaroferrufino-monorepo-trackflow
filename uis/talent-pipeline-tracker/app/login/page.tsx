"use client";

import Link from "next/link";
import { FormEvent, Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { apiUrl, saveToken } from "../lib/auth";

export default function LoginPage() {
  return <Suspense fallback={<p role="status">Cargando inicio de sesión…</p>}><LoginForm /></Suspense>;
}

function LoginForm() {
  const searchParams = useSearchParams();
  const passwordResetSucceeded = searchParams.get("passwordReset") === "success";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setBusy(true);
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 15000);
    try {
      const normalizedEmail = email.trim();
      const response = await fetch(apiUrl("/auth/login"), {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ email: normalizedEmail, password }),
        signal: controller.signal,
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok || typeof payload?.access_token !== "string") {
        const detail = typeof payload?.detail === "string"
          ? payload.detail
          : Array.isArray(payload?.detail)
            ? payload.detail.map((issue: { msg?: unknown }) => typeof issue?.msg === "string" ? issue.msg : "").filter(Boolean).join(" ")
            : "";
        throw new Error(response.status === 401
          ? "El email o la contraseña no son correctos."
          : detail || payload?.message || `No se pudo iniciar sesión (HTTP ${response.status}).`);
      }
      try {
        saveToken(payload.access_token);
      } catch {
        throw new Error("La autenticación fue correcta, pero el navegador no permite guardar la sesión. Habilita el almacenamiento del sitio e inténtalo de nuevo.");
      }
      const next = searchParams.get("next");
      const destination = next?.startsWith("/") && !next.startsWith("//") ? next : "/";
      window.location.replace(destination);
    } catch (reason) {
      setError(reason instanceof DOMException && reason.name === "AbortError"
        ? "La solicitud tardó demasiado. Comprueba que la API esté disponible e inténtalo de nuevo."
        : reason instanceof TypeError
          ? "No se pudo conectar con el servidor. Inténtalo de nuevo."
          : reason instanceof Error ? reason.message : "No se pudo conectar con el servidor.");
    } finally { window.clearTimeout(timeout); setBusy(false); }
  }

  return <main className="mx-auto w-full max-w-md px-6 py-16"><h1 className="mb-6 text-3xl font-semibold">Iniciar sesión</h1>
    {passwordResetSucceeded && <p role="status" className="mb-5 rounded border border-green-300 bg-green-50 p-3 text-green-900">Tu contraseña se ha actualizado correctamente. Ya puedes iniciar sesión.</p>}
    <form onSubmit={submit} noValidate className="space-y-4">
      <label className="block">Email<input className="mt-1 w-full rounded border p-2" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
      <label className="block">Contraseña<input className="mt-1 w-full rounded border p-2" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /></label>
      <p className="-mt-2 text-right"><Link className="text-sm underline" href="/forgot-password">¿Olvidaste tu contraseña?</Link></p>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <button className="w-full rounded bg-blue-700 p-2 text-white disabled:opacity-60" disabled={busy}>{busy ? "Accediendo…" : "Entrar"}</button>
    </form><p className="mt-5">¿No tienes cuenta? <Link className="underline" href="/register">Regístrate</Link></p>
  </main>;
}
