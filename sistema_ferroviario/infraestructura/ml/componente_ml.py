"""ComponenteMachineLearning (paquete "Detección y Predicción" de P1, bloque 4).

Implementa IModuloMachineLearning, el puerto del que depende ServicioIncidencias.

- detectar_incidencias: reglas exactas del etiquetado (sección 10.4). Lo que ya
  ha ocurrido se comprueba con código, no con un modelo.
- predecir_incidencias: modelo entrenado en el bloque 3 (GRU), consultado cada
  `paso_s` segundos hasta la última lectura recibida. Los instantes seguidos
  con alerta de un mismo tipo forman UNA predicción, con la hora del primero.
  `timestamp_prediccion` es el instante en que se emite el aviso: la
  incidencia se espera en los `horizonte_s` segundos siguientes.

Los ids son deterministas (tipo + hora). Así ServicioIncidencias no duplica
nada si procesa dos veces el mismo dispositivo.
"""

from dataclasses import asdict
from datetime import timezone
from pathlib import Path
from typing import Protocol

import numpy as np
import torch

from sistema_ferroviario.aplicacion.modulo_ml import IModuloMachineLearning
from sistema_ferroviario.dominio.incidencia import Incidencia, PrediccionIncidencia, TipoIncidencia
from sistema_ferroviario.dominio.medicion import MedicionElectrica
from sistema_ferroviario.infraestructura.ml.etiquetado import etiquetar_bloqueos, etiquetar_saltos
from sistema_ferroviario.infraestructura.ml.modelos import ClasificadorGRU
from sistema_ferroviario.infraestructura.ml.ventanas import (
    CLASES,
    ConfiguracionVentanas,
    ConjuntoVentanas,
    construir_ventanas_prediccion,
)

VERSION_FICHERO = 1


class Predictor(Protocol):
    def predecir(self, conjunto: ConjuntoVentanas) -> np.ndarray: ...


def _sello(hora) -> str:
    return hora.strftime("%Y%m%dT%H%M%S.%f")[:-3] + "Z"


class ComponenteMachineLearning(IModuloMachineLearning):
    def __init__(self, predictor: Predictor, umbrales: dict[str, float],
                 config_ventanas: ConfiguracionVentanas) -> None:
        faltan = [c for c in CLASES if c not in umbrales]
        if faltan:
            raise ValueError(f"Faltan los umbrales de: {', '.join(faltan)}")
        self._predictor = predictor
        self.umbrales = {c: float(umbrales[c]) for c in CLASES}
        self.config_ventanas = config_ventanas

    # --- Persistencia ---------------------------------------------------------

    def guardar(self, ruta: str | Path, version: int = VERSION_FICHERO) -> None:
        if not isinstance(self._predictor, ClasificadorGRU):
            raise TypeError(f"Solo se puede guardar un ClasificadorGRU, no {type(self._predictor).__name__}")
        torch.save({"version": version, "umbrales": self.umbrales,
                    "ventanas": asdict(self.config_ventanas), "modelo": self._predictor.exportar()}, Path(ruta))

    @classmethod
    def cargar(cls, ruta: str | Path) -> "ComponenteMachineLearning":
        ruta = Path(ruta)
        if not ruta.is_file():
            raise FileNotFoundError(f"No existe el modelo entrenado: {ruta}")
        datos = torch.load(ruta, weights_only=True)
        if datos.get("version") != VERSION_FICHERO:
            raise ValueError(f"El modelo tiene la versión {datos.get('version')!r} y se espera {VERSION_FICHERO}")
        return cls(ClasificadorGRU.importar(datos["modelo"]), datos["umbrales"],
                   ConfiguracionVentanas(**datos["ventanas"]))

    # --- IModuloMachineLearning -------------------------------------------------

    def detectar_incidencias(self, mediciones: list[MedicionElectrica]) -> list[Incidencia]:
        incidencias = [
            Incidencia(
                id_incidencia=f"INC-SALTO-{_sello(s.hora)}-{s.canal.value}{s.receptor}",
                tipo=TipoIncidencia.SALTO_FRECUENCIA,
                timestamp=s.hora,
                descripcion=(f"Salto de {s.delta_v:+.3f} V en R{s.receptor} del canal {s.canal.value} "
                             f"({s.voltaje_anterior:.3f} V -> {s.voltaje_nuevo:.3f} V)"),
            )
            for s in etiquetar_saltos(mediciones)
        ]
        incidencias += [
            Incidencia(
                id_incidencia=f"INC-BLOQUEO-{_sello(b.desde)}",
                tipo=TipoIncidencia.BLOQUEO_PROLONGADO,
                timestamp=b.desde,
                descripcion=(f"{b.duracion_s:.1f} s sin datos "
                             f"(de {b.desde.isoformat()} a {b.hasta.isoformat()})"),
            )
            for b in etiquetar_bloqueos(mediciones)
        ]
        return sorted(incidencias, key=lambda i: (i.timestamp, i.id_incidencia))

    def predecir_incidencias(self, mediciones: list[MedicionElectrica]) -> list[PrediccionIncidencia]:
        conjunto = construir_ventanas_prediccion(mediciones, self.config_ventanas)
        if len(conjunto) == 0:
            return []
        probabilidades = self._predictor.predecir(conjunto)
        hueco_maximo = np.timedelta64(int(self.config_ventanas.paso_s * 1000), "ms")
        predicciones = []
        for k, clase in enumerate(CLASES):
            alerta = probabilidades[:, k] >= self.umbrales[clase]
            for instante in self._inicios_de_racha(conjunto.instantes, alerta, hueco_maximo):
                hora = instante.astype("datetime64[ms]").item().replace(tzinfo=timezone.utc)
                predicciones.append(PrediccionIncidencia(
                    id_prediccion=f"PRED-{clase}-{_sello(hora)}",
                    tipo=TipoIncidencia[clase],
                    timestamp_prediccion=hora,
                ))
        return sorted(predicciones, key=lambda p: (p.timestamp_prediccion, p.id_prediccion))

    @staticmethod
    def _inicios_de_racha(instantes: np.ndarray, alerta: np.ndarray, hueco_maximo) -> list:
        """Primer instante de cada racha de alertas (instantes seguidos a <= un paso)."""
        inicios, anterior = [], None
        for instante in instantes[alerta]:
            if anterior is None or instante - anterior > hueco_maximo:
                inicios.append(instante)
            anterior = instante
        return inicios
