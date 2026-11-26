"""Tests de ServicioIncidencias (paquete "Detección y Predicción" de P1)."""

from datetime import datetime, timezone

import pytest

from sistema_ferroviario.aplicacion.modulo_ml import IModuloMachineLearning
from sistema_ferroviario.aplicacion.servicio_incidencias import ServicioIncidencias
from sistema_ferroviario.dominio.incidencia import Incidencia, PrediccionIncidencia, TipoIncidencia
from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.dominio.via import DispositivoNoEncontrado, DispositivoVia, ViaFerroviaria

HORA = datetime(2025, 4, 22, 22, 24, 21, 531000, tzinfo=timezone.utc)
AHORA = datetime(2026, 11, 26, 10, 0, tzinfo=timezone.utc)
MEDICIONES = [
    MedicionElectrica(HORA, Canal.A, 1.741, 1.6, EstadoOcupacion.LIBRE),
    MedicionElectrica(HORA, Canal.B, 0.0, 0.0, EstadoOcupacion.OCUPADO),
]
INC = Incidencia("INC-ML-1", TipoIncidencia.SALTO_FRECUENCIA, HORA, "Salto de 1,7 V en R1")
PRED = PrediccionIncidencia("PRED-ML-1", TipoIncidencia.BLOQUEO_PROLONGADO, HORA)


class ModuloFalso(IModuloMachineLearning):
    """Doble de prueba: devuelve resultados fijos y apunta lo que recibe."""

    def __init__(self, incidencias=(), predicciones=()):
        self.incidencias, self.predicciones = list(incidencias), list(predicciones)
        self.recibido = []

    def detectar_incidencias(self, mediciones):
        self.recibido.append(mediciones)
        return list(self.incidencias)

    def predecir_incidencias(self, mediciones):
        return list(self.predicciones)


@pytest.fixture
def via():
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    disp = DispositivoVia("TTC_4", 0)
    for m in MEDICIONES:
        disp.agregar_medicion(m)
    via.agregar_dispositivo(disp)
    return via


def servicio(via, modulo=None, ids=None):
    contador = iter(ids or [f"INC-{n}" for n in range(1, 100)])
    return ServicioIncidencias(modulo or ModuloFalso(), via, generador_ids=lambda: next(contador), reloj=lambda: AHORA)


# --- procesar_dispositivo ---------------------------------------------------

def test_procesar_registra_incidencias_y_predicciones_y_devuelve_cuantas(via):
    modulo = ModuloFalso([INC], [PRED])

    total = servicio(via, modulo).procesar_dispositivo("TTC_4")

    disp = via.buscar_dispositivo("TTC_4")
    assert total == 2
    assert disp.obtener_incidencias() == [INC]
    assert disp.obtener_predicciones() == [PRED]
    assert modulo.recibido == [MEDICIONES]


def test_procesar_dos_veces_no_duplica_ni_falla(via):
    # El ML devuelve ids estables: lo ya registrado se omite.
    srv = servicio(via, ModuloFalso([INC], [PRED]))
    assert srv.procesar_dispositivo("TTC_4") == 2
    assert srv.procesar_dispositivo("TTC_4") == 0
    assert len(via.buscar_dispositivo("TTC_4").obtener_incidencias()) == 1


def test_procesar_sin_resultados_devuelve_cero(via):
    assert servicio(via).procesar_dispositivo("TTC_4") == 0


def test_procesar_dispositivo_inexistente_lanza_error(via):
    with pytest.raises(DispositivoNoEncontrado):
        servicio(via).procesar_dispositivo("TTC_9")


def test_evaluar_y_generar_no_registran_nada(via):
    srv = servicio(via, ModuloFalso([INC], [PRED]))
    disp = via.buscar_dispositivo("TTC_4")
    assert srv.evaluar_incidencias(disp) == [INC]
    assert srv.generar_predicciones(disp) == [PRED]
    assert disp.obtener_incidencias() == [] and disp.obtener_predicciones() == []


def test_error_del_modulo_ml_se_propaga_sin_registrar_a_medias(via):
    class ModuloQueFallaAlPredecir(ModuloFalso):
        def predecir_incidencias(self, mediciones):
            raise RuntimeError("modelo no entrenado")

    with pytest.raises(RuntimeError, match="modelo no entrenado"):
        servicio(via, ModuloQueFallaAlPredecir([INC])).procesar_dispositivo("TTC_4")
    assert via.buscar_dispositivo("TTC_4").obtener_incidencias() == []


# --- publicar_incidencia_manual ---------------------------------------------

def test_publicar_incidencia_manual_la_registra_con_id_y_hora_actual(via):
    id_inc = servicio(via).publicar_incidencia_manual("salto_frecuencia", "Vibraciones raras", "USR-7", "TTC_4")

    [inc] = via.buscar_dispositivo("TTC_4").obtener_incidencias()
    assert id_inc == "INC-1" == inc.id_incidencia
    assert inc.tipo is TipoIncidencia.SALTO_FRECUENCIA
    assert inc.timestamp == AHORA
    assert inc.es_publicacion_manual() and inc.id_usuario_publicador == "USR-7"


@pytest.mark.parametrize("tipo, usuario, mensaje", [
    ("INCENDIO", "USR-7", "INCENDIO"),
    ("SALTO_FRECUENCIA", "", "id_usuario_publicador"),
])
def test_publicar_con_datos_invalidos_lanza_error_y_no_registra(via, tipo, usuario, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        servicio(via).publicar_incidencia_manual(tipo, "x", usuario, "TTC_4")
    assert via.buscar_dispositivo("TTC_4").obtener_incidencias() == []


def test_publicar_en_dispositivo_inexistente_lanza_error(via):
    with pytest.raises(DispositivoNoEncontrado):
        servicio(via).publicar_incidencia_manual("SALTO_FRECUENCIA", "x", "USR-7", "TTC_9")


def test_ids_generados_por_defecto_son_unicos(via):
    srv = ServicioIncidencias(ModuloFalso(), via)
    a = srv.publicar_incidencia_manual("SALTO_FRECUENCIA", "x", "USR-7", "TTC_4")
    b = srv.publicar_incidencia_manual("SALTO_FRECUENCIA", "x", "USR-7", "TTC_4")
    assert a != b and a.startswith("INC-")
