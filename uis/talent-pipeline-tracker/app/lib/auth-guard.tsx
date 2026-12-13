"use client";

import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { getToken, removeToken } from "./auth";

type AuthGuardProps = { children: ReactNode };

/** Client-side gate for views that require a signed-in user. */
export default function AuthGuard({ children }: AuthGuardProps) {
  const [checked, setChecked] = useState(false);
  const [authorized, setAuthorized] = useState(false);

  useEffect(() => {
    let token: string | null = null;
    try {
      token = getToken();
    } catch {
      // Storage may be unavailable (for example, browser privacy settings).
    }
    if (!token || !hasValidTokenShape(token)) {
      try { removeToken(); } catch { /* Continue to login even if storage is unavailable. */ }
      const next = encodeURIComponent(window.location.pathname + window.location.search);
      window.location.replace(`/login?next=${next}`);
      return;
    }
    const frame = window.requestAnimationFrame(() => {
      setAuthorized(true);
      setChecked(true);
    });
    return () => window.cancelAnimationFrame(frame);
  }, []);

  if (!checked || !authorized) return <main role="status" className="mx-auto w-full max-w-md px-6 py-16">Comprobando sesión… <Link className="underline" href="/login">Ir al inicio de sesión</Link></main>;
  return children;
}

/** Reject malformed/non-JWT tokens locally; the API remains authoritative for expiry/signature. */
function hasValidTokenShape(token: string): boolean {
  const parts = token.split(".");
  if (parts.length !== 3 || parts.some((part) => !part)) return false;

  try {
    const normalizedPayload = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const payload = JSON.parse(window.atob(normalizedPayload)) as { exp?: unknown };
    return typeof payload.exp === "number" && payload.exp * 1000 > Date.now();
  } catch {
    return false;
  }
}
