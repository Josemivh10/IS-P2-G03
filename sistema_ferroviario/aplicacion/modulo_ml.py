"""Puerto del módulo inteligente (interfaz IModuloMachineLearning de P1).

ServicioIncidencias (Dev A) depende solo de esta interfaz. La implementación
real es ComponenteMachineLearning, en la capa de infraestructura (Dev B).
"""

from abc import ABC, abstractmethod

from sistema_ferroviario.dominio.incidencia import Incidencia, PrediccionIncidencia
from sistema_ferroviario.dominio.medicion import MedicionElectrica


class IModuloMachineLearning(ABC):
    @abstractmethod
    def detectar_incidencias(self, mediciones: list[MedicionElectrica]) -> list[Incidencia]:
        """Incidencias presentes en las mediciones recibidas."""

    @abstractmethod
    def predecir_incidencias(self, mediciones: list[MedicionElectrica]) -> list[PrediccionIncidencia]:
        """Incidencias previstas a partir de las mediciones recibidas."""
