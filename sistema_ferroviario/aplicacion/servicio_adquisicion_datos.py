"""Servicio de adquisición de datos (paquete "Adquisición de Datos" de P1).

Carga un CSV con ILectorCSV y asocia las mediciones a un dispositivo de la vía.
Depende de la interfaz, no del adaptador: en los tests se usa un doble.
"""

from sistema_ferroviario.aplicacion.lector_csv import ILectorCSV
from sistema_ferroviario.dominio.medicion import MedicionElectrica
from sistema_ferroviario.dominio.via import DispositivoVia, ViaFerroviaria


class ServicioAdquisicionDatos:
    def __init__(self, lector_csv: ILectorCSV, via: ViaFerroviaria) -> None:
        self._lector_csv = lector_csv
        self._via = via

    def procesar_fichero_csv(self, id_dispositivo: str, ruta_fichero: str) -> int:
        """Lee el fichero, asocia sus mediciones al dispositivo y devuelve cuántas son.

        El dispositivo se busca antes de leer: si no existe, no se lee el
        fichero (TTC_4.csv tiene 415 348 filas). Si la lectura falla, no se
        asocia ninguna medición.
        """
        dispositivo = self._via.buscar_dispositivo(id_dispositivo)
        mediciones = self._lector_csv.leer_mediciones(ruta_fichero)
        self._asociar_mediciones(dispositivo, mediciones)
        return len(mediciones)

    @staticmethod
    def _asociar_mediciones(dispositivo: DispositivoVia, mediciones: list[MedicionElectrica]) -> None:
        for medicion in mediciones:
            dispositivo.agregar_medicion(medicion)
