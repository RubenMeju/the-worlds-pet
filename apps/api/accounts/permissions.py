"""Permisos compartidos de cuentas (Sprint 5).

`IsVerifiedUser`: autenticado **y** con el email verificado. Se usa igual en
las rutas nuevas de conversación y en las legadas de enseñar, para que no
exista una ruta alternativa de escritura en la memoria colectiva.
"""

from rest_framework.permissions import BasePermission


class IsVerifiedUser(BasePermission):
    message = "Email verification is required for this action."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        return bool(
            user is not None
            and user.is_authenticated
            and getattr(user, "email_verified_at", None) is not None
        )
