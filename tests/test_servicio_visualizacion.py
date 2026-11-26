"""Tests de ServicioVisualizacion y DatosGraficaMinuto (paquete "Visualización Gráfica" de P1)."""

from datetime import datetime, timedelta, timezone

import pytest

from sistema_ferroviario.aplicacion.servicio_visualizacion import (
    DatosGraficaMinuto,
    ServicioVisualizacion,
    SinMediciones,
)
from sistema_ferroviario.dominio.incidencia import Incidencia, PrediccionIncidencia, TipoIncidencia
from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.dominio.via import DispositivoNoEncontrado, DispositivoVia, ViaFerroviaria


def utc(h, m, s=0, ms=0):
    return datetime(2025, 4, 22, h, m, s, ms * 1000, tzinfo=timezone.utc)


LIBRE, OCUPADO = EstadoOcupacion.LIBRE, EstadoOcupacion.OCUPADO
M1 = MedicionElectrica(utc(22, 23, 21, 90), Canal.A, 1.741, 1.6, LIBRE)       # minuto 22:23
M2 = MedicionElectrica(utc(22, 24, 21, 512), Canal.A, 1.741, 1.6, LIBRE)      # minuto 22:24
M3 = MedicionElectrica(utc(22, 24, 21, 531), Canal.B, 1.765, 1.647, LIBRE)    # minuto 22:24
M4 = MedicionElectrica(utc(22, 25, 59, 112), Canal.A, 0.0, 0.0, OCUPADO)      # minuto 22:25
INC_2224 = Incidencia("INC-1", TipoIncidencia.SALTO_FRECUENCIA, utc(22, 24, 30), "Salto")
INC_2225 = Incidencia("INC-2", TipoIncidencia.BLOQUEO_PROLONGADO, utc(22, 25, 59), "Bloqueo")
PRED_2224 = PrediccionIncidencia("PRED-1", TipoIncidencia.BLOQUEO_PROLONGADO, utc(22, 24, 59, 999))


@pytest.fixture
def via():
    via = ViaFerroviaria("V1", "Madrid-Toledo")
    disp = DispositivoVia("TTC_4", 0)
    for m in (M1, M2, M3, M4):
        disp.agregar_medicion(m)
    for i in (INC_2224, INC_2225):
        disp.registrar_incidencia(i)
    disp.registrar_prediccion(PRED_2224)
    via.agregar_dispositivo(disp)
    via.agregar_dispositivo(DispositivoVia("VACIO", 200))
    return via


# --- ServicioVisualizacion --------------------------------------------------

def test_minuto_concreto_devuelve_solo_sus_datos(via):
    datos = ServicioVisualizacion(via).generar_datos_grafica_minuto("TTC_4", utc(22, 24, 45))

    assert datos.minuto_referencia == utc(22, 24)
    assert datos.horas == (M2.hora, M3.hora)
    assert datos.canales == (Canal.A, Canal.B)
    assert datos.voltajes_receptor1 == (1.741, 1.765)
    assert datos.voltajes_receptor2 == (1.6, 1.647)
    assert datos.estados_ocupacion == (LIBRE, LIBRE)
    assert datos.incidencias == (INC_2224,)
    assert datos.predicciones == (PRED_2224,)


def test_sin_minuto_devuelve_el_ultimo_minuto_con_datos(via):
    # Cadencia de 1 minuto: el cliente pide "lo último".
    datos = ServicioVisualizacion(via).generar_datos_grafica_minuto("TTC_4")
    assert datos.minuto_referencia == utc(22, 25)
    assert datos.estados_ocupacion == (OCUPADO,)
    assert datos.incidencias == (INC_2225,) and datos.predicciones == ()


def test_minuto_sin_mediciones_devuelve_estructura_vacia(via):
    datos = ServicioVisualizacion(via).generar_datos_grafica_minuto("TTC_4", utc(3, 0))
    assert datos.minuto_referencia == utc(3, 0)
    assert datos.horas == datos.voltajes_receptor1 == datos.incidencias == ()


def test_minuto_en_otra_zona_horaria_se_convierte_a_utc(via):
    madrid = timezone(timedelta(hours=2))
    datos = ServicioVisualizacion(via).generar_datos_grafica_minuto(
        "TTC_4", datetime(2025, 4, 23, 0, 24, tzinfo=madrid))
    assert datos.minuto_referencia == utc(22, 24) and len(datos.horas) == 2


def test_minuto_sin_zona_horaria_lanza_error(via):
    with pytest.raises(ValueError, match="zona horaria"):
        ServicioVisualizacion(via).generar_datos_grafica_minuto("TTC_4", datetime(2025, 4, 22, 22, 24))


def test_dispositivo_sin_mediciones_y_sin_minuto_lanza_error(via):
    with pytest.raises(SinMediciones, match="VACIO"):
        ServicioVisualizacion(via).generar_datos_grafica_minuto("VACIO")


def test_dispositivo_inexistente_lanza_error(via):
    with pytest.raises(DispositivoNoEncontrado):
        ServicioVisualizacion(via).generar_datos_grafica_minuto("TTC_9")


# --- DatosGraficaMinuto -----------------------------------------------------

def test_datos_grafica_con_series_de_distinta_longitud_lanza_error():
    with pytest.raises(ValueError, match="misma longitud"):
        DatosGraficaMinuto(
            minuto_referencia=utc(22, 24), horas=(M2.hora,), canales=(Canal.A,),
            voltajes_receptor1=(1.7, 1.8), voltajes_receptor2=(1.6,), estados_ocupacion=(LIBRE,),
            incidencias=(), predicciones=(),
        )


def test_minuto_referencia_debe_ser_un_minuto_exacto():
    with pytest.raises(ValueError, match="minuto exacto"):
        DatosGraficaMinuto(utc(22, 24, 5), (), (), (), (), (), (), ())
