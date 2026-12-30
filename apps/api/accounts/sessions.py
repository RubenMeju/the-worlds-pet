"""Revocación de sesiones (Sprint 2).

Al cambiar la contraseña, las demás sesiones quedan invalidadas por el
`_auth_user_hash` que guarda Django (deja de coincidir con el nuevo hash);
aun así se borran explícitamente para no dejar filas con el _auth_user_id
apuntando a una credencial ya rotada. A escala de beta, iterar las sesiones
no caducadas es trivial; si creciera, se añadiría un registro por usuario.
"""

from django.contrib.sessions.models import Session
from django.utils import timezone


def revoke_other_sessions(user, current_session_key):
    deleted = 0
    sessions = Session.objects.filter(expire_date__gte=timezone.now())
    if current_session_key:
        sessions = sessions.exclude(session_key=current_session_key)
    for session in sessions.iterator():
        try:
            decoded = session.get_decoded()
        except Exception:
            continue
        if decoded.get("_auth_user_id") == str(user.pk):
            session.delete()
            deleted += 1
    return deleted


def revoke_all_sessions(user):
    """Borra TODAS las sesiones de la cuenta (reset de contraseña)."""
    deleted = 0
    for session in Session.objects.filter(expire_date__gte=timezone.now()).iterator():
        try:
            decoded = session.get_decoded()
        except Exception:
            continue
        if decoded.get("_auth_user_id") == str(user.pk):
            session.delete()
            deleted += 1
    return deleted
