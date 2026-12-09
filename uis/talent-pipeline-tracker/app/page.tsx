"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { getLabel, getStageLabel, getStageValue, STAGE_LABELS, STATUS_LABELS } from "./lib/labels";
import { Plus } from "lucide-react";
import AuthGuard from "./lib/auth-guard";
import { apiUrl, protectedApiFetch } from "./lib/auth";

// Form is opened only on explicit user action; defer its client bundle until then.
const CandidateForm = dynamic(() => import("@/components/forms/candidate-form"), {
  loading: () => <p role="status" className="py-4 text-zinc-600">Cargando formulario...</p>,
});

interface Application {
  id: string;
  full_name: string;
  email: string;
  position: string;
  status: string;
  stage: string;
}

type LoadState =
  | { key: string; status: "success"; data: Application[] }
  | { key: string; status: "error"; message: string }
  | null;

function isApplication(value: unknown): value is Application {
  return (
    typeof value === "object" &&
    value !== null &&
    ["id", "full_name", "email", "position", "status", "stage"].every(
      (field) => field in value && typeof value[field as keyof typeof value] === "string",
    )
  );
}

function Loading() {
  return <p role="status" className="py-10 text-zinc-600">Cargando candidaturas...</p>;
}

function ApplicationList() {
  const searchParams = useSearchParams();
  const pathname = usePathname();
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [retry, setRetry] = useState(0);
  const [result, setResult] = useState<LoadState>(null);
  const [creating, setCreating] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");
  const statusParam = searchParams.get("status") ?? "";
  const stageParam = searchParams.get("stage") ?? "";
  const status = Object.hasOwn(STATUS_LABELS, statusParam) ? statusParam : "";
  const stage = Object.hasOwn(STAGE_LABELS, stageParam) ? stageParam : "";
  const requestKey = JSON.stringify([status, stage, retry]);
  const currentResult = result?.key === requestKey ? result : null;

  useEffect(() => {
    const controller = new AbortController();

    async function loadApplications() {
      try {
        const data: Application[] = [];
        let page = 1;
        let total = 0;

        do {
          const url = new URL(apiUrl("/records"), window.location.origin);
          url.searchParams.set("page", String(page));
          url.searchParams.set("limit", "100");
          if (status) url.searchParams.set("status", status);
          if (stage && stage !== "completed") url.searchParams.set("stage", stage);

          const response = await protectedApiFetch(url, { signal: controller.signal });
          if (!response.ok) {
            throw new Error(`La petición falló (HTTP ${response.status}).`);
          }

          const payload = await response.json();
          if (
            !payload ||
            !Array.isArray(payload.data) ||
            !payload.data.every(isApplication) ||
            !Number.isInteger(payload.total) ||
            payload.total < 0 ||
            (payload.data.length === 0 && data.length < payload.total)
          ) {
            throw new Error("La API devolvió una respuesta no válida.");
          }

          data.push(...payload.data);
          total = payload.total;
          page += 1;
        } while (data.length < total);

        if (!controller.signal.aborted) {
          setResult({ key: requestKey, status: "success", data });
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          setResult({
            key: requestKey,
            status: "error",
            message: error instanceof Error ? error.message : "Error de conexión.",
          });
        }
      }
    }

    void loadApplications();
    return () => controller.abort();
  }, [status, stage, requestKey]);

  function updateFilter(name: "status" | "stage", value: string) {
    const params = new URLSearchParams(searchParams.toString());
    if (value) {
      params.set(name, value);
    } else {
      params.delete(name);
    }
    params.delete("page");
    const query = params.toString();
    router.replace(`${pathname}${query ? `?${query}` : ""}${window.location.hash}`, {
      scroll: false,
    });
  }

  const query = search.trim().toLocaleLowerCase("es");
  const applications = useMemo(() => currentResult?.status === "success"
    ? currentResult.data.filter((application) =>
        (!stage || getStageValue(application) === stage) && (
          application.full_name.toLocaleLowerCase("es").includes(query) ||
          application.email.toLocaleLowerCase("es").includes(query)
        ),
      )
    : [], [currentResult, stage, query]);
  const inputClass = "min-h-11 w-full rounded-md border border-zinc-300 bg-white px-3 text-sm text-zinc-900 focus:outline-2 focus:outline-offset-2 focus:outline-emerald-700";

  return (
    <>
      <div className="mb-5 flex justify-end">
        <button type="button" disabled={creating} onClick={() => { setSuccessMessage(""); setCreating(true); }} className="inline-flex min-h-11 items-center gap-2 rounded-md bg-emerald-700 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-800 disabled:opacity-60">
          <Plus size={18} aria-hidden="true" /> Nueva candidatura
        </button>
      </div>
      {successMessage && <p role="status" className="mb-5 border-l-4 border-emerald-600 bg-emerald-50 p-3 text-sm text-emerald-900">{successMessage}</p>}
      {creating && (
        <div className="mb-6">
          <CandidateForm
            onCancel={() => setCreating(false)}
            onSuccess={() => {
              setCreating(false);
              setSuccessMessage("Candidatura registrada con éxito.");
              setRetry((value) => value + 1);
            }}
          />
        </div>
      )}
      <div className="grid gap-4 border-y border-zinc-200 py-5 sm:grid-cols-2 lg:grid-cols-[2fr_1fr_1fr]">
        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium">
          Buscar por nombre o email
          <input
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Nombre o email"
            className={inputClass}
          />
        </label>
        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium">
          Estado
          <select value={status} onChange={(event) => updateFilter("status", event.target.value)} className={inputClass}>
            <option value="">Todos los estados</option>
            {Object.entries(STATUS_LABELS).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </label>
        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium">
          Etapa
          <select value={stage} onChange={(event) => updateFilter("stage", event.target.value)} className={inputClass}>
            <option value="">Todas las etapas</option>
            {Object.entries(STAGE_LABELS).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </label>
      </div>

      <section aria-label="Listado de candidaturas" aria-busy={!currentResult}>
        {!currentResult ? (
          <Loading />
        ) : currentResult.status === "error" ? (
          <div className="border-l-4 border-red-600 bg-red-50 p-5 text-red-900">
            <div role="alert">
              <p className="font-semibold">No se pudieron cargar las candidaturas.</p>
              <p className="mt-1 text-sm">{currentResult.message}</p>
            </div>
            <button type="button" onClick={() => setRetry((value) => value + 1)} className="mt-4 rounded-md border border-red-700 px-4 py-2 text-sm font-medium hover:bg-red-100">
              Reintentar
            </button>
          </div>
        ) : (
          <>
            <p role="status" className="py-4 text-sm text-zinc-600">
              {applications.length} {applications.length === 1 ? "candidatura" : "candidaturas"}
            </p>
            {applications.length === 0 ? (
              <p className="py-8 text-zinc-600">No hay candidaturas que coincidan con la búsqueda y los filtros.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-y border-zinc-200 bg-zinc-50 text-zinc-600">
                    <tr>
                      <th scope="col" className="px-4 py-3 font-medium">Candidatura</th>
                      <th scope="col" className="px-4 py-3 font-medium">Puesto</th>
                      <th scope="col" className="px-4 py-3 font-medium">Estado</th>
                      <th scope="col" className="px-4 py-3 font-medium">Etapa</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-200">
                    {applications.map((application) => (
                      <tr key={application.id} className="hover:bg-zinc-50">
                        <th scope="row" className="max-w-xs break-words px-4 py-4 font-normal">
                          <Link
                            href={`/candidates/${encodeURIComponent(application.id)}`}
                            className="font-semibold text-emerald-800 hover:underline focus:outline-2 focus:outline-offset-2 focus:outline-emerald-700"
                          >
                            {application.full_name}
                          </Link>
                          <span className="mt-1 block text-zinc-600">{application.email}</span>
                        </th>
                        <td className="max-w-xs break-words px-4 py-4">{application.position}</td>
                        <td className="px-4 py-4">{getLabel(STATUS_LABELS, application.status, "Estado desconocido")}</td>
                        <td className="px-4 py-4">{getStageLabel(application)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </section>
    </>
  );
}

export default function Home() {
  return (
    <AuthGuard>
    <main lang="es" className="min-h-screen w-full bg-white px-4 py-8 font-sans text-zinc-900 sm:px-8">
      <div className="mx-auto max-w-6xl">
        <header className="mb-8 border-l-4 border-emerald-700 pl-4">
          <p className="text-lg font-semibold text-emerald-800">TrackFlow</p>
          <h1 className="mt-1 text-2xl font-semibold">Candidaturas</h1>
          <Link className="mt-2 inline-block text-sm underline" href="/account/profile">Mi perfil</Link>
        </header>
        <Suspense fallback={<Loading />}>
          <ApplicationList />
        </Suspense>
      </div>
    </main>
    </AuthGuard>
  );
}
