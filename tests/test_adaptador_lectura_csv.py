"""Tests del AdaptadorLecturaCSV (bloque 1: lectura y adaptación del dataset).

Cada test documenta una decisión de adaptación (docs/DOCUMENTACION_PRACTICA.md).
"""

from datetime import datetime, timezone
from pathlib import Path

import pytest

from sistema_ferroviario.aplicacion.lector_csv import ErrorFormatoCSV, ILectorCSV
from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV

CABECERA = "measurement,time,ttc_channel,ttc_id,ttc_name,value\n"
CSV_REAL = Path(__file__).resolve().parents[1] / "TTC_4.csv"


def escribir_csv(tmp_path: Path, filas: str, cabecera: str = CABECERA, bom: bool = False) -> str:
    ruta = tmp_path / "datos.csv"
    contenido = cabecera + filas
    ruta.write_text(contenido, encoding="utf-8-sig" if bom else "utf-8")
    return str(ruta)


def leer(ruta: str) -> list[MedicionElectrica]:
    return AdaptadorLecturaCSV().leer_mediciones(ruta)


# --- Camino feliz -----------------------------------------------------------

def test_implementa_la_interfaz_del_diseno():
    assert isinstance(AdaptadorLecturaCSV(), ILectorCSV)


def test_convierte_cada_lectura_de_canal_en_una_medicion(tmp_path):
    ruta = escribir_csv(tmp_path, (
        "status,2025-04-04T22:00:48.84Z,ALL,7,4,1\n"
        "voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,1.776\n"
        "voltageReceiver2,2025-04-04T22:00:48.84Z,a,7,4,1.588\n"
        "status,2025-04-04T22:00:48.858Z,ALL,7,4,0\n"
        "voltageReceiver1,2025-04-04T22:00:48.858Z,b,7,4,0.494\n"
        "voltageReceiver2,2025-04-04T22:00:48.858Z,b,7,4,1.624\n"
    ))

    mediciones = leer(ruta)

    assert mediciones == [
        MedicionElectrica(
            hora=datetime(2025, 4, 4, 22, 0, 48, 840000, tzinfo=timezone.utc),
            canal=Canal.A, voltaje_receptor1=1.776, voltaje_receptor2=1.588,
            estado=EstadoOcupacion.LIBRE,
        ),
        MedicionElectrica(
            hora=datetime(2025, 4, 4, 22, 0, 48, 858000, tzinfo=timezone.utc),
            canal=Canal.B, voltaje_receptor1=0.494, voltaje_receptor2=1.624,
            estado=EstadoOcupacion.OCUPADO,
        ),
    ]


def test_solo_cabecera_devuelve_lista_vacia(tmp_path):
    assert leer(escribir_csv(tmp_path, "")) == []


def test_acepta_bom_utf8_como_el_fichero_original(tmp_path):
    ruta = escribir_csv(tmp_path, (
        "status,2025-04-04T22:00:48.84Z,ALL,7,4,1\n"
        "voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,1.776\n"
        "voltageReceiver2,2025-04-04T22:00:48.84Z,a,7,4,1.588\n"
    ), bom=True)
    assert len(leer(ruta)) == 1


def test_ignora_lineas_vacias_al_final(tmp_path):
    ruta = escribir_csv(tmp_path, (
        "status,2025-04-04T22:00:48.84Z,ALL,7,4,1\n"
        "voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,1.776\n"
        "voltageReceiver2,2025-04-04T22:00:48.84Z,a,7,4,1.588\n"
        "\n\n"
    ))
    assert len(leer(ruta)) == 1


# --- Anomalías reales del dataset ------------------------------------------

@pytest.mark.parametrize("texto, microsegundos", [
    ("2025-04-04T22:00:48.531Z", 531000),  # 3 decimales (caso general)
    ("2025-04-04T22:00:48.84Z", 840000),   # 2 decimales
    ("2025-04-04T22:00:48.2Z", 200000),    # 1 decimal
    ("2025-04-04T22:00:48Z", 0),           # sin milisegundos
])
def test_hora_con_cualquier_numero_de_decimales_se_lee_en_utc(tmp_path, texto, microsegundos):
    ruta = escribir_csv(tmp_path, (
        f"status,{texto},ALL,7,4,1\n"
        f"voltageReceiver1,{texto},a,7,4,1.7\n"
        f"voltageReceiver2,{texto},a,7,4,1.6\n"
    ))
    [medicion] = leer(ruta)
    assert medicion.hora == datetime(2025, 4, 4, 22, 0, 48, microsegundos, tzinfo=timezone.utc)
    assert medicion.hora.utcoffset().total_seconds() == 0


def test_lectura_fusionada_a_y_b_se_parte_en_dos_mediciones(tmp_path):
    # Filas 312248-312252 del CSV real: un status con los canales a y b juntos.
    ruta = escribir_csv(tmp_path, (
        "status,2025-04-22T21:21:12.189Z,ALL,7,4,1\n"
        "voltageReceiver1,2025-04-22T21:21:12.189Z,a,7,4,1.741\n"
        "voltageReceiver1,2025-04-22T21:21:12.189Z,b,7,4,1.718\n"
        "voltageReceiver2,2025-04-22T21:21:12.189Z,a,7,4,1.6\n"
        "voltageReceiver2,2025-04-22T21:21:12.189Z,b,7,4,1.624\n"
    ))

    a, b = leer(ruta)

    assert (a.canal, a.voltaje_receptor1, a.voltaje_receptor2) == (Canal.A, 1.741, 1.6)
    assert (b.canal, b.voltaje_receptor1, b.voltaje_receptor2) == (Canal.B, 1.718, 1.624)
    assert a.hora == b.hora and a.estado == b.estado == EstadoOcupacion.LIBRE


def test_voltaje_cero_se_conserva_sin_corregir(tmp_path):
    # Decisión: el adaptador no limpia; los 0 V se tratan en el etiquetado.
    ruta = escribir_csv(tmp_path, (
        "status,2025-04-22T22:25:59.112Z,ALL,7,4,0\n"
        "voltageReceiver1,2025-04-22T22:25:59.112Z,a,7,4,0\n"
        "voltageReceiver2,2025-04-22T22:25:59.112Z,a,7,4,0\n"
    ))
    [medicion] = leer(ruta)
    assert (medicion.voltaje_receptor1, medicion.voltaje_receptor2) == (0.0, 0.0)


# --- Errores explícitos -----------------------------------------------------

def test_fichero_inexistente_lanza_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        leer(str(tmp_path / "no_existe.csv"))


def test_cabecera_incorrecta_lanza_error_con_las_columnas_que_faltan(tmp_path):
    ruta = escribir_csv(tmp_path, "", cabecera="measurement,time,value\n")
    with pytest.raises(ErrorFormatoCSV, match="ttc_channel"):
        leer(ruta)


@pytest.mark.parametrize("fila_erronea, motivo", [
    ("voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,abc", "value"),
    ("voltageReceiver1,22:00:48:840,a,7,4,1.7", "time"),
    ("voltageReceiver1,2025-04-04T22:00:48.84Z,c,7,4,1.7", "ttc_channel"),
    ("temperature,2025-04-04T22:00:48.84Z,a,7,4,1.7", "measurement"),
    ("voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,-0.1", "negativo"),
])
def test_fila_invalida_lanza_error_con_numero_de_linea(tmp_path, fila_erronea, motivo):
    ruta = escribir_csv(tmp_path, (
        "status,2025-04-04T22:00:48.84Z,ALL,7,4,1\n"
        f"{fila_erronea}\n"
        "voltageReceiver2,2025-04-04T22:00:48.84Z,a,7,4,1.588\n"
    ))
    with pytest.raises(ErrorFormatoCSV, match=rf"línea 3.*{motivo}"):
        leer(ruta)


def test_status_distinto_de_0_o_1_lanza_error(tmp_path):
    ruta = escribir_csv(tmp_path, (
        "status,2025-04-04T22:00:48.84Z,ALL,7,4,2\n"
        "voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,1.7\n"
        "voltageReceiver2,2025-04-04T22:00:48.84Z,a,7,4,1.6\n"
    ))
    with pytest.raises(ErrorFormatoCSV, match=r"línea 2.*status"):
        leer(ruta)


def test_lectura_sin_status_lanza_error(tmp_path):
    ruta = escribir_csv(tmp_path, (
        "voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,1.7\n"
        "voltageReceiver2,2025-04-04T22:00:48.84Z,a,7,4,1.6\n"
    ))
    with pytest.raises(ErrorFormatoCSV, match="sin status"):
        leer(ruta)


def test_canal_sin_uno_de_los_receptores_lanza_error(tmp_path):
    ruta = escribir_csv(tmp_path, (
        "status,2025-04-04T22:00:48.84Z,ALL,7,4,1\n"
        "voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,1.7\n"
    ))
    with pytest.raises(ErrorFormatoCSV, match="voltageReceiver2"):
        leer(ruta)


def test_mezclar_varios_dispositivos_en_un_fichero_lanza_error(tmp_path):
    ruta = escribir_csv(tmp_path, (
        "status,2025-04-04T22:00:48.84Z,ALL,7,4,1\n"
        "voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,1.7\n"
        "voltageReceiver2,2025-04-04T22:00:48.84Z,a,7,4,1.6\n"
        "status,2025-04-04T22:00:49.84Z,ALL,8,5,1\n"
        "voltageReceiver1,2025-04-04T22:00:49.84Z,a,8,5,1.7\n"
        "voltageReceiver2,2025-04-04T22:00:49.84Z,a,8,5,1.6\n"
    ))
    with pytest.raises(ErrorFormatoCSV, match="dispositivo"):
        leer(ruta)


# --- Integración con el dataset real ----------------------------------------

@pytest.mark.skipif(not CSV_REAL.exists(), reason="TTC_4.csv no está en la raíz del proyecto")
def test_dataset_real_ttc4():
    mediciones = leer(str(CSV_REAL))

    # 69 223 lecturas de cada canal + 2 fusionadas partidas en 2 = 138 450,
    # el mismo número de filas voltageReceiver1 que tiene el CSV.
    assert len(mediciones) == 138_450
    assert sum(m.canal is Canal.A for m in mediciones) == 69_225
    # 385 status=0; uno es la lectura fusionada de 22:25:59 y cuenta doble.
    assert sum(m.estado is EstadoOcupacion.OCUPADO for m in mediciones) == 386
    assert mediciones[0].hora == datetime(2025, 4, 4, 22, 0, 48, 840000, tzinfo=timezone.utc)
    assert all(a.hora <= b.hora for a, b in zip(mediciones, mediciones[1:]))
