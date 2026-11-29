"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { apiUrl } from "../lib/auth";

const CONFIRMATION = "Si esa dirección está registrada, recibirás un enlace en breve.";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || submitted) return;
    setBusy(true);
    setError("");
    try {
      const response = await fetch(apiUrl("/auth/forgot-password"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      if (!response.ok) throw new Error("No se pudo procesar la solicitud. Inténtalo de nuevo más tarde.");
      setSubmitted(true);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo conectar con el servidor.");
    } finally {
      setBusy(false);
    }
  }

  return <main className="mx-auto w-full max-w-md px-6 py-16">
    <h1 className="mb-3 text-3xl font-semibold">Recuperar contraseña</h1>
    <p className="mb-6 text-gray-600">Indica el email asociado a tu cuenta y te enviaremos instrucciones.</p>
    {submitted ? <p role="status" className="rounded border border-green-300 bg-green-50 p-4 text-green-900">{CONFIRMATION}</p> : <form onSubmit={submit} className="space-y-4">
      <label className="block">Email<input className="mt-1 w-full rounded border p-2" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} disabled={busy} /></label>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <button className="w-full rounded bg-blue-700 p-2 text-white disabled:opacity-60" disabled={busy}>{busy ? "Enviando…" : "Enviar enlace"}</button>
    </form>}
    <p className="mt-5"><Link className="underline" href="/login">Volver al inicio de sesión</Link></p>
  </main>;
}
