/**
 * Preparación i18n de la Fase 1 (PROJECT_SPEC.md §6.2, §14, P-11).
 * Sin librería externa todavía: diccionarios por locale con fallback a español.
 * Las traducciones del resto de idiomas objetivo (§7) se añaden progresivamente.
 */
export const locales = {
  es: {
    title: "THE WORLD'S PET",
    subtitle: "Una mascota para todo el mundo, construida por la comunidad.",
    placeholderNote: "Representación provisional — la mascota 3D llega en la Fase 3.",
    backend: "Backend",
    database: "Base de datos",
    aiProvider: "Proveedor de IA",
    loading: "Conectando con el backend…",
    error: "No se pudo contactar con el backend. Revisa que la API esté en marcha (ver README).",
    personality: "Personalidad (semilla provisional)",
    mood: "Estado",
    energy: "Energía",
    curiosity: "Curiosidad",
    sociability: "Sociabilidad",
    humor: "Humor",
    courage: "Valentía",
    affection: "Afectividad",
    patience: "Paciencia",
    ok: "OK",
    errorShort: "Error",
  },
  en: {
    title: "THE WORLD'S PET",
    subtitle: "One pet for the whole world, built by the community.",
    placeholderNote: "Temporary stand-in — the 3D pet arrives in Phase 3.",
    backend: "Backend",
    database: "Database",
    aiProvider: "AI provider",
    loading: "Connecting to the backend…",
    error: "Could not reach the backend. Check the API is running (see README).",
    personality: "Personality (provisional seed)",
    mood: "Mood",
    energy: "Energy",
    curiosity: "Curiosity",
    sociability: "Sociability",
    humor: "Humor",
    courage: "Courage",
    affection: "Affection",
    patience: "Patience",
    ok: "OK",
    errorShort: "Error",
  },
} as const;

export type Locale = keyof typeof locales;
export type LocaleStrings = (typeof locales)[Locale];

export function detectLocale(): Locale {
  return navigator.language.toLowerCase().startsWith("en") ? "en" : "es";
}
