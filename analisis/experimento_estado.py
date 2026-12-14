"""Experimento: predecir el estado de la vía (libre / ocupada) dentro de 30 s.

1. Lee el CSV REAL (TTC_4.csv): los cambios de estado no se tocan.
2. Una consulta cada 5 s: últimas 40 lecturas -> ¿ocupada en t + 30 s?
3. Reparto temporal. El corte 80/20 del modelo de incidencias (24/04) deja la
   prueba sin ningún tren, así que aquí se corta por trenes:
   - entrenamiento: hasta el 11/04 (11 trenes);
   - validación: 11/04 y 12/04 (3 trenes), para la parada temprana;
   - prueba: desde el 13/04 (3 trenes y el episodio del 22/04).
4. Compara la GRU con "seguirá igual" (repetir el estado actual).
5. Guarda resultados/estado.json y modelos/gru_estado.pt.

Uso:  .venv\\Scripts\\python -m analisis.experimento_estado
"""

import json
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV
from sistema_ferroviario.infraestructura.ml.estado import (
    ConfiguracionEstado,
    PredictorEstadoGRU,
    anticipacion_de_cambios,
    cambios_de_estado,
    construir_muestras_estado,
    estado_actual,
)

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "TTC_4.csv"
SALIDA = RAIZ / "resultados" / "estado.json"
MODELO = RAIZ / "modelos" / "gru_estado.pt"
INICIO_VALIDACION = datetime(2025, 4, 11, tzinfo=timezone.utc)
INICIO_PRUEBA = datetime(2025, 4, 13, tzinfo=timezone.utc)
UMBRAL = 0.5


def _a64(hora: datetime) -> np.datetime64:
    return np.datetime64(hora.replace(tzinfo=None), "ms")


def repartir(conjunto):
    validacion, prueba = _a64(INICIO_VALIDACION), _a64(INICIO_PRUEBA)
    t = conjunto.instantes
    return (conjunto.subconjunto(t < validacion),
            conjunto.subconjunto((t >= validacion) & (t < prueba)),
            conjunto.subconjunto(t >= prueba))


def resumen_parte(conjunto, cambios, prediccion: np.ndarray, horizonte_s: float) -> dict:
    real = conjunto.etiquetas[:, 0]
    igual = estado_actual(conjunto)
    por_cambio = anticipacion_de_cambios(cambios, conjunto.instantes, prediccion, horizonte_s)
    salidas = [c for c in por_cambio if c["tipo"] == "salida"]
    llegadas = [c for c in por_cambio if c["tipo"] == "llegada"]
    return {
        "consultas": int(len(conjunto)),
        "consultas_ocupada": int(real.sum()),
        "gru": {"aciertos_pct": round(100 * float((prediccion == real).mean()), 3),
                "errores": int((prediccion != real).sum())},
        "seguira_igual": {"aciertos_pct": round(100 * float((igual == real).mean()), 3),
                          "errores": int((igual != real).sum())},
        "llegadas": len(llegadas), "llegadas_anticipadas": sum(c["anticipado"] for c in llegadas),
        "salidas": len(salidas), "salidas_anticipadas": sum(c["anticipado"] for c in salidas),
        "cambios": por_cambio,
    }


def main() -> None:
    config = ConfiguracionEstado()
    mediciones = AdaptadorLecturaCSV().leer_mediciones(str(DATOS))
    cambios = cambios_de_estado(mediciones)
    conjunto = construir_muestras_estado(mediciones, config)
    partes = dict(zip(("entrenamiento", "validacion", "prueba"), repartir(conjunto)))
    limites = {"entrenamiento": (None, INICIO_VALIDACION), "validacion": (INICIO_VALIDACION, INICIO_PRUEBA),
               "prueba": (INICIO_PRUEBA, None)}

    modelo = PredictorEstadoGRU(config)
    inicio = time.perf_counter()
    historial = modelo.entrenar(partes["entrenamiento"], partes["validacion"])
    segundos = time.perf_counter() - inicio

    resultados = {"configuracion": asdict(config), "umbral": UMBRAL, "datos": DATOS.name,
                  "cambios_totales": len(cambios),
                  "inicio_validacion": INICIO_VALIDACION.isoformat(), "inicio_prueba": INICIO_PRUEBA.isoformat(),
                  "segundos_entrenamiento": round(segundos, 1), "historial": historial, "partes": {}}
    for nombre, parte in partes.items():
        desde, hasta = limites[nombre]
        suyos = [c for c in cambios if (desde is None or c.hora >= desde) and (hasta is None or c.hora < hasta)]
        prediccion = (modelo.predecir(parte) >= UMBRAL).astype(np.float32)
        resultados["partes"][nombre] = resumen_parte(parte, suyos, prediccion, config.horizonte_s)
        r = resultados["partes"][nombre]
        print(f"{nombre:>13}: consultas={r['consultas']} GRU={r['gru']} igual={r['seguira_igual']} "
              f"salidas {r['salidas_anticipadas']}/{r['salidas']} llegadas {r['llegadas_anticipadas']}/{r['llegadas']}")

    MODELO.parent.mkdir(exist_ok=True)
    modelo.guardar(MODELO)
    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(json.dumps(resultados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Guardado en {SALIDA.relative_to(RAIZ)} y {MODELO.relative_to(RAIZ)} ({segundos:.0f} s)")


if __name__ == "__main__":
    main()
