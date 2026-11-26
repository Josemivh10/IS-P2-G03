"""Entidades de incidencias (paquete "Incidencias y Predicciones" de P1).

Rediseño respecto a P1: `timestamp` y `timestampPrediccion` pasan de String a
datetime en UTC, igual que `MedicionElectrica.hora`.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum


class TipoIncidencia(Enum):
    """Los dos tipos de incidencia que pide el anexo de P1."""

    BLOQUEO_PROLONGADO = "BLOQUEO_PROLONGADO"  # más de 2 min sin datos
    SALTO_FRECUENCIA = "SALTO_FRECUENCIA"  # salto de al menos 0,5 V

    @classmethod
    def desde_texto(cls, texto: object) -> "TipoIncidencia":
        """Convierte el texto de una petición REST; ignora mayúsculas y espacios."""
        nombre = texto.strip().upper() if isinstance(texto, str) else None
        if nombre in cls.__members__:
            return cls[nombre]
        validos = ", ".join(cls.__members__)
        raise ValueError(f"Tipo de incidencia desconocido {texto!r}; válidos: {validos}")


def _validar_id(valor: str, campo: str) -> None:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{campo} debe ser un texto no vacío")


def _validar_tipo(tipo: object) -> None:
    if not isinstance(tipo, TipoIncidencia):
        raise ValueError(f"tipo debe ser un TipoIncidencia, no {tipo!r}")


def _a_utc(valor: object, campo: str) -> datetime:
    if not isinstance(valor, datetime):
        raise ValueError(f"{campo} debe ser un datetime, no {type(valor).__name__}")
    if valor.tzinfo is None:
        raise ValueError(f"{campo} necesita zona horaria (se trabaja en UTC)")
    return valor.astimezone(timezone.utc)


@dataclass(frozen=True)
class Incidencia:
    """Incidencia detectada por el sistema o publicada por un usuario."""

    id_incidencia: str
    tipo: TipoIncidencia
    timestamp: datetime
    descripcion: str
    id_usuario_publicador: str | None = None  # None = detectada por el sistema

    def __post_init__(self) -> None:
        _validar_id(self.id_incidencia, "id_incidencia")
        _validar_tipo(self.tipo)
        # frozen: el valor normalizado se asigna con object.__setattr__.
        object.__setattr__(self, "timestamp", _a_utc(self.timestamp, "timestamp"))
        if self.id_usuario_publicador is not None:
            _validar_id(self.id_usuario_publicador, "id_usuario_publicador")

    def es_publicacion_manual(self) -> bool:
        return self.id_usuario_publicador is not None


@dataclass(frozen=True)
class PrediccionIncidencia:
    """Incidencia que el modelo prevé para un instante futuro."""

    id_prediccion: str
    tipo: TipoIncidencia
    timestamp_prediccion: datetime

    def __post_init__(self) -> None:
        _validar_id(self.id_prediccion, "id_prediccion")
        _validar_tipo(self.tipo)
        object.__setattr__(
            self, "timestamp_prediccion", _a_utc(self.timestamp_prediccion, "timestamp_prediccion"))
