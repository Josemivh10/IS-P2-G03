"""Picture of the redesign for the report (section 4): P1 classes removed, kept, changed and added.

The lists come from comparing the class diagram of P1 (repo IS-P1-G03, commit e5803c9, 19 classes)
with the updated diagram UML/arquitectura_grupo3.puml (40 classes). The check in main() fails if a
list here stops matching the .puml file.

Usage:  .venv\\Scripts\\python -m analisis.imagen_rediseno
"""

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

RAIZ = Path(__file__).resolve().parents[1]
PUML = RAIZ / "UML" / "arquitectura_grupo3.puml"
SALIDA = RAIZ / "docs" / "graficas" / "rediseno_clases.png"

ELIMINADAS: list[str] = []
IGUALES = ["EstadoOcupacion", "Suscripcion", "DispositivoVia", "ILectorCSV", "IModuloMachineLearning",
           "AdaptadorLecturaCSV"]
MODIFICADAS = [
    ("MedicionElectrica", "2 receptores, canal y hora como fecha"),
    ("DatosGraficaMinuto", "2 receptores y canal"),
    ("Incidencia", "hora como fecha; autor opcional"),
    ("PrediccionIncidencia", "hora como fecha"),
    ("TipoIncidencia", "convierte texto en tipo"),
    ("ViaFerroviaria", "comprueba 200 o 500 m"),
    ("ServicioAdquisicionDatos", "busca el dispositivo antes de leer"),
    ("ServicioIncidencias", "procesar dos veces no duplica"),
    ("ServicioSuscripciones", "recibe sus dependencias"),
    ("ServicioVisualizacion", "minuto opcional"),
    ("IncidenciasController", "rutas seguras; suscribir solo gestores"),
    ("VisualizacionController", "devuelve JSON"),
    ("ComponenteMachineLearning", "reglas + GRU; guardar y cargar"),
]
ANADIDAS = [
    ("Datos del CSV", ["Canal"]),
    ("Seguridad", ["Rol", "Credencial", "Autenticador"]),
    ("Errores", ["ErrorFormatoCSV", "DispositivoNoEncontrado", "SuscripcionNoEncontrada", "SinMediciones",
                 "RutaNoPermitida"]),
    ("Machine Learning", ["Predictor", "ClasificadorGRU", "ConfiguracionEntrenamiento", "ConfiguracionVentanas",
                          "ConjuntoVentanas", "SaltoEtiquetado", "BloqueoEtiquetado"]),
    ("Solo para entrenar", ["ClasificadorLogistico", "ConfiguracionSintetica"]),
    ("Estado libre / ocupado", ["PredictorEstadoGRU", "ConfiguracionEstado", "CambioEstado"]),
]

COLOR = {"eliminadas": "#fee2e2", "iguales": "#f3f4f6", "modificadas": "#fef3c7", "anadidas": "#dcfce7"}
BORDE = {"eliminadas": "#dc2626", "iguales": "#6b7280", "modificadas": "#d97706", "anadidas": "#16a34a"}


def comprobar_contra_puml() -> None:
    texto = PUML.read_text(encoding="utf-8")
    clases = texto[texto.index("@startuml DiagramaClases"):]
    clases = set(re.findall(r"^\s*(?:class|interface|enum)\s+(\w+)", clases[:clases.index("@enduml")], re.M))
    clases -= {"Usuario", "Gestor"}   # actors, not classes
    nuestras = set(IGUALES) | {c for c, _ in MODIFICADAS} | {c for _, g in ANADIDAS for c in g}
    if clases != nuestras:
        raise ValueError(f"The lists do not match {PUML.name}: only in .puml {sorted(clases - nuestras)}, "
                         f"only here {sorted(nuestras - clases)}")


def _caja(ax, x, y, ancho, alto, clave, texto, nota=None) -> None:
    ax.add_patch(FancyBboxPatch((x, y), ancho, alto, boxstyle="round,pad=0.004,rounding_size=0.008",
                                facecolor=COLOR[clave], edgecolor=BORDE[clave], lw=1.2))
    if nota:
        ax.text(x + 0.008, y + alto * 0.64, texto, fontsize=9.5, fontweight="bold", va="center")
        ax.text(x + 0.008, y + alto * 0.27, nota, fontsize=8, va="center", color="#374151")
    else:
        ax.text(x + 0.008, y + alto / 2, texto, fontsize=9.5, fontweight="bold", va="center")


def dibujar():
    fig, ax = plt.subplots(figsize=(16, 10.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.09, 1)
    ax.axis("off")
    columnas = [("eliminadas", 0.0, 0.15, f"Eliminadas ({len(ELIMINADAS)})"),
                ("iguales", 0.17, 0.17, f"Sin cambios ({len(IGUALES)})"),
                ("modificadas", 0.365, 0.26, f"Modificadas ({len(MODIFICADAS)})"),
                ("anadidas", 0.645, 0.355, f"Añadidas ({sum(len(g) for _, g in ANADIDAS)})")]
    for clave, x, ancho, titulo in columnas:
        ax.text(x + ancho / 2, 0.955, titulo, ha="center", fontsize=14, fontweight="bold", color=BORDE[clave])

    ax.text(0.075, 0.88, "Ninguna:\nse mantienen\ntodas las clases\nde P1", ha="center", va="top", fontsize=10,
            color=BORDE["eliminadas"])
    for i, c in enumerate(IGUALES):
        _caja(ax, 0.17, 0.885 - i * 0.06, 0.17, 0.045, "iguales", c)
    for i, (c, nota) in enumerate(MODIFICADAS):
        _caja(ax, 0.365, 0.885 - i * 0.066, 0.26, 0.055, "modificadas", c, nota)

    y = 0.91
    for grupo, clases in ANADIDAS:
        ax.text(0.645, y, grupo, fontsize=10.5, fontweight="bold", color=BORDE["anadidas"], va="center")
        y -= 0.06
        for j, c in enumerate(clases):
            columna, fila = j % 2, j // 2
            _caja(ax, 0.645 + columna * 0.172, y - fila * 0.05, 0.165, 0.04, "anadidas", c)
        y -= ((len(clases) - 1) // 2) * 0.05 + 0.04

    fig.suptitle("Rediseño: clases de P1 frente a P2", fontsize=17, fontweight="bold", y=0.995)
    total_p1 = len(ELIMINADAS) + len(IGUALES) + len(MODIFICADAS)
    total_p2 = len(IGUALES) + len(MODIFICADAS) + sum(len(g) for _, g in ANADIDAS)
    fig.text(0.5, 0.005, f"P1: {total_p1} clases  →  P2: {total_p2} clases. "
             "Detalle de cada cambio y de las relaciones en las tablas de la sección 4.",
             ha="center", fontsize=11, color="#374151")
    fig.tight_layout(rect=(0, 0.02, 1, 0.97))
    return fig


def main() -> None:
    comprobar_contra_puml()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    fig = dibujar()
    fig.savefig(SALIDA, dpi=150)
    plt.close(fig)
    print(f"Saved {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
