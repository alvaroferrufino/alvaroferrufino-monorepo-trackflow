"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import AuthGuard from "../../lib/auth-guard";
import { apiUrl, protectedApiFetch } from "../../lib/auth";

export default function ChangePasswordPage() {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNotice("");
    if (newPassword !== confirmation) {
      setError("La nueva contraseña y su confirmación no coinciden.");
      return;
    }
    setBusy(true);
    try {
      const response = await protectedApiFetch(apiUrl("/auth/change-password"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok) {
        throw new Error(response.status === 400
          ? "La contraseña actual es incorrecta o la nueva contraseña no es válida."
          : typeof payload?.detail === "string" ? payload.detail : "No se pudo cambiar la contraseña. Inténtalo de nuevo.");
      }
      setCurrentPassword("");
      setNewPassword("");
      setConfirmation("");
      setNotice("Tu contraseña se ha actualizado correctamente.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo conectar con el servidor.");
    } finally {
      setBusy(false);
    }
  }

  return <AuthGuard><main className="mx-auto w-full max-w-xl px-6 py-12">
    <header className="mb-6 flex items-center justify-between gap-4"><h1 className="text-3xl font-semibold">Cambiar contraseña</h1><Link className="underline" href="/account/profile">Volver al perfil</Link></header>
    <form onSubmit={submit} className="space-y-4">
      <label className="block">Contraseña actual<input className="mt-1 w-full rounded border p-2" type="password" autoComplete="current-password" required value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} disabled={busy} /></label>
      <label className="block">Nueva contraseña (mínimo 8 caracteres)<input className="mt-1 w-full rounded border p-2" type="password" autoComplete="new-password" minLength={8} required value={newPassword} onChange={(event) => setNewPassword(event.target.value)} disabled={busy} /></label>
      <label className="block">Confirmar nueva contraseña<input className="mt-1 w-full rounded border p-2" type="password" autoComplete="new-password" minLength={8} required value={confirmation} onChange={(event) => setConfirmation(event.target.value)} disabled={busy} /></label>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      {notice && <p role="status" className="text-green-700">{notice}</p>}
      <button className="rounded bg-blue-700 px-4 py-2 text-white disabled:opacity-60" disabled={busy}>{busy ? "Actualizando…" : "Cambiar contraseña"}</button>
    </form>
  </main></AuthGuard>;
}
