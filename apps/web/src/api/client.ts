/**
 * Cliente mínimo de la API real (Sprint 3): timeout con AbortController y
 * guardas de runtime ligeras sobre el contrato OpenAPI. Ante cualquier
 * respuesta inesperada lanza error: la UI muestra un fallo honesto en vez
 * de pintar datos inventados.
 *
 * Errores diferenciados (diagnóstico Sprint 7): `ApiUnavailableError`
 * cuando el backend responde 503 con su propio `pet_text` (proveedor de IA
 * no disponible — NO es un fallo de conexión), `ApiTimeoutError` cuando el
 * cliente aborta por timeout, y `Error` genérico para el resto.
 */
import type {
  AskRequest,
  AskResponse,
  HealthResponse,
  PetState,
  TeachRequest,
  TeachResponse,
} from "./types.js";

// 35 s: por encima del timeout de IA del backend, para no abortar respuestas
// lentas pero legítimas del proveedor (diagnóstico Sprint 7). Ojo: el defecto
// del backend es 20 s (AI_TIMEOUT_MS en settings/.env.example); la demo local
// verificada usó 30 s solo vía .env local. 35 s cubre ambos casos. Formalizar
// el defecto del repo (20 s vs 30 s) es decisión pendiente documentada en
// docs/provider-verification.md §5 — este cliente no la cambia.
export const TIMEOUT_MS = 35_000;

export class ApiUnavailableError extends Error {
  readonly serverMessage: string;

  constructor(serverMessage: string) {
    super(serverMessage);
    this.name = "ApiUnavailableError";
    this.serverMessage = serverMessage;
  }
}

export class ApiTimeoutError extends Error {
  constructor() {
    super("timeout");
    this.name = "ApiTimeoutError";
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

async function requestJson(
  apiUrl: string,
  path: string,
  init?: RequestInit,
  timeoutMs: number = TIMEOUT_MS,
): Promise<unknown> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  let response: Response;
  try {
    response = await fetch(`${apiUrl}${path}`, {
      ...init,
      signal: controller.signal,
    });
  } catch (error) {
    if (controller.signal.aborted) {
      throw new ApiTimeoutError();
    }
    throw error;
  } finally {
    clearTimeout(timer);
  }
  const payload: unknown = await response.json().catch(() => null);
  if (response.status === 503 && isRecord(payload)) {
    const petText = payload["pet_text"];
    if (typeof petText === "string" && petText.trim()) {
      throw new ApiUnavailableError(petText);
    }
  }
  if (!response.ok || !isRecord(payload)) {
    throw new Error(`Respuesta no válida (${response.status})`);
  }
  return payload;
}

export async function fetchHealth(apiUrl: string): Promise<HealthResponse> {
  return (await requestJson(apiUrl, "/health")) as HealthResponse;
}

export async function fetchPet(apiUrl: string): Promise<PetState> {
  return (await requestJson(apiUrl, "/api/pet")) as PetState;
}

export async function askPet(
  apiUrl: string,
  body: AskRequest,
  timeoutMs: number = TIMEOUT_MS,
): Promise<AskResponse> {
  const payload = await requestJson(
    apiUrl,
    "/api/ask",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
    timeoutMs,
  );
  const status = (payload as Record<string, unknown>)["status"];
  if (
    status !== "known" &&
    status !== "disputed" &&
    status !== "unknown" &&
    status !== "ambiguous"
  ) {
    throw new Error("Respuesta de /api/ask sin estado válido");
  }
  return payload as unknown as AskResponse;
}

export async function teachPet(
  apiUrl: string,
  body: TeachRequest,
  timeoutMs: number = TIMEOUT_MS,
): Promise<TeachResponse> {
  const payload = await requestJson(
    apiUrl,
    "/api/interactions/teach",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
    timeoutMs,
  );
  const outcome = (payload as Record<string, unknown>)["outcome"];
  if (
    outcome !== "accepted" &&
    outcome !== "duplicate" &&
    outcome !== "disputed" &&
    outcome !== "pending_review" &&
    outcome !== "rejected"
  ) {
    throw new Error("Respuesta de /teach sin resultado válido");
  }
  return payload as unknown as TeachResponse;
}

/**
 * Referencia de sesión opaca y provisional (sin identidad ni cuentas):
 * solo la usa el backend para idempotencia de reintentos del mismo envío.
 */
export function getSessionRef(): string {
  try {
    const existing = window.localStorage.getItem("worldpet-session-ref");
    if (existing) return existing;
    const created =
      typeof window.crypto?.randomUUID === "function"
        ? window.crypto.randomUUID()
        : `s-${Date.now()}-${Math.random()}`;
    window.localStorage.setItem("worldpet-session-ref", created);
    return created;
  } catch {
    return "sin-sesion";
  }
}
