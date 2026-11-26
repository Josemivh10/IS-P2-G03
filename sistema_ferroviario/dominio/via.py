"""Vía y dispositivos (paquete "Gestión de Dispositivos" de P1).

ViaFerroviaria "1" *-- "0..*" DispositivoVia  (composición)
DispositivoVia "1" *-- "0..*" MedicionElectrica
DispositivoVia "1" o-- "0..*" Incidencia / PrediccionIncidencia
"""

from sistema_ferroviario.dominio.incidencia import Incidencia, PrediccionIncidencia
from sistema_ferroviario.dominio.medicion import MedicionElectrica

DISTANCIAS_PERMITIDAS_M = (200, 500)  # RF3.1


def _validar_texto(valor: object, campo: str) -> None:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{campo} debe ser un texto no vacío")


class DispositivoNoEncontrado(LookupError):
    """No existe un dispositivo con ese id en la vía."""


class DispositivoVia:
    """Dispositivo de un circuito de vía con sus mediciones y su análisis."""

    def __init__(self, id_dispositivo: str, posicion_metros: int) -> None:
        _validar_texto(id_dispositivo, "id_dispositivo")
        if isinstance(posicion_metros, bool) or not isinstance(posicion_metros, int) or posicion_metros < 0:
            raise ValueError(f"posicion_metros debe ser un entero >= 0, no {posicion_metros!r}")
        self._id_dispositivo = id_dispositivo
        self._posicion_metros = posicion_metros
        self._mediciones: list[MedicionElectrica] = []
        self._incidencias: list[Incidencia] = []
        self._predicciones: list[PrediccionIncidencia] = []

    @property
    def id_dispositivo(self) -> str:
        return self._id_dispositivo

    @property
    def posicion_metros(self) -> int:
        return self._posicion_metros

    def agregar_medicion(self, medicion: MedicionElectrica) -> None:
        if not isinstance(medicion, MedicionElectrica):
            raise TypeError(f"Se esperaba MedicionElectrica, no {type(medicion).__name__}")
        self._mediciones.append(medicion)

    def registrar_incidencia(self, incidencia: Incidencia) -> None:
        if not isinstance(incidencia, Incidencia):
            raise TypeError(f"Se esperaba Incidencia, no {type(incidencia).__name__}")
        if any(i.id_incidencia == incidencia.id_incidencia for i in self._incidencias):
            raise ValueError(f"La incidencia {incidencia.id_incidencia} ya está registrada")
        self._incidencias.append(incidencia)

    def registrar_prediccion(self, prediccion: PrediccionIncidencia) -> None:
        if not isinstance(prediccion, PrediccionIncidencia):
            raise TypeError(f"Se esperaba PrediccionIncidencia, no {type(prediccion).__name__}")
        if any(p.id_prediccion == prediccion.id_prediccion for p in self._predicciones):
            raise ValueError(f"La predicción {prediccion.id_prediccion} ya está registrada")
        self._predicciones.append(prediccion)

    # Se devuelven copias para que nadie modifique el estado desde fuera.
    def obtener_mediciones(self) -> list[MedicionElectrica]:
        return list(self._mediciones)

    def obtener_incidencias(self) -> list[Incidencia]:
        return list(self._incidencias)

    def obtener_predicciones(self) -> list[PrediccionIncidencia]:
        return list(self._predicciones)

    def __repr__(self) -> str:
        return f"DispositivoVia({self._id_dispositivo!r}, {self._posicion_metros})"


class ViaFerroviaria:
    """Vía con sus dispositivos, ordenados por posición."""

    def __init__(self, id_via: str, nombre: str) -> None:
        _validar_texto(id_via, "id_via")
        _validar_texto(nombre, "nombre")
        self._id_via = id_via
        self._nombre = nombre
        self._dispositivos: list[DispositivoVia] = []

    @property
    def id_via(self) -> str:
        return self._id_via

    @property
    def nombre(self) -> str:
        return self._nombre

    def agregar_dispositivo(self, dispositivo: DispositivoVia) -> None:
        if not isinstance(dispositivo, DispositivoVia):
            raise TypeError(f"Se esperaba DispositivoVia, no {type(dispositivo).__name__}")
        if any(d.id_dispositivo == dispositivo.id_dispositivo for d in self._dispositivos):
            raise ValueError(f"El dispositivo {dispositivo.id_dispositivo} ya está en la vía {self._id_via}")

        candidata = sorted([*self._dispositivos, dispositivo], key=lambda d: d.posicion_metros)
        for anterior, siguiente in zip(candidata, candidata[1:]):
            distancia = siguiente.posicion_metros - anterior.posicion_metros
            if distancia not in DISTANCIAS_PERMITIDAS_M:
                raise ValueError(
                    f"{anterior.id_dispositivo} y {siguiente.id_dispositivo} quedarían a {distancia} m; "
                    f"la distancia entre dispositivos consecutivos debe ser 200 o 500 m (RF3.1)"
                )
        self._dispositivos = candidata

    def buscar_dispositivo(self, id_dispositivo: str) -> DispositivoVia:
        for dispositivo in self._dispositivos:
            if dispositivo.id_dispositivo == id_dispositivo:
                return dispositivo
        raise DispositivoNoEncontrado(f"No hay ningún dispositivo {id_dispositivo} en la vía {self._id_via}")

    def obtener_dispositivos(self) -> list[DispositivoVia]:
        return list(self._dispositivos)
