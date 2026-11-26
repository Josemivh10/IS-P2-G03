"""Suscripciones de gestores a tipos de incidencia (paquete "Suscripciones" de P1)."""

from sistema_ferroviario.dominio.incidencia import TipoIncidencia


class Suscripcion:
    """Un gestor suscrito a un tipo de incidencia. Solo cambia su estado activo."""

    def __init__(self, id_suscripcion: str, id_gestor: str, tipo: TipoIncidencia) -> None:
        for valor, campo in ((id_suscripcion, "id_suscripcion"), (id_gestor, "id_gestor")):
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"{campo} debe ser un texto no vacío")
        if not isinstance(tipo, TipoIncidencia):
            raise ValueError(f"tipo debe ser un TipoIncidencia, no {tipo!r}")
        self._id_suscripcion = id_suscripcion
        self._id_gestor = id_gestor
        self._tipo = tipo
        self._activa = True

    @property
    def id_suscripcion(self) -> str:
        return self._id_suscripcion

    @property
    def id_gestor(self) -> str:
        return self._id_gestor

    @property
    def tipo(self) -> TipoIncidencia:
        return self._tipo

    def activar(self) -> None:
        self._activa = True

    def desactivar(self) -> None:
        self._activa = False

    def is_activa(self) -> bool:
        return self._activa


class SuscripcionNoEncontrada(LookupError):
    """No existe una suscripción con ese id."""
