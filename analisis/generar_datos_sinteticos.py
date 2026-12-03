"""Genera datos/TTC_4_sintetico.csv y su manifiesto a partir de TTC_4.csv (D14).

Uso:  .venv\\Scripts\\python -m analisis.generar_datos_sinteticos
"""

from pathlib import Path

from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV
from sistema_ferroviario.infraestructura.ml.etiquetado import etiquetar_bloqueos, etiquetar_saltos
from sistema_ferroviario.infraestructura.ml.generador_sintetico import (
    ConfiguracionSintetica,
    generar_dataset_sintetico,
)

RAIZ = Path(__file__).resolve().parents[1]
ORIGINAL = RAIZ / "TTC_4.csv"
SALIDA = RAIZ / "datos" / "TTC_4_sintetico.csv"
MANIFIESTO = RAIZ / "datos" / "TTC_4_sintetico_manifiesto.json"


def main() -> None:
    SALIDA.parent.mkdir(exist_ok=True)
    m = generar_dataset_sintetico(ORIGINAL, SALIDA, MANIFIESTO, ConfiguracionSintetica())
    t = m["totales"]
    print(f"Corte 80/20: {m['corte_entrenamiento_prueba']}  (semilla {m['semilla']})")
    print(f"Episodios reales válidos: {m['episodios_reales_validos']}")
    print(f"Bloqueos sintéticos:  {t['bloqueos']}")
    print(f"Episodios trasplantados: {t['episodios']}  -> saltos {t['saltos_en_episodios']}")
    print(f"Líneas borradas: {t['lineas_borradas']}  ({t['mediciones_borradas']} mediciones)")
    print(f"Líneas insertadas (copias): {t['lineas_insertadas']}  ({t['mediciones_insertadas']} mediciones)")
    duraciones = [b["duracion_s"] for b in m["bloqueos"]]
    print(f"Duración bloqueos: {min(duraciones)}-{max(duraciones)} s")
    print(f"Origen de cada episodio: {[(e['parte'][0], e['episodio_origen']) for e in m['episodios']]}")

    mediciones = AdaptadorLecturaCSV().leer_mediciones(str(SALIDA))
    print(f"\nComprobación con el etiquetado: {len(mediciones)} mediciones, "
          f"{len(etiquetar_bloqueos(mediciones))} bloqueos, {len(etiquetar_saltos(mediciones))} saltos")


if __name__ == "__main__":
    main()
