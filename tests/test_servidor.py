"""Tests del arranque del servidor (bloque 4).

La configuración entra SOLO por variables de entorno: los tokens nunca están en
el código. El extremo a extremo usa el ComponenteMachineLearning real con una
GRU pequeña entrenada en el test.
"""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.infraestructura.ml.componente_ml import ComponenteMachineLearning
from sistema_ferroviario.infraestructura.ml.modelos import ClasificadorGRU, ConfiguracionEntrenamiento
from sistema_ferroviario.infraestructura.ml.ventanas import ConfiguracionVentanas, construir_ventanas
from sistema_ferroviario.presentacion.autenticacion import Credencial, Rol
from sistema_ferroviario.servidor import crear_app_desde_entorno, leer_dispositivos, leer_tokens

T0 = datetime(2025, 4, 24, 10, 0, 0, tzinfo=timezone.utc)
VENTANAS = ConfiguracionVentanas(paso_s=10, lecturas_ventana=3, horizonte_s=60)
TOKENS = "tok-u:USR-1:usuario;tok-g:GES-1:gestor"
USUARIO = {"Authorization": "Bearer tok-u"}


# --- Tokens y dispositivos ------------------------------------------------------

def test_lee_los_tokens_con_su_usuario_y_rol():
    assert leer_tokens(TOKENS) == {"tok-u": Credencial("USR-1", Rol.USUARIO),
                                   "tok-g": Credencial("GES-1", Rol.GESTOR)}


@pytest.mark.parametrize("texto, mensaje", [
    ("tok-u:USR-1", r"entrada 1.*token:id_usuario:rol"),
    ("tok-u:USR-1:usuario;tok-g::gestor", r"entrada 2"),
    ("tok-u:USR-1:jefe", r"rol 'jefe'.*usuario, gestor"),
    ("tok-u:USR-1:usuario;tok-u:USR-2:gestor", r"repetido"),
    ("  ", r"ningún token"),
])
def test_tokens_mal_formados_lanzan_error_claro(texto, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        leer_tokens(texto)


def test_lee_los_dispositivos_y_su_posicion():
    assert leer_dispositivos("TTC_4:0;TTC_5:200") == [("TTC_4", 0), ("TTC_5", 200)]
    with pytest.raises(ValueError, match="posición"):
        leer_dispositivos("TTC_4:cero")


# --- Errores de configuración -----------------------------------------------------

def test_sin_sf_tokens_no_arranca(tmp_path):
    with pytest.raises(ValueError, match="SF_TOKENS"):
        crear_app_desde_entorno({"SF_DIRECTORIO_DATOS": str(tmp_path)})


def test_sin_modelo_entrenado_no_arranca(tmp_path):
    with pytest.raises(FileNotFoundError, match="modelo"):
        crear_app_desde_entorno({"SF_TOKENS": TOKENS, "SF_DIRECTORIO_DATOS": str(tmp_path),
                                 "SF_MODELO": str(tmp_path / "no_existe.pt")})


# --- Extremo a extremo con la GRU real -------------------------------------------

def _mediciones():
    datos, hora = [], T0
    for k in range(10):                                  # 10 episodios: bajada de R1 y un hueco de 150 s
        for s in range(0, 900, 30):
            v1 = 0.2 if s == 600 else 1.7
            datos.append(MedicionElectrica(T0 + timedelta(seconds=k * 1200 + s), Canal.A, v1, 1.6,
                                           EstadoOcupacion.LIBRE))
    return datos


def _csv(mediciones) -> str:
    filas = ["measurement,time,ttc_channel,ttc_id,ttc_name,value"]
    for x in mediciones:
        h = x.hora.strftime("%Y-%m-%dT%H:%M:%SZ")
        filas += [f"status,{h},ALL,7,4,1", f"voltageReceiver1,{h},a,7,4,{x.voltaje_receptor1}",
                  f"voltageReceiver2,{h},a,7,4,{x.voltaje_receptor2}"]
    return "\n".join(filas) + "\n"


@pytest.fixture(scope="module")
def entorno(tmp_path_factory):
    directorio = tmp_path_factory.mktemp("servidor")
    mediciones = _mediciones()
    (directorio / "TTC_4.csv").write_text(_csv(mediciones), encoding="utf-8")
    conjunto = construir_ventanas(mediciones, VENTANAS)
    gru = ClasificadorGRU(ConfiguracionEntrenamiento(semilla=5, oculto=8, epocas=3, tamano_lote=64))
    gru.entrenar(conjunto, conjunto)
    modelo = directorio / "modelo.pt"
    ComponenteMachineLearning(gru, {"SALTO_FRECUENCIA": 0.5, "BLOQUEO_PROLONGADO": 0.5}, VENTANAS).guardar(modelo)
    return {"SF_TOKENS": TOKENS, "SF_DIRECTORIO_DATOS": str(directorio), "SF_MODELO": str(modelo)}


def test_extremo_a_extremo_cargar_procesar_y_ver_la_grafica(entorno):
    cliente = TestClient(crear_app_desde_entorno(entorno), raise_server_exceptions=False)
    r = cliente.post("/dispositivos/TTC_4/cargas", json={"ruta_fichero": "TTC_4.csv"}, headers=USUARIO)
    assert r.status_code == 200 and r.json() == {"mediciones_cargadas": 300}
    r = cliente.post("/dispositivos/TTC_4/procesamiento", headers=USUARIO)
    assert r.status_code == 200
    # 20 saltos (bajada y subida en 10 episodios) + 9 bloqueos (huecos de 330 s) + predicciones
    assert r.json()["registradas"] >= 20 + 9
    assert cliente.post("/dispositivos/TTC_4/procesamiento", headers=USUARIO).json() == {"registradas": 0}

    r = cliente.get("/dispositivos/TTC_4/grafica", params={"minuto": "2025-04-24T10:10:00+00:00"}, headers=USUARIO)
    assert r.status_code == 200
    tipos = {i["tipo"] for i in r.json()["incidencias"]}
    assert tipos == {"SALTO_FRECUENCIA"} and all(not i["manual"] for i in r.json()["incidencias"])


def test_extremo_a_extremo_sin_token_devuelve_401(entorno):
    cliente = TestClient(crear_app_desde_entorno(entorno), raise_server_exceptions=False)
    assert cliente.post("/dispositivos/TTC_4/procesamiento").status_code == 401


def test_dispositivo_por_defecto_es_ttc_4_en_la_posicion_0(entorno):
    cliente = TestClient(crear_app_desde_entorno(entorno), raise_server_exceptions=False)
    assert cliente.post("/dispositivos/OTRO/procesamiento", headers=USUARIO).status_code == 404
