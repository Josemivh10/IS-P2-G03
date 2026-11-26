"""Adaptador que implementa ILectorCSV para el formato TTC_x.csv.

Formato de entrada (largo): una fila por medida.
    measurement,time,ttc_channel,ttc_id,ttc_name,value
    status,2025-04-04T22:00:48.84Z,ALL,7,4,1
    voltageReceiver1,2025-04-04T22:00:48.84Z,a,7,4,1.776
    voltageReceiver2,2025-04-04T22:00:48.84Z,a,7,4,1.588

Salida: una MedicionElectrica por instante y canal (formato ancho).

El adaptador solo traduce y valida el formato. No limpia ni corrige valores
(voltajes a 0, estados incoherentes): eso se decide en el etiquetado.
"""

import csv
from dataclasses import dataclass
from datetime import datetime, timezone

from sistema_ferroviario.aplicacion.lector_csv import ErrorFormatoCSV, ILectorCSV
from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica

COLUMNAS = ("measurement", "time", "ttc_channel", "ttc_id", "ttc_name", "value")
STATUS = "status"
RECEPTORES = ("voltageReceiver1", "voltageReceiver2")
CANAL_STATUS = "ALL"


@dataclass(frozen=True)
class _Fila:
    """Una fila del CSV ya validada."""

    linea: int
    medida: str
    hora: datetime
    canal: Canal | None  # None para las filas de status
    valor: float


class AdaptadorLecturaCSV(ILectorCSV):
    def leer_mediciones(self, ruta_fichero: str) -> list[MedicionElectrica]:
        # utf-8-sig: el fichero original empieza con BOM.
        with open(ruta_fichero, encoding="utf-8-sig", newline="") as fichero:
            lector = csv.DictReader(fichero)
            self._validar_cabecera(lector.fieldnames)

            mediciones: list[MedicionElectrica] = []
            grupo: list[_Fila] = []
            dispositivo: tuple[str, str] | None = None

            for registro in lector:
                linea = lector.line_num
                dispositivo = self._validar_dispositivo(registro, linea, dispositivo)
                fila = self._parsear_fila(registro, linea)

                # Las filas de una misma lectura comparten la hora exacta.
                if grupo and fila.hora != grupo[0].hora:
                    mediciones.extend(self._convertir_grupo(grupo))
                    grupo = []
                grupo.append(fila)

            if grupo:
                mediciones.extend(self._convertir_grupo(grupo))
        return mediciones

    # --- Validación por fila ------------------------------------------------

    @staticmethod
    def _validar_cabecera(columnas: list[str] | None) -> None:
        faltan = [c for c in COLUMNAS if c not in (columnas or [])]
        if faltan:
            raise ErrorFormatoCSV(f"Cabecera incorrecta: faltan las columnas {', '.join(faltan)}")

    @staticmethod
    def _validar_dispositivo(registro: dict, linea: int, actual: tuple[str, str] | None) -> tuple[str, str]:
        dispositivo = (registro["ttc_id"], registro["ttc_name"])
        if actual is not None and dispositivo != actual:
            raise ErrorFormatoCSV(
                f"línea {linea}: el fichero mezcla varios dispositivos "
                f"({'/'.join(actual)} y {'/'.join(dispositivo)})"
            )
        return dispositivo

    def _parsear_fila(self, registro: dict, linea: int) -> _Fila:
        medida = registro["measurement"]
        if medida != STATUS and medida not in RECEPTORES:
            raise ErrorFormatoCSV(f"línea {linea}: measurement desconocido '{medida}'")

        hora = self._parsear_hora(registro["time"], linea)
        canal = self._parsear_canal(medida, registro["ttc_channel"], linea)
        valor = self._parsear_valor(medida, registro["value"], linea)
        return _Fila(linea, medida, hora, canal, valor)

    @staticmethod
    def _parsear_hora(texto: str, linea: int) -> datetime:
        # ISO 8601 con 0 a 3 decimales y sufijo Z (UTC). Ej.: 2025-04-04T22:00:48.84Z
        try:
            hora = datetime.fromisoformat(texto)
        except ValueError as error:
            raise ErrorFormatoCSV(f"línea {linea}: time no es ISO 8601 '{texto}'") from error
        if hora.tzinfo is None:
            raise ErrorFormatoCSV(f"línea {linea}: time sin zona horaria '{texto}'")
        return hora.astimezone(timezone.utc)

    @staticmethod
    def _parsear_canal(medida: str, texto: str, linea: int) -> Canal | None:
        if medida == STATUS:
            if texto != CANAL_STATUS:
                raise ErrorFormatoCSV(f"línea {linea}: ttc_channel de status debe ser ALL, no '{texto}'")
            return None
        try:
            return Canal(texto)
        except ValueError as error:
            raise ErrorFormatoCSV(f"línea {linea}: ttc_channel desconocido '{texto}'") from error

    @staticmethod
    def _parsear_valor(medida: str, texto: str, linea: int) -> float:
        try:
            valor = float(texto)
        except ValueError as error:
            raise ErrorFormatoCSV(f"línea {linea}: value no es numérico '{texto}'") from error
        if medida == STATUS and valor not in (0.0, 1.0):
            raise ErrorFormatoCSV(f"línea {linea}: status debe ser 0 o 1, no '{texto}'")
        if valor < 0:
            raise ErrorFormatoCSV(f"línea {linea}: voltaje negativo '{texto}'")
        return valor

    # --- Paso de formato largo a ancho ---------------------------------------

    @staticmethod
    def _convertir_grupo(grupo: list[_Fila]) -> list[MedicionElectrica]:
        """Convierte las filas de un instante en una medición por canal.

        Lo normal es 1 status + R1 y R2 de un canal. En 2 casos del dataset
        real llegan los dos canales con un solo status (lectura fusionada):
        se generan dos mediciones con la misma hora y el mismo estado.
        """
        primera = grupo[0].linea
        status = [f for f in grupo if f.medida == STATUS]
        if len(status) != 1:
            motivo = "sin status" if not status else f"con {len(status)} status"
            raise ErrorFormatoCSV(f"línea {primera}: lectura {motivo}")
        estado = EstadoOcupacion(int(status[0].valor))

        voltajes: dict[tuple[str, Canal], float] = {}
        for fila in grupo:
            if fila.medida == STATUS:
                continue
            clave = (fila.medida, fila.canal)
            if clave in voltajes:
                raise ErrorFormatoCSV(f"línea {fila.linea}: {fila.medida} repetido en el canal {fila.canal.value}")
            voltajes[clave] = fila.valor

        canales = sorted({canal for _, canal in voltajes}, key=lambda c: c.value)
        if not canales:
            raise ErrorFormatoCSV(f"línea {primera}: status sin voltajes")

        mediciones = []
        for canal in canales:
            for receptor in RECEPTORES:
                if (receptor, canal) not in voltajes:
                    raise ErrorFormatoCSV(f"línea {primera}: canal {canal.value} sin {receptor}")
            mediciones.append(MedicionElectrica(
                hora=status[0].hora,
                canal=canal,
                voltaje_receptor1=voltajes[(RECEPTORES[0], canal)],
                voltaje_receptor2=voltajes[(RECEPTORES[1], canal)],
                estado=estado,
            ))
        return mediciones
