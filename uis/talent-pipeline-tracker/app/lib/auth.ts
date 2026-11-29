"use client";

import { useRouter } from "next/navigation";

const TOKEN_KEY = "trackflow_access_token";

export function saveToken(token: string): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function removeToken(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(TOKEN_KEY);
}

/** Fetch helper for authenticated API calls. */
export async function protectedApiFetch(
  input: string | URL,
  init: RequestInit = {},
): Promise<Response> {
  const token = getToken();
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(input, { ...init, headers });
  if (response.status === 401) {
    removeToken();
    redirectToLogin();
  }
  return response;
}

/** React hook exposing logout with App Router navigation. */
export function useLogout(): () => void {
  const router = useRouter();
  return () => {
    removeToken();
    router.replace("/login");
  };
}

/** Non-hook logout for event handlers outside React components. */
export function logout(): void {
  removeToken();
  redirectToLogin();
}

function redirectToLogin(): void {
  if (typeof window === "undefined" || window.location.pathname === "/login") return;
  // The shared fetch helper is not a React component, so it cannot use useRouter.
  window.location.replace("/login");
}
