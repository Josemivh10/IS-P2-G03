"""Ventanas temporales y etiquetas de predicción (bloque 3, decisión D16).

El sistema predice en tiempo real. Por eso el modelo se consulta cada
`paso_s` segundos, no solo cuando llega una lectura: así puede ver crecer un
silencio antes de que se convierta en bloqueo.

En cada instante t:
- Entrada: las últimas N lecturas con hora <= t (nunca lecturas futuras) y
  los segundos de silencio desde la última.
- Etiqueta por clase: 1 si la incidencia OCURRE en (t, t + H].
  * SALTO_FRECUENCIA ocurre en la hora de la lectura donde se observa.
  * BLOQUEO_PROLONGADO ocurre cuando el silencio alcanza el umbral
    (última lectura + 90 s). Mientras dura un bloqueo (silencio >= 90 s) no
    hay muestras: el estado ya se conoce y no sería una predicción.
Solo hay muestras mientras se conoce el futuro completo (t + H <= última lectura).
"""

from dataclasses import dataclass, replace

import numpy as np

from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion, MedicionElectrica
from sistema_ferroviario.infraestructura.ml.etiquetado import (
    UMBRAL_BLOQUEO_S,
    etiquetar_bloqueos,
    etiquetar_saltos,
)


@dataclass(frozen=True)
class ConfiguracionVentanas:
    paso_s: float = 10.0            # cada cuánto se consulta el modelo
    lecturas_ventana: int = 40      # N: ~10 min de historia (4 lecturas por minuto)
    horizonte_s: float = 120.0      # H: cuánto se anticipa la predicción


CARACTERISTICAS = ("voltaje_receptor1", "voltaje_receptor2", "canal_b", "ocupado", "log_dt_anterior")
CLASES = ("SALTO_FRECUENCIA", "BLOQUEO_PROLONGADO")
_MS = np.timedelta64(1, "ms")


@dataclass(frozen=True)
class ConjuntoVentanas:
    lecturas: np.ndarray        # (M, F) características de cada lectura
    fin: np.ndarray             # (S,) índice de la última lectura conocida en cada instante
    silencio_s: np.ndarray      # (S,) segundos desde esa lectura
    instantes: np.ndarray       # (S,) datetime64[ms], UTC sin zona
    etiquetas: np.ndarray       # (S, 2) en el orden de CLASES
    lecturas_ventana: int

    def __len__(self) -> int:
        return len(self.fin)

    def ventanas(self, indices: np.ndarray) -> np.ndarray:
        """(B, N, F): las N últimas lecturas de cada muestra, de la más antigua a la más reciente."""
        desplazamientos = np.arange(-self.lecturas_ventana + 1, 1)
        return self.lecturas[self.fin[indices][:, None] + desplazamientos]

    def matriz_plana(self) -> np.ndarray:
        """(S, N*F + 1): ventana aplanada + silencio, para la regresión logística."""
        planas = self.ventanas(np.arange(len(self))).reshape(len(self), -1)
        return np.hstack([planas, self.silencio_s[:, None]]).astype(np.float32)

    def subconjunto(self, mascara: np.ndarray) -> "ConjuntoVentanas":
        return replace(self, fin=self.fin[mascara], silencio_s=self.silencio_s[mascara],
                       instantes=self.instantes[mascara], etiquetas=self.etiquetas[mascara])


def construir_ventanas(mediciones: list[MedicionElectrica],
                       config: ConfiguracionVentanas = ConfiguracionVentanas()) -> ConjuntoVentanas:
    """Muestras con etiqueta para entrenar y evaluar (solo instantes con t + H conocido)."""
    n = config.lecturas_ventana
    if len(mediciones) < n:
        raise ValueError(f"Hacen falta al menos {n} lecturas y hay {len(mediciones)}")
    # Etiquetado primero: también comprueba el orden temporal.
    saltos = np.array(sorted({_ms(s.hora) for s in etiquetar_saltos(mediciones)}), dtype="datetime64[ms]")
    inicios_bloqueo = np.array(
        [_ms(b.desde) + np.timedelta64(int(UMBRAL_BLOQUEO_S * 1000), "ms") for b in etiquetar_bloqueos(mediciones)],
        dtype="datetime64[ms]")
    horas = np.array([_ms(x.hora) for x in mediciones], dtype="datetime64[ms]")
    horizonte = np.timedelta64(int(config.horizonte_s * 1000), "ms")
    instantes = _instantes(horas, config, hasta=horas[-1] - horizonte)
    if len(instantes) == 0:
        raise ValueError(f"No hay ningún instante con {n} lecturas previas y {config.horizonte_s} s de futuro")
    etiquetas = np.stack([_ocurre_en(saltos, instantes, horizonte),
                          _ocurre_en(inicios_bloqueo, instantes, horizonte)], axis=1)
    return _conjunto(mediciones, horas, instantes, etiquetas, n)


def construir_ventanas_prediccion(mediciones: list[MedicionElectrica],
                                  config: ConfiguracionVentanas = ConfiguracionVentanas()) -> ConjuntoVentanas:
    """Muestras sin etiqueta para predecir en tiempo real (bloque 4).

    Llega hasta la hora de la última lectura (el "ahora" del lote), aunque no
    caiga en un múltiplo del paso. Con menos de N lecturas devuelve un conjunto
    vacío: el dispositivo todavía no tiene historia suficiente para predecir.
    """
    n = config.lecturas_ventana
    if len(mediciones) < n:
        vacio = np.array([], dtype="datetime64[ms]")
        return _conjunto(mediciones, vacio, vacio, np.zeros((0, len(CLASES))), n)
    etiquetar_bloqueos(mediciones)  # comprueba el orden temporal
    horas = np.array([_ms(x.hora) for x in mediciones], dtype="datetime64[ms]")
    instantes = _instantes(horas, config, hasta=horas[-1])
    if instantes[-1] != horas[-1]:
        instantes = np.append(instantes, horas[-1])
    return _conjunto(mediciones, horas, instantes, np.zeros((len(instantes), len(CLASES))), n)


def _instantes(horas: np.ndarray, config: ConfiguracionVentanas, hasta: np.datetime64) -> np.ndarray:
    paso = np.timedelta64(int(config.paso_s * 1000), "ms")
    primero = _redondear_arriba(horas[config.lecturas_ventana - 1], paso)
    if hasta < primero:
        return np.array([], dtype="datetime64[ms]")
    return np.arange(primero, hasta + _MS, paso)


def _conjunto(mediciones, horas, instantes, etiquetas, n) -> ConjuntoVentanas:
    lecturas = (_caracteristicas(mediciones, horas) if len(horas)
                else np.zeros((len(mediciones), len(CARACTERISTICAS)), dtype=np.float32))
    if len(instantes) == 0:
        return ConjuntoVentanas(lecturas, np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.float32),
                                instantes, np.zeros((0, len(CLASES)), dtype=np.float32), n)
    fin = np.searchsorted(horas, instantes, side="right") - 1
    silencio = ((instantes - horas[fin]) / np.timedelta64(1, "s")).astype(np.float32)
    # Bloqueo ya empezado: el estado se conoce y no hay nada que predecir.
    vigentes = silencio < UMBRAL_BLOQUEO_S
    return ConjuntoVentanas(lecturas, fin[vigentes], silencio[vigentes], instantes[vigentes],
                            np.asarray(etiquetas, dtype=np.float32)[vigentes], n)


def _ms(hora) -> np.datetime64:
    return np.datetime64(hora.replace(tzinfo=None), "ms")


def _redondear_arriba(hora: np.datetime64, paso: np.timedelta64) -> np.datetime64:
    resto = (hora - np.datetime64(0, "ms")) % paso
    return hora if resto == 0 else hora + (paso - resto)


def _ocurre_en(eventos: np.ndarray, instantes: np.ndarray, horizonte: np.timedelta64) -> np.ndarray:
    """1 si algún evento cae en (t, t + H]."""
    if len(eventos) == 0:
        return np.zeros(len(instantes))
    despues = np.searchsorted(eventos, instantes, side="right")             # primer evento > t
    hasta = np.searchsorted(eventos, instantes + horizonte, side="right")   # eventos <= t + H
    return (hasta > despues).astype(float)


def _caracteristicas(mediciones: list[MedicionElectrica], horas: np.ndarray) -> np.ndarray:
    dt = np.zeros(len(horas))
    dt[1:] = (horas[1:] - horas[:-1]) / np.timedelta64(1, "s")
    return np.column_stack([
        [x.voltaje_receptor1 for x in mediciones],
        [x.voltaje_receptor2 for x in mediciones],
        [x.canal is Canal.B for x in mediciones],
        [x.estado is EstadoOcupacion.OCUPADO for x in mediciones],
        np.log1p(dt),
    ]).astype(np.float32)
