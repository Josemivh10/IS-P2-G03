"""Pruebas de validación (rol de tester): una o más por requisito de P1.

Son pruebas de caja negra. Solo usan lo que ve un usuario: la API HTTP del
servidor, montada igual que en producción (`crear_app_desde_entorno`), con el
modelo entrenado real (`modelos/gru_incidencias.pt`). No llaman a clases
internas. Las de "datos reales" usan `TTC_4.csv` completo.

Requisitos: `Requisitos_Practica1_G3.xlsx` del repositorio de P1.
"""

import os
import socket
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from sistema_ferroviario.servidor import crear_app_desde_entorno

RAIZ = Path(__file__).resolve().parents[1]
TOKENS = "tok-u:USR-1:usuario;tok-g:GES-1:gestor"
USUARIO = {"Authorization": "Bearer tok-u"}
GESTOR = {"Authorization": "Bearer tok-g"}
T0 = datetime(2025, 4, 24, 10, 0, 0, tzinfo=timezone.utc)


def cliente(directorio: Path, dispositivos: str = "TTC_4:0") -> TestClient:
    app = crear_app_desde_entorno({"SF_TOKENS": TOKENS, "SF_DIRECTORIO_DATOS": str(directorio),
                                   "SF_DISPOSITIVOS": dispositivos})
    return TestClient(app, raise_server_exceptions=False)


def csv(lecturas) -> str:
    """lecturas: (segundos desde T0, voltaje R1, status). Canal a, R2 = 1,6 V."""
    filas = ["measurement,time,ttc_channel,ttc_id,ttc_name,value"]
    for s, v1, status in lecturas:
        h = (T0 + timedelta(seconds=s)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        filas += [f"status,{h},ALL,7,4,{status}", f"voltageReceiver1,{h},a,7,4,{v1}",
                  f"voltageReceiver2,{h},a,7,4,1.6"]
    return "\n".join(filas) + "\n"


def cargar_y_procesar(tmp_path: Path, lecturas) -> TestClient:
    (tmp_path / "TTC_4.csv").write_text(csv(lecturas), encoding="utf-8")
    c = cliente(tmp_path)
    assert c.post("/dispositivos/TTC_4/cargas", json={"ruta_fichero": "TTC_4.csv"}, headers=USUARIO).status_code == 200
    assert c.post("/dispositivos/TTC_4/procesamiento", headers=USUARIO).status_code == 200
    return c


def incidencias_del_minuto(c: TestClient, minuto: str) -> list[dict]:
    r = c.get("/dispositivos/TTC_4/grafica", params={"minuto": minuto}, headers=USUARIO)
    assert r.status_code == 200
    return r.json()["incidencias"]


# --- Datos reales: TTC_4.csv completo y modelo final ---------------------------

@pytest.fixture(scope="module")
def real():
    c = cliente(RAIZ)
    carga = c.post("/dispositivos/TTC_4/cargas", json={"ruta_fichero": "TTC_4.csv"}, headers=USUARIO)
    proceso = c.post("/dispositivos/TTC_4/procesamiento", headers=USUARIO)
    return c, carga, proceso


def test_rf2_lee_todo_el_csv_real(real):
    _, carga, _ = real
    assert carga.status_code == 200 and carga.json() == {"mediciones_cargadas": 138_450}


def test_rf1_y_rf1_1_detecta_y_predice_con_el_modulo_de_ml_en_los_datos_reales(real):
    _, _, proceso = real
    # 267 saltos + 2 bloqueos detectados + 24 predicciones de la GRU (sección 9)
    assert proceso.status_code == 200 and proceso.json() == {"registradas": 293}


def test_rf1_procesar_dos_veces_no_duplica(real):
    c, _, _ = real
    assert c.post("/dispositivos/TTC_4/procesamiento", headers=USUARIO).json() == {"registradas": 0}


def test_rf5_2_la_grafica_muestra_el_bloqueo_real_del_22_04(real):
    c, _, _ = real
    incidencias = incidencias_del_minuto(c, "2025-04-22T22:24:00+00:00")
    assert [i["tipo"] for i in incidencias] == ["BLOQUEO_PROLONGADO"]
    assert incidencias[0]["manual"] is False


def test_rf2_1_y_rf5_1_cada_dato_trae_hora_con_milisegundos_estado_y_voltajes(real):
    c, _, _ = real
    r = c.get("/dispositivos/TTC_4/grafica", params={"minuto": "2025-04-04T22:00:00+00:00"}, headers=USUARIO)
    primera = r.json()["mediciones"][0]
    assert primera == {"hora": "2025-04-04T22:00:48.840000+00:00", "canal": "a",
                       "voltaje_receptor1": 1.776, "voltaje_receptor2": 1.588, "estado": "LIBRE"}


def test_rf2_2_el_estado_solo_es_ocupado_o_libre_en_un_minuto_con_tren(real):
    c, _, _ = real
    r = c.get("/dispositivos/TTC_4/grafica", params={"minuto": "2025-04-06T15:16:00+00:00"}, headers=USUARIO)
    estados = [m["estado"] for m in r.json()["mediciones"]]
    assert set(estados) == {"LIBRE", "OCUPADO"}


def test_rf5_3_la_grafica_devuelve_solo_un_minuto(real):
    c, _, _ = real
    r = c.get("/dispositivos/TTC_4/grafica", params={"minuto": "2025-04-06T15:16:30+00:00"}, headers=USUARIO)
    datos = r.json()
    inicio = datetime.fromisoformat(datos["minuto_referencia"])
    assert inicio == datetime(2025, 4, 6, 15, 16, tzinfo=timezone.utc)
    assert all(inicio <= datetime.fromisoformat(m["hora"]) < inicio + timedelta(minutes=1)
               for m in datos["mediciones"])


# --- RF1.2, RF1.3 y RF1.4 con datos controlados ---------------------------------

def reposo(desde: int, hasta: int, paso: int = 30):
    return [(s, 1.7, 1) for s in range(desde, hasta, paso)]


def tipos_en(c: TestClient, minutos: range) -> list[str]:
    """Tipos de las incidencias registradas en esos minutos desde T0."""
    return [i["tipo"] for m in minutos for i in incidencias_del_minuto(c, (T0 + timedelta(minutes=m)).isoformat())]


def test_rf1_3_un_silencio_de_mas_de_2_minutos_es_bloqueo(tmp_path):
    # Última lectura a los 870 s y la siguiente a los 1021 s: 151 s sin datos.
    c = cargar_y_procesar(tmp_path, reposo(0, 900) + reposo(900 + 121, 1800))
    assert tipos_en(c, range(30)) == ["BLOQUEO_PROLONGADO"]


def test_rf1_3_el_silencio_normal_entre_rafagas_no_es_bloqueo(tmp_path):
    c = cargar_y_procesar(tmp_path, reposo(0, 1800, paso=60))
    assert "BLOQUEO_PROLONGADO" not in tipos_en(c, range(30))


def test_rf1_4_un_cambio_de_0_5_v_es_salto_de_frecuencia(tmp_path):
    c = cargar_y_procesar(tmp_path, reposo(0, 600) + [(600, 1.2, 1)] + reposo(630, 1200))
    # Baja 0,5 V a los 600 s y vuelve a subir 0,5 V a los 630 s: son 2 saltos.
    assert tipos_en(c, range(20)) == ["SALTO_FRECUENCIA", "SALTO_FRECUENCIA"]


def test_rf1_4_un_cambio_menor_de_0_5_v_no_es_salto(tmp_path):
    c = cargar_y_procesar(tmp_path, reposo(0, 600) + [(600, 1.25, 1)] + reposo(630, 1200))
    assert tipos_en(c, range(20)) == []


def test_rf1_2_solo_se_aceptan_los_2_tipos_de_incidencia(tmp_path):
    c = cargar_y_procesar(tmp_path, reposo(0, 600))
    for tipo in ("SALTO_FRECUENCIA", "BLOQUEO_PROLONGADO"):
        r = c.post("/dispositivos/TTC_4/incidencias", json={"tipo": tipo, "descripcion": "x"}, headers=USUARIO)
        assert r.status_code == 201
    r = c.post("/dispositivos/TTC_4/incidencias", json={"tipo": "DESCARRILAMIENTO", "descripcion": "x"},
               headers=USUARIO)
    assert r.status_code == 400


# --- RF2.2: datos de entrada incorrectos ----------------------------------------

def test_rf2_2_un_estado_distinto_de_0_o_1_se_rechaza(tmp_path):
    (tmp_path / "TTC_4.csv").write_text(csv([(0, 1.7, 2)]), encoding="utf-8")
    r = cliente(tmp_path).post("/dispositivos/TTC_4/cargas", json={"ruta_fichero": "TTC_4.csv"}, headers=USUARIO)
    assert r.status_code == 400 and "status" in r.json()["detalle"]


def test_rf2_un_csv_vacio_o_sin_cabecera_se_rechaza(tmp_path):
    for contenido in ("", "esto,no,es,el,formato\n1,2,3,4,5\n"):
        (tmp_path / "TTC_4.csv").write_text(contenido, encoding="utf-8")
        r = cliente(tmp_path).post("/dispositivos/TTC_4/cargas", json={"ruta_fichero": "TTC_4.csv"},
                                   headers=USUARIO)
        assert r.status_code == 400


# --- RF3: dispositivos de vía -----------------------------------------------------

def test_rf3_y_rf3_1_dispositivos_a_200_o_500_m_se_aceptan(tmp_path):
    c = cliente(tmp_path, "TTC_4:0;TTC_5:200;TTC_6:700")
    for dispositivo in ("TTC_4", "TTC_5", "TTC_6"):
        r = c.get(f"/dispositivos/{dispositivo}/grafica", headers=USUARIO)
        assert r.status_code == 404 and "medicion" in r.json()["detalle"].lower()   # existe, pero sin datos


def test_rf3_1_dispositivos_a_otra_distancia_no_arrancan(tmp_path):
    with pytest.raises(ValueError, match="200 o 500"):
        cliente(tmp_path, "TTC_4:0;TTC_5:300")


def test_rf3_2_un_identificador_que_no_existe_da_404(tmp_path):
    r = cliente(tmp_path).post("/dispositivos/NO_EXISTE/procesamiento", headers=USUARIO)
    assert r.status_code == 404


# --- RF4: publicación y suscripción ----------------------------------------------

def test_rf4_1_un_usuario_publica_una_incidencia_y_aparece_en_la_grafica(tmp_path):
    c = cargar_y_procesar(tmp_path, reposo(0, 600))
    antes = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    r = c.post("/dispositivos/TTC_4/incidencias", json={"tipo": "SALTO_FRECUENCIA", "descripcion": "Vista en campo"},
               headers=USUARIO)
    despues = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    assert r.status_code == 201
    # La incidencia manual lleva la hora de publicación: se busca en ese minuto.
    vistas = [i for minuto in {antes, despues} for i in incidencias_del_minuto(c, minuto.isoformat())]
    assert [(i["id_incidencia"], i["descripcion"], i["manual"]) for i in vistas] == \
        [(r.json()["id_incidencia"], "Vista en campo", True)]


def test_rf4_2_un_gestor_se_suscribe_y_un_usuario_no(tmp_path):
    c = cliente(tmp_path)
    assert c.post("/suscripciones", json={"tipo": "BLOQUEO_PROLONGADO"}, headers=GESTOR).status_code == 201
    assert c.post("/suscripciones", json={"tipo": "BLOQUEO_PROLONGADO"}, headers=USUARIO).status_code == 403


# --- RF1.5 y RD1: aplicación web sobre HTTP/REST --------------------------------

def test_rf1_5_la_aplicacion_web_se_sirve_desde_el_servidor(tmp_path):
    c = cliente(tmp_path)
    r = c.get("/")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]


def test_rd1_la_api_es_rest_con_json_y_pide_token(tmp_path):
    c = cliente(tmp_path)
    assert c.get("/dispositivos/TTC_4/grafica").status_code == 401
    r = c.get("/dispositivos/TTC_4/grafica", headers=USUARIO)
    assert r.headers["content-type"].startswith("application/json")


# --- Servidor real en otro proceso ----------------------------------------------

def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_servidor_real_arranca_y_responde_por_http(tmp_path):
    puerto = _puerto_libre()
    entorno = {**os.environ, "SF_TOKENS": TOKENS, "SF_DIRECTORIO_DATOS": str(RAIZ), "SF_PUERTO": str(puerto)}
    proceso = subprocess.Popen([sys.executable, "-m", "sistema_ferroviario.servidor"], cwd=RAIZ, env=entorno,
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        base = f"http://127.0.0.1:{puerto}"
        for _ in range(120):
            if proceso.poll() is not None:
                pytest.fail(f"El servidor terminó: {proceso.stderr.read().decode(errors='replace')}")
            try:
                if httpx.get(f"{base}/", follow_redirects=True, timeout=1).status_code == 200:
                    break
            except httpx.TransportError:
                time.sleep(0.5)
        else:
            pytest.fail("El servidor no respondió en 60 s")
        assert httpx.get(f"{base}/dispositivos/TTC_4/grafica", timeout=5).status_code == 401
        r = httpx.post(f"{base}/dispositivos/TTC_4/cargas", json={"ruta_fichero": "TTC_4.csv"},
                       headers=USUARIO, timeout=60)
        assert r.status_code == 200 and r.json() == {"mediciones_cargadas": 138_450}
    finally:
        proceso.terminate()
        proceso.wait(timeout=10)
