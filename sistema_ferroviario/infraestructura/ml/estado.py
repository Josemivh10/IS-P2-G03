"""Predicción del estado de la vía: libre u ocupada (indicación del profesor, 14/12/2026).

El modelo se consulta cada `paso_s` segundos (instante t) y responde:
"¿estará la vía ocupada dentro de H segundos?".

- Entrada: las mismas que el modelo de incidencias (ventanas.py): las N
  últimas lecturas con hora <= t, en orden, y el silencio desde la última.
- Etiqueta: el estado de la última lectura con hora <= t + H.

Qué se puede anticipar (medido en TTC_4.csv):
- La llegada de un tren NO: las lecturas son normales hasta la primera
  lectura ocupada.
- La salida SÍ: el receptor 2 se recupera antes que el receptor 1, unos
  25-35 s antes de que la vía quede libre.

Casi todas las muestras repiten el estado actual. Sin ayuda, la red aprende
a copiarlo ("seguirá igual"). Por eso las muestras en las que el estado
cambia dentro del horizonte pesan `peso_cambios` veces más al entrenar.
"""

from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
from torch import nn

from sistema_ferroviario.dominio.medicion import EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.infraestructura.ml.ventanas import (
    CARACTERISTICAS,
    ConfiguracionVentanas,
    ConjuntoVentanas,
    _conjunto,
    _instantes,
    _ms,
)

_OCUPADO = CARACTERISTICAS.index("ocupado")


@dataclass(frozen=True)
class ConfiguracionEstado:
    paso_s: float = 5.0             # cada cuánto se consulta el modelo
    lecturas_ventana: int = 40      # N: ~10 min de historia
    horizonte_s: float = 30.0       # H: cuánto se anticipa
    peso_cambios: float = 8.0       # peso de las muestras en las que el estado cambia
    semilla: int = 2026
    oculto: int = 32
    epocas: int = 10
    tamano_lote: int = 512
    tasa_aprendizaje: float = 1e-3
    paciencia: int = 3              # épocas sin mejorar en validación antes de parar


@dataclass(frozen=True)
class CambioEstado:
    hora: datetime
    anterior: EstadoOcupacion
    nuevo: EstadoOcupacion

    @property
    def es_llegada(self) -> bool:
        """Llega un tren: la vía pasa de libre a ocupada."""
        return self.nuevo is EstadoOcupacion.OCUPADO


def cambios_de_estado(mediciones: list[MedicionElectrica]) -> list[CambioEstado]:
    """Cada lectura cuyo estado es distinto del de la lectura anterior."""
    cambios = []
    for anterior, actual in zip(mediciones, mediciones[1:]):
        if actual.hora < anterior.hora:
            raise ValueError(f"Las mediciones deben estar en orden temporal ({actual.hora} < {anterior.hora})")
        if actual.estado is not anterior.estado:
            cambios.append(CambioEstado(actual.hora, anterior.estado, actual.estado))
    return cambios


def construir_muestras_estado(mediciones: list[MedicionElectrica],
                              config: ConfiguracionEstado = ConfiguracionEstado()) -> ConjuntoVentanas:
    """Muestras con etiqueta (S, 1): 1 si la vía estará ocupada en t + H."""
    n = config.lecturas_ventana
    if len(mediciones) < n:
        raise ValueError(f"Hacen falta al menos {n} lecturas y hay {len(mediciones)}")
    cambios_de_estado(mediciones)  # comprueba el orden temporal
    horas = np.array([_ms(x.hora) for x in mediciones], dtype="datetime64[ms]")
    ocupado = np.array([x.estado is EstadoOcupacion.OCUPADO for x in mediciones], dtype=float)
    horizonte = np.timedelta64(int(config.horizonte_s * 1000), "ms")
    ventanas = ConfiguracionVentanas(paso_s=config.paso_s, lecturas_ventana=n, horizonte_s=config.horizonte_s)
    instantes = _instantes(horas, ventanas, hasta=horas[-1] - horizonte)
    if len(instantes) == 0:
        raise ValueError(f"No hay ningún instante con {n} lecturas previas y {config.horizonte_s} s de futuro")
    futuro = np.searchsorted(horas, instantes + horizonte, side="right") - 1
    return _conjunto(mediciones, horas, instantes, ocupado[futuro][:, None], n)


def estado_actual(conjunto: ConjuntoVentanas) -> np.ndarray:
    """1 si la última lectura conocida en t dice "ocupado". Es la predicción "seguirá igual"."""
    return conjunto.lecturas[conjunto.fin, _OCUPADO].astype(np.float32)


class _Red(nn.Module):
    def __init__(self, caracteristicas: int, oculto: int) -> None:
        super().__init__()
        self.gru = nn.GRU(caracteristicas, oculto, batch_first=True)
        self.salida = nn.Linear(oculto + 1, 1)

    def forward(self, ventanas: torch.Tensor, silencio: torch.Tensor) -> torch.Tensor:
        _, memoria = self.gru(ventanas)
        return self.salida(torch.cat([memoria[-1], silencio], dim=1))[:, 0]


class PredictorEstadoGRU:
    def __init__(self, config: ConfiguracionEstado = ConfiguracionEstado()) -> None:
        self.config = config
        self._red: _Red | None = None
        self._norma: dict[str, np.ndarray | float] | None = None

    def entrenar(self, entrenamiento: ConjuntoVentanas, validacion: ConjuntoVentanas) -> list[dict]:
        cambia = estado_actual(entrenamiento) != entrenamiento.etiquetas[:, 0]
        if not cambia.any():
            raise ValueError("El conjunto de entrenamiento no tiene ningún cambio de estado")
        c = self.config
        torch.manual_seed(c.semilla)
        generador = np.random.default_rng(c.semilla)
        self._norma = _normalizacion(entrenamiento)
        red = _Red(entrenamiento.lecturas.shape[1], c.oculto)
        optimizador = torch.optim.Adam(red.parameters(), lr=c.tasa_aprendizaje)

        historial, mejor, mejor_estado, sin_mejorar = [], float("inf"), None, 0
        for epoca in range(1, c.epocas + 1):
            red.train()
            orden = generador.permutation(len(entrenamiento))
            total = 0.0
            for inicio in range(0, len(orden), c.tamano_lote):
                indices = orden[inicio: inicio + c.tamano_lote]
                optimizador.zero_grad()
                valor = self._perdida(red, entrenamiento, indices)
                valor.backward()
                optimizador.step()
                total += valor.item() * len(indices)
            red.eval()
            with torch.no_grad():
                perdida_validacion = float(self._perdida(red, validacion, np.arange(len(validacion))))
            historial.append({"epoca": epoca, "perdida_entrenamiento": total / len(entrenamiento),
                              "perdida_validacion": perdida_validacion})
            if perdida_validacion < mejor:
                mejor, sin_mejorar = perdida_validacion, 0
                mejor_estado = {k: v.clone() for k, v in red.state_dict().items()}
            else:
                sin_mejorar += 1
                if sin_mejorar >= c.paciencia:
                    break
        red.load_state_dict(mejor_estado)
        self._red = red
        return historial

    def predecir(self, conjunto: ConjuntoVentanas) -> np.ndarray:
        """Probabilidad de que la vía esté ocupada en t + H, una por muestra."""
        if self._red is None:
            raise RuntimeError("Hay que entrenar el modelo antes de predecir")
        self._red.eval()
        salidas = []
        with torch.no_grad():
            for inicio in range(0, len(conjunto), 4096):
                indices = np.arange(inicio, min(inicio + 4096, len(conjunto)))
                salidas.append(torch.sigmoid(self._red(*self._lote(conjunto, indices))))
        return torch.cat(salidas).numpy() if salidas else np.zeros(0, dtype=np.float32)

    def guardar(self, ruta: Path | str) -> None:
        if self._red is None:
            raise RuntimeError("Hay que entrenar el modelo antes de guardarlo")
        torch.save({"configuracion": asdict(self.config), "caracteristicas": int(self._red.gru.input_size),
                    "pesos": self._red.state_dict(),
                    "norma": {k: torch.as_tensor(v) for k, v in self._norma.items()}}, ruta)

    @classmethod
    def cargar(cls, ruta: Path | str) -> "PredictorEstadoGRU":
        datos = torch.load(ruta, weights_only=True)
        modelo = cls(ConfiguracionEstado(**datos["configuracion"]))
        red = _Red(datos["caracteristicas"], modelo.config.oculto)
        red.load_state_dict(datos["pesos"])
        modelo._red = red
        modelo._norma = {k: v.numpy() if v.ndim else float(v) for k, v in datos["norma"].items()}
        return modelo

    def _lote(self, conjunto: ConjuntoVentanas, indices: np.ndarray) -> tuple[torch.Tensor, torch.Tensor]:
        n = self._norma
        ventanas = (conjunto.ventanas(indices) - n["media"]) / n["desviacion"]
        silencio = (np.log1p(conjunto.silencio_s[indices]) - n["media_silencio"]) / n["desviacion_silencio"]
        return (torch.from_numpy(ventanas.astype(np.float32)),
                torch.from_numpy(silencio.astype(np.float32))[:, None])

    def _perdida(self, red: _Red, conjunto: ConjuntoVentanas, indices: np.ndarray) -> torch.Tensor:
        objetivo = conjunto.etiquetas[indices, 0]
        peso = np.where(estado_actual(conjunto)[indices] != objetivo, self.config.peso_cambios, 1.0)
        logits = red(*self._lote(conjunto, indices))
        return nn.functional.binary_cross_entropy_with_logits(
            logits, torch.from_numpy(objetivo.astype(np.float32)), weight=torch.from_numpy(peso.astype(np.float32)))


def _normalizacion(conjunto: ConjuntoVentanas) -> dict[str, np.ndarray | float]:
    """Media y desviación calculadas SOLO con entrenamiento."""
    usadas = conjunto.lecturas[: conjunto.fin.max() + 1]
    desviacion = usadas.std(axis=0)
    silencio = np.log1p(conjunto.silencio_s)
    return {"media": usadas.mean(axis=0), "desviacion": np.where(desviacion > 0, desviacion, 1.0),
            "media_silencio": float(silencio.mean()), "desviacion_silencio": float(silencio.std()) or 1.0}


def anticipacion_de_cambios(cambios: list[CambioEstado], instantes: np.ndarray, prediccion: np.ndarray,
                            horizonte_s: float) -> list[dict]:
    """Por cada cambio en T: ¿alguna consulta anterior ya predijo el estado nuevo?

    Cuentan las consultas t con T - H <= t < T y posteriores al cambio anterior:
    antes de él, la vía estaba en otro estado y acertar sería casualidad.
    `prediccion` es 1 (ocupada en t + H) o 0 (libre) por consulta.
    """
    horizonte = np.timedelta64(int(horizonte_s * 1000), "ms")
    filas, anterior = [], None
    for cambio in cambios:
        t = _ms(cambio.hora)
        desde = t - horizonte if anterior is None else max(t - horizonte, anterior)
        acierto = (instantes >= desde) & (instantes < t) & (prediccion == (1 if cambio.es_llegada else 0))
        adelanto = float((t - instantes[acierto].min()) / np.timedelta64(1, "s")) if acierto.any() else 0.0
        filas.append({"hora": cambio.hora.isoformat(), "tipo": "llegada" if cambio.es_llegada else "salida",
                      "anticipado": bool(acierto.any()), "adelanto_s": adelanto})
        anterior = t
    return filas
