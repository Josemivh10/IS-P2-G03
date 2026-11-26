"""Servicio de detección y predicción (paquete "Detección y Predicción" de P1).

Depende de IModuloMachineLearning, no del modelo concreto: en los tests se usa
un doble y en producción ComponenteMachineLearning.
"""

import uuid
from collections.abc import Callable
from datetime import datetime, timezone

from sistema_ferroviario.aplicacion.modulo_ml import IModuloMachineLearning
from sistema_ferroviario.dominio.incidencia import Incidencia, PrediccionIncidencia, TipoIncidencia
from sistema_ferroviario.dominio.via import DispositivoVia, ViaFerroviaria


def _id_aleatorio() -> str:
    return f"INC-{uuid.uuid4().hex[:12]}"


def _ahora_utc() -> datetime:
    return datetime.now(timezone.utc)


class ServicioIncidencias:
    def __init__(
        self,
        modulo_ml: IModuloMachineLearning,
        via: ViaFerroviaria,
        generador_ids: Callable[[], str] = _id_aleatorio,
        reloj: Callable[[], datetime] = _ahora_utc,
    ) -> None:
        self._modulo_ml = modulo_ml
        self._via = via
        self._generador_ids = generador_ids
        self._reloj = reloj

    def procesar_dispositivo(self, id_dispositivo: str) -> int:
        """Analiza las mediciones del dispositivo y registra lo nuevo.

        Devuelve cuántas incidencias y predicciones nuevas se han registrado.
        Lo que ya estaba registrado (mismo id) se omite, así que procesar dos
        veces no duplica nada. Si el módulo ML falla, no se registra nada.
        """
        dispositivo = self._via.buscar_dispositivo(id_dispositivo)
        incidencias = self.evaluar_incidencias(dispositivo)
        predicciones = self.generar_predicciones(dispositivo)

        ids_inc = {i.id_incidencia for i in dispositivo.obtener_incidencias()}
        ids_pred = {p.id_prediccion for p in dispositivo.obtener_predicciones()}
        nuevas_inc = [i for i in incidencias if i.id_incidencia not in ids_inc]
        nuevas_pred = [p for p in predicciones if p.id_prediccion not in ids_pred]

        for incidencia in nuevas_inc:
            dispositivo.registrar_incidencia(incidencia)
        for prediccion in nuevas_pred:
            dispositivo.registrar_prediccion(prediccion)
        return len(nuevas_inc) + len(nuevas_pred)

    def evaluar_incidencias(self, dispositivo: DispositivoVia) -> list[Incidencia]:
        """Incidencias que detecta el módulo ML. No las registra."""
        return self._modulo_ml.detectar_incidencias(dispositivo.obtener_mediciones())

    def generar_predicciones(self, dispositivo: DispositivoVia) -> list[PrediccionIncidencia]:
        """Predicciones del módulo ML. No las registra."""
        return self._modulo_ml.predecir_incidencias(dispositivo.obtener_mediciones())

    def publicar_incidencia_manual(
        self, tipo: str, descripcion: str, id_usuario: str, id_dispositivo: str
    ) -> str:
        """Registra una incidencia publicada por un usuario y devuelve su id."""
        tipo_incidencia = TipoIncidencia.desde_texto(tipo)
        dispositivo = self._via.buscar_dispositivo(id_dispositivo)
        incidencia = Incidencia(
            id_incidencia=self._generador_ids(),
            tipo=tipo_incidencia,
            timestamp=self._reloj(),
            descripcion=descripcion,
            id_usuario_publicador=id_usuario,
        )
        dispositivo.registrar_incidencia(incidencia)
        return incidencia.id_incidencia
