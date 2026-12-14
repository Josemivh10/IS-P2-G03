"""Graphs of the state prediction (free / occupied) for the report (section 8.6).

Every number comes from what was actually run:
- TTC_4.csv                 the real data (state changes are not modified)
- modelos/gru_estado.pt     written by analisis.experimento_estado
- resultados/estado.json    written by analisis.experimento_estado

Graphs (written to docs/graficas/):
5. estado_real_y_predicho.png   real state and predicted state around each test train
6. cambios_anticipados.png      test state changes, one by one: did the GRU anticipate them?

Usage:  .venv\\Scripts\\python -m analisis.graficas_estado
"""

import json
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import matplotlib
import matplotlib.dates
import matplotlib.pyplot as plt
import numpy as np

from sistema_ferroviario.dominio.medicion import EstadoOcupacion
from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV
from sistema_ferroviario.infraestructura.ml.estado import (
    PredictorEstadoGRU,
    cambios_de_estado,
    construir_muestras_estado,
)

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "TTC_4.csv"
MODELO = RAIZ / "modelos" / "gru_estado.pt"
RESULTADOS = RAIZ / "resultados" / "estado.json"
SALIDA = RAIZ / "docs" / "graficas"

AZUL, GRIS, VERDE, NEGRO = "#2563eb", "#9ca3af", "#16a34a", "#111827"
PASO_GRAFICA_S = 2.0                      # 30 marks per minute in the graph
MARGEN = np.timedelta64(90, "s")          # time shown before the arrival and after the departure
EPISODIO_22_04 = "2025-04-22"             # irregular episode (27 changes in 30 min, same day as the real blocks)


def _a64(hora: datetime) -> np.datetime64:
    return np.datetime64(hora.replace(tzinfo=None), "ms")


def _escalon(horas: np.ndarray, valores: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Value of the last point with time <= x (state holds until the next reading)."""
    return valores[np.searchsorted(horas, x, side="right") - 1]


def trenes_de_prueba(resultados: dict, cambios) -> list[tuple[np.datetime64, np.datetime64]]:
    """(arrival, departure) of each normal train of the test part (the 22/04 episode goes apart)."""
    inicio = datetime.fromisoformat(resultados["inicio_prueba"])
    normales = [c for c in cambios if c.hora >= inicio and not c.hora.isoformat().startswith(EPISODIO_22_04)]
    return [(_a64(a.hora), _a64(s.hora)) for a, s in zip(normales[::2], normales[1::2])
            if a.es_llegada and not s.es_llegada]


def _desfases(x_pred: np.ndarray, pred: np.ndarray, llegada: np.datetime64,
              salida: np.datetime64) -> tuple[float, float]:
    """Seconds the blue line rises after the arrival, and falls before the departure."""
    sube = x_pred[(x_pred >= llegada) & (pred == 1)]
    if len(sube) == 0:
        raise RuntimeError(f"The GRU never predicts the train that arrives at {llegada}")
    baja = x_pred[(x_pred > sube[0]) & (pred == 0)]
    if len(baja) == 0:
        raise RuntimeError(f"The GRU never predicts the departure at {salida}")
    segundos = np.timedelta64(1, "s")
    return float((sube[0] - llegada) / segundos), float((salida - baja[0]) / segundos)


def estado_real_y_predicho(resultados: dict):
    """Graph 5: one panel per test train. Black: real state. Blue dashed: state the GRU predicted 30 s before."""
    mediciones = AdaptadorLecturaCSV().leer_mediciones(str(DATOS))
    modelo = PredictorEstadoGRU.cargar(MODELO)
    horizonte = np.timedelta64(int(modelo.config.horizonte_s * 1000), "ms")
    conjunto = construir_muestras_estado(mediciones, replace(modelo.config, paso_s=PASO_GRAFICA_S))
    horas = np.array([_a64(m.hora) for m in mediciones])
    ocupado = np.array([m.estado is EstadoOcupacion.OCUPADO for m in mediciones], dtype=float)
    trenes = trenes_de_prueba(resultados, cambios_de_estado(mediciones))
    if not trenes:
        raise RuntimeError("No normal train in the test part: check resultados/estado.json")

    fig, ejes = plt.subplots(len(trenes), 1, figsize=(11, 2.6 * len(trenes) + 0.8), squeeze=False)
    for n, (ax, (llegada, salida)) in enumerate(zip(ejes[:, 0], trenes)):
        ini, fin = llegada - MARGEN, salida + MARGEN
        consultas = (conjunto.instantes >= ini - horizonte) & (conjunto.instantes <= fin - horizonte)
        prob = modelo.predecir(conjunto.subconjunto(consultas))
        x_pred = (conjunto.instantes[consultas] + horizonte)
        pred = (prob >= 0.5).astype(float)
        x = np.arange(ini, fin, np.timedelta64(int(PASO_GRAFICA_S * 1000), "ms"))
        real = _escalon(horas, ocupado, x)
        ax.step(x.astype(datetime), real, where="post", color=NEGRO, lw=2.5, label="Estado real")
        ax.step(x_pred.astype(datetime), pred, where="post", color=AZUL, lw=2, ls="--",
                label="Estado que predijo la GRU 30 s antes")
        lecturas = horas[(horas >= ini) & (horas <= fin)]
        ax.plot(lecturas.astype(datetime), _escalon(horas, ocupado, lecturas), "o", color=GRIS, ms=4,
                label="Lectura del sensor")
        retraso, adelanto = _desfases(x_pred, pred, llegada, salida)
        dia = llegada.astype(datetime).strftime("%d/%m/%Y")
        ax.set_title(f"Tren del {dia}: la llegada se ve {retraso:.0f} s tarde (nada la anuncia); "
                     f"la salida se predice {adelanto:.0f} s antes",
                     fontsize=10.5, loc="left")
        ax.set_yticks([0, 1], ["Libre", "Ocupada"])
        ax.set_ylim(-0.15, 1.15)
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%H:%M"))
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", alpha=0.3)
        if n == len(trenes) - 1:
            ax.set_xlabel("Hora UTC (en Madrid son 2 horas más). Una consulta al modelo cada 2 s")
    ejes[-1, 0].legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.45), ncol=3)
    fig.suptitle("Estado de la vía: real frente a predicción (trenes de la prueba, datos reales)", fontweight="bold")
    fig.tight_layout()
    return fig


def cambios_anticipados(resultados: dict):
    """Graph 6: test state changes, one by one: did the GRU predict the new state before it happened?"""
    cambios = resultados["partes"]["prueba"]["cambios"]
    grupos = [("Trenes normales", [c for c in cambios if not c["hora"].startswith(EPISODIO_22_04)]),
              ("Episodio irregular\ndel 22/04", [c for c in cambios if c["hora"].startswith(EPISODIO_22_04)])]
    filas = [(f"{g}\n{tipo}s", [c for c in lista if c["tipo"] == tipo])
             for g, lista in grupos for tipo in ("salida", "llegada")]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    for y, (etiqueta, lista) in enumerate(reversed(filas)):
        si = sum(c["anticipado"] for c in lista)
        no = len(lista) - si
        ax.barh(y, si, color=VERDE, label="La predijo antes" if y == 0 else None)
        ax.barh(y, no, left=si, color=GRIS, label="No la predijo antes" if y == 0 else None)
        ax.text(si + no + 0.4, y, f"{si} de {si + no}", va="center", fontsize=11)
    ax.set_yticks(range(len(filas)), [f[0] for f in reversed(filas)], fontsize=9.5)
    ax.set_xticks([])
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.set_xlim(0, 32)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=2)
    ax.set_title("Cambios de estado de la prueba: ¿predijo la GRU el estado nuevo antes de que ocurriera?",
                 fontweight="bold", loc="left", fontsize=11)
    fig.tight_layout()
    return fig


def main() -> None:
    for ruta in (DATOS, MODELO, RESULTADOS):
        if not ruta.is_file():
            raise FileNotFoundError(f"Missing {ruta.relative_to(RAIZ)}. Run analisis.experimento_estado first.")
    matplotlib.use("Agg")
    SALIDA.mkdir(parents=True, exist_ok=True)
    resultados = json.loads(RESULTADOS.read_text(encoding="utf-8"))
    for nombre, fig in (("estado_real_y_predicho", estado_real_y_predicho(resultados)),
                        ("cambios_anticipados", cambios_anticipados(resultados))):
        fig.savefig(SALIDA / f"{nombre}.png", dpi=150)
        plt.close(fig)
    print(f"Graphs saved to {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
