"""Memoria de trabajo por conversación (Fase 3).

Estado estructurado y privado de cada conversación para resolver referentes,
retomar el tema y seguir el hilo sin enviar más historial del necesario.
Nunca es conocimiento colectivo ni se mezcla con otra cuenta.
"""

from __future__ import annotations

from typing import Iterable

MAX_ACTIVE_CONCEPTS = 8


def _normalize_entry(entry) -> dict | None:
    if entry is None:
        return None
    if isinstance(entry, dict):
        raw_id = entry.get("id") or entry.get("concept_id")
        term = entry.get("term") or ""
    else:
        raw_id = getattr(entry, "id", entry)
        term = getattr(entry, "canonical_key", "") or ""
    if raw_id is None:
        return None
    entry_id = str(raw_id)
    if not entry_id:
        return None
    return {"id": entry_id, "term": str(term or "")}


def normalize_state(state) -> dict:
    if not isinstance(state, dict):
        return {
            "active_concepts": [],
            "last_intent": None,
            "last_topic": None,
            "assistant_turns": 0,
            "greeted": False,
        }
    active = [
        entry
        for entry in (_normalize_entry(item) for item in state.get("active_concepts", []))
        if entry is not None
    ]
    last_topic = _normalize_entry(state.get("last_topic"))
    try:
        turns = max(0, int(state.get("assistant_turns", 0) or 0))
    except (TypeError, ValueError):
        turns = 0
    return {
        "active_concepts": active[:MAX_ACTIVE_CONCEPTS],
        "last_intent": state.get("last_intent"),
        "last_topic": last_topic or (active[0] if active else None),
        "assistant_turns": turns,
        "greeted": bool(state.get("greeted", False)),
    }


def update_state(
    state,
    *,
    intent: str | None = None,
    concepts: Iterable | None = None,
    assistant_turn: bool = False,
    greeted: bool = False,
) -> dict:
    """Actualiza la memoria de trabajo: conceptos recientes al frente."""
    normalized = normalize_state(state)
    entries = [
        entry
        for entry in (_normalize_entry(item) for item in (concepts or []))
        if entry is not None
    ]
    seen: set[str] = set()
    ordered_new: list[dict] = []
    for entry in entries:
        if entry["id"] in seen:
            continue
        seen.add(entry["id"])
        ordered_new.append(entry)
    existing = normalized["active_concepts"]
    # Conservar términos previos si el nuevo no trae término.
    terms_by_id = {entry["id"]: entry.get("term", "") for entry in existing}
    for entry in ordered_new:
        if not entry.get("term") and terms_by_id.get(entry["id"]):
            entry["term"] = terms_by_id[entry["id"]]
    others = [entry for entry in existing if entry["id"] not in seen]
    active = [*ordered_new, *others][:MAX_ACTIVE_CONCEPTS]
    result = normalize_state(
        {
            "active_concepts": active,
            "last_intent": intent if intent is not None else normalized.get("last_intent"),
            "last_topic": active[0] if active else normalized.get("last_topic"),
            "assistant_turns": normalized.get("assistant_turns", 0)
            + (1 if assistant_turn else 0),
            "greeted": bool(normalized.get("greeted", False) or greeted),
        }
    )
    return result


def active_concept_ids(state) -> list[str]:
    normalized = normalize_state(state)
    return [entry["id"] for entry in normalized["active_concepts"]]


def concept_entries_from_objects(concepts) -> list[dict]:
    entries: list[dict] = []
    for concept in concepts or []:
        if concept is None:
            continue
        entries.append(
            {
                "id": str(getattr(concept, "id", concept)),
                "term": str(getattr(concept, "canonical_key", "") or ""),
            }
        )
    return entries


def concept_entries_from_ids(ids, terms: dict | None = None) -> list[dict]:
    terms = terms or {}
    entries = []
    for concept_id in ids or []:
        if concept_id is None:
            continue
        key = str(concept_id)
        entries.append({"id": key, "term": str(terms.get(key) or terms.get(concept_id) or "")})
    return entries
