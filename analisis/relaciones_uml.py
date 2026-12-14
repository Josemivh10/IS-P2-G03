"""Compare the relationships of the class diagram of P1 and P2 (section 4).

- P1: UML/P1/arquitectura_grupo3_P1.puml (copy of commit e5803c9 of the P1 repo)
- P2: UML/arquitectura_grupo3.puml (current design, checked against the code)

Prints, for the report, the relationships that are new, removed or changed
(same two classes, different kind of relationship or different meaning).

Usage:  .venv\\Scripts\\python -m analisis.relaciones_uml
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
P1 = RAIZ / "UML" / "P1" / "arquitectura_grupo3_P1.puml"
P2 = RAIZ / "UML" / "arquitectura_grupo3.puml"

_FLECHA = r"(?P<flecha>[<*o]?\|?[-.]+(?:(?:up|down|left|right)[-.]+)?\|?[>*o]?)"
_RELACION = re.compile(
    r'^\s*(?P<a>\w+)\s*(?:"(?P<ma>[^"]*)"\s*)?' + _FLECHA + r'\s*(?:"(?P<mb>[^"]*)"\s*)?(?P<b>\w+)\s*(?::\s*(?P<texto>.*))?$')


def _tipo(flecha: str) -> tuple[str, bool]:
    """(kind, reversed). `reversed` is True when the arrow points from right to left."""
    limpia = re.sub(r"up|down|left|right", "", flecha)
    if "|>" in limpia or "<|" in limpia:
        return ("realización" if "." in limpia else "herencia"), limpia.startswith("<|")
    if "*" in limpia:
        return "composición", limpia.endswith("*")
    if limpia.startswith("o") or limpia.endswith("o"):
        return "agregación", limpia.endswith("o")
    if "." in limpia:
        return "dependencia", limpia.startswith("<")
    return "asociación", limpia.startswith("<")


def relaciones(ruta: Path) -> dict[tuple[str, str], tuple[str, str]]:
    """{(from, to): (kind, label)} of the DiagramaClases block, without hidden layout arrows."""
    texto = ruta.read_text(encoding="utf-8")
    inicio = texto.index("@startuml DiagramaClases")
    bloque = texto[inicio: texto.index("@enduml", inicio)]
    clases = set(re.findall(r"^\s*(?:abstract\s+)?(?:class|interface|enum|actor)\s+(\w+)", bloque, re.M))
    resultado = {}
    for linea in bloque.splitlines():
        if "hidden" in linea:
            continue
        m = _RELACION.match(linea)
        if not m or m["a"] not in clases or m["b"] not in clases:
            continue
        tipo, al_reves = _tipo(m["flecha"])
        a, b = (m["b"], m["a"]) if al_reves else (m["a"], m["b"])
        etiqueta = (m["texto"] or "").replace("\\n", " ").strip()
        resultado[(a, b)] = (tipo, etiqueta)
    if not resultado:
        raise ValueError(f"No relationship found in {ruta}")
    return resultado


def comparar(antes: dict, despues: dict) -> dict[str, list]:
    return {
        "eliminadas": sorted((k, antes[k]) for k in antes.keys() - despues.keys()),
        "nuevas": sorted((k, despues[k]) for k in despues.keys() - antes.keys()),
        "cambiadas": sorted((k, antes[k], despues[k]) for k in antes.keys() & despues.keys()
                            if antes[k] != despues[k]),
        "iguales": sorted(k for k in antes.keys() & despues.keys() if antes[k] == despues[k]),
    }


def main() -> None:
    antes, despues = relaciones(P1), relaciones(P2)
    cambios = comparar(antes, despues)
    print(f"P1: {len(antes)} relaciones; P2: {len(despues)}")
    print({k: len(v) for k, v in cambios.items()})
    for (a, b), (tipo, texto) in cambios["eliminadas"]:
        print(f"ELIMINADA | {a} -> {b} | {tipo} | {texto}")
    for (a, b), antes_, despues_ in cambios["cambiadas"]:
        print(f"CAMBIADA  | {a} -> {b} | {antes_[0]} ({antes_[1]}) -> {despues_[0]} ({despues_[1]})")
    for (a, b), (tipo, texto) in cambios["nuevas"]:
        print(f"NUEVA     | {a} -> {b} | {tipo} | {texto}")


if __name__ == "__main__":
    main()
