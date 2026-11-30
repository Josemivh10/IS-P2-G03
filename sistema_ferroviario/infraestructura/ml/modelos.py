"""Modelos de predicción de incidencias (bloque 3, decisión D17).

- ClasificadorGRU (modelo principal): una red recurrente GRU lee las N
  últimas lecturas EN ORDEN y resume lo que importa en su memoria.
  * Salto: capa lineal sobre la memoria + el silencio desde la última lectura.
  * Bloqueo: capa lineal SOLO sobre el silencio.
- ClasificadorLogistico (línea base): una regresión logística por clase.
  * Salto: ventana aplanada (N*F columnas + silencio). No sabe qué columna va
    antes que otra: el tiempo solo entra por cómo se construyen las columnas.
  * Bloqueo: solo el silencio.
  La regularización (C) se elige en validación.

Por qué el bloqueo usa solo el silencio (sección 11.3): un bloqueo es una
caída de la comunicación y lo único que lo anuncia es el tiempo sin datos.
Con 30 bloqueos de entrenamiento, cualquier otra entrada (voltajes, historial
de intervalos) se memoriza y no generaliza: PR-AUC en prueba 0,244 solo con el
silencio, 0,042 con 4 intervalos previos y 0,002 con la ventana completa.

Los dos compensan el desbalance de clases (pocas incidencias) dando más peso
a los positivos.
"""

from dataclasses import asdict, dataclass

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.preprocessing import StandardScaler
from torch import nn

from sistema_ferroviario.infraestructura.ml.ventanas import CLASES, ConjuntoVentanas


@dataclass(frozen=True)
class ConfiguracionEntrenamiento:
    semilla: int = 2026
    oculto: int = 32
    epocas: int = 30
    tamano_lote: int = 512
    tasa_aprendizaje: float = 1e-3
    paciencia: int = 5           # épocas sin mejorar en validación antes de parar


def _comprobar_positivos(etiquetas: np.ndarray) -> None:
    for k, clase in enumerate(CLASES):
        if etiquetas[:, k].sum() == 0:
            raise ValueError(f"El conjunto de entrenamiento no tiene ningún positivo de {clase}")


class _Normalizador:
    """Media y desviación de cada característica, calculadas SOLO con entrenamiento."""

    def __init__(self, conjunto: ConjuntoVentanas) -> None:
        usadas = conjunto.lecturas[: conjunto.fin.max() + 1]
        self.media = usadas.mean(axis=0)
        self.desviacion = np.where(usadas.std(axis=0) > 0, usadas.std(axis=0), 1.0)
        silencio = np.log1p(conjunto.silencio_s)
        self.media_silencio = float(silencio.mean())
        self.desviacion_silencio = float(silencio.std()) or 1.0

    def lote(self, conjunto: ConjuntoVentanas, indices: np.ndarray) -> tuple[torch.Tensor, torch.Tensor]:
        ventanas = (conjunto.ventanas(indices) - self.media) / self.desviacion
        silencio = (np.log1p(conjunto.silencio_s[indices]) - self.media_silencio) / self.desviacion_silencio
        return (torch.from_numpy(ventanas.astype(np.float32)),
                torch.from_numpy(silencio.astype(np.float32))[:, None])


class _RedGRU(nn.Module):
    def __init__(self, caracteristicas: int, oculto: int, clases: int) -> None:
        super().__init__()
        if clases != 2:
            raise ValueError(f"La red está diseñada para 2 clases (salto, bloqueo), no {clases}")
        self.gru = nn.GRU(caracteristicas, oculto, batch_first=True)
        self.salida_salto = nn.Linear(oculto + 1, 1)
        self.salida_bloqueo = nn.Linear(1, 1)

    def forward(self, ventanas: torch.Tensor, silencio: torch.Tensor) -> torch.Tensor:
        _, memoria = self.gru(ventanas)          # memoria tras leer la última lectura
        salto = self.salida_salto(torch.cat([memoria[-1], silencio], dim=1))
        return torch.cat([salto, self.salida_bloqueo(silencio)], dim=1)


class ClasificadorGRU:
    def __init__(self, config: ConfiguracionEntrenamiento = ConfiguracionEntrenamiento()) -> None:
        self.config = config
        self._red: _RedGRU | None = None
        self._normalizador: _Normalizador | None = None

    def entrenar(self, entrenamiento: ConjuntoVentanas, validacion: ConjuntoVentanas) -> list[dict]:
        _comprobar_positivos(entrenamiento.etiquetas)
        c = self.config
        torch.manual_seed(c.semilla)
        generador = np.random.default_rng(c.semilla)
        self._normalizador = _Normalizador(entrenamiento)
        red = _RedGRU(entrenamiento.lecturas.shape[1], c.oculto, len(CLASES))
        positivos = entrenamiento.etiquetas.sum(axis=0)
        peso = torch.tensor((len(entrenamiento) - positivos) / positivos, dtype=torch.float32)
        perdida = nn.BCEWithLogitsLoss(pos_weight=peso)
        optimizador = torch.optim.Adam(red.parameters(), lr=c.tasa_aprendizaje)

        historial, mejor, mejor_estado, sin_mejorar = [], float("inf"), None, 0
        for epoca in range(1, c.epocas + 1):
            red.train()
            orden = generador.permutation(len(entrenamiento))
            total = 0.0
            for inicio in range(0, len(orden), c.tamano_lote):
                indices = orden[inicio: inicio + c.tamano_lote]
                ventanas, silencio = self._normalizador.lote(entrenamiento, indices)
                objetivo = torch.from_numpy(entrenamiento.etiquetas[indices])
                optimizador.zero_grad()
                valor = perdida(red(ventanas, silencio), objetivo)
                valor.backward()
                optimizador.step()
                total += valor.item() * len(indices)
            perdida_validacion = self._perdida(red, perdida, validacion)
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
        if self._red is None:
            raise RuntimeError("Hay que entrenar el modelo antes de predecir")
        if len(conjunto) == 0:
            return np.zeros((0, len(CLASES)), dtype=np.float32)
        return torch.sigmoid(self._logits(self._red, conjunto)).numpy()

    def exportar(self) -> dict:
        """Todo lo necesario para predecir: configuración, pesos y normalizador."""
        if self._red is None:
            raise RuntimeError("Hay que entrenar el modelo antes de exportarlo")
        n = self._normalizador
        return {
            "configuracion": asdict(self.config),
            "caracteristicas": int(self._red.gru.input_size),
            "pesos": self._red.state_dict(),
            "normalizador": {"media": torch.from_numpy(n.media), "desviacion": torch.from_numpy(n.desviacion),
                             "media_silencio": n.media_silencio, "desviacion_silencio": n.desviacion_silencio},
        }

    @classmethod
    def importar(cls, datos: dict) -> "ClasificadorGRU":
        modelo = cls(ConfiguracionEntrenamiento(**datos["configuracion"]))
        red = _RedGRU(datos["caracteristicas"], modelo.config.oculto, len(CLASES))
        red.load_state_dict(datos["pesos"])
        normalizador = _Normalizador.__new__(_Normalizador)
        n = datos["normalizador"]
        normalizador.media, normalizador.desviacion = n["media"].numpy(), n["desviacion"].numpy()
        normalizador.media_silencio, normalizador.desviacion_silencio = n["media_silencio"], n["desviacion_silencio"]
        modelo._red, modelo._normalizador = red, normalizador
        return modelo

    def _logits(self, red: _RedGRU, conjunto: ConjuntoVentanas) -> torch.Tensor:
        red.eval()
        salidas = []
        with torch.no_grad():
            for inicio in range(0, len(conjunto), 4096):
                indices = np.arange(inicio, min(inicio + 4096, len(conjunto)))
                salidas.append(red(*self._normalizador.lote(conjunto, indices)))
        return torch.cat(salidas)

    def _perdida(self, red, perdida, conjunto: ConjuntoVentanas) -> float:
        return float(perdida(self._logits(red, conjunto), torch.from_numpy(conjunto.etiquetas)))


class ClasificadorLogistico:
    def __init__(self, semilla: int = 2026, valores_c: tuple[float, ...] = (1.0, 0.1, 0.01, 0.001)) -> None:
        self.semilla = semilla
        self.valores_c = valores_c
        self.c_elegido: dict[str, float] = {}
        self._escaladores: list[StandardScaler] = []
        self._modelos: list[LogisticRegression] = []

    @staticmethod
    def _entrada(conjunto: ConjuntoVentanas, clase: int) -> np.ndarray:
        if CLASES[clase] == "BLOQUEO_PROLONGADO":
            return np.log1p(conjunto.silencio_s)[:, None]
        return conjunto.matriz_plana()

    def entrenar(self, entrenamiento: ConjuntoVentanas, validacion: ConjuntoVentanas | None = None) -> None:
        """Con validación, elige el C con mejor PR-AUC; sin ella (o sin positivos), usa el primero."""
        _comprobar_positivos(entrenamiento.etiquetas)
        self._escaladores, self._modelos, self.c_elegido = [], [], {}
        for k, clase in enumerate(CLASES):
            escalador = StandardScaler().fit(self._entrada(entrenamiento, k))
            x = escalador.transform(self._entrada(entrenamiento, k))
            candidatos = [
                (c, LogisticRegression(class_weight="balanced", C=c, max_iter=2000, random_state=self.semilla)
                 .fit(x, entrenamiento.etiquetas[:, k]))
                for c in self.valores_c]
            elegido = candidatos[0]
            if validacion is not None and validacion.etiquetas[:, k].any():
                xv = escalador.transform(self._entrada(validacion, k))
                elegido = max(candidatos, key=lambda cm: average_precision_score(
                    validacion.etiquetas[:, k], cm[1].predict_proba(xv)[:, 1]))
            self.c_elegido[clase] = elegido[0]
            self._escaladores.append(escalador)
            self._modelos.append(elegido[1])

    def predecir(self, conjunto: ConjuntoVentanas) -> np.ndarray:
        if not self._modelos:
            raise RuntimeError("Hay que entrenar el modelo antes de predecir")
        return np.column_stack([
            modelo.predict_proba(escalador.transform(self._entrada(conjunto, k)))[:, 1]
            for k, (escalador, modelo) in enumerate(zip(self._escaladores, self._modelos))])
