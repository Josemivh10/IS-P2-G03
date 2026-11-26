"""Servicio de suscripciones (paquete "Gestión de Suscripciones" de P1).

Las suscripciones se guardan en memoria. No hay base de datos en el diseño.
"""

import uuid
from collections.abc import Callable

from sistema_ferroviario.dominio.incidencia import TipoIncidencia
from sistema_ferroviario.dominio.suscripcion import Suscripcion, SuscripcionNoEncontrada


def _id_aleatorio() -> str:
    return f"SUS-{uuid.uuid4().hex[:12]}"


class ServicioSuscripciones:
    def __init__(self, generador_ids: Callable[[], str] = _id_aleatorio) -> None:
        self._generador_ids = generador_ids
        self._suscripciones: dict[str, Suscripcion] = {}

    def registrar_suscripcion(self, id_gestor: str, tipo_incidencia: str) -> str:
        """Suscribe al gestor y devuelve el id de la suscripción.

        Idempotente: si el gestor ya tiene una suscripción a ese tipo, se
        reactiva (si estaba cancelada) y se devuelve su id.
        """
        tipo = TipoIncidencia.desde_texto(tipo_incidencia)
        for suscripcion in self._suscripciones.values():
            if suscripcion.id_gestor == id_gestor and suscripcion.tipo is tipo:
                suscripcion.activar()
                return suscripcion.id_suscripcion

        nueva = Suscripcion(self._generador_ids(), id_gestor, tipo)
        self._suscripciones[nueva.id_suscripcion] = nueva
        return nueva.id_suscripcion

    def cancelar_suscripcion(self, id_suscripcion: str) -> bool:
        """True si se ha cancelado ahora; False si ya estaba cancelada."""
        suscripcion = self._suscripciones.get(id_suscripcion)
        if suscripcion is None:
            raise SuscripcionNoEncontrada(f"No existe la suscripción {id_suscripcion}")
        if not suscripcion.is_activa():
            return False
        suscripcion.desactivar()
        return True

    def consultar_suscripciones_por_tipo(self, tipo_incidencia: str) -> list[Suscripcion]:
        """Suscripciones activas a un tipo: los gestores a los que hay que avisar."""
        tipo = TipoIncidencia.desde_texto(tipo_incidencia)
        return [s for s in self._suscripciones.values() if s.tipo is tipo and s.is_activa()]

    def consultar_suscripciones_por_gestor(self, id_gestor: str) -> list[Suscripcion]:
        """Todas las suscripciones del gestor, activas y canceladas."""
        return [s for s in self._suscripciones.values() if s.id_gestor == id_gestor]
