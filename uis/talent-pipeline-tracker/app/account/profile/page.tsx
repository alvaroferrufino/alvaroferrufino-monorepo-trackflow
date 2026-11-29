"use client";

import { FormEvent, useEffect, useState } from "react";
import AuthGuard from "../../lib/auth-guard";
import { protectedApiFetch, useLogout } from "../../lib/auth";
import Link from "next/link";

type Profile = { name: string | null; phone: string | null; address: string | null };
type Me = { email: string; profile: Profile };
function apiUrl(path: string) {
  const base = process.env.NEXT_PUBLIC_API_URL;
  if (!base) throw new Error("Falta configurar NEXT_PUBLIC_API_URL.");
  return `${base.replace(/\/$/, "")}${path}`;
}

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

  return <AuthGuard><main className="mx-auto w-full max-w-xl px-6 py-12">
    <header className="mb-6 flex items-center justify-between"><h1 className="text-3xl font-semibold">Mi perfil</h1><div className="flex items-center gap-3"><Link className="underline" href="/">Volver al inicio</Link><button onClick={logout} className="rounded border px-4 py-2">Cerrar sesión</button></div></header>
    {loading ? <p role="status">Cargando perfil…</p> : error && !user ? <p role="alert" className="text-red-700">{error}</p> : user && <>
      <p className="mb-6"><span className="font-medium">Email:</span> {user.email}</p>
      <form onSubmit={submit} className="space-y-4">
        <label className="block">Nombre<input className="mt-1 w-full rounded border p-2" value={form.name ?? ""} onChange={(e) => setForm((current) => ({ ...current, name: e.target.value }))} /></label>
        <label className="block">Teléfono<input className="mt-1 w-full rounded border p-2" type="tel" value={form.phone ?? ""} onChange={(e) => setForm((current) => ({ ...current, phone: e.target.value }))} /></label>
        <label className="block">Dirección<textarea className="mt-1 w-full rounded border p-2" value={form.address ?? ""} onChange={(e) => setForm((current) => ({ ...current, address: e.target.value }))} /></label>
        {error && <p role="alert" className="text-red-700">{error}</p>}{notice && <p role="status" className="text-green-700">{notice}</p>}
        <button disabled={saving} className="rounded bg-blue-700 px-4 py-2 text-white disabled:opacity-60">{saving ? "Guardando…" : "Guardar cambios"}</button>
      </form>
    </>}
  </main></AuthGuard>;
}
