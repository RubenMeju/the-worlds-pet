"""IP del cliente para throttles detrás de proxy inverso de confianza."""

from django.test import RequestFactory, override_settings

from accounts.throttling import _client_ip


def _request(remote_addr, **extra):
    request = RequestFactory().get("/api/auth/login", **extra)
    request.META["REMOTE_ADDR"] = remote_addr
    return request


def test_sin_cabecera_configurada_usa_remote_addr():
    request = _request("10.0.0.2", HTTP_X_REAL_IP="203.0.113.7")
    assert _client_ip(request) == "10.0.0.2"


@override_settings(TRUST_PROXY_IP_HEADER="X-Real-IP")
def test_cabecera_de_proxy_de_confianza_se_usa_y_normaliza():
    request = _request("10.0.0.2", HTTP_X_REAL_IP="203.0.113.7")
    assert _client_ip(request) == "203.0.113.7"
    request_v6 = _request("10.0.0.2", HTTP_X_REAL_IP="2001:db8::1")
    assert _client_ip(request_v6) == "2001:db8::1"


@override_settings(TRUST_PROXY_IP_HEADER="X-Real-IP")
def test_cabecera_invalida_o_en_lista_cae_a_remote_addr():
    missing = _request("10.0.0.2")
    assert _client_ip(missing) == "10.0.0.2"
    malformed = _request("10.0.0.2", HTTP_X_REAL_IP="no-es-una-ip")
    assert _client_ip(malformed) == "10.0.0.2"
    # No se aceptan listas inyectadas por el cliente.
    listed = _request("10.0.0.2", HTTP_X_REAL_IP="203.0.113.7, 198.51.100.1")
    assert _client_ip(listed) == "10.0.0.2"
