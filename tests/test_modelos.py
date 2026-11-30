"""Tests de los modelos de predicción (bloque 3, D17) y de las métricas.

Datos de juguete:
- Salto: depende de la TENDENCIA dentro de la ventana (la última lectura es
  >= 0,5 V más baja que la primera). Hay que mirar el orden de las lecturas.
- Bloqueo: depende solo del silencio (> 60 s), como en los datos reales.

Diseño (sección 11.3): la salida de bloqueo usa SOLO el silencio. Con pocos
bloqueos, cualquier otra entrada se memoriza y no generaliza.
"""

from dataclasses import replace

import numpy as np
import pytest

from sistema_ferroviario.infraestructura.ml.evaluacion import elegir_umbral, evaluar
from sistema_ferroviario.infraestructura.ml.modelos import (
    ClasificadorGRU,
    ClasificadorLogistico,
    ConfiguracionEntrenamiento,
)
from sistema_ferroviario.infraestructura.ml.ventanas import CARACTERISTICAS, ConjuntoVentanas

N = 5
RAPIDO = ConfiguracionEntrenamiento(semilla=1, oculto=16, epocas=25, tamano_lote=64,
                                    tasa_aprendizaje=1e-2, paciencia=5)


def juguete(muestras: int, semilla: int, sin_positivos: bool = False) -> ConjuntoVentanas:
    rng = np.random.default_rng(semilla)
    total = muestras + N - 1
    lecturas = np.zeros((total, len(CARACTERISTICAS)), dtype=np.float32)
    lecturas[:, 0] = 1.6 + rng.normal(0, 0.05, total)
    lecturas[:, 1] = 1.6 + rng.normal(0, 0.05, total)
    # Rampas de bajada de 1 V a lo largo de varias lecturas.
    for inicio in rng.choice(total - N, size=total // 12, replace=False):
        lecturas[inicio: inicio + N, 0] -= np.linspace(0, 1.0, N)
    fin = np.arange(N - 1, total)
    etiquetas = np.zeros((muestras, 2), dtype=np.float32)
    etiquetas[:, 0] = (lecturas[fin - N + 1, 0] - lecturas[fin, 0]) >= 0.5
    silencio = rng.uniform(0, 89, muestras).astype(np.float32)
    etiquetas[:, 1] = silencio > 60
    if sin_positivos:
        etiquetas[:, 0] = 0
    instantes = np.datetime64("2025-04-04T22:00:00", "ms") + np.arange(muestras) * np.timedelta64(10, "s")
    return ConjuntoVentanas(lecturas, fin, silencio, instantes, etiquetas, N)


def misma_espera_distintas_lecturas(conjunto: ConjuntoVentanas) -> ConjuntoVentanas:
    """Copia con otras lecturas (todas a 0) y el mismo silencio."""
    return replace(conjunto, lecturas=np.zeros_like(conjunto.lecturas))


@pytest.fixture(scope="module")
def datos():
    return juguete(1500, 1), juguete(400, 2), juguete(600, 3)


@pytest.fixture(scope="module")
def gru(datos):
    entrenamiento, validacion, _ = datos
    modelo = ClasificadorGRU(RAPIDO)
    historial = modelo.entrenar(entrenamiento, validacion)
    return modelo, historial


# --- GRU ------------------------------------------------------------------------

def test_gru_aprende_una_tendencia_dentro_de_la_ventana(gru, datos):
    modelo, _ = gru
    _, validacion, prueba = datos
    umbral = elegir_umbral(validacion.etiquetas[:, 0], modelo.predecir(validacion)[:, 0])
    m = evaluar(prueba.etiquetas[:, 0], modelo.predecir(prueba)[:, 0], umbral)
    assert m["recall"] >= 0.8 and m["precision"] >= 0.8


def test_gru_devuelve_una_probabilidad_por_muestra_y_clase(gru, datos):
    modelo, _ = gru
    p = modelo.predecir(datos[2])
    assert p.shape == (len(datos[2]), 2)
    assert ((p >= 0) & (p <= 1)).all()


def test_gru_misma_semilla_mismas_predicciones(gru, datos):
    modelo, _ = gru
    otro = ClasificadorGRU(RAPIDO)
    otro.entrenar(datos[0], datos[1])
    np.testing.assert_allclose(otro.predecir(datos[2]), modelo.predecir(datos[2]), atol=1e-6)


def test_gru_guarda_el_historial_y_para_antes_si_no_mejora(gru):
    _, historial = gru
    assert 1 <= len(historial) <= RAPIDO.epocas
    assert {"epoca", "perdida_entrenamiento", "perdida_validacion"} <= set(historial[0])


def test_gru_aprende_el_bloqueo_por_el_silencio(gru, datos):
    modelo, _ = gru
    _, validacion, prueba = datos
    umbral = elegir_umbral(validacion.etiquetas[:, 1], modelo.predecir(validacion)[:, 1])
    m = evaluar(prueba.etiquetas[:, 1], modelo.predecir(prueba)[:, 1], umbral)
    assert m["recall"] >= 0.9 and m["precision"] >= 0.9


@pytest.mark.parametrize("clase", ["gru", "logistica"])
def test_la_salida_de_bloqueo_solo_depende_del_silencio(gru, datos, clase):
    entrenamiento, validacion, prueba = datos
    if clase == "gru":
        modelo = gru[0]
    else:
        modelo = ClasificadorLogistico(semilla=1)
        modelo.entrenar(entrenamiento, validacion)
    original = modelo.predecir(prueba)
    otras_lecturas = modelo.predecir(misma_espera_distintas_lecturas(prueba))
    np.testing.assert_allclose(otras_lecturas[:, 1], original[:, 1], atol=1e-6)
    assert not np.allclose(otras_lecturas[:, 0], original[:, 0])   # el salto sí mira las lecturas


def test_gru_sin_entrenar_lanza_error(datos):
    with pytest.raises(RuntimeError, match="entrenar"):
        ClasificadorGRU(RAPIDO).predecir(datos[2])


def test_gru_sin_positivos_de_una_clase_lanza_error(datos):
    with pytest.raises(ValueError, match="SALTO_FRECUENCIA"):
        ClasificadorGRU(RAPIDO).entrenar(juguete(300, 4, sin_positivos=True), datos[1])


# --- Regresión logística (línea base) ----------------------------------------

def test_logistica_aprende_una_regla_lineal_con_la_ventana_aplanada(datos):
    # Con la ventana completa como columnas, la tendencia SÍ es lineal (v1 primera - v1 última).
    entrenamiento, validacion, prueba = datos
    modelo = ClasificadorLogistico(semilla=1)
    modelo.entrenar(entrenamiento, validacion)
    umbral = elegir_umbral(validacion.etiquetas[:, 0], modelo.predecir(validacion)[:, 0])
    m = evaluar(prueba.etiquetas[:, 0], modelo.predecir(prueba)[:, 0], umbral)
    assert m["recall"] >= 0.8


def test_logistica_elige_la_regularizacion_en_validacion(datos):
    modelo = ClasificadorLogistico(semilla=1, valores_c=(1.0, 0.01))
    modelo.entrenar(datos[0], datos[1])
    assert set(modelo.c_elegido) == {"SALTO_FRECUENCIA", "BLOQUEO_PROLONGADO"}
    assert set(modelo.c_elegido.values()) <= {1.0, 0.01}


def test_logistica_forma_y_errores(datos):
    modelo = ClasificadorLogistico(semilla=1)
    with pytest.raises(RuntimeError, match="entrenar"):
        modelo.predecir(datos[2])
    with pytest.raises(ValueError, match="SALTO_FRECUENCIA"):
        modelo.entrenar(juguete(300, 4, sin_positivos=True))
    modelo.entrenar(datos[0])
    assert modelo.predecir(datos[2]).shape == (len(datos[2]), 2)


# --- Métricas ----------------------------------------------------------------

def test_evaluar_cuenta_la_matriz_de_confusion():
    y = np.array([1, 1, 0, 0, 0, 1])
    p = np.array([0.9, 0.4, 0.6, 0.1, 0.2, 0.8])
    m = evaluar(y, p, 0.5)
    assert m["matriz"] == {"vp": 2, "fn": 1, "fp": 1, "vn": 2}
    assert m["precision"] == pytest.approx(2 / 3)
    assert m["recall"] == pytest.approx(2 / 3)
    assert m["f1"] == pytest.approx(2 / 3)
    assert m["positivos"] == 3 and m["umbral"] == 0.5
    assert 0 < m["pr_auc"] <= 1


def test_evaluar_sin_positivos_no_divide_por_cero():
    m = evaluar(np.zeros(4), np.array([0.1, 0.7, 0.2, 0.3]), 0.5)
    assert m["recall"] == 0 and m["pr_auc"] is None
    assert m["matriz"]["fp"] == 1


def test_elegir_umbral_maximiza_f1():
    y = np.array([0, 0, 0, 1, 1])
    p = np.array([0.1, 0.2, 0.35, 0.4, 0.9])
    umbral = elegir_umbral(y, p)
    assert 0.35 < umbral <= 0.4
    assert evaluar(y, p, umbral)["f1"] == 1


def test_elegir_umbral_sin_positivos_devuelve_0_5():
    assert elegir_umbral(np.zeros(3), np.array([0.2, 0.3, 0.9])) == 0.5
