"""Retirada de aportaciones por cuenta y recálculo de claims (v0.7)."""

import pytest
from conftest import make_auth_api_client
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from worldpet import learning, retrieval, services
from worldpet.models import Contribution, KnowledgeClaim

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def _user(email):
    return get_user_model().objects.create_user(
        email, "ClaveSegura123!", email_verified_at=timezone.now()
    )


def _staff_client(email="staff-retract@example.com"):
    client = make_auth_api_client(email)
    user = get_user_model().objects.get(email=email)
    user.is_staff = True
    user.save(update_fields=["is_staff"])
    return client


def test_withdraw_account_contributions_downgrades_then_retracts(pet):
    user_a = _user("a-retract@example.com")
    user_b = _user("b-retract@example.com")
    learning.teach_pet(
        "Los pulpos tienen tres corazones", language="es", provider=None, submitted_by=user_a
    )
    learning.teach_pet(
        "Los pulpos tienen tres corazones", language="es", provider=None, submitted_by=user_b
    )
    claim = KnowledgeClaim.objects.get()
    assert claim.epistemic_status == "supported"
    assert claim.source_count == 2

    client = _staff_client()
    response = client.post(f"/api/staff/users/{user_a.pk}/withdraw-contributions")
    assert response.status_code == 200, response.content
    body = response.json()
    assert body["contributions_withdrawn"] == 1
    assert body["claims_affected"] == 1
    assert body["claims_retracted"] == 0
    claim.refresh_from_db()
    assert claim.status == "accepted"
    assert claim.epistemic_status == "told"
    assert claim.source_count == 1
    assert claim.confidence == pytest.approx(0.55)
    assert Contribution.objects.get(submitted_by=user_a).status == "withdrawn"

    # Retirar la última fuente deja el claim retirado y no respondible.
    response = client.post(f"/api/staff/users/{user_b.pk}/withdraw-contributions")
    assert response.status_code == 200, response.content
    assert response.json()["claims_retracted"] == 1
    claim.refresh_from_db()
    assert claim.status == "rejected"
    assert claim.epistemic_status == "retracted"
    assert claim.source_count == 0
    answer = retrieval.answer_question("¿Cuántos corazones tiene un pulpo?", language="es")
    assert answer.status is retrieval.KnowledgeStatus.UNKNOWN


def test_withdraw_account_contributions_is_idempotent_and_audited(pet):
    user = _user("retract-idem@example.com")
    learning.teach_pet(
        "Los pulpos tienen tres corazones", language="es", provider=None, submitted_by=user
    )
    client = _staff_client("staff-idem@example.com")
    first = client.post(f"/api/staff/users/{user.pk}/withdraw-contributions")
    second = client.post(f"/api/staff/users/{user.pk}/withdraw-contributions")
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["contributions_withdrawn"] == 1
    assert second.json()["contributions_withdrawn"] == 0
    assert second.json()["claims_affected"] == 0


def test_withdraw_account_contributions_is_staff_only_and_404(pet):
    user = _user("retract-regular@example.com")
    regular = make_auth_api_client("regular-retract@example.com")
    anonymous = APIClient()
    assert anonymous.post(f"/api/staff/users/{user.pk}/withdraw-contributions").status_code == 403
    assert regular.post(f"/api/staff/users/{user.pk}/withdraw-contributions").status_code == 403
    staff = _staff_client("staff-missing@example.com")
    assert staff.post("/api/staff/users/999999/withdraw-contributions").status_code == 404
