/**
 * Tipos del contrato de la API: derivados SIEMPRE de `schema.d.ts`
 * (generado desde OpenAPI con `pnpm api:schema`). AUD-07: no mantener
 * interfaces manuales paralelas que puedan derivar del contrato real.
 */
import type { components } from "./schema.js";

export type HealthResponse = components["schemas"]["Health"];
export type Personality = components["schemas"]["Personality"];
export type PetState = components["schemas"]["PetState"];
export type AskRequest = components["schemas"]["AskRequest"];
export type AskResponse = components["schemas"]["AskResponse"];
export type TeachRequest = components["schemas"]["TeachRequest"];
export type TeachResponse = components["schemas"]["TeachResponse"];
