"""Tests del etiquetado del dataset (bloque 2).

Reglas (decisiones D10 y D12 de la documentación):
- SALTO_FRECUENCIA: |ΔV| >= 0,5 V entre lecturas consecutivas del mismo canal
  y receptor. Se guarda si coincide con un cambio de estado (paso de tren).
- BLOQUEO_PROLONGADO: más de 90 s sin ninguna medición (D11: el profesor
  indica bajar los 120 s de P1; el latido normal llega cada ~59 s).
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV
from sistema_ferroviario.infraestructura.ml.etiquetado import (
    UMBRAL_BLOQUEO_S,
    UMBRAL_SALTO_V,
    BloqueoEtiquetado,
    SaltoEtiquetado,
    etiquetar_bloqueos,
    etiquetar_saltos,
)

CSV_REAL = Path(__file__).resolve().parents[1] / "TTC_4.csv"
LIBRE, OCUPADO = EstadoOcupacion.LIBRE, EstadoOcupacion.OCUPADO
T0 = datetime(2025, 4, 22, 22, 0, 0, tzinfo=timezone.utc)


def m(segundos: float, canal: Canal, v1: float, v2: float, estado=LIBRE) -> MedicionElectrica:
    return MedicionElectrica(T0 + timedelta(seconds=segundos), canal, v1, v2, estado)


# --- Umbrales -------------------------------------------------------------

def test_umbrales_del_enunciado():
    assert UMBRAL_SALTO_V == 0.5
    assert UMBRAL_BLOQUEO_S == 90


# --- Saltos ---------------------------------------------------------------

def test_lista_vacia_no_tiene_saltos_ni_bloqueos():
    assert etiquetar_saltos([]) == []
    assert etiquetar_bloqueos([]) == []


def test_variacion_menor_de_0_5_no_es_salto():
    datos = [m(0, Canal.A, 1.70, 1.60), m(1, Canal.A, 1.25, 1.20)]
    assert etiquetar_saltos(datos) == []


def test_salto_en_receptor1_se_etiqueta_con_sus_datos():
    datos = [m(0, Canal.A, 1.74, 1.60), m(1, Canal.A, 0.20, 1.60)]
    assert etiquetar_saltos(datos) == [
        SaltoEtiquetado(T0 + timedelta(seconds=1), Canal.A, 1, 1.74, 0.20, False)
    ]


def test_salto_exacto_de_0_5_cuenta_pese_al_redondeo_binario():
    # 1.2 - 0.7 = 0.49999999999999994 en coma flotante.
    datos = [m(0, Canal.B, 1.60, 1.2), m(1, Canal.B, 1.60, 0.7)]
    saltos = etiquetar_saltos(datos)
    assert [(s.receptor, s.canal) for s in saltos] == [(2, Canal.B)]


def test_subida_y_bajada_cuentan_igual():
    datos = [m(0, Canal.A, 0.1, 1.6), m(1, Canal.A, 1.7, 1.6), m(2, Canal.A, 0.1, 1.6)]
    assert len(etiquetar_saltos(datos)) == 2


def test_salto_en_los_dos_receptores_genera_dos_etiquetas():
    datos = [m(0, Canal.A, 1.7, 1.6), m(1, Canal.A, 0.1, 0.0)]
    assert sorted(s.receptor for s in etiquetar_saltos(datos)) == [1, 2]


def test_solo_se_comparan_lecturas_del_mismo_canal():
    # a y b tienen niveles distintos: compararlos entre sí daría saltos falsos.
    datos = [m(0, Canal.A, 1.7, 1.6), m(0.02, Canal.B, 1.0, 0.9),
             m(0.3, Canal.A, 1.7, 1.6), m(0.32, Canal.B, 1.0, 0.9)]
    assert etiquetar_saltos(datos) == []


def test_salto_con_cambio_de_estado_se_marca():
    datos = [m(0, Canal.A, 1.7, 1.6, LIBRE), m(1, Canal.A, 0.2, 1.6, OCUPADO)]
    assert etiquetar_saltos(datos)[0].coincide_cambio_estado is True


def test_salto_hacia_0_v_se_conserva():
    # D8: los 0 V se mantienen como dato real.
    datos = [m(0, Canal.A, 0.6, 0.6, OCUPADO), m(1, Canal.A, 0.6, 0.0, OCUPADO)]
    assert len(etiquetar_saltos(datos)) == 1


def test_mediciones_desordenadas_lanzan_error():
    datos = [m(5, Canal.A, 1.7, 1.6), m(1, Canal.A, 1.7, 1.6)]
    with pytest.raises(ValueError, match="orden"):
        etiquetar_saltos(datos)
    with pytest.raises(ValueError, match="orden"):
        etiquetar_bloqueos(datos)


# --- Bloqueos -------------------------------------------------------------

def test_hueco_de_90_s_exactos_no_es_bloqueo():
    # Bloqueo es "más de" el umbral, como en P1.
    datos = [m(0, Canal.A, 1.7, 1.6), m(90, Canal.A, 1.7, 1.6)]
    assert etiquetar_bloqueos(datos) == []


def test_hueco_de_mas_de_90_s_es_bloqueo():
    datos = [m(0, Canal.A, 1.7, 1.6), m(90.001, Canal.B, 1.7, 1.6)]
    bloqueo = etiquetar_bloqueos(datos)
    assert bloqueo == [BloqueoEtiquetado(T0, T0 + timedelta(seconds=90.001))]
    assert bloqueo[0].duracion_s == pytest.approx(90.001)


def test_hueco_se_mide_entre_cualquier_canal():
    # Si llega el canal b, el dispositivo está vivo aunque falte el a.
    datos = [m(0, Canal.A, 1.7, 1.6), m(80, Canal.B, 1.7, 1.6), m(160, Canal.A, 1.7, 1.6)]
    assert etiquetar_bloqueos(datos) == []


def test_varios_bloqueos_se_devuelven_en_orden():
    datos = [m(0, Canal.A, 1.7, 1.6), m(200, Canal.A, 1.7, 1.6),
             m(201, Canal.A, 1.7, 1.6), m(500, Canal.A, 1.7, 1.6)]
    assert [b.desde for b in etiquetar_bloqueos(datos)] == [T0, T0 + timedelta(seconds=201)]


def test_bloqueo_con_fin_anterior_al_inicio_lanza_error():
    with pytest.raises(ValueError):
        BloqueoEtiquetado(T0, T0 - timedelta(seconds=1))


# --- Dataset real ---------------------------------------------------------

@pytest.mark.skipif(not CSV_REAL.exists(), reason="TTC_4.csv no está en la raíz del proyecto")
def test_dataset_real_ttc4():
    # Cifras medidas en la exploración (analisis/exploracion_bloque2.py).
    mediciones = AdaptadorLecturaCSV().leer_mediciones(str(CSV_REAL))
    saltos = etiquetar_saltos(mediciones)
    assert len(saltos) == 86 + 83 + 49 + 49
    assert sum(s.coincide_cambio_estado for s in saltos) == 48 + 48 + 27 + 27
    # D11: con 90 s salen los 2 huecos del 22/04 (97,6 s y 95,1 s).
    bloqueos = etiquetar_bloqueos(mediciones)
    assert [round(b.duracion_s, 1) for b in bloqueos] == [97.6, 95.1]  # en orden temporal
    assert {b.desde.date().isoformat() for b in bloqueos} == {"2025-04-22"}
