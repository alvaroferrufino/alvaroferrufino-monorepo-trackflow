"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { FormEvent, Suspense, useState } from "react";
import { apiUrl } from "../lib/auth";

export default function ResetPasswordPage() {
  return <Suspense fallback={<p role="status" className="p-8">Cargando formulario…</p>}><ResetPasswordForm /></Suspense>;
}

function ResetPasswordForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (!token) {
      setError("El enlace no contiene un token de restablecimiento. Solicita uno nuevo.");
      return;
    }
    if (password !== confirmation) {
      setError("La contraseña y su confirmación no coinciden.");
      return;
    }
    setBusy(true);
    try {
      const response = await fetch(apiUrl("/auth/reset-password"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, new_password: password }),
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok) {
        throw new Error(response.status === 400
          ? "El enlace es inválido, ha caducado o ya se ha utilizado. Solicita uno nuevo."
          : typeof payload?.detail === "string" ? payload.detail : "No se pudo restablecer la contraseña. Inténtalo de nuevo.");
      }
      router.replace("/login?passwordReset=success");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo conectar con el servidor.");
    } finally {
      setBusy(false);
    }
  }

  return <main className="mx-auto w-full max-w-md px-6 py-16">
    <h1 className="mb-3 text-3xl font-semibold">Crear nueva contraseña</h1>
    <p className="mb-6 text-gray-600">Elige una contraseña de al menos 8 caracteres.</p>
    {!token && <p role="alert" className="mb-4 text-red-700">Falta el token del enlace. Solicita un nuevo enlace para continuar.</p>}
    <form onSubmit={submit} className="space-y-4">
      <label className="block">Nueva contraseña<input className="mt-1 w-full rounded border p-2" type="password" autoComplete="new-password" minLength={8} required value={password} onChange={(event) => setPassword(event.target.value)} disabled={busy || !token} /></label>
      <label className="block">Confirmar contraseña<input className="mt-1 w-full rounded border p-2" type="password" autoComplete="new-password" minLength={8} required value={confirmation} onChange={(event) => setConfirmation(event.target.value)} disabled={busy || !token} /></label>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <button className="w-full rounded bg-blue-700 p-2 text-white disabled:opacity-60" disabled={busy || !token}>{busy ? "Actualizando…" : "Guardar contraseña"}</button>
    </form>
    <p className="mt-5"><Link className="underline" href="/forgot-password">Solicitar otro enlace</Link></p>
  </main>;
}
