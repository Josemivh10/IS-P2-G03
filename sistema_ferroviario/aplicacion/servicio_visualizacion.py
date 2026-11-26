"""Servicio de visualización (paquete "Visualización Gráfica" de P1).

Prepara los datos de un minuto para la gráfica: voltajes, estados e
incidencias. Las series son paralelas: el elemento i de cada una corresponde
a la misma medición.

Rediseño de DatosGraficaMinuto respecto a P1: `voltajes` se divide en
receptor 1 y receptor 2, se añade `canales`, y las horas pasan a datetime UTC.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sistema_ferroviario.dominio.incidencia import Incidencia, PrediccionIncidencia
from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion
from sistema_ferroviario.dominio.via import ViaFerroviaria

UN_MINUTO = timedelta(minutes=1)


class SinMediciones(LookupError):
    """El dispositivo no tiene mediciones y no se ha indicado un minuto."""


@dataclass(frozen=True)
class DatosGraficaMinuto:
    minuto_referencia: datetime
    horas: tuple[datetime, ...]
    canales: tuple[Canal, ...]
    voltajes_receptor1: tuple[float, ...]
    voltajes_receptor2: tuple[float, ...]
    estados_ocupacion: tuple[EstadoOcupacion, ...]
    incidencias: tuple[Incidencia, ...]
    predicciones: tuple[PrediccionIncidencia, ...]

    def __post_init__(self) -> None:
        if self.minuto_referencia != _truncar_minuto(self.minuto_referencia):
            raise ValueError(f"minuto_referencia debe ser un minuto exacto, no {self.minuto_referencia}")
        series = (self.horas, self.canales, self.voltajes_receptor1,
                  self.voltajes_receptor2, self.estados_ocupacion)
        if len({len(s) for s in series}) > 1:
            raise ValueError("Las series de mediciones deben tener la misma longitud")


def _truncar_minuto(hora: datetime) -> datetime:
    return hora.replace(second=0, microsecond=0)


class ServicioVisualizacion:
    def __init__(self, via: ViaFerroviaria) -> None:
        self._via = via

    def generar_datos_grafica_minuto(
        self, id_dispositivo: str, minuto: datetime | None = None
    ) -> DatosGraficaMinuto:
        """Datos de un minuto del dispositivo.

        Sin `minuto`, se usa el minuto de la última medición: es lo que pide el
        cliente web en su consulta periódica (cada minuto).
        """
        dispositivo = self._via.buscar_dispositivo(id_dispositivo)
        mediciones = dispositivo.obtener_mediciones()

        if minuto is None:
            if not mediciones:
                raise SinMediciones(f"El dispositivo {id_dispositivo} no tiene mediciones")
            minuto = max(m.hora for m in mediciones)
        elif minuto.tzinfo is None:
            raise ValueError("minuto necesita zona horaria (se trabaja en UTC)")

        inicio = _truncar_minuto(minuto.astimezone(timezone.utc))
        fin = inicio + UN_MINUTO

        def en_minuto(hora: datetime) -> bool:
            return inicio <= hora < fin

        del_minuto = [m for m in mediciones if en_minuto(m.hora)]
        return DatosGraficaMinuto(
            minuto_referencia=inicio,
            horas=tuple(m.hora for m in del_minuto),
            canales=tuple(m.canal for m in del_minuto),
            voltajes_receptor1=tuple(m.voltaje_receptor1 for m in del_minuto),
            voltajes_receptor2=tuple(m.voltaje_receptor2 for m in del_minuto),
            estados_ocupacion=tuple(m.estado for m in del_minuto),
            incidencias=tuple(i for i in dispositivo.obtener_incidencias() if en_minuto(i.timestamp)),
            predicciones=tuple(p for p in dispositivo.obtener_predicciones() if en_minuto(p.timestamp_prediccion)),
        )
