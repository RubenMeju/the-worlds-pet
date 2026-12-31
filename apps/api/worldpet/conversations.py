"""Historial privado y envío de mensajes (Sprint 5).

La conversación y la memoria colectiva son sistemas distintos:

* **Preguntar**: se recupera de la memoria global y se persiste el par de
  mensajes. Nunca crea conocimiento ni envía el historial al proveedor.
* **Enseñar**: el servicio de aprendizaje escribe la contribución/claims en
  su propia transacción; después se persiste el par privado enlazado a esa
  contribución. Si esa segunda persistencia falla, el registro de operación
  queda en `memory_recorded` con el resultado guardado: el reintento con la
  **misma clave de idempotencia** repara el historial sin repetir la
  extracción ni duplicar conocimiento. No hay atomicidad total entre ambas
  transacciones (la llamada al proveedor va fuera de toda transacción), y
  así queda documentado a propósito.

El propietario se deriva siempre de `request.user`; un UUID ajeno es 404.
"""

import hashlib
import json
import re
from dataclasses import dataclass

from django.db import transaction
from django.shortcuts import get_object_or_404

from . import (
    conversation_flow,
    curiosity,
    learning,
    moderation,
    retrieval,
    services,
    style_guard,
    working_memory,
)
from .ai import AIProviderError
from .models import Contribution, Conversation, Message, MessageOperation, UserMemory


class PetNotSeededError(Exception):
    pass


class ArchivedConversationError(Exception):
    pass


class OperationConflictError(Exception):
    """La clave de idempotencia ya se usó con otro payload."""


class OperationInProgressError(Exception):
    """La operación con esa clave sigue en curso."""


@dataclass
class SendOutcome:
    conversation: Conversation
    user_message: Message | None
    assistant_message: Message
    replayed: bool = False
    intent: str = "question"


def _intent_for_replay(operation) -> str:
    if operation.kind == MessageOperation.Kind.TEACH:
        return "teach"
    assistant = operation.assistant_message
    outcome = assistant.outcome if assistant is not None else None
    if outcome in ("greeting", "emotion", "social"):
        return outcome
    return "question"


def owned_conversation(user, pk):
    """Conversación propia o 404 (sin revelar si existe otra)."""
    return get_object_or_404(Conversation.objects.filter(owner=user), pk=pk)


def derive_title(content: str) -> str:
    compact = re.sub(r"\s+", " ", content).strip()
    return compact[:79].rstrip() + "…" if len(compact) > 80 else compact


def _payload_hash(kind, content, language) -> str:
    raw = json.dumps(
        {"kind": kind, "content": content, "language": language},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _begin_or_replay(user, conversation, kind, content, language, key):
    """Devuelve (operation, mode) con mode en new|replay|resume_memory."""
    payload_hash = _payload_hash(kind, content, language)
    with transaction.atomic():
        operation, created = MessageOperation.objects.get_or_create(
            user=user,
            conversation=conversation,
            idempotency_key=key,
            defaults={
                "payload_hash": payload_hash,
                "kind": kind,
                "status": MessageOperation.Status.PROCESSING,
            },
        )
        operation = MessageOperation.objects.select_for_update().get(pk=operation.pk)
        if created:
            return operation, "new"
        if operation.payload_hash != payload_hash:
            raise OperationConflictError
        if operation.status == MessageOperation.Status.COMPLETED:
            return operation, "replay"
        if operation.status == MessageOperation.Status.PROCESSING:
            raise OperationInProgressError
        if operation.status == MessageOperation.Status.MEMORY_RECORDED:
            return operation, "resume_memory"
        # failed: reintento explícito de la misma operación.
        operation.status = MessageOperation.Status.PROCESSING
        operation.save(update_fields=["status", "updated_at"])
        return operation, "new"


def _mark_failed(operation):
    with transaction.atomic():
        locked = MessageOperation.objects.select_for_update().get(pk=operation.pk)
        if locked.status not in (
            MessageOperation.Status.COMPLETED,
            MessageOperation.Status.MEMORY_RECORDED,
        ):
            locked.status = MessageOperation.Status.FAILED
            locked.save(update_fields=["status", "updated_at"])


def _record_memory_result(
    operation,
    result,
    *,
    response_content=None,
    response_language=None,
    concept_term=None,
):
    with transaction.atomic():
        locked = MessageOperation.objects.select_for_update().get(pk=operation.pk)
        locked.status = MessageOperation.Status.MEMORY_RECORDED
        locked.contribution_id = result.contribution_id
        locked.outcome = result.outcome.value
        locked.response_content = (
            response_content if response_content is not None else result.pet_text
        )
        locked.concept_term = concept_term if concept_term is not None else result.concept_term
        locked.learned_from_language = result.learned_from_language
        locked.response_language = response_language or result.language
        locked.save(
            update_fields=[
                "status",
                "contribution_id",
                "outcome",
                "response_content",
                "concept_term",
                "learned_from_language",
                "response_language",
                "updated_at",
            ]
        )


def _persist_pair(
    operation,
    *,
    user_content,
    user_language,
    assistant_content,
    assistant_language,
    outcome,
    concept_term=None,
    learned_from_language=None,
    pending_resolution=None,
    pending_plan=None,
    working_memory_update=None,
    preserve_pending=False,
):
    """Persiste usuario+assistant y completa la operación en una transacción.

    S3: la curiosidad nace y muere aquí, dentro de la misma transacción
    (`pending_resolution` resuelve/caduca la pendiente previa; `pending_plan`
    crea como máximo una nueva y aporta su `follow_up_question`).
    `preserve_pending` (turno unavailable por error del proveedor) deja
    viva la pendiente actual para el reintento.
    """
    with transaction.atomic():
        conversation = Conversation.objects.select_for_update().get(pk=operation.conversation_id)
        if conversation.archived_at is not None:
            raise ArchivedConversationError
        locked = MessageOperation.objects.select_for_update().get(pk=operation.pk)
        # `operation` en memoria puede no tener el contribution_id que guardó
        # `_record_memory_result`; el registro bloqueado es la verdad.
        contribution_id = locked.contribution_id
        user_message = None
        if user_content is not None:
            user_message = Message.objects.create(
                conversation=conversation,
                role=Message.Role.USER,
                kind=locked.kind,
                content=user_content,
                language=user_language,
                origin_contribution_id=contribution_id,
            )
        follow_up_question = curiosity.persist_pending_state(
            conversation,
            user_message,
            pending_resolution,
            pending_plan,
            owner_id=locked.user_id,
            preserve_active=preserve_pending,
        )
        already_has_assistant = Message.objects.filter(
            conversation=conversation, role=Message.Role.ASSISTANT
        ).exists()
        if already_has_assistant and assistant_content and outcome != "greeting":
            user_name = (
                UserMemory.objects.filter(
                    owner_id=locked.user_id,
                    fact_type="user.name",
                    valid_to__isnull=True,
                )
                .values_list("value_text", flat=True)
                .first()
            )
            assistant_content = style_guard.sanitize_assistant_text(
                assistant_content, allow_greeting=False, user_name=user_name
            )
        assistant_message = Message.objects.create(
            conversation=conversation,
            role=Message.Role.ASSISTANT,
            kind=Message.Kind.RESPONSE,
            content=assistant_content,
            language=assistant_language,
            outcome=outcome,
            concept_term=concept_term,
            learned_from_language=learned_from_language,
            follow_up_question=follow_up_question,
        )
        if not conversation.content_language:
            conversation.content_language = user_language
        if not conversation.title and user_content:
            conversation.title = derive_title(user_content)
        save_fields = ["title", "content_language", "updated_at"]
        if working_memory_update is not None:
            wm_kwargs = dict(working_memory_update)
            wm_kwargs.setdefault("assistant_turn", True)
            if outcome == "greeting":
                wm_kwargs["greeted"] = True
            conversation.working_memory = working_memory.update_state(
                conversation.working_memory, **wm_kwargs
            )
            save_fields.append("working_memory")
        conversation.save(update_fields=save_fields)
        # S2a: enlaza los hechos privados destilados de esta enseñanza con el
        # mensaje del usuario. Al borrar la conversación, el mensaje se borra
        # en cascada y con él el recuerdo privado derivado.
        if user_message is not None and contribution_id is not None:
            UserMemory.objects.filter(
                owner_id=locked.user_id,
                source_contribution_id=contribution_id,
                source_message__isnull=True,
            ).update(source_message=user_message)
        locked.user_message = user_message
        locked.assistant_message = assistant_message
        locked.status = MessageOperation.Status.COMPLETED
        locked.save(
            update_fields=[
                "user_message",
                "assistant_message",
                "status",
                "updated_at",
            ]
        )
        return user_message, assistant_message


def _recent_messages(conversation) -> list[tuple[str, str]]:
    recent = list(
        Message.objects.filter(conversation=conversation)
        .order_by("-created_at", "-id")
        .values_list("role", "content")[:4]
    )
    recent.reverse()
    return recent


def _pending_concepts(active_pending) -> list[dict]:
    if active_pending is None:
        return []
    context = active_pending.context or {}
    entries: list[dict] = []
    concept_id = context.get("concept_id") or context.get("subject_concept_id")
    if concept_id:
        entries.append(
            {
                "id": str(concept_id),
                "term": context.get("term") or context.get("subject_term") or "",
            }
        )
    if active_pending.subject_concept_id and str(active_pending.subject_concept_id) not in {
        entry["id"] for entry in entries
    }:
        entries.append(
            {
                "id": str(active_pending.subject_concept_id),
                "term": context.get("subject_term") or "",
            }
        )
    return entries


def send_message(
    user, conversation, *, kind=None, content, language, idempotency_key, provider=None
):
    """Envía un mensaje en la conversación (S2b: composer único; S3 curiosidad).

    `kind` es opcional y se conserva por compatibilidad transitoria con
    clientes viejos. Sin `kind`, el backend clasifica la intención de forma
    determinista (`conversation_flow.detect_intent`): saludo/emoción/estado se
    responden sin IA; pregunta va a recuperación (0/1 llamada); el resto va
    al pipeline de enseñanza (1 extracción, ámbito privado/global backend).
    Antes de todo, si hay una pregunta pendiente de Meli, el mensaje se
    procesa primero contra ese hueco.
    """
    if services.get_pet() is None:
        raise PetNotSeededError

    auto = kind is None
    mixed = conversation_flow.split_mixed_message(content) if auto else None
    intent = conversation_flow.detect_intent(content) if auto else None
    if mixed is not None:
        intent = conversation_flow.Intent.TEACH
    operation_kind = kind or (
        MessageOperation.Kind.TEACH
        if intent is conversation_flow.Intent.TEACH
        else MessageOperation.Kind.ASK
    )
    response_intent = (
        "teach"
        if operation_kind == MessageOperation.Kind.TEACH
        else (intent.value if auto and intent else "question")
    )
    greeting_allowed = not Message.objects.filter(
        conversation=conversation, role=Message.Role.ASSISTANT
    ).exists()

    operation, mode = _begin_or_replay(
        user, conversation, operation_kind, content, language, idempotency_key
    )
    if mode == "replay":
        return SendOutcome(
            conversation=conversation,
            user_message=operation.user_message,
            assistant_message=operation.assistant_message,
            replayed=True,
            intent=_intent_for_replay(operation),
        )

    pending_resolution = None
    pending_plan = None
    pending_unknown = None
    pending_unanswered = None
    active_pending = curiosity.get_active_pending(conversation) if auto and mode == "new" else None

    def _persist_pending_outcome(outcome, *, plan=None, preserve_pending=False):
        try:
            user_message, assistant_message = _persist_pair(
                operation,
                user_content=None if outcome.outcome == "rejected" else content,
                user_language=language,
                assistant_content=outcome.pet_text,
                assistant_language=outcome.language,
                outcome=outcome.outcome,
                concept_term=outcome.concept_term,
                learned_from_language=outcome.learned_from_language,
                pending_resolution=pending_resolution,
                pending_plan=plan,
                preserve_pending=preserve_pending,
                working_memory_update={
                    "intent": outcome.intent,
                    "concepts": _pending_concepts(active_pending),
                },
            )
        except ArchivedConversationError:
            _mark_failed(operation)
            raise
        except Exception:
            _mark_failed(operation)
            raise
        return SendOutcome(
            conversation,
            user_message,
            assistant_message,
            intent=outcome.intent,
        )

    if active_pending is not None:
        if curiosity.is_dismissal(content):
            outcome = curiosity.dismissal_outcome(language)
            pending_resolution = {"id": active_pending.pk, "status": "dismissed"}
            return _persist_pending_outcome(outcome)

        pending_moderation = moderation.pre_moderate(content, language or active_pending.language)
        if pending_moderation.decision is not moderation.ModerationDecision.ACCEPT:
            from .moderation import response_text

            outcome = curiosity.PendingAnswerOutcome(
                handled=True,
                pet_text=response_text(
                    pending_moderation, language or active_pending.language, context="ask"
                ),
                language=language or active_pending.language,
                outcome="rejected",
                intent="teach",
                pending_status="expired",
            )
            return _persist_pending_outcome(outcome)

        gap = active_pending.gap_type
        outcome = None
        if gap == curiosity.GAP_MISSING_QUANTITY:
            outcome = curiosity.answer_quantity(active_pending, content, language)
        elif gap == curiosity.GAP_MISSING_PRIVATE_FACT:
            outcome = curiosity.answer_private_fact(active_pending, user, content, language)
        elif gap == curiosity.GAP_MISSING_ALIAS:
            outcome = curiosity.answer_alias(active_pending, content, language)
        elif gap == curiosity.GAP_AMBIGUOUS:
            if (active_pending.context or {}).get("deferred_contribution_id"):
                # Aclaración de una enseñanza diferida por homónimo.
                outcome = curiosity.answer_teaching_ambiguous(
                    active_pending,
                    content,
                    language,
                    provider=provider,
                    user=user,
                )
            if outcome is None:
                outcome = curiosity.answer_ambiguous(
                    active_pending,
                    content,
                    language,
                    provider=provider,
                    user=user,
                )
        elif gap == curiosity.GAP_CONTRADICTION:
            outcome = curiosity.answer_contradiction(
                active_pending,
                content,
                language,
                provider=provider,
                user=user,
            )
        elif gap == curiosity.GAP_MISSING_RELATION:
            outcome = curiosity.answer_missing_relation(
                active_pending,
                content,
                language,
                provider=provider,
                user=user,
            )
        elif gap == curiosity.GAP_LOW_CONFIDENCE:
            outcome = curiosity.answer_low_confidence(
                active_pending,
                content,
                language,
                provider=provider,
                user=user,
            )
        elif gap == curiosity.GAP_UNKNOWN_TERM:
            # Con enseñanza diferida, la definición reprocesa también lo
            # aplazado; sin diferida devuelve None y sigue el flujo normal.
            outcome = curiosity.answer_deferred_definition(
                active_pending,
                content,
                language,
                provider=provider,
                user=user,
            )
        if outcome is not None:
            if outcome.outcome == "unavailable":
                # Error del proveedor: no se resuelve la pendiente; queda
                # viva (con un intento más) para reintentar el mismo texto.
                return _persist_pending_outcome(outcome, preserve_pending=True)
            plan = None
            if gap == curiosity.GAP_MISSING_PRIVATE_FACT:
                plan = curiosity.plan_after_pending_private(user, conversation, outcome, language)
            if getattr(outcome, "deferred_terms", ()):
                # Cadena de la cola de definiciones: la persona acaba de
                # responder, así que no aplica el cooldown entre preguntas.
                plan = curiosity.plan_definition_question(
                    user,
                    conversation,
                    outcome.deferred_terms,
                    language,
                    deferred_contribution_id=getattr(outcome, "deferred_contribution_id", None),
                    allow_during_cooldown=True,
                    allow_during_active=True,
                )
                if plan is None and getattr(outcome, "deferred_contribution_id", None):
                    Contribution.objects.filter(
                        pk=outcome.deferred_contribution_id,
                        status="deferred_definition",
                    ).update(status="expired")
                if plan is not None and getattr(outcome, "deferral_sentence", ""):
                    outcome.pet_text = f"{outcome.pet_text} {outcome.deferral_sentence}".strip()
            elif getattr(outcome, "ambiguous_terms", ()):
                plan = curiosity.plan_teaching_ambiguous(
                    user,
                    conversation,
                    outcome.ambiguous_terms,
                    outcome.ambiguous_candidates,
                    language,
                    deferred_contribution_id=getattr(outcome, "ambiguous_contribution_id", None),
                    allow_during_cooldown=True,
                    allow_during_active=True,
                )
                if plan is None and getattr(outcome, "ambiguous_contribution_id", None):
                    Contribution.objects.filter(
                        pk=outcome.ambiguous_contribution_id,
                        status="deferred_ambiguous",
                    ).update(status="expired")
                if (
                    plan is not None
                    and outcome.outcome == "accepted"
                    and getattr(outcome, "ambiguous_question", "")
                ):
                    outcome.pet_text = f"{outcome.pet_text} {outcome.ambiguous_question}".strip()
            pending_resolution = {"id": active_pending.pk, "status": "answered"}
            if outcome.contribution_id is not None:
                try:
                    teach_outcome = learning.TeachOutcome(outcome.outcome)
                except ValueError:
                    teach_outcome = learning.TeachOutcome.ACCEPTED
                from .learning import TeachResult

                _record_memory_result(
                    operation,
                    TeachResult(
                        outcome=teach_outcome,
                        pet_text=outcome.pet_text,
                        language=outcome.language,
                        concept_term=outcome.concept_term,
                        learned_from_language=outcome.learned_from_language,
                        contribution_id=outcome.contribution_id,
                    ),
                )
            return _persist_pending_outcome(outcome, plan=plan)

        if gap == curiosity.GAP_UNKNOWN_TERM:
            if (
                intent is conversation_flow.Intent.TEACH
                and "?" not in content
                and "¿" not in content
            ):
                pending_unknown = active_pending
            else:
                pending_resolution = {"id": active_pending.pk, "status": "expired"}
        elif gap == curiosity.GAP_UNANSWERED_QUESTION:
            if (
                intent is conversation_flow.Intent.TEACH
                and "?" not in content
                and "¿" not in content
            ):
                # No se marca respondida hasta confirmar que la enseñanza se acepta.
                pending_unanswered = active_pending
            else:
                pending_resolution = {"id": active_pending.pk, "status": "expired"}
        else:
            pending_resolution = {"id": active_pending.pk, "status": "expired"}

    if operation_kind == MessageOperation.Kind.ASK:
        if mode == "resume_memory":  # ask no registra memoria: equivale a failed
            operation.status = MessageOperation.Status.PROCESSING
        if auto and intent in (
            conversation_flow.Intent.GREETING,
            conversation_flow.Intent.EMOTION,
            conversation_flow.Intent.SOCIAL,
        ):
            quick = conversation_flow.smalltalk_answer(
                content, intent, user=user, language=language
            )
            stored_user_content = None if quick.outcome == "rejected" else content
            try:
                user_message, assistant_message = _persist_pair(
                    operation,
                    user_content=stored_user_content,
                    user_language=language,
                    assistant_content=quick.pet_text,
                    assistant_language=quick.language,
                    outcome=quick.outcome,
                    pending_resolution=pending_resolution,
                    pending_plan=None,
                    working_memory_update={"intent": quick.outcome, "concepts": []},
                )
            except ArchivedConversationError:
                _mark_failed(operation)
                raise
            except Exception:
                _mark_failed(operation)
                raise
            return SendOutcome(
                conversation,
                user_message,
                assistant_message,
                intent=response_intent,
            )
        recent = _recent_messages(conversation)
        answer = retrieval.answer_question(
            content,
            language=language,
            provider=provider,
            user=user,
            recent_messages=recent,
            working_memory_state=conversation.working_memory,
            greeting_allowed=greeting_allowed,
        )
        # Pregunta rechazada por moderación: no se guarda su texto (misma
        # regla de minimización que en enseñanzas); solo la respuesta.
        stored_user_content = None if answer.status.value == "rejected" else content
        if auto and answer.status.value != "rejected":
            pending_plan = curiosity.plan_after_question(
                user, conversation, answer, content, language
            )
        answer_concepts = working_memory.concept_entries_from_objects(
            getattr(answer, "resolved_concepts", []) or []
        )
        try:
            user_message, assistant_message = _persist_pair(
                operation,
                user_content=stored_user_content,
                user_language=language,
                assistant_content=answer.pet_text,
                assistant_language=answer.language,
                outcome=answer.status.value,
                concept_term=answer.concept_term,
                learned_from_language=answer.learned_from_language,
                pending_resolution=pending_resolution,
                pending_plan=pending_plan,
                working_memory_update={
                    "intent": response_intent,
                    "concepts": answer_concepts,
                },
            )
        except ArchivedConversationError:
            _mark_failed(operation)
            raise
        except Exception:
            _mark_failed(operation)
            raise
        retrieval.record_successful_answer(answer)
        return SendOutcome(
            conversation,
            user_message,
            assistant_message,
            intent=response_intent,
        )

    # --- Enseñar / afirmación -------------------------------------------------
    teach_input = mixed.teach_text if mixed is not None else content
    teach_concepts: list[dict] = []
    combined_concepts: list[dict] = []
    final_intent = "teach"
    if mode == "resume_memory":
        # La memoria ya se confirmó antes: no repetir extracción ni IA.
        outcome = operation.outcome
        response_content = operation.response_content
        response_language = operation.response_language or language
        concept_term = operation.concept_term
        learned_from = operation.learned_from_language
    else:
        try:
            result = learning.teach_pet(
                teach_input,
                language=language,
                provider=provider,
                submitted_by=user,
                session_ref=None,
                # Composer unificado: preguntar la definición de un término
                # nuevo antes de almacenar sus claims (resto del mensaje
                # sí se guarda). La ruta legada conserva el comportamiento
                # histórico sin conversación donde colgar la pregunta.
                defer_undefined=auto,
                defer_gate=(
                    (
                        lambda kind, terms: curiosity.can_plan_ambiguous_question(
                            user, conversation, terms
                        )
                        if kind == "ambiguous"
                        else curiosity.can_plan_definition_question(
                            user, conversation, terms
                        )
                    )
                    if auto
                    else None
                ),
            )
        except AIProviderError:
            # Error del proveedor: no se caduca ninguna pendiente; el mismo
            # texto reenviado la encontrará viva y podrá completarse.
            user_message, assistant_message = _persist_pair(
                operation,
                user_content=content,
                user_language=language,
                assistant_content=conversation_flow.unavailable_text(language),
                assistant_language=language,
                outcome="unavailable",
                pending_resolution=None,
                pending_plan=None,
                preserve_pending=True,
                working_memory_update={"intent": "teach", "concepts": []},
            )
            return SendOutcome(conversation, user_message, assistant_message, intent=final_intent)
        except Exception:
            _mark_failed(operation)
            raise
        # Redes de rescate pregunta→enseñanza: el extractor rechaza una
        # pregunta como no asertada, o la deja en revisión por baja
        # confianza pese a que el texto parece una petición («dime…»).
        # En ambos casos se responde como pregunta sin gastar otra IA.
        rerouted_question = (
            auto
            and mixed is None
            and (
                (
                    result.outcome is learning.TeachOutcome.REJECTED
                    and result.reason == "non_asserted_modality"
                )
                or (
                    result.outcome is learning.TeachOutcome.PENDING_REVIEW
                    and result.reason == "low_confidence_hint"
                    and conversation_flow.looks_like_question(teach_input)
                )
            )
        )
        if rerouted_question:
            if result.outcome is learning.TeachOutcome.PENDING_REVIEW:
                # La fila recién creada en pending_review era una pregunta,
                # no una enseñanza para la cola de staff: se retira.
                Contribution.objects.filter(
                    pk=result.contribution_id, status="pending_review"
                ).delete()
            question_answer = retrieval.answer_question(
                teach_input,
                language=language,
                provider=None,
                user=user,
                recent_messages=_recent_messages(conversation),
                working_memory_state=conversation.working_memory,
                greeting_allowed=greeting_allowed,
            )
            outcome = question_answer.status.value
            response_content = question_answer.pet_text
            response_language = question_answer.language
            concept_term = question_answer.concept_term
            learned_from = question_answer.learned_from_language
            final_intent = "question"
            combined_concepts = working_memory.concept_entries_from_objects(
                getattr(question_answer, "resolved_concepts", []) or []
            )
            if pending_unanswered is not None:
                pending_resolution = {"id": pending_unanswered.pk, "status": "expired"}
            if auto and outcome != "rejected":
                pending_plan = curiosity.plan_after_question(
                    user, conversation, question_answer, teach_input, language
                )
        else:
            outcome = result.outcome.value
            response_content = result.pet_text
            response_language = result.language
            concept_term = result.concept_term
            learned_from = result.learned_from_language
            teach_concepts = working_memory.concept_entries_from_ids(
                getattr(result, "concept_ids", ()) or ()
            )
            combined_concepts = list(teach_concepts)
            if mixed is not None and result.outcome is not learning.TeachOutcome.REJECTED:
                # Mismo presupuesto: la extracción ya gastó la única llamada;
                # la pregunta incrustada se responde con recuperación determinista.
                wm_for_answer = working_memory.update_state(
                    conversation.working_memory, intent="teach", concepts=teach_concepts
                )
                question_answer = retrieval.answer_question(
                    mixed.question_text,
                    language=language,
                    provider=None,
                    user=user,
                    recent_messages=_recent_messages(conversation),
                    working_memory_state=wm_for_answer,
                )
                response_content = f"{result.pet_text} {question_answer.pet_text}".strip()
                answer_concepts = working_memory.concept_entries_from_objects(
                    getattr(question_answer, "resolved_concepts", []) or []
                )
                seen_concept_ids = {entry["id"] for entry in combined_concepts}
                for entry in answer_concepts:
                    if entry["id"] not in seen_concept_ids:
                        combined_concepts.append(entry)
                        seen_concept_ids.add(entry["id"])
            # La pregunta pendiente se decide antes de registrar el resultado:
            # la frase de diferido solo se muestra si quedó registrada.
            if outcome not in ("rejected", "unavailable"):
                if getattr(result, "deferred_terms", ()):
                    pending_plan = curiosity.plan_definition_question(
                        user,
                        conversation,
                        result.deferred_terms,
                        language,
                        deferred_contribution_id=getattr(result, "deferred_contribution_id", None),
                    )
                    if pending_plan is None and getattr(result, "deferred_contribution_id", None):
                        Contribution.objects.filter(
                            pk=result.deferred_contribution_id,
                            status="deferred_definition",
                        ).update(status="expired")
                    if pending_plan is not None and getattr(result, "deferral_sentence", ""):
                        response_content = f"{response_content} {result.deferral_sentence}".strip()
                elif getattr(result, "ambiguous_terms", ()):
                    pending_plan = curiosity.plan_teaching_ambiguous(
                        user,
                        conversation,
                        result.ambiguous_terms,
                        result.ambiguous_candidates,
                        language,
                        deferred_contribution_id=getattr(result, "ambiguous_contribution_id", None),
                    )
                    if pending_plan is None and getattr(result, "ambiguous_contribution_id", None):
                        Contribution.objects.filter(
                            pk=result.ambiguous_contribution_id,
                            status="deferred_ambiguous",
                        ).update(status="expired")
                    if (
                        pending_plan is not None
                        and result.outcome is learning.TeachOutcome.ACCEPTED
                    ):
                        pending_plan["follow_up_question"] = pending_plan["question_text"]
                elif auto and mixed is None:
                    if result.outcome is learning.TeachOutcome.DISPUTED:
                        pending_plan = curiosity.plan_after_dispute(
                            user, conversation, result, language
                        )
                    else:
                        pending_plan = curiosity.plan_after_teaching(
                            user, conversation, result, teach_input, language
                        )
            if result.outcome is not learning.TeachOutcome.REJECTED:
                _record_memory_result(
                    operation,
                    result,
                    response_content=response_content,
                    response_language=response_language,
                    concept_term=concept_term,
                )
            if pending_unknown is not None:
                pending_resolution = {
                    "id": pending_unknown.pk,
                    "status": "answered" if outcome != "rejected" else "expired",
                }
            if pending_unanswered is not None:
                pending_resolution = {
                    "id": pending_unanswered.pk,
                    "status": "answered"
                    if outcome not in ("rejected", "unavailable")
                    else "expired",
                }
    try:
        # Rechazada por moderación: NO se guarda el texto del usuario (D2).
        user_content = None if outcome == "rejected" else content
        user_message, assistant_message = _persist_pair(
            operation,
            user_content=user_content,
            user_language=language,
            assistant_content=response_content,
            assistant_language=response_language,
            outcome=outcome,
            concept_term=concept_term,
            learned_from_language=learned_from,
            pending_resolution=pending_resolution,
            pending_plan=pending_plan,
            working_memory_update={
                "intent": final_intent,
                "concepts": combined_concepts if mode != "resume_memory" else [],
            },
        )
    except ArchivedConversationError:
        raise
    except Exception:
        # Si hay memoria registrada, la operación queda en memory_recorded
        # a propósito: el reintento con la misma clave repara el historial.
        if outcome == "rejected":
            _mark_failed(operation)
        raise
    return SendOutcome(conversation, user_message, assistant_message, intent=final_intent)
