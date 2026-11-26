"""Tests de Suscripcion (paquete "Suscripciones" de P1)."""

import pytest

from sistema_ferroviario.dominio.incidencia import TipoIncidencia
from sistema_ferroviario.dominio.suscripcion import Suscripcion


def test_suscripcion_nueva_esta_activa():
    s = Suscripcion("SUS-1", "GES-1", TipoIncidencia.SALTO_FRECUENCIA)
    assert (s.id_suscripcion, s.id_gestor, s.tipo) == ("SUS-1", "GES-1", TipoIncidencia.SALTO_FRECUENCIA)
    assert s.is_activa() is True


def test_desactivar_y_volver_a_activar():
    s = Suscripcion("SUS-1", "GES-1", TipoIncidencia.BLOQUEO_PROLONGADO)
    s.desactivar()
    assert s.is_activa() is False
    s.activar()
    assert s.is_activa() is True


def test_activar_o_desactivar_dos_veces_no_falla():
    # Idempotente: el servicio puede repetir la orden sin comprobar antes.
    s = Suscripcion("SUS-1", "GES-1", TipoIncidencia.BLOQUEO_PROLONGADO)
    s.activar()
    s.desactivar()
    s.desactivar()
    assert s.is_activa() is False


def test_identidad_y_tipo_no_se_pueden_cambiar():
    s = Suscripcion("SUS-1", "GES-1", TipoIncidencia.SALTO_FRECUENCIA)
    with pytest.raises(AttributeError):
        s.tipo = TipoIncidencia.BLOQUEO_PROLONGADO


@pytest.mark.parametrize("args, mensaje", [
    (("", "GES-1", TipoIncidencia.SALTO_FRECUENCIA), "id_suscripcion"),
    (("SUS-1", "", TipoIncidencia.SALTO_FRECUENCIA), "id_gestor"),
    (("SUS-1", "GES-1", "SALTO_FRECUENCIA"), "tipo"),
])
def test_suscripcion_invalida_lanza_error(args, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        Suscripcion(*args)
