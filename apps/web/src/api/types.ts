/**
 * Tipos del contrato de la API REST (Django/DRF).
 * Deben mantenerse alineados con los serializers del backend;
 * `pnpm --filter @worldspet/web run generate:api` regenera el esquema OpenAPI
 * en `schema.d.ts` cuando el backend está en marcha (PROJECT_SPEC.md §17 P-14).
 */

export interface HealthResponse {
  status: string;
  database: "ok" | "error";
  ai_provider: string;
}

export interface Personality {
  curiosity: number;
  sociability: number;
  humor: number;
  courage: number;
  affection: number;
  patience: number;
  version: number;
}

export interface PetState {
  name: string;
  birth_date: string;
  current_mood: string;
  energy: number;
  personality: Personality;
}
