"use client";

import { useRouter } from "next/navigation";

const TOKEN_STORAGE_KEY = "trackflow_access_token";

/** Public API paths are served through Next's same-origin reverse proxy. */
export function apiUrl(path: string): string {
  return `/api${path.startsWith("/") ? path : `/${path}`}`;
}

/** Store the access token in the browser. */
export function saveToken(token: string): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

/** Read the stored access token, if available. */
export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

/** Remove the stored access token. */
export function removeToken(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(TOKEN_STORAGE_KEY);
}

/** Fetch an authenticated API resource and clear invalid sessions on 401. */
export async function protectedApiFetch(
  input: RequestInfo | URL,
  init: RequestInit = {},
): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getToken();

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(input, { ...init, headers });

  if (response.status === 401 && typeof window !== "undefined") {
    removeToken();
    if (window.location.pathname !== "/login") {
      window.location.replace("/login");
    }
  }

  return response;
}

/** End the local session and return the user to the login page. */
export function logout(): void {
  removeToken();
  if (typeof window !== "undefined") {
    window.location.replace("/login");
  }
}

export function useLogout(): () => void {
  const router = useRouter();
  return () => {
    removeToken();
    router.replace("/login");
  };
}
