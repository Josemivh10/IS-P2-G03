"""Tests de la predicción del estado de la vía (libre / ocupado).

Esquema:
- El modelo se consulta cada `paso_s` segundos (instante t).
- Entrada: las últimas N lecturas con hora <= t y el silencio desde la última.
- Etiqueta: 1 si la vía estará OCUPADA en t + H, es decir, el estado de la
  última lectura con hora <= t + H.
"""

from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.infraestructura.ml.estado import (
    CambioEstado,
    ConfiguracionEstado,
    PredictorEstadoGRU,
    anticipacion_de_cambios,
    cambios_de_estado,
    construir_muestras_estado,
    estado_actual,
)

T0 = datetime(2025, 4, 4, 22, 0, 0, tzinfo=timezone.utc)
LIBRE, OCUPADO = EstadoOcupacion.LIBRE, EstadoOcupacion.OCUPADO
CONFIG = ConfiguracionEstado(paso_s=10, lecturas_ventana=3, horizonte_s=30)


def m(s, estado=LIBRE, v1=1.7, v2=1.6, canal=Canal.A):
    return MedicionElectrica(T0 + timedelta(seconds=s), canal, v1, v2, estado)


def instante(conjunto, segundos):
    objetivo = np.datetime64((T0 + timedelta(seconds=segundos)).replace(tzinfo=None), "ms")
    (indices,) = np.nonzero(conjunto.instantes == objetivo)
    assert len(indices) == 1, f"No hay muestra en t = {segundos} s"
    return indices[0]


# --- Cambios de estado -------------------------------------------------------

def test_cambios_de_estado_encuentra_llegadas_y_salidas_con_su_hora():
    lecturas = [m(0), m(60), m(70, OCUPADO), m(80, OCUPADO), m(130), m(190)]
    cambios = cambios_de_estado(lecturas)
    assert cambios == [CambioEstado(T0 + timedelta(seconds=70), LIBRE, OCUPADO),
                       CambioEstado(T0 + timedelta(seconds=130), OCUPADO, LIBRE)]
    assert [c.es_llegada for c in cambios] == [True, False]


def test_sin_cambios_de_estado_devuelve_lista_vacia():
    assert cambios_de_estado([m(0), m(60), m(120)]) == []


def test_cambios_de_estado_exige_orden_temporal():
    with pytest.raises(ValueError, match="orden"):
        cambios_de_estado([m(60), m(0, OCUPADO)])


# --- Muestras ----------------------------------------------------------------

def test_etiqueta_es_el_estado_de_la_ultima_lectura_en_t_mas_h():
    lecturas = [m(0), m(10), m(20), m(55, OCUPADO), m(65, OCUPADO), m(100), m(160), m(220)]
    conjunto = construir_muestras_estado(lecturas, CONFIG)
    # t = 20: en t + 30 = 50 la última lectura es la de 20 s -> libre.
    assert conjunto.etiquetas[instante(conjunto, 20), 0] == 0
    # t = 30: en 60 s la última es la de 55 s -> ocupado.
    assert conjunto.etiquetas[instante(conjunto, 30), 0] == 1
    # t = 70: en 100 s llega una lectura libre (<= t + H cuenta).
    assert conjunto.etiquetas[instante(conjunto, 70), 0] == 0


def test_la_entrada_nunca_contiene_lecturas_posteriores_a_t():
    lecturas = [m(0), m(10), m(20), m(55, OCUPADO), m(65, OCUPADO), m(100), m(160), m(220)]
    conjunto = construir_muestras_estado(lecturas, CONFIG)
    i = instante(conjunto, 50)
    assert estado_actual(conjunto)[i] == 0          # la lectura ocupada de 55 s aún no ha llegado
    assert conjunto.silencio_s[i] == pytest.approx(30)


def test_estado_actual_es_el_de_la_ultima_lectura_conocida():
    lecturas = [m(0), m(10), m(20), m(55, OCUPADO), m(65, OCUPADO), m(100), m(160), m(220)]
    conjunto = construir_muestras_estado(lecturas, CONFIG)
    assert estado_actual(conjunto)[instante(conjunto, 60)] == 1
    assert estado_actual(conjunto)[instante(conjunto, 110)] == 0


def test_solo_hay_muestras_si_se_conoce_el_estado_en_t_mas_h():
    conjunto = construir_muestras_estado([m(s) for s in range(0, 300, 20)], CONFIG)
    ultimo = (conjunto.instantes[-1] - np.datetime64(T0.replace(tzinfo=None), "ms")) / np.timedelta64(1, "s")
    assert ultimo + CONFIG.horizonte_s <= 280


def test_muestras_con_pocas_lecturas_lanza_error():
    with pytest.raises(ValueError, match="al menos 3"):
        construir_muestras_estado([m(0), m(10)], CONFIG)


# --- Anticipación de cada cambio ----------------------------------------------

def _consultas(*segundos):
    return np.array([np.datetime64((T0 + timedelta(seconds=s)).replace(tzinfo=None), "ms") for s in segundos])


def test_cambio_anticipado_si_una_consulta_de_los_h_segundos_previos_ya_predijo_el_nuevo_estado():
    salida = CambioEstado(T0 + timedelta(seconds=100), OCUPADO, LIBRE)
    instantes = _consultas(60, 70, 80, 90, 100)
    prediccion = np.array([1, 0, 0, 0, 0])        # ocupado en t + H: 0 = libre
    (fila,) = anticipacion_de_cambios([salida], instantes, prediccion, horizonte_s=30)
    assert fila == {"hora": salida.hora.isoformat(), "tipo": "salida", "anticipado": True, "adelanto_s": 30.0}


def test_cambio_no_anticipado_si_solo_acierta_despues_de_ocurrir():
    llegada = CambioEstado(T0 + timedelta(seconds=100), LIBRE, OCUPADO)
    instantes = _consultas(80, 90, 100, 110)
    (fila,) = anticipacion_de_cambios([llegada], instantes, np.array([0, 0, 1, 1]), horizonte_s=30)
    assert fila["tipo"] == "llegada" and not fila["anticipado"] and fila["adelanto_s"] == 0.0


def test_no_cuenta_una_prediccion_hecha_antes_del_cambio_anterior():
    # Llega un tren a los 100 s y se va 1 s después. La consulta de los 90 s
    # decía "libre" porque aún no había llegado: no anticipa la salida.
    llegada = CambioEstado(T0 + timedelta(seconds=100), LIBRE, OCUPADO)
    salida = CambioEstado(T0 + timedelta(seconds=101), OCUPADO, LIBRE)
    instantes = _consultas(80, 90, 100.5)
    filas = anticipacion_de_cambios([llegada, salida], instantes, np.array([0, 0, 1]), horizonte_s=30)
    assert [f["anticipado"] for f in filas] == [False, False]


# --- Predictor ---------------------------------------------------------------

RAPIDO = ConfiguracionEstado(paso_s=5, lecturas_ventana=6, horizonte_s=30, semilla=1, oculto=16,
                             epocas=40, tamano_lote=64, tasa_aprendizaje=1e-2, paciencia=40)


def trenes(n_trenes: int, inicio: float = 0.0) -> list[MedicionElectrica]:
    """Vía en reposo (una lectura por minuto) y trenes con el patrón real.

    Al llegar el tren cae R2; después cae R1; R2 se recupera y 30 s más tarde
    la vía vuelve a estar libre. La recuperación de R2 anuncia la salida.
    """
    lecturas, t = [], inicio
    for _ in range(n_trenes):
        for _ in range(8):
            lecturas.append(m(t))
            t += 60
        lecturas += [m(t, OCUPADO, 1.7, 0.1), m(t + 20, OCUPADO, 0.1, 0.1),
                     m(t + 40, OCUPADO, 0.1, 1.4), m(t + 70, LIBRE, 1.6, 1.6)]
        t += 100
    return lecturas + [m(t + 60 * k) for k in range(4)]


@pytest.fixture(scope="module")
def entrenado():
    entrenamiento = construir_muestras_estado(trenes(12), RAPIDO)
    validacion = construir_muestras_estado(trenes(3, inicio=100_000), RAPIDO)
    modelo = PredictorEstadoGRU(RAPIDO)
    historial = modelo.entrenar(entrenamiento, validacion)
    return modelo, validacion, historial


def test_predictor_anticipa_la_salida_cuando_se_recupera_r2(entrenado):
    modelo, validacion, _ = entrenado
    probabilidad = modelo.predecir(validacion)
    actual = estado_actual(validacion)
    # Muestras con la vía ocupada ahora y libre en t + H tras recuperarse R2.
    salida = (actual == 1) & (validacion.etiquetas[:, 0] == 0)
    assert salida.any()
    assert (probabilidad[salida] < 0.5).mean() >= 0.8


def test_predictor_devuelve_una_probabilidad_por_muestra(entrenado):
    modelo, validacion, _ = entrenado
    probabilidad = modelo.predecir(validacion)
    assert probabilidad.shape == (len(validacion),)
    assert ((probabilidad >= 0) & (probabilidad <= 1)).all()


def test_predictor_misma_semilla_mismo_resultado(entrenado):
    modelo, validacion, _ = entrenado
    otro = PredictorEstadoGRU(RAPIDO)
    otro.entrenar(construir_muestras_estado(trenes(12), RAPIDO), validacion)
    np.testing.assert_allclose(modelo.predecir(validacion), otro.predecir(validacion), atol=1e-6)


def test_predictor_guarda_el_historial(entrenado):
    _, _, historial = entrenado
    assert historial and {"epoca", "perdida_entrenamiento", "perdida_validacion"} <= historial[0].keys()


def test_guardar_y_cargar_da_las_mismas_predicciones(entrenado, tmp_path):
    modelo, validacion, _ = entrenado
    ruta = tmp_path / "estado.pt"
    modelo.guardar(ruta)
    cargado = PredictorEstadoGRU.cargar(ruta)
    np.testing.assert_allclose(cargado.predecir(validacion), modelo.predecir(validacion), atol=1e-6)
    assert cargado.config == RAPIDO


def test_predictor_sin_entrenar_lanza_error():
    conjunto = construir_muestras_estado(trenes(1), RAPIDO)
    with pytest.raises(RuntimeError, match="entrenar"):
        PredictorEstadoGRU(RAPIDO).predecir(conjunto)


def test_entrenar_sin_ningun_cambio_de_estado_lanza_error():
    reposo = construir_muestras_estado([m(60 * k) for k in range(40)], RAPIDO)
    with pytest.raises(ValueError, match="cambio de estado"):
        PredictorEstadoGRU(RAPIDO).entrenar(reposo, reposo)
