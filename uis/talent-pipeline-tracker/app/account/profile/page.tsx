"use client";

import { FormEvent, useEffect, useState } from "react";
import AuthGuard from "../../lib/auth-guard";
import { apiUrl, protectedApiFetch, useLogout } from "../../lib/auth";
import Link from "next/link";

type Profile = { name: string | null; phone: string | null; address: string | null };
type Me = { email: string; profile: Profile };
export default function ProfilePage() {
  const logout = useLogout();
  const [user, setUser] = useState<Me | null>(null);
  const [form, setForm] = useState<Profile>({ name: "", phone: "", address: "" });
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const response = await protectedApiFetch(apiUrl("/auth/me"), { signal: controller.signal });
        const payload = await response.json().catch(() => null);
        if (!response.ok) throw new Error(payload?.detail ?? `No se pudo cargar el perfil (HTTP ${response.status}).`);
        const me = payload as Me;
        setUser(me);
        setForm({ name: me.profile?.name ?? "", phone: me.profile?.phone ?? "", address: me.profile?.address ?? "" });
      } catch (reason) {
        if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Error de conexión.");
      } finally { if (!controller.signal.aborted) setLoading(false); }
    }
    void load();
    return () => controller.abort();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setNotice(""); setSaving(true);
    try {
      const response = await protectedApiFetch(apiUrl("/profiles/me"), {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(form),
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok) throw new Error(payload?.detail ?? `No se pudo guardar (HTTP ${response.status}).`);
      const profile = payload as Profile;
      setForm({ name: profile.name ?? "", phone: profile.phone ?? "", address: profile.address ?? "" });
      setUser((current) => current ? { ...current, profile } : current);
      setNotice("Perfil actualizado correctamente.");
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Error de conexión."); }
    finally { setSaving(false); }
  }

  return <AuthGuard><main lang="es" className="mx-auto w-full max-w-3xl px-4 py-8 font-sans text-zinc-900 sm:px-8">
    <header className="mb-8 border-l-4 border-emerald-700 pl-4">
      <p className="text-lg font-semibold text-emerald-800">TrackFlow</p>
      <div className="mt-2 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <h1 className="text-2xl font-semibold">Mi perfil</h1>
        <nav aria-label="Acciones del perfil" className="flex flex-wrap gap-2">
          <Link className="inline-flex min-h-11 items-center justify-center rounded-md border border-zinc-300 bg-white px-4 py-2 text-sm font-medium text-zinc-800 transition hover:border-emerald-700 hover:bg-emerald-50 focus:outline-2 focus:outline-offset-2 focus:outline-emerald-700" href="/">Volver al inicio</Link>
          <Link className="inline-flex min-h-11 items-center justify-center rounded-md border border-emerald-700 bg-white px-4 py-2 text-sm font-medium text-emerald-800 transition hover:bg-emerald-50 focus:outline-2 focus:outline-offset-2 focus:outline-emerald-700" href="/account/change-password">Cambiar contraseña</Link>
          <button type="button" onClick={logout} className="inline-flex min-h-11 items-center justify-center rounded-md bg-emerald-700 px-4 py-2 text-sm font-medium text-white transition hover:bg-emerald-800 focus:outline-2 focus:outline-offset-2 focus:outline-emerald-700">Cerrar sesión</button>
        </nav>
      </div>
    </header>
    {loading ? <p role="status">Cargando perfil…</p> : error && !user ? <p role="alert" className="text-red-700">{error}</p> : user && <>
      <p className="mb-6"><span className="font-medium">Email:</span> {user.email}</p>
      <form onSubmit={submit} className="space-y-4">
        <label className="block text-sm font-medium text-zinc-800">Nombre<input className="mt-1 min-h-11 w-full rounded-md border border-zinc-300 bg-white px-3 py-2 font-normal focus:outline-2 focus:outline-offset-2 focus:outline-emerald-700" value={form.name ?? ""} onChange={(e) => setForm((current) => ({ ...current, name: e.target.value }))} /></label>
        <label className="block text-sm font-medium text-zinc-800">Teléfono<input className="mt-1 min-h-11 w-full rounded-md border border-zinc-300 bg-white px-3 py-2 font-normal focus:outline-2 focus:outline-offset-2 focus:outline-emerald-700" type="tel" value={form.phone ?? ""} onChange={(e) => setForm((current) => ({ ...current, phone: e.target.value }))} /></label>
        <label className="block text-sm font-medium text-zinc-800">Dirección<textarea className="mt-1 w-full rounded-md border border-zinc-300 bg-white px-3 py-2 font-normal focus:outline-2 focus:outline-offset-2 focus:outline-emerald-700" rows={4} value={form.address ?? ""} onChange={(e) => setForm((current) => ({ ...current, address: e.target.value }))} /></label>
        {error && <p role="alert" className="text-red-700">{error}</p>}{notice && <p role="status" className="text-green-700">{notice}</p>}
        <button disabled={saving} className="inline-flex min-h-11 items-center justify-center rounded-md bg-emerald-700 px-5 py-2 text-sm font-medium text-white transition hover:bg-emerald-800 focus:outline-2 focus:outline-offset-2 focus:outline-emerald-700 disabled:cursor-not-allowed disabled:opacity-60">{saving ? "Guardando…" : "Guardar cambios"}</button>
      </form>
    </>}
  </main></AuthGuard>;
}
