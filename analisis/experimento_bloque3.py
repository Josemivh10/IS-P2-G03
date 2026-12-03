"""Experimento del bloque 3: GRU frente a regresión logística (D13-D17).

1. Lee datos/TTC_4_sintetico.csv (generar antes con analisis.generar_datos_sinteticos).
2. Construye una muestra cada 10 s: últimas 40 lecturas -> ¿incidencia en 120 s?
3. Reparto temporal: 80 % entrenamiento / 20 % prueba (corte del manifiesto).
   Validación = último 15 % del entrenamiento (parada temprana y umbral).
4. Entrena los dos modelos, elige el umbral en validación y evalúa en prueba.
5. Guarda resultados/bloque3.json y la GRU (con sus umbrales) en modelos/gru_incidencias.pt
   para ComponenteMachineLearning (bloque 4).

Uso:  .venv\\Scripts\\python -m analisis.experimento_bloque3
"""

import json
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import numpy as np

from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV
from sistema_ferroviario.infraestructura.ml.componente_ml import ComponenteMachineLearning
from sistema_ferroviario.infraestructura.ml.evaluacion import elegir_umbral, evaluar
from sistema_ferroviario.infraestructura.ml.modelos import (
    ClasificadorGRU,
    ClasificadorLogistico,
    ConfiguracionEntrenamiento,
)
from sistema_ferroviario.infraestructura.ml.ventanas import CLASES, ConfiguracionVentanas, construir_ventanas

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos" / "TTC_4_sintetico.csv"
MANIFIESTO = RAIZ / "datos" / "TTC_4_sintetico_manifiesto.json"
SALIDA = RAIZ / "resultados" / "bloque3.json"
MODELO = RAIZ / "modelos" / "gru_incidencias.pt"
FRACCION_VALIDACION = 0.15


def repartir(conjunto, corte: datetime):
    corte64 = np.datetime64(corte.replace(tzinfo=None), "ms")
    en_entrenamiento = conjunto.instantes < corte64
    limite = int(en_entrenamiento.sum() * (1 - FRACCION_VALIDACION))
    indices = np.arange(len(conjunto))
    return (conjunto.subconjunto(indices < limite),
            conjunto.subconjunto(en_entrenamiento & (indices >= limite)),
            conjunto.subconjunto(~en_entrenamiento))


def main() -> None:
    manifiesto = json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    corte = datetime.fromisoformat(manifiesto["corte_entrenamiento_prueba"])
    config_ventanas = ConfiguracionVentanas()
    config_entrenamiento = ConfiguracionEntrenamiento()

    conjunto = construir_ventanas(AdaptadorLecturaCSV().leer_mediciones(str(DATOS)), config_ventanas)
    partes = dict(zip(("entrenamiento", "validacion", "prueba"), repartir(conjunto, corte)))
    resumen = {nombre: {"muestras": len(p), "desde": str(p.instantes[0]), "hasta": str(p.instantes[-1]),
                        **{c: int(p.etiquetas[:, k].sum()) for k, c in enumerate(CLASES)}}
               for nombre, p in partes.items()}
    for nombre, r in resumen.items():
        print(f"{nombre:>13}: {r}")

    resultados = {"configuracion_ventanas": asdict(config_ventanas),
                  "configuracion_entrenamiento": asdict(config_entrenamiento),
                  "corte": corte.isoformat(), "partes": resumen, "modelos": {}}
    modelos = {"regresion_logistica": ClasificadorLogistico(config_entrenamiento.semilla),
               "gru": ClasificadorGRU(config_entrenamiento)}
    for nombre, modelo in modelos.items():
        inicio = time.perf_counter()
        historial = modelo.entrenar(partes["entrenamiento"], partes["validacion"])
        segundos = time.perf_counter() - inicio
        p_validacion = modelo.predecir(partes["validacion"])
        p_prueba = modelo.predecir(partes["prueba"])
        por_clase = {}
        for k, clase in enumerate(CLASES):
            umbral = elegir_umbral(partes["validacion"].etiquetas[:, k], p_validacion[:, k])
            por_clase[clase] = {
                "validacion": evaluar(partes["validacion"].etiquetas[:, k], p_validacion[:, k], umbral),
                "prueba": evaluar(partes["prueba"].etiquetas[:, k], p_prueba[:, k], umbral),
            }
        resultados["modelos"][nombre] = {"segundos_entrenamiento": round(segundos, 1),
                                         "historial": historial, "clases": por_clase,
                                         "c_elegido": getattr(modelo, "c_elegido", None)}
        print(f"\n== {nombre} ({segundos:.0f} s)")
        for clase, r in por_clase.items():
            m = r["prueba"]
            print(f"  {clase:<20} prueba: P={m['precision']:.3f} R={m['recall']:.3f} F1={m['f1']:.3f} "
                  f"PR-AUC={m['pr_auc'] if m['pr_auc'] is None else round(m['pr_auc'], 3)} "
                  f"umbral={m['umbral']:.3f} matriz={m['matriz']}")

    gru = modelos["gru"]
    umbrales = {c: r["prueba"]["umbral"] for c, r in resultados["modelos"]["gru"]["clases"].items()}
    MODELO.parent.mkdir(exist_ok=True)
    ComponenteMachineLearning(gru, umbrales, config_ventanas).guardar(MODELO)
    print(f"Modelo guardado en {MODELO.relative_to(RAIZ)} con umbrales {umbrales}")

    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(json.dumps(resultados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nGuardado en {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
