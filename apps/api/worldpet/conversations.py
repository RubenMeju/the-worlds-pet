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
from django.utils import timezone

from . import learning, retrieval, services
from .ai import AIProviderError
from .models import Conversation, Message, MessageOperation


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


def _record_memory_result(operation, result):
    with transaction.atomic():
        locked = MessageOperation.objects.select_for_update().get(pk=operation.pk)
        locked.status = MessageOperation.Status.MEMORY_RECORDED
        locked.contribution_id = result.contribution_id
        locked.outcome = result.outcome.value
        locked.response_content = result.pet_text
        locked.concept_term = result.concept_term
        locked.learned_from_language = result.learned_from_language
        locked.response_language = result.language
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
):
    """Persiste usuario+assistant y completa la operación en una transacción."""
    with transaction.atomic():
        conversation = Conversation.objects.select_for_update().get(
            pk=operation.conversation_id
        )
        if conversation.archived_at is not None:
            raise ArchivedConversationError
        user_message = None
        if user_content is not None:
            user_message = Message.objects.create(
                conversation=conversation,
                role=Message.Role.USER,
                kind=operation.kind,
                content=user_content,
                language=user_language,
                origin_contribution_id=operation.contribution_id,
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
        )
        if not conversation.content_language:
            conversation.content_language = user_language
        if not conversation.title and user_content:
            conversation.title = derive_title(user_content)
        conversation.save(update_fields=["title", "content_language", "updated_at"])
        locked = MessageOperation.objects.select_for_update().get(pk=operation.pk)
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


def _unavailable_text(language):
    return (
        "Ahora mismo no puedo pensar con claridad. Inténtalo de nuevo en un rato."
        if (language or "").startswith("es")
        else "I can't think clearly right now. Please try again in a little while."
    )


def send_message(
    user, conversation, *, kind, content, language, idempotency_key, provider=None
):
    if services.get_pet() is None:
        raise PetNotSeededError

    operation, mode = _begin_or_replay(
        user, conversation, kind, content, language, idempotency_key
    )
    if mode == "replay":
        return SendOutcome(
            conversation=conversation,
            user_message=operation.user_message,
            assistant_message=operation.assistant_message,
            replayed=True,
        )

    if kind == MessageOperation.Kind.ASK:
        if mode == "resume_memory":  # ask no registra memoria: equivale a failed
            operation.status = MessageOperation.Status.PROCESSING
        answer = retrieval.answer_question(
            content, language=language, provider=provider
        )
        try:
            user_message, assistant_message = _persist_pair(
                operation,
                user_content=content,
                user_language=language,
                assistant_content=answer.pet_text,
                assistant_language=answer.language,
                outcome=answer.status.value,
                concept_term=answer.concept_term,
                learned_from_language=answer.learned_from_language,
            )
        except ArchivedConversationError:
            _mark_failed(operation)
            raise
        except Exception:
            _mark_failed(operation)
            raise
        return SendOutcome(conversation, user_message, assistant_message)

    # --- Enseñar -------------------------------------------------------------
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
                content,
                language=language,
                provider=provider,
                submitted_by=user,
                session_ref=None,
            )
        except AIProviderError:
            user_message, assistant_message = _persist_pair(
                operation,
                user_content=content,
                user_language=language,
                assistant_content=_unavailable_text(language),
                assistant_language=language,
                outcome="unavailable",
            )
            return SendOutcome(conversation, user_message, assistant_message)
        except Exception:
            _mark_failed(operation)
            raise
        outcome = result.outcome.value
        response_content = result.pet_text
        response_language = result.language
        concept_term = result.concept_term
        learned_from = result.learned_from_language
        if result.outcome is not learning.TeachOutcome.REJECTED:
            _record_memory_result(operation, result)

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
        )
    except ArchivedConversationError:
        raise
    except Exception:
        # Si hay memoria registrada, la operación queda en memory_recorded
        # a propósito: el reintento con la misma clave repara el historial.
        if outcome == "rejected":
            _mark_failed(operation)
        raise
    return SendOutcome(conversation, user_message, assistant_message)
