"""Tests de las ventanas temporales y las etiquetas de predicción (bloque 3, D16).

Esquema de predicción en tiempo real:
- El modelo se consulta cada `paso_s` segundos (instante t).
- Entrada: las últimas N lecturas con hora <= t (nunca lecturas futuras) y los
  segundos de silencio desde la última lectura.
- Etiqueta: 1 si la incidencia OCURRE en (t, t + H].
  * Salto: en la hora de la lectura donde se observa.
  * Bloqueo: cuando el silencio alcanza el umbral (desde + 90 s).
"""

from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.infraestructura.ml.etiquetado import UMBRAL_BLOQUEO_S
from sistema_ferroviario.infraestructura.ml.ventanas import (
    CARACTERISTICAS,
    CLASES,
    ConfiguracionVentanas,
    construir_ventanas,
    construir_ventanas_prediccion,
)

T0 = datetime(2025, 4, 4, 22, 0, 0, tzinfo=timezone.utc)
LIBRE, OCUPADO = EstadoOcupacion.LIBRE, EstadoOcupacion.OCUPADO
CONFIG = ConfiguracionVentanas(paso_s=10, lecturas_ventana=3, horizonte_s=60)
SALTO, BLOQUEO = CLASES.index("SALTO_FRECUENCIA"), CLASES.index("BLOQUEO_PROLONGADO")


def m(s, v1=1.7, canal=Canal.A, estado=LIBRE, v2=1.6):
    return MedicionElectrica(T0 + timedelta(seconds=s), canal, v1, v2, estado)


def reposo(segundos=range(0, 1200, 30)):
    return [m(s) for s in segundos]


def instante(conjunto, segundos):
    """Índice de la muestra cuyo instante es T0 + segundos."""
    objetivo = np.datetime64((T0 + timedelta(seconds=segundos)).replace(tzinfo=None), "ms")
    (indices,) = np.nonzero(conjunto.instantes == objetivo)
    assert len(indices) == 1, f"No hay muestra en t = {segundos} s"
    return indices[0]


# --- Instantes de consulta ---------------------------------------------------

def test_consulta_cada_paso_desde_que_hay_n_lecturas_hasta_que_se_conoce_el_futuro():
    conjunto = construir_ventanas(reposo(), CONFIG)
    segundos = (conjunto.instantes - np.datetime64(T0.replace(tzinfo=None), "ms")) / np.timedelta64(1, "s")
    # 3.ª lectura en t = 60 s; última en 1170 s; el horizonte de 60 s debe caber.
    assert segundos[0] == 60 and segundos[-1] == 1110
    assert set(np.diff(segundos)) == {10}


def test_ventana_son_las_n_ultimas_lecturas_con_hora_menor_o_igual_que_t():
    conjunto = construir_ventanas(reposo(), CONFIG)
    i = instante(conjunto, 90)                 # lecturas en 0, 30, 60, 90
    assert conjunto.fin[i] == 3                # la de t = 90 s cuenta
    j = instante(conjunto, 100)
    assert conjunto.fin[j] == 3 and conjunto.silencio_s[j] == pytest.approx(10)


def test_ninguna_ventana_contiene_lecturas_posteriores_a_su_instante():
    conjunto = construir_ventanas(reposo(), CONFIG)
    horas = np.array([np.datetime64(x.hora.replace(tzinfo=None), "ms") for x in reposo()])
    assert (horas[conjunto.fin] <= conjunto.instantes).all()
    assert (conjunto.fin >= CONFIG.lecturas_ventana - 1).all()


def test_menos_lecturas_que_la_ventana_lanza_error():
    with pytest.raises(ValueError, match="lecturas"):
        construir_ventanas(reposo(range(0, 60, 30)), CONFIG)


# --- Características ---------------------------------------------------------

def test_caracteristicas_de_cada_lectura():
    datos = [m(0), m(30, v1=0.1, canal=Canal.B, estado=OCUPADO, v2=0.0)] + reposo(range(60, 600, 30))
    conjunto = construir_ventanas(datos, CONFIG)
    assert conjunto.lecturas.shape == (len(datos), len(CARACTERISTICAS))
    assert conjunto.lecturas.dtype == np.float32
    fila = dict(zip(CARACTERISTICAS, conjunto.lecturas[1]))
    assert fila["voltaje_receptor1"] == pytest.approx(0.1)
    assert fila["voltaje_receptor2"] == 0.0
    assert fila["canal_b"] == 1 and fila["ocupado"] == 1
    assert fila["log_dt_anterior"] == pytest.approx(np.log1p(30))
    assert conjunto.lecturas[0, CARACTERISTICAS.index("log_dt_anterior")] == 0


def test_ventana_y_matriz_plana_para_la_linea_base():
    conjunto = construir_ventanas(reposo(), CONFIG)
    assert conjunto.ventanas(np.array([0, 1])).shape == (2, 3, len(CARACTERISTICAS))
    plana = conjunto.matriz_plana()
    assert plana.shape == (len(conjunto), 3 * len(CARACTERISTICAS) + 1)
    assert plana[0, -1] == conjunto.silencio_s[0]


# --- Etiquetas ---------------------------------------------------------------

def test_salto_se_etiqueta_si_ocurre_en_el_horizonte_y_no_si_ya_ocurrio():
    datos = reposo(range(0, 300, 30)) + [m(300, v1=0.2)] + reposo(range(330, 1200, 30))
    conjunto = construir_ventanas(datos, CONFIG)
    etiqueta = lambda s: conjunto.etiquetas[instante(conjunto, s), SALTO]
    assert etiqueta(240) == 1   # 300 está en (240, 300]
    assert etiqueta(290) == 1
    assert etiqueta(230) == 0   # 300 queda fuera de (230, 290]
    assert etiqueta(300) == 1   # en t = 300 ya se ve la bajada, pero la subida llega en 330
    assert etiqueta(330) == 0   # los dos saltos ya han ocurrido


def test_bloqueo_se_etiqueta_cuando_el_silencio_alcanza_el_umbral():
    datos = reposo(range(0, 300, 30)) + reposo(range(500, 1500, 30))   # silencio de 270 a 500
    conjunto = construir_ventanas(datos, CONFIG)
    inicio = 270 + UMBRAL_BLOQUEO_S                                     # 360 s
    etiqueta = lambda s: conjunto.etiquetas[instante(conjunto, s), BLOQUEO]
    assert etiqueta(inicio - 60) == 1 and etiqueta(inicio - 10) == 1
    assert etiqueta(inicio - 70) == 0
    assert conjunto.silencio_s[instante(conjunto, inicio - 10)] == pytest.approx(80)


def test_durante_un_bloqueo_ya_empezado_no_hay_muestras():
    # Con silencio >= 90 s el bloqueo ya se conoce: no es una predicción. Si se
    # etiquetaran como 0, silencio 60-90 s daría 1 y silencio > 90 s daría 0.
    datos = reposo(range(0, 300, 30)) + reposo(range(500, 1500, 30))
    conjunto = construir_ventanas(datos, CONFIG)
    assert (conjunto.silencio_s < UMBRAL_BLOQUEO_S).all()
    with pytest.raises(AssertionError, match="No hay muestra"):
        instante(conjunto, 270 + UMBRAL_BLOQUEO_S)
    instante(conjunto, 500)                  # vuelven al llegar la siguiente lectura


def test_sin_incidencias_todas_las_etiquetas_son_cero():
    conjunto = construir_ventanas(reposo(), CONFIG)
    assert conjunto.etiquetas.shape == (len(conjunto), 2)
    assert conjunto.etiquetas.sum() == 0


def test_subconjunto_comparte_lecturas_y_filtra_muestras():
    conjunto = construir_ventanas(reposo(), CONFIG)
    mascara = np.zeros(len(conjunto), dtype=bool)
    mascara[:5] = True
    parte = conjunto.subconjunto(mascara)
    assert len(parte) == 5
    assert parte.lecturas is conjunto.lecturas
    assert (parte.fin == conjunto.fin[:5]).all()


def test_mediciones_desordenadas_lanzan_error():
    with pytest.raises(ValueError, match="orden"):
        construir_ventanas(list(reversed(reposo())), CONFIG)


# --- Modo predicción (bloque 4): sin etiquetas, hasta la última lectura -------

def test_modo_prediccion_llega_hasta_la_ultima_lectura_sin_etiquetas():
    conjunto = construir_ventanas_prediccion(reposo(), CONFIG)
    segundos = (conjunto.instantes - np.datetime64(T0.replace(tzinfo=None), "ms")) / np.timedelta64(1, "s")
    assert segundos[0] == 60 and segundos[-1] == 1170      # la última lectura, sin esperar al horizonte
    assert conjunto.etiquetas.sum() == 0
    assert conjunto.fin[-1] == len(reposo()) - 1


def test_modo_prediccion_incluye_la_ultima_lectura_aunque_no_caiga_en_el_paso():
    conjunto = construir_ventanas_prediccion(reposo(range(0, 1205, 30)), CONFIG)   # última en 1200
    ultimo = conjunto.instantes[-1] - np.datetime64(T0.replace(tzinfo=None), "ms")
    assert ultimo / np.timedelta64(1, "s") == 1200


def test_modo_prediccion_con_pocas_lecturas_devuelve_conjunto_vacio():
    assert len(construir_ventanas_prediccion(reposo(range(0, 60, 30)), CONFIG)) == 0
