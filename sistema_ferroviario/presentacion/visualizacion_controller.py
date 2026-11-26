"""VisualizacionController (paquete "Visualización REST" de P1).

Pide al servicio los datos de un minuto y los convierte a JSON. Las horas se
envían en ISO 8601 con zona horaria UTC explícita.
"""

from datetime import datetime

from sistema_ferroviario.aplicacion.servicio_visualizacion import DatosGraficaMinuto, ServicioVisualizacion


class VisualizacionController:
    def __init__(self, servicio_visualizacion: ServicioVisualizacion) -> None:
        self._servicio_visualizacion = servicio_visualizacion

    def obtener_datos_grafica(self, id_dispositivo: str, minuto: datetime | None = None) -> dict:
        datos = self._servicio_visualizacion.generar_datos_grafica_minuto(id_dispositivo, minuto)
        return self._a_json(datos)

    @staticmethod
    def _a_json(datos: DatosGraficaMinuto) -> dict:
        return {
            "minuto_referencia": datos.minuto_referencia.isoformat(),
            "mediciones": [
                {
                    "hora": hora.isoformat(),
                    "canal": canal.value,
                    "voltaje_receptor1": v1,
                    "voltaje_receptor2": v2,
                    "estado": estado.name,
                }
                for hora, canal, v1, v2, estado in zip(
                    datos.horas, datos.canales, datos.voltajes_receptor1,
                    datos.voltajes_receptor2, datos.estados_ocupacion)
            ],
            "incidencias": [
                {
                    "id_incidencia": i.id_incidencia,
                    "tipo": i.tipo.name,
                    "timestamp": i.timestamp.isoformat(),
                    "descripcion": i.descripcion,
                    "manual": i.es_publicacion_manual(),
                }
                for i in datos.incidencias
            ],
            "predicciones": [
                {
                    "id_prediccion": p.id_prediccion,
                    "tipo": p.tipo.name,
                    "timestamp_prediccion": p.timestamp_prediccion.isoformat(),
                }
                for p in datos.predicciones
            ],
        }
