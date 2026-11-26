"""Entidades de dominio para las mediciones de un circuito de vía.

Rediseño respecto a P1 (ver docs/DOCUMENTACION_PRACTICA.md, sección Rediseño):
- MedicionElectrica tenía un único `voltaje`; el dataset trae dos receptores
  (R1 y R2) por canal (a/b). Ahora guarda los dos voltajes y el canal.
- `hora` pasa de String "HH:MM:SS:MS" a datetime con zona horaria UTC.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class EstadoOcupacion(Enum):
    """Estado de la vía según el campo `status` del CSV."""

    OCUPADO = 0  # hay tren
    LIBRE = 1  # no hay tren


class Canal(Enum):
    """Canal por el que emiten los receptores (nuevo en el rediseño)."""

    A = "a"
    B = "b"


@dataclass(frozen=True)
class MedicionElectrica:
    """Una lectura de un canal: estado de la vía y voltaje de R1 y R2."""

    hora: datetime
    canal: Canal
    voltaje_receptor1: float
    voltaje_receptor2: float
    estado: EstadoOcupacion
