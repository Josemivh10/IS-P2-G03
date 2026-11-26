"""IncidenciasController (paquete "Incidencias y Suscripciones REST" de P1).

Recibe las peticiones ya autenticadas y delega en los servicios de aplicación.
La traducción a HTTP (rutas, códigos de estado) está en api.py.
"""

from pathlib import Path

from sistema_ferroviario.aplicacion.servicio_adquisicion_datos import ServicioAdquisicionDatos
from sistema_ferroviario.aplicacion.servicio_incidencias import ServicioIncidencias
from sistema_ferroviario.aplicacion.servicio_suscripciones import ServicioSuscripciones


class RutaNoPermitida(ValueError):
    """La ruta pedida queda fuera del directorio de datos del servidor."""


class IncidenciasController:
    def __init__(
        self,
        servicio_adquisicion: ServicioAdquisicionDatos,
        servicio_incidencias: ServicioIncidencias,
        servicio_suscripciones: ServicioSuscripciones,
        directorio_datos: str | Path,
    ) -> None:
        self._servicio_adquisicion = servicio_adquisicion
        self._servicio_incidencias = servicio_incidencias
        self._servicio_suscripciones = servicio_suscripciones
        self._directorio_datos = Path(directorio_datos).resolve()

    def cargar_datos_csv(self, id_dispositivo: str, ruta_fichero: str) -> int:
        ruta = self._resolver_ruta(ruta_fichero)
        return self._servicio_adquisicion.procesar_fichero_csv(id_dispositivo, str(ruta))

    def procesar_dispositivo(self, id_dispositivo: str) -> int:
        return self._servicio_incidencias.procesar_dispositivo(id_dispositivo)

    def publicar_incidencia(self, tipo: str, descripcion: str, id_usuario: str, id_dispositivo: str) -> str:
        return self._servicio_incidencias.publicar_incidencia_manual(tipo, descripcion, id_usuario, id_dispositivo)

    def suscribir_gestor(self, id_gestor: str, tipo_incidencia: str) -> str:
        return self._servicio_suscripciones.registrar_suscripcion(id_gestor, tipo_incidencia)

    def _resolver_ruta(self, ruta_fichero: str) -> Path:
        """Ruta relativa al directorio de datos. Rechaza `..` y rutas absolutas."""
        ruta = (self._directorio_datos / ruta_fichero).resolve()
        if not ruta.is_relative_to(self._directorio_datos):
            raise RutaNoPermitida("La ruta del fichero debe estar dentro del directorio de datos")
        return ruta
