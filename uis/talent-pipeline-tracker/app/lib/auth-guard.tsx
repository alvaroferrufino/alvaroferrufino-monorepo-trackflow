"use client";

import { useEffect, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { getToken, removeToken } from "./auth";

type AuthGuardProps = { children: ReactNode };

/** Client-side gate for views that require a signed-in user. */
export default function AuthGuard({ children }: AuthGuardProps) {
  const router = useRouter();
  const [checked, setChecked] = useState(false);
  const [authorized, setAuthorized] = useState(false);

  useEffect(() => {
    const token = getToken();
    if (!token || !hasValidTokenShape(token)) {
      removeToken();
      router.replace("/login?next=" + encodeURIComponent(window.location.pathname));
      const frame = window.requestAnimationFrame(() => setChecked(true));
      return () => window.cancelAnimationFrame(frame);
    }
    const frame = window.requestAnimationFrame(() => {
      setAuthorized(true);
      setChecked(true);
    });
    return () => window.cancelAnimationFrame(frame);
  }, [router]);

  if (!checked || !authorized) return <p role="status">Comprobando sesión...</p>;
  return children;
}

/** Reject malformed/non-JWT tokens locally; the API remains authoritative for expiry/signature. */
function hasValidTokenShape(token: string): boolean {
  const parts = token.split(".");
  if (parts.length !== 3 || parts.some((part) => !part)) return false;

  try {
    const normalizedPayload = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const payload = JSON.parse(window.atob(normalizedPayload)) as { exp?: unknown };
    return typeof payload.exp !== "number" || payload.exp * 1000 > Date.now();
  } catch {
    return false;
  }
}
