"""Concurrencia de tokens (Sprint 4): dos consumos simultáneos, solo uno pasa.

Archivo separado porque necesita commits reales (`transaction=True`): los
hilos usan conexiones propias y deben ver la fila del token.
"""

import threading

import pytest
from django.contrib.auth import get_user_model
from django.db import connection

from accounts import email_tokens
from accounts.models import EmailToken

User = get_user_model()


@pytest.mark.django_db(transaction=True)
def test_concurrent_consume_only_one_succeeds():
    user = User.objects.create_user("concurrente@example.com", "ClaveSegura123!")
    raw = email_tokens.issue(user, EmailToken.Purpose.VERIFY)

    barrier = threading.Barrier(2)
    results = []

    def attempt():
        try:
            barrier.wait(timeout=10)
            email_tokens.mark_verified_with_token(raw)
            results.append("ok")
        except email_tokens.InvalidTokenError:
            results.append("invalid")
        except Exception as exc:  # pragma: no cover - diagnóstico
            results.append(type(exc).__name__)
        finally:
            connection.close()

    threads = [threading.Thread(target=attempt) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)

    assert sorted(results) == ["invalid", "ok"]
    user.refresh_from_db()
    assert user.email_verified_at is not None
    token = EmailToken.objects.get(user=user)
    assert token.used_at is not None
