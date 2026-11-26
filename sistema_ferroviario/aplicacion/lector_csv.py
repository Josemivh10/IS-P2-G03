"""Puerto de entrada de datos (interfaz ILectorCSV del diseño de P1)."""

from abc import ABC, abstractmethod

from sistema_ferroviario.dominio.medicion import MedicionElectrica


class ErrorFormatoCSV(ValueError):
    """El fichero existe pero su contenido no cumple el formato esperado."""


class ILectorCSV(ABC):
    """Lee un fichero de mediciones y lo convierte en entidades de dominio."""

    @abstractmethod
    def leer_mediciones(self, ruta_fichero: str) -> list[MedicionElectrica]:
        """Devuelve las mediciones del fichero en el orden en que aparecen.

        Lanza FileNotFoundError si el fichero no existe y ErrorFormatoCSV si
        su contenido no es válido.
        """
