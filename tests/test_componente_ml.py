"""Tests de ComponenteMachineLearning (bloque 4): implementación de IModuloMachineLearning.

- detectar_incidencias: reglas exactas del etiquetado (sección 10.4). Lo que
  ya ha ocurrido no necesita un modelo.
- predecir_incidencias: modelo entrenado (GRU) consultado cada `paso_s`
  segundos hasta la última lectura. Las alertas seguidas forman UNA predicción.
- Ids deterministas: procesar dos veces no duplica nada en ServicioIncidencias.
"""

from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from sistema_ferroviario.aplicacion.modulo_ml import IModuloMachineLearning
from sistema_ferroviario.aplicacion.servicio_incidencias import ServicioIncidencias
from sistema_ferroviario.dominio.incidencia import TipoIncidencia
from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.dominio.via import DispositivoVia, ViaFerroviaria
from sistema_ferroviario.infraestructura.ml.componente_ml import ComponenteMachineLearning
from sistema_ferroviario.infraestructura.ml.modelos import ClasificadorGRU, ConfiguracionEntrenamiento
from sistema_ferroviario.infraestructura.ml.ventanas import (
    CARACTERISTICAS,
    ConfiguracionVentanas,
    construir_ventanas,
)

T0 = datetime(2025, 4, 24, 10, 0, 0, tzinfo=timezone.utc)
VENTANAS = ConfiguracionVentanas(paso_s=10, lecturas_ventana=3, horizonte_s=60)
UMBRALES = {"SALTO_FRECUENCIA": 0.5, "BLOQUEO_PROLONGADO": 0.5}
SALTO, BLOQUEO = TipoIncidencia.SALTO_FRECUENCIA, TipoIncidencia.BLOQUEO_PROLONGADO


def m(s, v1=1.7, canal=Canal.A):
    return MedicionElectrica(T0 + timedelta(seconds=s), canal, v1, 1.6, EstadoOcupacion.LIBRE)


def reposo(segundos):
    return [m(s) for s in segundos]


class PredictorFalso:
    """Alerta de salto si la última lectura tiene R1 < 1 V; de bloqueo si el silencio > 60 s."""

    def __init__(self, probabilidad: float = 1.0) -> None:
        self.probabilidad = probabilidad

    def predecir(self, conjunto):
        r1 = conjunto.lecturas[conjunto.fin, CARACTERISTICAS.index("voltaje_receptor1")]
        return np.column_stack([(r1 < 1) * self.probabilidad,
                                (conjunto.silencio_s > 60) * self.probabilidad]).astype(np.float32)


def componente(predictor=None, umbrales=UMBRALES):
    return ComponenteMachineLearning(predictor or PredictorFalso(), umbrales, VENTANAS)


# --- Detección (reglas) -------------------------------------------------------

def test_implementa_la_interfaz_del_diseno():
    assert isinstance(componente(), IModuloMachineLearning)


def test_detecta_cada_salto_con_su_descripcion():
    datos = reposo(range(0, 300, 30)) + [m(300, v1=0.2)] + reposo(range(330, 600, 30))
    incidencias = componente().detectar_incidencias(datos)
    assert [i.tipo for i in incidencias] == [SALTO, SALTO]
    bajada = incidencias[0]
    assert bajada.timestamp == T0 + timedelta(seconds=300)
    assert bajada.id_usuario_publicador is None
    assert "R1" in bajada.descripcion and "canal a" in bajada.descripcion and "-1.500 V" in bajada.descripcion


def test_detecta_el_bloqueo_con_su_duracion():
    datos = reposo(range(0, 300, 30)) + reposo(range(500, 800, 30))
    (bloqueo,) = componente().detectar_incidencias(datos)
    assert bloqueo.tipo is BLOQUEO
    assert bloqueo.timestamp == T0 + timedelta(seconds=270)
    assert "230.0 s sin datos" in bloqueo.descripcion


def test_ids_deterministas_y_unicos():
    datos = reposo(range(0, 300, 30)) + [m(300, v1=0.2)] + reposo(range(330, 600, 30)) + reposo(range(800, 900, 30))
    primera = componente().detectar_incidencias(datos)
    segunda = componente().detectar_incidencias(datos)
    assert [i.id_incidencia for i in primera] == [i.id_incidencia for i in segunda]
    assert len({i.id_incidencia for i in primera}) == len(primera) == 3


def test_sin_mediciones_no_hay_incidencias_ni_predicciones():
    assert componente().detectar_incidencias([]) == []
    assert componente().predecir_incidencias([]) == []


# --- Predicción (modelo) ------------------------------------------------------

def test_alertas_seguidas_forman_una_sola_prediccion():
    # R1 bajo en 300 y 330 (dos lecturas): alerta desde t = 300 hasta 359.
    datos = reposo(range(0, 300, 30)) + [m(300, v1=0.2), m(330, v1=0.2)] + reposo(range(360, 600, 30))
    predicciones = componente().predecir_incidencias(datos)
    assert [(p.tipo, p.timestamp_prediccion) for p in predicciones] == [(SALTO, T0 + timedelta(seconds=300))]


def test_alertas_separadas_dan_predicciones_separadas_por_tipo():
    datos = (reposo(range(0, 300, 30)) + [m(300, v1=0.2)] + reposo(range(330, 600, 30))
             + reposo(range(670, 800, 30)))                      # silencio de 570 a 670
    predicciones = componente().predecir_incidencias(datos)
    assert [(p.tipo, (p.timestamp_prediccion - T0).total_seconds()) for p in predicciones] == [
        (SALTO, 300), (BLOQUEO, 640)]                            # bloqueo: primer instante con silencio > 60


def test_respeta_el_umbral_de_cada_clase():
    datos = reposo(range(0, 300, 30)) + [m(300, v1=0.2)] + reposo(range(330, 600, 30))
    assert componente(PredictorFalso(0.5), {"SALTO_FRECUENCIA": 0.9, "BLOQUEO_PROLONGADO": 0.9}) \
        .predecir_incidencias(datos) == []


def test_predice_hasta_la_ultima_lectura():
    # Tiempo real: la última lectura (R1 bajo) ya debe generar la alerta.
    datos = reposo(range(0, 300, 30)) + [m(305, v1=0.2)]
    (prediccion,) = componente().predecir_incidencias(datos)
    assert prediccion.timestamp_prediccion == T0 + timedelta(seconds=305)


def test_con_pocas_lecturas_no_predice():
    assert componente().predecir_incidencias(reposo(range(0, 60, 30))) == []


def test_ids_de_prediccion_deterministas():
    datos = reposo(range(0, 300, 30)) + [m(300, v1=0.2)] + reposo(range(330, 600, 30))
    a = componente().predecir_incidencias(datos)
    b = componente().predecir_incidencias(datos)
    assert [p.id_prediccion for p in a] == [p.id_prediccion for p in b]
    assert a[0].id_prediccion.startswith("PRED-SALTO_FRECUENCIA-")


def test_faltan_umbrales_lanza_error():
    with pytest.raises(ValueError, match="BLOQUEO_PROLONGADO"):
        componente(umbrales={"SALTO_FRECUENCIA": 0.5})


# --- Guardar y cargar el modelo entrenado --------------------------------------

@pytest.fixture(scope="module")
def gru_entrenada():
    datos = []
    for k in range(12):                     # 12 episodios: bajada de R1 y un hueco de 150 s
        base = k * 1500
        datos += [m(base + s) for s in range(0, 600, 30)] + [m(base + 600, v1=0.2)]
        datos += [m(base + s) for s in range(630, 900, 30)] + [m(base + s) for s in range(1050, 1500, 30)]
    conjunto = construir_ventanas(datos, VENTANAS)
    gru = ClasificadorGRU(ConfiguracionEntrenamiento(semilla=3, oculto=8, epocas=3, tamano_lote=64))
    gru.entrenar(conjunto, conjunto)
    return gru, datos


def test_guardar_y_cargar_da_las_mismas_predicciones(tmp_path, gru_entrenada):
    gru, datos = gru_entrenada
    original = ComponenteMachineLearning(gru, UMBRALES, VENTANAS)
    ruta = tmp_path / "modelo.pt"
    original.guardar(ruta)
    cargado = ComponenteMachineLearning.cargar(ruta)
    assert cargado.umbrales == UMBRALES and cargado.config_ventanas == VENTANAS
    assert cargado.predecir_incidencias(datos) == original.predecir_incidencias(datos)


def test_cargar_fichero_inexistente_o_de_otra_version_lanza_error(tmp_path, gru_entrenada):
    with pytest.raises(FileNotFoundError):
        ComponenteMachineLearning.cargar(tmp_path / "no_existe.pt")
    ruta = tmp_path / "modelo.pt"
    ComponenteMachineLearning(gru_entrenada[0], UMBRALES, VENTANAS).guardar(ruta, version=99)
    with pytest.raises(ValueError, match="versión"):
        ComponenteMachineLearning.cargar(ruta)


def test_solo_se_puede_guardar_una_gru(tmp_path):
    with pytest.raises(TypeError, match="ClasificadorGRU"):
        componente().guardar(tmp_path / "modelo.pt")


# --- Integración con ServicioIncidencias ---------------------------------------

def test_servicio_registra_una_vez_lo_que_detecta_y_predice():
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    dispositivo = DispositivoVia("TTC_4", 0)
    for x in reposo(range(0, 300, 30)) + [m(300, v1=0.2)] + reposo(range(330, 600, 30)):
        dispositivo.agregar_medicion(x)
    via.agregar_dispositivo(dispositivo)
    servicio = ServicioIncidencias(componente(), via)
    assert servicio.procesar_dispositivo("TTC_4") == 2 + 1     # 2 saltos + 1 predicción
    assert servicio.procesar_dispositivo("TTC_4") == 0         # nada duplicado
