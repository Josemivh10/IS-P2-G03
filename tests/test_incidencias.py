"""Tests de las entidades de incidencias y de la interfaz IModuloMachineLearning."""

import dataclasses
from datetime import datetime, timezone

import pytest

from sistema_ferroviario.aplicacion.modulo_ml import IModuloMachineLearning
from sistema_ferroviario.dominio.incidencia import Incidencia, PrediccionIncidencia, TipoIncidencia
from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica

HORA = datetime(2025, 4, 22, 22, 24, 21, 531000, tzinfo=timezone.utc)


def incidencia(**cambios) -> Incidencia:
    datos = dict(
        id_incidencia="INC-1",
        tipo=TipoIncidencia.SALTO_FRECUENCIA,
        timestamp=HORA,
        descripcion="Salto de 0,8 V en R1, canal a",
    )
    datos.update(cambios)
    return Incidencia(**datos)


def prediccion(**cambios) -> PrediccionIncidencia:
    datos = dict(id_prediccion="PRED-1", tipo=TipoIncidencia.BLOQUEO_PROLONGADO, timestamp_prediccion=HORA)
    datos.update(cambios)
    return PrediccionIncidencia(**datos)


# --- TipoIncidencia ---------------------------------------------------------

def test_solo_existen_los_dos_tipos_del_enunciado():
    assert {t.name for t in TipoIncidencia} == {"BLOQUEO_PROLONGADO", "SALTO_FRECUENCIA"}


@pytest.mark.parametrize("texto", ["SALTO_FRECUENCIA", "salto_frecuencia", "  Salto_Frecuencia "])
def test_tipo_desde_texto_no_distingue_mayusculas(texto):
    # Los controladores REST reciben el tipo como texto.
    assert TipoIncidencia.desde_texto(texto) is TipoIncidencia.SALTO_FRECUENCIA


@pytest.mark.parametrize("texto", ["INCENDIO", "", None])
def test_tipo_desde_texto_desconocido_lanza_error_con_los_validos(texto):
    with pytest.raises(ValueError, match="BLOQUEO_PROLONGADO"):
        TipoIncidencia.desde_texto(texto)


# --- Incidencia -------------------------------------------------------------

def test_incidencia_detectada_por_el_sistema_no_es_manual():
    inc = incidencia()
    assert inc.id_usuario_publicador is None
    assert inc.es_publicacion_manual() is False


def test_incidencia_publicada_por_un_usuario_es_manual():
    assert incidencia(id_usuario_publicador="USR-7").es_publicacion_manual() is True


def test_incidencia_es_inmutable():
    with pytest.raises(dataclasses.FrozenInstanceError):
        incidencia().descripcion = "otra"


@pytest.mark.parametrize("cambio, mensaje", [
    ({"id_incidencia": ""}, "id_incidencia"),
    ({"id_incidencia": "   "}, "id_incidencia"),
    ({"tipo": "SALTO_FRECUENCIA"}, "tipo"),
    ({"timestamp": datetime(2025, 4, 22, 22, 24)}, "zona horaria"),
    ({"timestamp": "2025-04-22T22:24:21Z"}, "timestamp"),
    ({"id_usuario_publicador": ""}, "id_usuario_publicador"),
])
def test_incidencia_invalida_lanza_error(cambio, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        incidencia(**cambio)


def test_timestamp_de_otra_zona_se_normaliza_a_utc():
    from datetime import timedelta
    madrid = timezone(timedelta(hours=2))
    inc = incidencia(timestamp=datetime(2025, 4, 23, 0, 24, 21, 531000, tzinfo=madrid))
    assert inc.timestamp == HORA
    assert inc.timestamp.utcoffset() == timedelta(0)


# --- PrediccionIncidencia ---------------------------------------------------

def test_prediccion_valida_conserva_sus_datos():
    pred = prediccion()
    assert (pred.id_prediccion, pred.tipo, pred.timestamp_prediccion) == (
        "PRED-1", TipoIncidencia.BLOQUEO_PROLONGADO, HORA)


@pytest.mark.parametrize("cambio, mensaje", [
    ({"id_prediccion": ""}, "id_prediccion"),
    ({"tipo": 1}, "tipo"),
    ({"timestamp_prediccion": datetime(2025, 4, 22)}, "zona horaria"),
])
def test_prediccion_invalida_lanza_error(cambio, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        prediccion(**cambio)


# --- IModuloMachineLearning -------------------------------------------------

def test_la_interfaz_ml_no_se_puede_instanciar():
    with pytest.raises(TypeError):
        IModuloMachineLearning()


def test_una_implementacion_incompleta_no_se_puede_instanciar():
    class SoloDetecta(IModuloMachineLearning):
        def detectar_incidencias(self, mediciones):
            return []

    with pytest.raises(TypeError):
        SoloDetecta()


def test_una_implementacion_completa_cumple_el_contrato():
    # Doble de prueba: así Dev A puede programar ServicioIncidencias sin el modelo real.
    class ModuloFalso(IModuloMachineLearning):
        def detectar_incidencias(self, mediciones):
            return [incidencia(timestamp=m.hora) for m in mediciones if m.voltaje_receptor1 == 0]

        def predecir_incidencias(self, mediciones):
            return []

    mediciones = [
        MedicionElectrica(HORA, Canal.A, 0.0, 0.0, EstadoOcupacion.OCUPADO),
        MedicionElectrica(HORA, Canal.B, 1.7, 1.6, EstadoOcupacion.LIBRE),
    ]
    modulo = ModuloFalso()

    [detectada] = modulo.detectar_incidencias(mediciones)
    assert isinstance(detectada, Incidencia) and detectada.timestamp == HORA
    assert modulo.predecir_incidencias(mediciones) == []
