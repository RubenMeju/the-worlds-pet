"""Autenticación por sesión de DRF que exige CSRF también a anónimos.

`SessionAuthentication` de DRF solo aplica el chequeo CSRF si ya hay un
usuario autenticado, lo que dejaría registro/login (anónimos por definición)
sin protección CSRF (login CSRF). Esta subclase aplica `enforce_csrf` en
todo método inseguro **antes** de delegar, y se declara explícitamente en
las vistas de auth. No se aplica globalmente: teach/ask conservan su
política actual hasta el Sprint 5.
"""

from rest_framework.authentication import SessionAuthentication


class CsrfEnforcingSessionAuthentication(SessionAuthentication):
    def authenticate(self, request):
        if request.method not in ("GET", "HEAD", "OPTIONS", "TRACE"):
            self.enforce_csrf(request)
        return super().authenticate(request)
