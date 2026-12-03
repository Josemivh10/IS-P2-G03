"""Tests del generador de incidencias sintéticas (D14, bloque 2).

Versión 2: los saltos se generan trasplantando EPISODIOS REALES completos.

Criterio de validez (secciones 10.7 y 10.10 de la documentación):
- Misma estructura: el AdaptadorLecturaCSV lo lee y las líneas no tocadas son
  idénticas byte a byte.
- Bloqueo: se BORRAN ráfagas reales en reposo.
- Salto: se sustituye un tramo en reposo por una COPIA de un episodio real
  (ráfagas completas, valores y status intactos). Solo cambia la hora, que se
  desplaza en bloque.
- El etiquetado encuentra exactamente lo que dice el manifiesto.
- Ningún episodio real se usa a la vez en entrenamiento y en prueba.
- Reproducible con semilla; TTC_4.csv no se modifica.
"""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion
from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV
from sistema_ferroviario.infraestructura.ml.etiquetado import etiquetar_bloqueos, etiquetar_saltos
from sistema_ferroviario.infraestructura.ml.generador_sintetico import (
    ConfiguracionSintetica,
    generar_dataset_sintetico,
)

CSV_REAL = Path(__file__).resolve().parents[1] / "TTC_4.csv"
CABECERA = "measurement,time,ttc_channel,ttc_id,ttc_name,value"
T0 = datetime(2025, 4, 4, 22, 0, 48, 840000, tzinfo=timezone.utc)
TRENES = (range(100, 104), range(200, 203), range(300, 305))  # 3 episodios reales
CONFIG = ConfiguracionSintetica(
    semilla=7, bloqueos_entrenamiento=3, bloqueos_prueba=2,
    episodios_entrenamiento=1, episodios_prueba=2, margen_corte=timedelta(minutes=10))


def _hora(t: datetime) -> str:
    ms = f"{t.microsecond // 1000:03d}".rstrip("0")
    return t.strftime("%Y-%m-%dT%H:%M:%S") + (f".{ms}" if ms else "") + "Z"


def _lectura(t, canal, v1, v2, status) -> list[str]:
    h = _hora(t)
    return [f"status,{h},ALL,7,4,{status}",
            f"voltageReceiver1,{h},{canal},7,4,{v1}",
            f"voltageReceiver2,{h},{canal},7,4,{v2}"]


def escribir_csv(tmp_path: Path, rafagas: int = 600, trenes=TRENES) -> Path:
    """Imita TTC_4.csv: cada ~59,76 s una ráfaga a, b, a, b; con tren, status 0 y R1 bajo."""
    lineas = [CABECERA]
    for i in range(rafagas):
        t = T0 + timedelta(seconds=59.76 * i)
        con_tren = any(i in tren for tren in trenes)
        status, r1a, r1b = (0, 0.12, 0.15) if con_tren else (1, 1.776, 1.753)
        for dt, canal, v1, v2 in ((0, "a", r1a, 1.588), (0.018, "b", r1b, 1.624),
                                  (0.664, "a", r1a, 1.6), (0.682, "b", r1b, 1.612)):
            lineas += _lectura(t + timedelta(seconds=dt), canal, v1, v2, status)
    ruta = tmp_path / "original.csv"
    ruta.write_bytes(("﻿" + "\n".join(lineas) + "\n").encode("utf-8"))
    return ruta


def generar(tmp_path, original, config=CONFIG, nombre="sintetico"):
    salida, manifiesto = tmp_path / f"{nombre}.csv", tmp_path / f"{nombre}.json"
    return salida, generar_dataset_sintetico(original, salida, manifiesto, config)


def leer(ruta):
    return AdaptadorLecturaCSV().leer_mediciones(str(ruta))


def claves_saltos(mediciones):
    return {(s.hora, s.canal, s.receptor) for s in etiquetar_saltos(mediciones)}


def saltos_del_manifiesto(m):
    return {(datetime.fromisoformat(s["hora"]), Canal(s["canal"]), s["receptor"])
            for e in m["episodios"] for s in e["saltos_esperados"]}


def con(config, **cambios):
    return ConfiguracionSintetica(**{**config.__dict__, **cambios})


@pytest.fixture
def original(tmp_path):
    return escribir_csv(tmp_path)


# --- Reproducibilidad y original intacto ----------------------------------

def test_misma_semilla_da_el_mismo_fichero_y_otra_semilla_no(tmp_path, original):
    a, _ = generar(tmp_path, original, nombre="a")
    b, _ = generar(tmp_path, original, nombre="b")
    c, _ = generar(tmp_path, original, con(CONFIG, semilla=8), "c")
    assert a.read_bytes() == b.read_bytes()
    assert a.read_bytes() != c.read_bytes()


def test_no_modifica_el_fichero_original(tmp_path, original):
    antes = hashlib.sha256(original.read_bytes()).hexdigest()
    generar(tmp_path, original)
    assert hashlib.sha256(original.read_bytes()).hexdigest() == antes


def test_manifiesto_se_guarda_en_json_igual_al_devuelto(tmp_path, original):
    _, manifiesto = generar(tmp_path, original)
    assert json.loads((tmp_path / "sintetico.json").read_text(encoding="utf-8")) == manifiesto
    assert manifiesto["semilla"] == 7


# --- Misma estructura -------------------------------------------------------

def test_salida_conserva_bom_cabecera_y_se_lee_con_el_adaptador(tmp_path, original):
    salida, _ = generar(tmp_path, original)
    assert salida.read_bytes().startswith(b"\xef\xbb\xbf" + CABECERA.encode() + b"\n")
    assert len(leer(salida)) > 0


def test_salida_son_lineas_originales_sin_las_borradas_mas_las_copias(tmp_path, original):
    salida, m = generar(tmp_path, original)
    orig = original.read_text(encoding="utf-8").splitlines()
    nuevo = salida.read_text(encoding="utf-8").splitlines()
    borradas = {n for x in m["bloqueos"] + m["episodios"] for n in x["lineas_borradas"]}
    conservadas = [linea for n, linea in enumerate(orig, start=1) if n not in borradas]
    insertadas = sum(e["lineas_insertadas"] for e in m["episodios"])
    assert len(nuevo) == len(conservadas) + insertadas
    assert m["totales"]["lineas_borradas"] == len(borradas)
    assert m["totales"]["lineas_insertadas"] == insertadas
    # Las conservadas aparecen en el mismo orden y sin cambios.
    it = iter(nuevo)
    assert all(any(linea == x for x in it) for linea in conservadas)


def test_copia_del_episodio_solo_cambia_la_hora(tmp_path, original):
    salida, m = generar(tmp_path, original)
    orig = original.read_text(encoding="utf-8").splitlines()
    nuevo = salida.read_text(encoding="utf-8").splitlines()
    for e in m["episodios"]:
        primera, ultima = e["lineas_origen"]
        desplazamiento = timedelta(seconds=e["desplazamiento_s"])
        copia = [x.split(",") for x in orig[primera - 1: ultima]]
        for campos in copia:
            campos[1] = _hora(datetime.fromisoformat(campos[1]) + desplazamiento)
        bloque = [",".join(c) for c in copia]
        inicio = nuevo.index(bloque[0])
        assert nuevo[inicio: inicio + len(bloque)] == bloque


def test_conserva_todos_los_trenes_reales(tmp_path, original):
    salida, _ = generar(tmp_path, original)
    ocupado = lambda ms: {(x.hora, x.canal) for x in ms if x.estado is EstadoOcupacion.OCUPADO}
    assert ocupado(leer(original)) <= ocupado(leer(salida))


# --- El etiquetado encuentra lo que dice el manifiesto ---------------------

def test_bloqueos_detectados_coinciden_con_el_manifiesto(tmp_path, original):
    salida, m = generar(tmp_path, original)
    detectados = [(b.desde.isoformat(), b.hasta.isoformat()) for b in etiquetar_bloqueos(leer(salida))]
    assert detectados == [(b["desde"], b["hasta"]) for b in m["bloqueos"]]
    assert len(detectados) == 5


def test_saltos_detectados_son_los_reales_mas_los_de_los_episodios(tmp_path, original):
    salida, m = generar(tmp_path, original)
    esperados = saltos_del_manifiesto(m)
    assert claves_saltos(leer(salida)) == claves_saltos(leer(original)) | esperados
    assert len(esperados) == sum(len(e["saltos_esperados"]) for e in m["episodios"]) > 0


def test_cada_parte_tiene_las_incidencias_pedidas(tmp_path, original):
    _, m = generar(tmp_path, original)
    corte = datetime.fromisoformat(m["corte_entrenamiento_prueba"])
    for x in m["bloqueos"] + m["episodios"]:
        en_prueba = datetime.fromisoformat(x["desde"]) >= corte
        assert en_prueba == (x["parte"] == "prueba")
    assert m["totales"]["bloqueos"] == {"entrenamiento": 3, "prueba": 2}
    assert m["totales"]["episodios"] == {"entrenamiento": 1, "prueba": 2}


def test_ningun_episodio_real_se_usa_en_entrenamiento_y_prueba(tmp_path, original):
    _, m = generar(tmp_path, original)
    origen = lambda parte: {e["episodio_origen"] for e in m["episodios"] if e["parte"] == parte}
    assert not origen("entrenamiento") & origen("prueba")
    assert len(origen("prueba")) == 2  # sin repetir dentro de la misma parte


# --- Casos límite y errores ----------------------------------------------------

def test_linea_vacia_final_se_conserva(tmp_path, original):
    original.write_bytes(original.read_bytes() + b"\n")
    salida, _ = generar(tmp_path, original)
    assert salida.read_bytes().endswith(b"\n\n")


def test_si_no_caben_las_incidencias_lanza_error(tmp_path, original):
    with pytest.raises(ValueError, match="Solo caben"):
        generar(tmp_path, original, con(CONFIG, bloqueos_prueba=500))


def test_si_no_hay_episodios_reales_suficientes_lanza_error(tmp_path, original):
    with pytest.raises(ValueError, match="episodios reales"):
        generar(tmp_path, original, con(CONFIG, episodios_entrenamiento=2, episodios_prueba=2))


def test_sin_saltos_reales_lanza_error(tmp_path):
    sin_tren = escribir_csv(tmp_path, trenes=())
    with pytest.raises(ValueError, match="saltos reales"):
        generar(tmp_path, sin_tren)


# --- Dataset real -----------------------------------------------------------

@pytest.mark.skipif(not CSV_REAL.exists(), reason="TTC_4.csv no está en la raíz del proyecto")
def test_dataset_real_ttc4(tmp_path):
    salida, m = generar(tmp_path, CSV_REAL, ConfiguracionSintetica())
    original, nuevo = leer(CSV_REAL), leer(salida)
    corte = datetime.fromisoformat(m["corte_entrenamiento_prueba"])

    bloqueos = etiquetar_bloqueos(nuevo)
    assert len(bloqueos) == 2 + 30 + 8          # 2 reales del 22/04
    assert sum(b.desde >= corte for b in bloqueos) == 8

    assert claves_saltos(nuevo) == claves_saltos(original) | saltos_del_manifiesto(m)
    saltos_prueba = sum(h >= corte for h, _, _ in claves_saltos(nuevo))
    # La prueba debe tener en torno al 20 % de los saltos.
    assert 0.12 <= saltos_prueba / len(claves_saltos(nuevo)) <= 0.30
