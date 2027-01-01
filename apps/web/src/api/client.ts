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
  CareResponse,
  ConstellationResponse,
  ConversationCreateRequest,
  ConversationResponse,
  DetailResponse,
  EmailOnlyRequest,
  HealthResponse,
  LoginRequest,
  MeResponse,
  MeUpdateRequest,
  MessageResponse,
  PetState,
  RegisterRequest,
  ResetConfirmRequest,
  SendMessageRequest,
  SendMessageResponse,
  TokenRequest,
  TrialAskResponse,
  UserMemoryResponse,
  VoiceTranscribeResponse,
} from "./types.js";

// 35 s para peticiones generales. Los mensajes de conversación (ask/teach)
// usan MESSAGE_TIMEOUT_MS porque la extracción de IA del backend tiene su
// propio timeout de 60 s (AI_EXTRACTION_TIMEOUT_MS) y el cliente no debe
// abortar antes de que el servidor termine.
export const TIMEOUT_MS = 35_000;
export const MESSAGE_TIMEOUT_MS = 75_000;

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

/** Error HTTP con status/payload para que la UI mapee mensajes localizados
 * sin mostrar jamás el `detail` crudo del servidor ni tokens. */
export class ApiRequestError extends Error {
  readonly status: number;
  readonly payload: unknown;
  constructor(status: number, payload: unknown) {
    super(`Respuesta no válida (${status})`);
    this.name = "ApiRequestError";
    this.status = status;
    this.payload = payload;
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/** Error tipado de la voz autogestionada: `code` es el del contrato
 * (`voice_busy`, `voice_unavailable`, `voice_timeout`, …). La UI lo mapea
 * a textos localizados sin mostrar jamás el payload crudo. */
export class VoiceApiError extends Error {
  readonly code: string;
  readonly status: number;
  constructor(code: string, status: number) {
    super(code);
    this.name = "VoiceApiError";
    this.code = code;
    this.status = status;
  }
}

function voiceErrorFrom(error: unknown, fallbackStatus: number): VoiceApiError {
  if (error instanceof VoiceApiError) return error;
  if (error instanceof ApiTimeoutError) {
    return new VoiceApiError("voice_timeout", fallbackStatus);
  }
  if (error instanceof ApiRequestError && isRecord(error.payload)) {
    const code = error.payload["error"];
    if (typeof code === "string" && code) {
      return new VoiceApiError(code, error.status);
    }
  }
  return new VoiceApiError("voice_unavailable", fallbackStatus);
}

async function requestJson(
  apiUrl: string,
  path: string,
  init?: RequestInit,
  timeoutMs: number = TIMEOUT_MS,
): Promise<unknown> {
  const controller = new AbortController();
  const external = init?.signal;
  const onExternalAbort = () => controller.abort();
  if (external?.aborted) controller.abort();
  else external?.addEventListener("abort", onExternalAbort, { once: true });
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  let response: Response;
  try {
    response = await fetch(`${apiUrl}${path}`, {
      ...init,
      // «include» siempre: la API de auth usa cookie de sesión (ya hay CORS
      // con credenciales solo para orígenes explícitos en el backend).
      credentials: "include",
      signal: controller.signal,
    });
  } catch (error) {
    if (controller.signal.aborted) {
      if (external?.aborted) {
        throw new DOMException("Aborted", "AbortError");
      }
      throw new ApiTimeoutError();
    }
    throw error;
  } finally {
    clearTimeout(timer);
    external?.removeEventListener("abort", onExternalAbort);
  }
  const payload: unknown = await response.json().catch(() => null);
  if (response.status === 503 && isRecord(payload)) {
    const petText = payload["pet_text"];
    if (typeof petText === "string" && petText.trim()) {
      throw new ApiUnavailableError(petText);
    }
  }
  if (response.status === 204) return {};
  if (!response.ok) {
    throw new ApiRequestError(response.status, payload);
  }
  if (!isRecord(payload)) {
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

/** Prueba limitada sin cuenta (v0.7): no guarda la pregunta ni crea recuerdos. */
export async function askTrial(
  apiUrl: string,
  body: AskRequest,
): Promise<TrialAskResponse> {
  return (await requestJson(apiUrl, "/api/trial/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })) as TrialAskResponse;
}

export async function carePet(
  apiUrl: string,
  action: "feed" | "pet" | "play",
  language: string = "es",
): Promise<CareResponse> {
  return authPost<CareResponse>(apiUrl, `/api/care/${action}`, { language });
}

/** Token CSRF de la cookie (no httpOnly) para el double-submit. */
export function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  for (const part of document.cookie.split(";")) {
    const [name, ...rest] = part.trim().split("=");
    if (name === "csrftoken") return rest.join("=");
  }
  return null;
}

export async function fetchCsrfToken(apiUrl: string): Promise<string> {
  const payload = (await requestJson(apiUrl, "/api/auth/csrf")) as Record<
    string,
    unknown
  >;
  const token = payload["csrf_token"];
  if (typeof token !== "string" || !token) {
    throw new Error("Respuesta de /api/auth/csrf sin token");
  }
  return token;
}

/** Perfil propio; lanza si no hay sesión (403) o falla la red. */
export async function fetchMe(apiUrl: string): Promise<MeResponse> {
  return (await requestJson(apiUrl, "/api/auth/me")) as MeResponse;
}

export async function ensureCsrfToken(apiUrl: string): Promise<string> {
  return getCsrfToken() ?? (await fetchCsrfToken(apiUrl));
}

async function authPost<T>(
  apiUrl: string,
  path: string,
  body: unknown,
  timeoutMs: number = TIMEOUT_MS,
): Promise<T> {
  const token = await ensureCsrfToken(apiUrl);
  return (await requestJson(
    apiUrl,
    path,
    {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": token },
      body: JSON.stringify(body),
    },
    timeoutMs,
  )) as T;
}

export async function updateMe(
  apiUrl: string,
  patch: MeUpdateRequest,
): Promise<MeResponse> {
  const token = await ensureCsrfToken(apiUrl);
  return (await requestJson(apiUrl, "/api/auth/me", {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": token,
    },
    body: JSON.stringify(patch),
  })) as MeResponse;
}

export async function registerAccount(
  apiUrl: string,
  body: RegisterRequest,
): Promise<DetailResponse> {
  return authPost<DetailResponse>(apiUrl, "/api/auth/register", body);
}

export async function loginAccount(
  apiUrl: string,
  body: LoginRequest,
): Promise<MeResponse> {
  return authPost<MeResponse>(apiUrl, "/api/auth/login", body);
}

export async function logoutAccount(apiUrl: string): Promise<void> {
  await authPost(apiUrl, "/api/auth/logout", {});
}

export async function changePassword(
  apiUrl: string,
  currentPassword: string,
  newPassword: string,
): Promise<void> {
  await authPost(apiUrl, "/api/auth/change-password", {
    current_password: currentPassword,
    new_password: newPassword,
  });
}

export async function deleteAccount(apiUrl: string, password: string): Promise<void> {
  await authPost(apiUrl, "/api/auth/delete-account", { password });
}

export async function listMyMemories(apiUrl: string): Promise<UserMemoryResponse[]> {
  return (await requestJson(apiUrl, "/api/me/memories")) as UserMemoryResponse[];
}

export async function deleteMyMemory(apiUrl: string, memoryId: string): Promise<void> {
  const token = await ensureCsrfToken(apiUrl);
  await requestJson(apiUrl, `/api/me/memories/${memoryId}`, {
    method: "DELETE",
    headers: { "X-CSRFToken": token },
  });
}

export async function resendVerification(
  apiUrl: string,
  email: string,
): Promise<DetailResponse> {
  const body: EmailOnlyRequest = { email };
  return authPost<DetailResponse>(apiUrl, "/api/auth/verify/resend", body);
}

export async function confirmVerification(
  apiUrl: string,
  token: string,
): Promise<DetailResponse> {
  const body: TokenRequest = { token };
  return authPost<DetailResponse>(apiUrl, "/api/auth/verify/confirm", body);
}

export async function requestPasswordReset(
  apiUrl: string,
  email: string,
): Promise<DetailResponse> {
  const body: EmailOnlyRequest = { email };
  return authPost<DetailResponse>(
    apiUrl,
    "/api/auth/password-reset/request",
    body,
  );
}

export async function confirmPasswordReset(
  apiUrl: string,
  body: ResetConfirmRequest,
): Promise<DetailResponse> {
  return authPost<DetailResponse>(
    apiUrl,
    "/api/auth/password-reset/confirm",
    body,
  );
}

export async function listConversations(
  apiUrl: string,
  limit = 50,
  offset = 0,
): Promise<ConversationResponse[]> {
  return (await requestJson(
    apiUrl,
    `/api/conversations?limit=${limit}&offset=${offset}`,
  )) as ConversationResponse[];
}

/** Cielo de la memoria colectiva (Sprint 5): conceptos accepted como
 *  estrellas, con el término en el idioma del visitante. */
export async function listConstellation(
  apiUrl: string,
  lang?: string,
  limit = 300,
): Promise<ConstellationResponse> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (lang) params.set("lang", lang);
  return (await requestJson(
    apiUrl,
    `/api/constellation?${params.toString()}`,
  )) as ConstellationResponse;
}

/** Micrófono → texto (S5): multipart con CSRF; el audio no se guarda en
 * ningún sitio y la transcripción se devuelve para editarla antes de enviar. */
export async function transcribeAudio(
  apiUrl: string,
  audio: Blob,
  language: string,
  signal?: AbortSignal,
): Promise<VoiceTranscribeResponse> {
  const token = await ensureCsrfToken(apiUrl);
  const form = new FormData();
  form.append("audio", audio, "voice.webm");
  form.append("language", language);
  try {
    const payload = await requestJson(
      apiUrl,
      "/api/voice/transcribe",
      {
        method: "POST",
        headers: { "X-CSRFToken": token },
        body: form,
        signal,
      },
      45_000,
    );
    if (!isRecord(payload) || typeof payload["text"] !== "string") {
      throw new VoiceApiError("voice_unavailable", 502);
    }
    return {
      text: payload["text"],
      language: typeof payload["language"] === "string" ? payload["language"] : language,
    };
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw voiceErrorFrom(error, 503);
  }
}

/** Texto → WAV efímero (S6): bien blob válido o VoiceApiError tipado. */
export async function synthesizeSpeech(
  apiUrl: string,
  text: string,
  language: string,
  signal?: AbortSignal,
  preset?: string | null,
): Promise<Blob> {
  const token = await ensureCsrfToken(apiUrl);
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 20_000);
  const onAbort = () => controller.abort();
  signal?.addEventListener("abort", onAbort, { once: true });
  try {
    const body = preset ? { text, language, preset } : { text, language };
    const response = await fetch(`${apiUrl}/api/voice/synthesize`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", "X-CSRFToken": token },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
    if (!response.ok) {
      const payload: unknown = await response.json().catch(() => null);
      throw voiceErrorFrom(
        new ApiRequestError(response.status, payload),
        response.status,
      );
    }
    return await response.blob();
  } catch (error) {
    if (error instanceof VoiceApiError) throw error;
    if (controller.signal.aborted && !signal?.aborted) {
      throw new VoiceApiError("voice_timeout", 503);
    }
    throw voiceErrorFrom(error, 503);
  } finally {
    clearTimeout(timeout);
    signal?.removeEventListener("abort", onAbort);
  }
}

export async function createConversation(
  apiUrl: string,
  body: ConversationCreateRequest = {},
): Promise<ConversationResponse> {
  return authPost<ConversationResponse>(apiUrl, "/api/conversations", body);
}

export async function listMessages(
  apiUrl: string,
  conversationId: string,
  limit = 100,
  offset = 0,
): Promise<MessageResponse[]> {
  return (await requestJson(
    apiUrl,
    `/api/conversations/${conversationId}/messages?limit=${limit}&offset=${offset}`,
  )) as MessageResponse[];
}

export async function sendMessage(
  apiUrl: string,
  conversationId: string,
  body: SendMessageRequest,
  timeoutMs: number = MESSAGE_TIMEOUT_MS,
): Promise<SendMessageResponse> {
  return authPost<SendMessageResponse>(
    apiUrl,
    `/api/conversations/${conversationId}/messages`,
    body,
    timeoutMs,
  );
}

export async function updateConversationTitle(
  apiUrl: string,
  conversationId: string,
  title: string,
): Promise<ConversationResponse> {
  const token = await ensureCsrfToken(apiUrl);
  return (await requestJson(apiUrl, `/api/conversations/${conversationId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", "X-CSRFToken": token },
    body: JSON.stringify({ title }),
  })) as ConversationResponse;
}

export async function archiveConversation(
  apiUrl: string,
  conversationId: string,
): Promise<ConversationResponse> {
  return authPost<ConversationResponse>(
    apiUrl,
    `/api/conversations/${conversationId}/archive`,
    {},
  );
}

export async function deleteConversation(
  apiUrl: string,
  conversationId: string,
): Promise<void> {
  const token = await ensureCsrfToken(apiUrl);
  await requestJson(apiUrl, `/api/conversations/${conversationId}`, {
    method: "DELETE",
    headers: { "X-CSRFToken": token },
  });
}
