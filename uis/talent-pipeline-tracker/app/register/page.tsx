"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { saveToken } from "../lib/auth";

const fields = ["email", "password", "name", "phone", "address"] as const;
type Field = (typeof fields)[number];
type Values = Record<Field, string>;
type ApiError = { loc?: unknown[]; msg?: string; detail?: unknown };
function apiUrl(path: string) {
  const base = process.env.NEXT_PUBLIC_API_URL;
  if (!base) throw new Error("Falta configurar NEXT_PUBLIC_API_URL.");
  return `${base.replace(/\/$/, "")}${path}`;
}

export default function RegisterPage() {
  const router = useRouter();
  const [values, setValues] = useState<Values>({ email: "", password: "", name: "", phone: "", address: "" });
  const [errors, setErrors] = useState<Partial<Record<Field, string>>>({});
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);
  function update(field: Field, value: string) { setValues((current) => ({ ...current, [field]: value })); }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setErrors({}); setFormError(""); setBusy(true);
    try {
      const userResponse = await fetch(apiUrl("/users"), {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: values.email, password: values.password, name: values.name || null, phone: values.phone || null, address: values.address || null }),
      });
      if (!userResponse.ok) {
        const payload = await userResponse.json().catch(() => null);
        const detail = payload?.detail;
        if (Array.isArray(detail)) {
          const mapped: Partial<Record<Field, string>> = {};
          for (const item of detail as ApiError[]) {
            const field = item.loc?.at(-1);
            if (fields.includes(field as Field)) mapped[field as Field] = item.msg ?? "Valor no válido.";
          }
          setErrors(mapped);
          if (!Object.keys(mapped).length) setFormError("Revisa los datos: no se pudo crear la cuenta.");
        } else if (userResponse.status === 409) setErrors({ email: "Ya existe una cuenta con este email." });
        else setFormError(typeof detail === "string" ? detail : "No se pudo crear la cuenta. Revisa los datos e inténtalo de nuevo.");
        return;
      }
      const loginResponse = await fetch(apiUrl("/auth/login"), {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: values.email, password: values.password }),
      });
      const token = await loginResponse.json().catch(() => null);
      if (!loginResponse.ok || typeof token?.access_token !== "string") throw new Error("La cuenta se creó, pero no se pudo iniciar sesión. Intenta acceder desde el formulario de login.");
      saveToken(token.access_token); router.replace("/");
    } catch (reason) { setFormError(reason instanceof Error ? reason.message : "No se pudo conectar con el servidor."); }
    finally { setBusy(false); }
  }

  return <main className="mx-auto w-full max-w-xl px-6 py-12"><h1 className="mb-6 text-3xl font-semibold">Crear cuenta</h1>
    <form onSubmit={submit} className="space-y-4">
      <label className="block">Email<input className="mt-1 w-full rounded border p-2" type="email" autoComplete="email" required value={values.email} onChange={(e) => update("email", e.target.value)} />{errors.email && <span className="text-sm text-red-700">{errors.email}</span>}</label>
      <label className="block">Contraseña (mínimo 8 caracteres)<input className="mt-1 w-full rounded border p-2" type="password" autoComplete="new-password" minLength={8} required value={values.password} onChange={(e) => update("password", e.target.value)} />{errors.password && <span className="text-sm text-red-700">{errors.password}</span>}</label>
      <label className="block">Nombre (opcional)<input className="mt-1 w-full rounded border p-2" value={values.name} onChange={(e) => update("name", e.target.value)} />{errors.name && <span className="text-sm text-red-700">{errors.name}</span>}</label>
      <label className="block">Teléfono (opcional)<input className="mt-1 w-full rounded border p-2" type="tel" value={values.phone} onChange={(e) => update("phone", e.target.value)} />{errors.phone && <span className="text-sm text-red-700">{errors.phone}</span>}</label>
      <label className="block">Dirección (opcional)<textarea className="mt-1 w-full rounded border p-2" value={values.address} onChange={(e) => update("address", e.target.value)} />{errors.address && <span className="text-sm text-red-700">{errors.address}</span>}</label>
      {formError && <p role="alert" className="text-red-700">{formError}</p>}
      <button className="w-full rounded bg-blue-700 p-2 text-white disabled:opacity-60" disabled={busy}>{busy ? "Creando cuenta…" : "Registrarme"}</button>
    </form><p className="mt-5">¿Ya tienes cuenta? <Link className="underline" href="/login">Inicia sesión</Link></p>
  </main>;
}
