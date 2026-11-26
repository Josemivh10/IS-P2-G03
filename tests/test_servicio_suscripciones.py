"""Tests de ServicioSuscripciones (paquete "Gestión de Suscripciones" de P1)."""

import pytest

from sistema_ferroviario.aplicacion.servicio_suscripciones import ServicioSuscripciones
from sistema_ferroviario.dominio.incidencia import TipoIncidencia
from sistema_ferroviario.dominio.suscripcion import SuscripcionNoEncontrada

SALTO, BLOQUEO = TipoIncidencia.SALTO_FRECUENCIA, TipoIncidencia.BLOQUEO_PROLONGADO


@pytest.fixture
def srv():
    contador = iter(f"SUS-{n}" for n in range(1, 100))
    return ServicioSuscripciones(generador_ids=lambda: next(contador))


def test_registrar_devuelve_id_y_queda_activa(srv):
    id_sus = srv.registrar_suscripcion("GES-1", "SALTO_FRECUENCIA")
    [sus] = srv.consultar_suscripciones_por_gestor("GES-1")
    assert id_sus == "SUS-1" == sus.id_suscripcion
    assert sus.tipo is SALTO and sus.is_activa()


def test_registrar_dos_veces_lo_mismo_devuelve_la_misma_suscripcion(srv):
    a = srv.registrar_suscripcion("GES-1", "SALTO_FRECUENCIA")
    b = srv.registrar_suscripcion("GES-1", "salto_frecuencia")
    assert a == b and len(srv.consultar_suscripciones_por_gestor("GES-1")) == 1


def test_registrar_de_nuevo_reactiva_una_cancelada(srv):
    id_sus = srv.registrar_suscripcion("GES-1", "BLOQUEO_PROLONGADO")
    srv.cancelar_suscripcion(id_sus)
    assert srv.registrar_suscripcion("GES-1", "BLOQUEO_PROLONGADO") == id_sus
    assert srv.consultar_suscripciones_por_gestor("GES-1")[0].is_activa()


def test_cancelar_devuelve_true_la_primera_vez_y_false_si_ya_estaba_cancelada(srv):
    id_sus = srv.registrar_suscripcion("GES-1", "SALTO_FRECUENCIA")
    assert srv.cancelar_suscripcion(id_sus) is True
    assert srv.cancelar_suscripcion(id_sus) is False


def test_cancelar_suscripcion_inexistente_lanza_error(srv):
    with pytest.raises(SuscripcionNoEncontrada, match="SUS-404"):
        srv.cancelar_suscripcion("SUS-404")


def test_por_tipo_devuelve_solo_las_activas_de_ese_tipo(srv):
    # Uso previsto: saber a qué gestores avisar de una incidencia.
    a = srv.registrar_suscripcion("GES-1", "SALTO_FRECUENCIA")
    srv.registrar_suscripcion("GES-2", "SALTO_FRECUENCIA")
    srv.registrar_suscripcion("GES-3", "BLOQUEO_PROLONGADO")
    srv.cancelar_suscripcion(a)

    assert [s.id_gestor for s in srv.consultar_suscripciones_por_tipo("SALTO_FRECUENCIA")] == ["GES-2"]


def test_por_gestor_incluye_tambien_las_canceladas(srv):
    a = srv.registrar_suscripcion("GES-1", "SALTO_FRECUENCIA")
    srv.registrar_suscripcion("GES-1", "BLOQUEO_PROLONGADO")
    srv.cancelar_suscripcion(a)
    assert {s.tipo for s in srv.consultar_suscripciones_por_gestor("GES-1")} == {SALTO, BLOQUEO}


def test_consultas_sin_resultados_devuelven_lista_vacia(srv):
    assert srv.consultar_suscripciones_por_gestor("NADIE") == []
    assert srv.consultar_suscripciones_por_tipo("BLOQUEO_PROLONGADO") == []


@pytest.mark.parametrize("gestor, tipo, mensaje", [("GES-1", "INCENDIO", "INCENDIO"), ("", "SALTO_FRECUENCIA", "id_gestor")])
def test_registrar_con_datos_invalidos_lanza_error(srv, gestor, tipo, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        srv.registrar_suscripcion(gestor, tipo)
    assert srv.consultar_suscripciones_por_tipo("SALTO_FRECUENCIA") == []


def test_consultar_tipo_desconocido_lanza_error(srv):
    with pytest.raises(ValueError, match="INCENDIO"):
        srv.consultar_suscripciones_por_tipo("INCENDIO")


def test_ids_por_defecto_son_unicos():
    srv = ServicioSuscripciones()
    a = srv.registrar_suscripcion("GES-1", "SALTO_FRECUENCIA")
    b = srv.registrar_suscripcion("GES-2", "SALTO_FRECUENCIA")
    assert a != b and a.startswith("SUS-")
