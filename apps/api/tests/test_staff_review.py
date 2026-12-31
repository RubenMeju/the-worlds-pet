"""Saneamiento: revisión staff de pending_review y retirada de claims.

La superficie `/api/staff/...` es interna: solo cuentas `is_staff`. Aceptar
reprocesa por el pipeline normal de enseñanza (nunca escribe a mano) y
retirar deja el claim en `rejected` sin borrar historia.
"""

import pytest
from conftest import make_auth_api_client
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from worldpet import learning, services
from worldpet.models import Concept, Contribution, KnowledgeClaim

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


@pytest.fixture
def staff_client():
    client = make_auth_api_client("staff@example.com")
    user = get_user_model().objects.get(email="staff@example.com")
    user.is_staff = True
    user.save(update_fields=["is_staff"])
    return client


@pytest.fixture
def regular_client():
    return make_auth_api_client("regular@example.com")


def _pending(*, text="Los pulpos tienen tres corazones", submitted_by=None):
    return Contribution.objects.create(
        actor_type="user" if submitted_by is not None else "visitor",
        submitted_by=submitted_by,
        language="es",
        contribution_type="teaching",
        status="pending_review",
        original_text=text,
    )


def test_pending_review_queue_is_staff_only(pet, staff_client, regular_client):
    pending = _pending()
    assert APIClient().get("/api/staff/pending-reviews").status_code == 403
    assert regular_client.get("/api/staff/pending-reviews").status_code == 403

    response = staff_client.get("/api/staff/pending-reviews")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["id"] == str(pending.id)
    assert body["results"][0]["original_text"] == "Los pulpos tienen tres corazones"


def test_reject_pending_review(pet, staff_client):
    pending = _pending()
    response = staff_client.post(f"/api/staff/pending-reviews/{pending.id}/reject")
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    pending.refresh_from_db()
    assert pending.status == "rejected"
    assert Concept.objects.count() == 0


def test_reject_unknown_pending_review_is_404(pet, staff_client):
    response = staff_client.post(
        "/api/staff/pending-reviews/00000000-0000-0000-0000-000000000000/reject"
    )
    assert response.status_code == 404


def test_accept_pending_review_reprocesses_through_pipeline(pet, staff_client, regular_client):
    teacher = get_user_model().objects.get(email="regular@example.com")
    pending = _pending(submitted_by=teacher)
    response = staff_client.post(f"/api/staff/pending-reviews/{pending.id}/accept")
    assert response.status_code == 200
    body = response.json()
    assert body["outcome"] == "accepted"
    assert body["status"] == "accepted"
    pending.refresh_from_db()
    assert pending.status == "accepted"
    claim = KnowledgeClaim.objects.get()
    assert claim.status == "accepted"
    # La procedencia del claim reaprovechado es el pipeline, no la fila en cola.
    assert claim.sources.exists()


def test_withdraw_claim_marks_rejected_without_deleting(pet, staff_client):
    learning.teach_pet("Los pulpos tienen tres corazones", language="es", provider=None)
    claim = KnowledgeClaim.objects.get()
    response = staff_client.post(f"/api/staff/claims/{claim.id}/withdraw")
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    claim.refresh_from_db()
    assert claim.status == "rejected"
    assert KnowledgeClaim.objects.count() == 1


def test_withdraw_claim_staff_only(pet, regular_client):
    learning.teach_pet("Los pulpos tienen tres corazones", language="es", provider=None)
    claim = KnowledgeClaim.objects.get()
    response = regular_client.post(f"/api/staff/claims/{claim.id}/withdraw")
    assert response.status_code == 403
    claim.refresh_from_db()
    assert claim.status == "accepted"
