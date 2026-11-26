"""Tests de la API REST: IncidenciasController y VisualizacionController.

Cada endpoint cubre como mínimo: éxito (200/201), autenticación (401/403),
entrada inválida (400), recurso inexistente (404), fallo interno (500) y el
caso más arriesgado del endpoint (+1). Si un caso no aplica, se documenta.
"""

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from sistema_ferroviario.aplicacion.modulo_ml import IModuloMachineLearning
from sistema_ferroviario.aplicacion.servicio_adquisicion_datos import ServicioAdquisicionDatos
from sistema_ferroviario.aplicacion.servicio_incidencias import ServicioIncidencias
from sistema_ferroviario.aplicacion.servicio_suscripciones import ServicioSuscripciones
from sistema_ferroviario.aplicacion.servicio_visualizacion import ServicioVisualizacion
from sistema_ferroviario.dominio.incidencia import Incidencia, PrediccionIncidencia, TipoIncidencia
from sistema_ferroviario.dominio.via import DispositivoVia, ViaFerroviaria
from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV
from sistema_ferroviario.presentacion.api import crear_app
from sistema_ferroviario.presentacion.autenticacion import Autenticador, Credencial, Rol
from sistema_ferroviario.presentacion.incidencias_controller import IncidenciasController
from sistema_ferroviario.presentacion.visualizacion_controller import VisualizacionController

USUARIO = {"Authorization": "Bearer tok-usuario"}
GESTOR = {"Authorization": "Bearer tok-gestor"}
HORA_INC = datetime(2025, 4, 22, 22, 24, 30, tzinfo=timezone.utc)

CSV_VALIDO = (
    "measurement,time,ttc_channel,ttc_id,ttc_name,value\n"
    "status,2025-04-22T22:24:21.512Z,ALL,7,4,1\n"
    "voltageReceiver1,2025-04-22T22:24:21.512Z,a,7,4,1.741\n"
    "voltageReceiver2,2025-04-22T22:24:21.512Z,a,7,4,1.6\n"
    "status,2025-04-22T22:24:21.531Z,ALL,7,4,1\n"
    "voltageReceiver1,2025-04-22T22:24:21.531Z,b,7,4,1.765\n"
    "voltageReceiver2,2025-04-22T22:24:21.531Z,b,7,4,1.647\n"
)


class ModuloFalso(IModuloMachineLearning):
    def detectar_incidencias(self, mediciones):
        return [Incidencia("INC-ML-1", TipoIncidencia.SALTO_FRECUENCIA, HORA_INC, "Salto")]

    def predecir_incidencias(self, mediciones):
        return [PrediccionIncidencia("PRED-ML-1", TipoIncidencia.BLOQUEO_PROLONGADO, HORA_INC)]


class Sistema:
    """Monta la aplicación completa con servicios reales y un ML falso."""

    def __init__(self, directorio):
        (directorio / "TTC_4.csv").write_text(CSV_VALIDO, encoding="utf-8")
        (directorio / "roto.csv").write_text("measurement,time\nstatus,ayer\n", encoding="utf-8")
        self.via = ViaFerroviaria("V1", "Madrid-Toledo")
        self.via.agregar_dispositivo(DispositivoVia("TTC_4", 0))
        self.via.agregar_dispositivo(DispositivoVia("VACIO", 200))
        self.adquisicion = ServicioAdquisicionDatos(AdaptadorLecturaCSV(), self.via)
        self.incidencias = ServicioIncidencias(ModuloFalso(), self.via)
        self.suscripciones = ServicioSuscripciones()
        self.visualizacion = ServicioVisualizacion(self.via)
        app = crear_app(
            IncidenciasController(self.adquisicion, self.incidencias, self.suscripciones, directorio),
            VisualizacionController(self.visualizacion),
            Autenticador({
                "tok-usuario": Credencial("USR-1", Rol.USUARIO),
                "tok-gestor": Credencial("GES-1", Rol.GESTOR),
            }),
        )
        self.cliente = TestClient(app, raise_server_exceptions=False)

    def cargar(self):
        r = self.cliente.post("/dispositivos/TTC_4/cargas", json={"ruta_fichero": "TTC_4.csv"}, headers=USUARIO)
        assert r.status_code == 200, r.text


@pytest.fixture
def s(tmp_path):
    return Sistema(tmp_path)


def fallo_interno(*args, **kwargs):
    raise RuntimeError("detalle interno que no debe salir: /ruta/secreta")


def assert_500_sin_detalles(r):
    assert r.status_code == 500
    assert r.json() == {"detalle": "Error interno del servidor"}
    assert "secreta" not in r.text


# --- Autenticación (común) --------------------------------------------------

@pytest.mark.parametrize("cabeceras", [{}, {"Authorization": "Bearer falso"}, {"Authorization": "tok-usuario"}])
def test_sin_token_valido_devuelve_401_en_todos_los_endpoints(s, cabeceras):
    peticiones = [
        ("post", "/dispositivos/TTC_4/cargas", {"ruta_fichero": "TTC_4.csv"}),
        ("post", "/dispositivos/TTC_4/procesamiento", None),
        ("post", "/dispositivos/TTC_4/incidencias", {"tipo": "SALTO_FRECUENCIA", "descripcion": "x"}),
        ("post", "/suscripciones", {"tipo": "SALTO_FRECUENCIA"}),
        ("get", "/dispositivos/TTC_4/grafica", None),
    ]
    for metodo, url, cuerpo in peticiones:
        r = getattr(s.cliente, metodo)(url, json=cuerpo, headers=cabeceras) if cuerpo else \
            getattr(s.cliente, metodo)(url, headers=cabeceras)
        assert r.status_code == 401, url
        assert r.headers["WWW-Authenticate"] == "Bearer"


# --- POST /dispositivos/{id}/cargas -----------------------------------------

def test_cargas_200_devuelve_mediciones_cargadas(s):
    r = s.cliente.post("/dispositivos/TTC_4/cargas", json={"ruta_fichero": "TTC_4.csv"}, headers=USUARIO)
    assert r.status_code == 200 and r.json() == {"mediciones_cargadas": 2}
    assert len(s.via.buscar_dispositivo("TTC_4").obtener_mediciones()) == 2


@pytest.mark.parametrize("cuerpo", [{}, {"ruta_fichero": ""}, {"ruta_fichero": 5}])
def test_cargas_400_cuerpo_invalido(s, cuerpo):
    r = s.cliente.post("/dispositivos/TTC_4/cargas", json=cuerpo, headers=USUARIO)
    assert r.status_code == 400 and "detalle" in r.json()


def test_cargas_400_csv_con_formato_incorrecto(s):
    r = s.cliente.post("/dispositivos/TTC_4/cargas", json={"ruta_fichero": "roto.csv"}, headers=USUARIO)
    assert r.status_code == 400 and "Cabecera incorrecta" in r.json()["detalle"]


@pytest.mark.parametrize("dispositivo, fichero", [("TTC_9", "TTC_4.csv"), ("TTC_4", "no_existe.csv")])
def test_cargas_404_dispositivo_o_fichero_inexistente(s, dispositivo, fichero):
    r = s.cliente.post(f"/dispositivos/{dispositivo}/cargas", json={"ruta_fichero": fichero}, headers=USUARIO)
    assert r.status_code == 404


def test_cargas_500_fallo_interno_sin_filtrar_detalles(s, monkeypatch):
    monkeypatch.setattr(s.adquisicion, "procesar_fichero_csv", fallo_interno)
    assert_500_sin_detalles(s.cliente.post("/dispositivos/TTC_4/cargas", json={"ruta_fichero": "TTC_4.csv"}, headers=USUARIO))


@pytest.mark.parametrize("ruta", ["../fuera.csv", "sub/../../fuera.csv", "C:/Windows/win.ini", "/etc/passwd"])
def test_cargas_rechaza_rutas_fuera_del_directorio_de_datos(s, tmp_path, ruta):
    # +1: la ruta llega del cliente; sin esta comprobación podría leer cualquier fichero del servidor.
    (tmp_path.parent / "fuera.csv").write_text(CSV_VALIDO, encoding="utf-8")
    r = s.cliente.post("/dispositivos/TTC_4/cargas", json={"ruta_fichero": ruta}, headers=USUARIO)
    assert r.status_code == 400 and "directorio de datos" in r.json()["detalle"]
    assert s.via.buscar_dispositivo("TTC_4").obtener_mediciones() == []


# --- POST /dispositivos/{id}/procesamiento ----------------------------------

def test_procesamiento_200_registra_incidencias_y_predicciones(s):
    s.cargar()
    r = s.cliente.post("/dispositivos/TTC_4/procesamiento", headers=USUARIO)
    assert r.status_code == 200 and r.json() == {"registradas": 2}


def test_procesamiento_400_no_aplica():
    pytest.skip("No aplica: el endpoint no tiene cuerpo ni parámetros; el id inválido es un 404.")


def test_procesamiento_404_dispositivo_inexistente(s):
    assert s.cliente.post("/dispositivos/TTC_9/procesamiento", headers=USUARIO).status_code == 404


def test_procesamiento_500_si_falla_el_modulo_ml(s, monkeypatch):
    monkeypatch.setattr(s.incidencias, "procesar_dispositivo", fallo_interno)
    assert_500_sin_detalles(s.cliente.post("/dispositivos/TTC_4/procesamiento", headers=USUARIO))


def test_procesamiento_repetido_no_duplica(s):
    # +1: el cliente puede reintentar la petición.
    s.cargar()
    s.cliente.post("/dispositivos/TTC_4/procesamiento", headers=USUARIO)
    r = s.cliente.post("/dispositivos/TTC_4/procesamiento", headers=USUARIO)
    assert r.status_code == 200 and r.json() == {"registradas": 0}


# --- POST /dispositivos/{id}/incidencias ------------------------------------

def test_incidencias_201_devuelve_id_y_queda_registrada(s):
    r = s.cliente.post("/dispositivos/TTC_4/incidencias",
                       json={"tipo": "salto_frecuencia", "descripcion": "Vibraciones"}, headers=USUARIO)
    assert r.status_code == 201
    [inc] = s.via.buscar_dispositivo("TTC_4").obtener_incidencias()
    assert r.json() == {"id_incidencia": inc.id_incidencia}


@pytest.mark.parametrize("cuerpo", [
    {"tipo": "INCENDIO", "descripcion": "x"},
    {"tipo": "SALTO_FRECUENCIA"},
    {"tipo": "SALTO_FRECUENCIA", "descripcion": "x" * 1001},
])
def test_incidencias_400_cuerpo_invalido(s, cuerpo):
    r = s.cliente.post("/dispositivos/TTC_4/incidencias", json=cuerpo, headers=USUARIO)
    assert r.status_code == 400
    assert s.via.buscar_dispositivo("TTC_4").obtener_incidencias() == []


def test_incidencias_404_dispositivo_inexistente(s):
    r = s.cliente.post("/dispositivos/TTC_9/incidencias",
                       json={"tipo": "SALTO_FRECUENCIA", "descripcion": "x"}, headers=USUARIO)
    assert r.status_code == 404


def test_incidencias_500_fallo_interno(s, monkeypatch):
    monkeypatch.setattr(s.incidencias, "publicar_incidencia_manual", fallo_interno)
    assert_500_sin_detalles(s.cliente.post(
        "/dispositivos/TTC_4/incidencias", json={"tipo": "SALTO_FRECUENCIA", "descripcion": "x"}, headers=USUARIO))


def test_incidencias_el_autor_sale_del_token_no_del_cuerpo(s):
    # +1: un usuario no puede publicar en nombre de otro.
    s.cliente.post("/dispositivos/TTC_4/incidencias",
                   json={"tipo": "SALTO_FRECUENCIA", "descripcion": "x", "id_usuario": "GES-1"}, headers=USUARIO)
    [inc] = s.via.buscar_dispositivo("TTC_4").obtener_incidencias()
    assert inc.id_usuario_publicador == "USR-1"


# --- POST /suscripciones -------------------------------------------------------

def test_suscripciones_201_suscribe_al_gestor_del_token(s):
    r = s.cliente.post("/suscripciones", json={"tipo": "BLOQUEO_PROLONGADO"}, headers=GESTOR)
    assert r.status_code == 201
    [sus] = s.suscripciones.consultar_suscripciones_por_gestor("GES-1")
    assert r.json() == {"id_suscripcion": sus.id_suscripcion}


def test_suscripciones_403_un_usuario_no_gestor_no_puede_suscribirse(s):
    r = s.cliente.post("/suscripciones", json={"tipo": "BLOQUEO_PROLONGADO"}, headers=USUARIO)
    assert r.status_code == 403
    assert s.suscripciones.consultar_suscripciones_por_gestor("USR-1") == []


@pytest.mark.parametrize("cuerpo", [{}, {"tipo": "INCENDIO"}, {"tipo": None}])
def test_suscripciones_400_tipo_invalido(s, cuerpo):
    assert s.cliente.post("/suscripciones", json=cuerpo, headers=GESTOR).status_code == 400


def test_suscripciones_404_no_aplica():
    pytest.skip("No aplica: la ruta no identifica ningún recurso; el gestor sale del token.")


def test_suscripciones_500_fallo_interno(s, monkeypatch):
    monkeypatch.setattr(s.suscripciones, "registrar_suscripcion", fallo_interno)
    assert_500_sin_detalles(s.cliente.post("/suscripciones", json={"tipo": "BLOQUEO_PROLONGADO"}, headers=GESTOR))


def test_suscripciones_repetir_devuelve_la_misma(s):
    # +1: idempotencia ante reintentos del cliente.
    a = s.cliente.post("/suscripciones", json={"tipo": "SALTO_FRECUENCIA"}, headers=GESTOR).json()
    b = s.cliente.post("/suscripciones", json={"tipo": "SALTO_FRECUENCIA"}, headers=GESTOR).json()
    assert a == b and len(s.suscripciones.consultar_suscripciones_por_gestor("GES-1")) == 1


# --- GET /dispositivos/{id}/grafica -------------------------------------------

def test_grafica_200_devuelve_el_ultimo_minuto(s):
    s.cargar()
    s.cliente.post("/dispositivos/TTC_4/procesamiento", headers=USUARIO)

    r = s.cliente.get("/dispositivos/TTC_4/grafica", headers=USUARIO)

    assert r.status_code == 200
    datos = r.json()
    assert datos["minuto_referencia"] == "2025-04-22T22:24:00+00:00"
    assert datos["mediciones"] == [
        {"hora": "2025-04-22T22:24:21.512000+00:00", "canal": "a",
         "voltaje_receptor1": 1.741, "voltaje_receptor2": 1.6, "estado": "LIBRE"},
        {"hora": "2025-04-22T22:24:21.531000+00:00", "canal": "b",
         "voltaje_receptor1": 1.765, "voltaje_receptor2": 1.647, "estado": "LIBRE"},
    ]
    assert datos["incidencias"] == [{"id_incidencia": "INC-ML-1", "tipo": "SALTO_FRECUENCIA",
                                     "timestamp": "2025-04-22T22:24:30+00:00", "descripcion": "Salto",
                                     "manual": False}]
    assert datos["predicciones"] == [{"id_prediccion": "PRED-ML-1", "tipo": "BLOQUEO_PROLONGADO",
                                      "timestamp_prediccion": "2025-04-22T22:24:30+00:00"}]


@pytest.mark.parametrize("minuto", ["ayer", "2025-04-22T22:24"])
def test_grafica_400_minuto_invalido_o_sin_zona(s, minuto):
    s.cargar()
    r = s.cliente.get("/dispositivos/TTC_4/grafica", params={"minuto": minuto}, headers=USUARIO)
    assert r.status_code == 400


@pytest.mark.parametrize("dispositivo", ["TTC_9", "VACIO"])
def test_grafica_404_dispositivo_inexistente_o_sin_mediciones(s, dispositivo):
    assert s.cliente.get(f"/dispositivos/{dispositivo}/grafica", headers=USUARIO).status_code == 404


def test_grafica_500_fallo_interno(s, monkeypatch):
    monkeypatch.setattr(s.visualizacion, "generar_datos_grafica_minuto", fallo_interno)
    assert_500_sin_detalles(s.cliente.get("/dispositivos/TTC_4/grafica", headers=USUARIO))


def test_grafica_minuto_en_hora_de_madrid_se_convierte_a_utc(s):
    # +1: el lío de Excel (UTC frente a hora local) no puede repetirse en la API.
    s.cargar()
    r = s.cliente.get("/dispositivos/TTC_4/grafica",
                      params={"minuto": "2025-04-23T00:24:00+02:00"}, headers=GESTOR)
    assert r.status_code == 200
    assert r.json()["minuto_referencia"] == "2025-04-22T22:24:00+00:00"
    assert len(r.json()["mediciones"]) == 2
