"""Tests de ServicioAdquisicionDatos (paquete "Adquisición de Datos" de P1)."""

from datetime import datetime, timezone

import pytest

from sistema_ferroviario.aplicacion.lector_csv import ErrorFormatoCSV, ILectorCSV
from sistema_ferroviario.aplicacion.servicio_adquisicion_datos import ServicioAdquisicionDatos
from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.dominio.via import DispositivoNoEncontrado, DispositivoVia, ViaFerroviaria
from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV

HORA = datetime(2025, 4, 4, 22, 0, 48, 840000, tzinfo=timezone.utc)
MEDICIONES = [
    MedicionElectrica(HORA, Canal.A, 1.776, 1.588, EstadoOcupacion.LIBRE),
    MedicionElectrica(HORA, Canal.B, 1.765, 1.647, EstadoOcupacion.LIBRE),
]


class LectorFalso(ILectorCSV):
    """Doble de prueba: devuelve mediciones fijas y apunta las rutas leídas."""

    def __init__(self, mediciones=None, error=None):
        self.mediciones = mediciones or []
        self.error = error
        self.rutas_leidas = []

    def leer_mediciones(self, ruta_fichero):
        self.rutas_leidas.append(ruta_fichero)
        if self.error:
            raise self.error
        return list(self.mediciones)


@pytest.fixture
def via():
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    via.agregar_dispositivo(DispositivoVia("TTC_4", 0))
    return via


def test_asocia_las_mediciones_al_dispositivo_y_devuelve_cuantas(via):
    lector = LectorFalso(MEDICIONES)
    servicio = ServicioAdquisicionDatos(lector, via)

    total = servicio.procesar_fichero_csv("TTC_4", "datos.csv")

    assert total == 2
    assert lector.rutas_leidas == ["datos.csv"]
    assert via.buscar_dispositivo("TTC_4").obtener_mediciones() == MEDICIONES


def test_dos_cargas_seguidas_acumulan_mediciones(via):
    servicio = ServicioAdquisicionDatos(LectorFalso(MEDICIONES), via)
    servicio.procesar_fichero_csv("TTC_4", "dia1.csv")
    servicio.procesar_fichero_csv("TTC_4", "dia2.csv")
    assert len(via.buscar_dispositivo("TTC_4").obtener_mediciones()) == 4


def test_fichero_sin_mediciones_devuelve_cero(via):
    assert ServicioAdquisicionDatos(LectorFalso([]), via).procesar_fichero_csv("TTC_4", "vacio.csv") == 0


def test_dispositivo_inexistente_falla_sin_leer_el_fichero(via):
    lector = LectorFalso(MEDICIONES)
    with pytest.raises(DispositivoNoEncontrado, match="TTC_9"):
        ServicioAdquisicionDatos(lector, via).procesar_fichero_csv("TTC_9", "datos.csv")
    assert lector.rutas_leidas == []


@pytest.mark.parametrize("error", [ErrorFormatoCSV("línea 3: value no es numérico"), FileNotFoundError("x.csv")])
def test_error_de_lectura_se_propaga_y_no_asocia_nada(via, error):
    with pytest.raises(type(error)):
        ServicioAdquisicionDatos(LectorFalso(error=error), via).procesar_fichero_csv("TTC_4", "malo.csv")
    assert via.buscar_dispositivo("TTC_4").obtener_mediciones() == []


def test_integracion_con_el_adaptador_csv_real(via, tmp_path):
    ruta = tmp_path / "TTC_4.csv"
    ruta.write_text(
        "measurement,time,ttc_channel,ttc_id,ttc_name,value\n"
        "status,2025-04-04T22:00:48.84Z,ALL,7,4,1\n"
        "voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,1.776\n"
        "voltageReceiver2,2025-04-04T22:00:48.84Z,a,7,4,1.588\n",
        encoding="utf-8",
    )
    servicio = ServicioAdquisicionDatos(AdaptadorLecturaCSV(), via)
    assert servicio.procesar_fichero_csv("TTC_4", str(ruta)) == 1
    assert via.buscar_dispositivo("TTC_4").obtener_mediciones()[0].voltaje_receptor1 == 1.776
