"""Contrato público de la interfaz, con la GRU real de la fixture del servidor."""

import pytest
from fastapi.testclient import TestClient

from tests.test_servidor import entorno  # Reutiliza el montaje con modelo entrenado.
from sistema_ferroviario.servidor import crear_app_desde_entorno


@pytest.fixture
def cliente_web(entorno):
    return TestClient(crear_app_desde_entorno(entorno))


def test_raiz_redirige_a_la_interfaz(cliente_web):
    respuesta = cliente_web.get("/", follow_redirects=False)
    assert respuesta.status_code == 307
    assert respuesta.headers["location"] == "/web/index.html"


def test_html_publico_contiene_controles_y_grafica(cliente_web):
    respuesta = cliente_web.get("/web/index.html")
    assert respuesta.status_code == 200
    assert "text/html" in respuesta.headers["content-type"]
    assert 'type="password"' in respuesta.text
    assert 'type="datetime-local"' in respuesta.text
    assert '<canvas id="grafica"' in respuesta.text


def test_javascript_publico(cliente_web):
    assert cliente_web.get("/web/grafica.js").status_code == 200


def test_estilos_publicos(cliente_web):
    respuesta = cliente_web.get("/web/estilos.css")
    assert respuesta.status_code == 200
    assert "text/css" in respuesta.headers["content-type"]


def test_interfaz_publica_no_elimina_autenticacion_api(cliente_web):
    assert cliente_web.get("/web/index.html").status_code == 200
    assert cliente_web.get("/dispositivos/TTC_4/grafica").status_code == 401


def test_recurso_web_inexistente(cliente_web):
    assert cliente_web.get("/web/no_existe.html").status_code == 404


@pytest.mark.parametrize("ruta", ["/web/../servidor.py", "/web/%2e%2e/servidor.py",
                                  "/web/%2e%2e%2fapi.py"])
def test_no_permite_salir_del_directorio_web(cliente_web, ruta):
    respuesta = cliente_web.get(ruta)
    assert respuesta.status_code == 404
    assert "import " not in respuesta.text
