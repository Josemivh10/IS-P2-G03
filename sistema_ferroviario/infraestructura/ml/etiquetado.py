"""Etiquetado del dataset (bloque 2).

Marca en las mediciones las dos incidencias del anexo de P1:

- SALTO_FRECUENCIA: |ΔV| >= 0,5 V entre dos lecturas consecutivas del mismo
  canal y receptor (regla literal, decisión D12). Cada salto guarda si coincide
  con un cambio de estado, es decir, con la entrada o salida de un tren.
- BLOQUEO_PROLONGADO: más de 90 s sin ninguna medición del dispositivo,
  de cualquier canal (decisión D11). P1 decía 120 s; el profesor indica bajarlo.
  El latido normal llega cada ~59 s (máximo 59,09 s), así que 90 s deja 31 s
  de margen y detecta los 2 huecos del 22/04 (95,1 s y 97,6 s).

Los datos no se limpian: 0 V y contradicciones de estado se conservan como
anomalías normales de un sistema real (D8, D9).
"""

from dataclasses import dataclass
from datetime import datetime

from sistema_ferroviario.dominio.medicion import Canal, MedicionElectrica

UMBRAL_SALTO_V = 0.5
UMBRAL_BLOQUEO_S = 90.0
# Absorbe el error de coma flotante: 1.2 - 0.7 = 0.49999999999999994.
_TOLERANCIA_V = 1e-9
_RECEPTORES = {1: "voltaje_receptor1", 2: "voltaje_receptor2"}


@dataclass(frozen=True)
class SaltoEtiquetado:
    hora: datetime
    canal: Canal
    receptor: int
    voltaje_anterior: float
    voltaje_nuevo: float
    coincide_cambio_estado: bool

    @property
    def delta_v(self) -> float:
        return self.voltaje_nuevo - self.voltaje_anterior


@dataclass(frozen=True)
class BloqueoEtiquetado:
    desde: datetime
    hasta: datetime

    def __post_init__(self) -> None:
        if self.hasta < self.desde:
            raise ValueError(f"El bloqueo termina ({self.hasta}) antes de empezar ({self.desde})")

    @property
    def duracion_s(self) -> float:
        return (self.hasta - self.desde).total_seconds()


def etiquetar_saltos(mediciones: list[MedicionElectrica]) -> list[SaltoEtiquetado]:
    _comprobar_orden(mediciones)
    saltos: list[SaltoEtiquetado] = []
    anterior_por_canal: dict[Canal, MedicionElectrica] = {}
    for actual in mediciones:
        anterior = anterior_por_canal.get(actual.canal)
        anterior_por_canal[actual.canal] = actual
        if anterior is None:
            continue
        for receptor, atributo in _RECEPTORES.items():
            v_antes, v_ahora = getattr(anterior, atributo), getattr(actual, atributo)
            if abs(v_ahora - v_antes) >= UMBRAL_SALTO_V - _TOLERANCIA_V:
                saltos.append(SaltoEtiquetado(
                    actual.hora, actual.canal, receptor, v_antes, v_ahora,
                    coincide_cambio_estado=anterior.estado != actual.estado))
    return saltos


def etiquetar_bloqueos(mediciones: list[MedicionElectrica]) -> list[BloqueoEtiquetado]:
    _comprobar_orden(mediciones)
    return [
        BloqueoEtiquetado(a.hora, b.hora)
        for a, b in zip(mediciones, mediciones[1:])
        if (b.hora - a.hora).total_seconds() > UMBRAL_BLOQUEO_S
    ]


def _comprobar_orden(mediciones: list[MedicionElectrica]) -> None:
    for posicion, (a, b) in enumerate(zip(mediciones, mediciones[1:]), start=1):
        if b.hora < a.hora:
            raise ValueError(
                f"Mediciones fuera de orden temporal en la posición {posicion}: "
                f"{b.hora.isoformat()} va después de {a.hora.isoformat()}")
