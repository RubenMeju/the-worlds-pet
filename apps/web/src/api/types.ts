/**
 * Tipos del contrato de la API: derivados SIEMPRE de `schema.d.ts`
 * (generado desde OpenAPI con `pnpm api:schema`). AUD-07: no mantener
 * interfaces manuales paralelas que puedan derivar del contrato real.
 */
import type { components } from "./schema.js";

export type HealthResponse = components["schemas"]["Health"];
export type Personality = components["schemas"]["Personality"];
export type PetState = components["schemas"]["PetState"];
export type CareResponse = components["schemas"]["CareResponse"];
export type PetHistoryEntry = components["schemas"]["PetHistoryEntry"];
export type ConceptListResponse = components["schemas"]["ConceptList"];
export type AskRequest = components["schemas"]["AskRequest"];
export type AskResponse = components["schemas"]["AskResponse"];
export type TrialAskResponse = components["schemas"]["TrialAskResponse"];
export type TeachRequest = components["schemas"]["TeachRequest"];
export type TeachResponse = components["schemas"]["TeachResponse"];
export type MeResponse = components["schemas"]["Me"];
export type MeUpdateRequest = components["schemas"]["PatchedMeUpdate"];
export type DetailResponse = components["schemas"]["Detail"];
export type RegisterRequest = components["schemas"]["Register"];
export type LoginRequest = components["schemas"]["Login"];
export type EmailOnlyRequest = components["schemas"]["EmailOnly"];
export type TokenRequest = components["schemas"]["Token"];
export type ResetConfirmRequest = components["schemas"]["ResetConfirm"];
export type ConversationResponse = components["schemas"]["Conversation"];
export type ConversationCreateRequest = components["schemas"]["ConversationCreate"];
export type ConversationTitleRequest = components["schemas"]["PatchedConversationTitle"];
export type MessageResponse = components["schemas"]["MessageOut"];
export type SendMessageRequest = components["schemas"]["SendMessageRequest"];
export type SendMessageResponse = components["schemas"]["SendMessageResponse"];
export type UserMemoryResponse = components["schemas"]["UserMemory"];
export type DeleteAccountRequest = components["schemas"]["DeleteAccount"];
export type VoiceTranscribeResponse = components["schemas"]["VoiceTranscribeResponse"];
export type VoiceSynthesizeRequest = components["schemas"]["VoiceSynthesizeRequest"];

/** Estrella del cielo colectivo (Sprint 5): un concepto accepted. */
export type ConstellationStar = components["schemas"]["ConstellationStar"];

/** Cuerpo de GET /api/constellation (cacheado 5 min por lang+limit). */
export type ConstellationResponse = components["schemas"]["Constellation"];
