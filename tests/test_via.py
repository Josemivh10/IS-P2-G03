"""Tests de ViaFerroviaria y DispositivoVia (paquete "Gestión de Dispositivos" de P1)."""

from datetime import datetime, timezone

import pytest

from sistema_ferroviario.dominio.incidencia import Incidencia, PrediccionIncidencia, TipoIncidencia
from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.dominio.via import DispositivoNoEncontrado, DispositivoVia, ViaFerroviaria

HORA = datetime(2025, 4, 4, 22, 0, 48, 840000, tzinfo=timezone.utc)
MEDICION = MedicionElectrica(HORA, Canal.A, 1.776, 1.588, EstadoOcupacion.LIBRE)
INCIDENCIA = Incidencia("INC-1", TipoIncidencia.SALTO_FRECUENCIA, HORA, "Salto en R1")
PREDICCION = PrediccionIncidencia("PRED-1", TipoIncidencia.BLOQUEO_PROLONGADO, HORA)


# --- DispositivoVia -----------------------------------------------------------

def test_dispositivo_nuevo_esta_vacio():
    disp = DispositivoVia("TTC_4", 0)
    assert disp.id_dispositivo == "TTC_4" and disp.posicion_metros == 0
    assert disp.obtener_mediciones() == []
    assert disp.obtener_incidencias() == [] and disp.obtener_predicciones() == []


def test_dispositivo_guarda_mediciones_incidencias_y_predicciones_en_orden():
    disp = DispositivoVia("TTC_4", 0)
    otra = MedicionElectrica(HORA, Canal.B, 1.765, 1.647, EstadoOcupacion.LIBRE)

    disp.agregar_medicion(MEDICION)
    disp.agregar_medicion(otra)
    disp.registrar_incidencia(INCIDENCIA)
    disp.registrar_prediccion(PREDICCION)

    assert disp.obtener_mediciones() == [MEDICION, otra]
    assert disp.obtener_incidencias() == [INCIDENCIA]
    assert disp.obtener_predicciones() == [PREDICCION]


def test_las_listas_devueltas_son_copias():
    # Encapsulación: modificar la lista devuelta no cambia el dispositivo.
    disp = DispositivoVia("TTC_4", 0)
    disp.agregar_medicion(MEDICION)
    disp.obtener_mediciones().clear()
    disp.obtener_incidencias().append(INCIDENCIA)
    assert len(disp.obtener_mediciones()) == 1
    assert disp.obtener_incidencias() == []


def test_incidencia_o_prediccion_con_id_repetido_lanza_error():
    disp = DispositivoVia("TTC_4", 0)
    disp.registrar_incidencia(INCIDENCIA)
    disp.registrar_prediccion(PREDICCION)
    with pytest.raises(ValueError, match="INC-1"):
        disp.registrar_incidencia(INCIDENCIA)
    with pytest.raises(ValueError, match="PRED-1"):
        disp.registrar_prediccion(PREDICCION)


@pytest.mark.parametrize("metodo, valor", [
    ("agregar_medicion", "1.7"),
    ("registrar_incidencia", PREDICCION),
    ("registrar_prediccion", INCIDENCIA),
])
def test_tipo_de_objeto_incorrecto_lanza_error(metodo, valor):
    with pytest.raises(TypeError):
        getattr(DispositivoVia("TTC_4", 0), metodo)(valor)


@pytest.mark.parametrize("id_disp, posicion, mensaje", [
    ("", 0, "id_dispositivo"),
    ("TTC_4", -200, "posicion_metros"),
    ("TTC_4", 1.5, "posicion_metros"),
])
def test_dispositivo_invalido_lanza_error(id_disp, posicion, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        DispositivoVia(id_disp, posicion)


# --- ViaFerroviaria ------------------------------------------------------------

def test_via_busca_dispositivos_por_id():
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    d1, d2 = DispositivoVia("TTC_4", 0), DispositivoVia("TTC_5", 200)
    via.agregar_dispositivo(d1)
    via.agregar_dispositivo(d2)

    assert via.buscar_dispositivo("TTC_5") is d2
    assert via.obtener_dispositivos() == [d1, d2]


def test_buscar_dispositivo_inexistente_lanza_error_explicito():
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    with pytest.raises(DispositivoNoEncontrado, match="TTC_9"):
        via.buscar_dispositivo("TTC_9")


def test_dispositivos_se_devuelven_ordenados_por_posicion():
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    lejos, cerca = DispositivoVia("TTC_5", 500), DispositivoVia("TTC_4", 0)
    via.agregar_dispositivo(lejos)
    via.agregar_dispositivo(cerca)
    assert via.obtener_dispositivos() == [cerca, lejos]


def test_dispositivo_con_id_repetido_lanza_error():
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    via.agregar_dispositivo(DispositivoVia("TTC_4", 0))
    with pytest.raises(ValueError, match="TTC_4"):
        via.agregar_dispositivo(DispositivoVia("TTC_4", 200))


@pytest.mark.parametrize("posiciones", [[0, 200, 700], [0, 500, 700], [200, 0]])
def test_distancias_de_200_o_500_metros_son_validas(posiciones):
    # RF3.1: un dispositivo cada 200 o 500 metros.
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    for i, pos in enumerate(posiciones):
        via.agregar_dispositivo(DispositivoVia(f"D{i}", pos))
    assert len(via.obtener_dispositivos()) == len(posiciones)


@pytest.mark.parametrize("posiciones", [[0, 300], [0, 0], [0, 200, 300]])
def test_distancia_distinta_de_200_o_500_lanza_error_y_no_anade(posiciones):
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    for i, pos in enumerate(posiciones[:-1]):
        via.agregar_dispositivo(DispositivoVia(f"D{i}", pos))
    with pytest.raises(ValueError, match="200 o 500"):
        via.agregar_dispositivo(DispositivoVia("NUEVO", posiciones[-1]))
    assert len(via.obtener_dispositivos()) == len(posiciones) - 1


def test_las_lista_de_dispositivos_es_una_copia():
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    via.agregar_dispositivo(DispositivoVia("TTC_4", 0))
    via.obtener_dispositivos().clear()
    assert len(via.obtener_dispositivos()) == 1


@pytest.mark.parametrize("id_via, nombre, mensaje", [("", "X", "id_via"), ("V1", " ", "nombre")])
def test_via_invalida_lanza_error(id_via, nombre, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        ViaFerroviaria(id_via, nombre)
