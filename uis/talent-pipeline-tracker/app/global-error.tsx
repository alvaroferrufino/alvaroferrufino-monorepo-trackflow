"use client";

import type { ReactNode } from "react";

/** Minimal root-level error UI; deliberately avoids navigation and context hooks. */
export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html lang="es">
      <body>
        <main role="alert" className="mx-auto max-w-xl p-8 font-sans">
          <h1 className="text-2xl font-semibold">No se pudo cargar TrackFlow</h1>
          <p className="mt-3">Se produjo un error inesperado. Vuelve a intentarlo.</p>
          {error.digest && <p className="mt-2 text-sm">Referencia: {error.digest}</p>}
          <button type="button" onClick={() => reset()} className="mt-5 rounded bg-blue-700 px-4 py-2 text-white">
            Reintentar
          </button>
        </main>
      </body>
    </html>
  );
}
