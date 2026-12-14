"""Tests of the P1 vs P2 relationship comparison of the class diagram (section 4)."""

import pytest

from analisis.relaciones_uml import comparar, relaciones

CABECERA = "@startuml DiagramaPaquetes\nA ..> B\n@enduml\n@startuml DiagramaClases\n"
CLASES = "class A\nclass B\nclass C\ninterface I\nenum E {\n X\n}\n"


def puml(tmp_path, cuerpo: str):
    ruta = tmp_path / "d.puml"
    ruta.write_text(CABECERA + CLASES + cuerpo + "\n@enduml\n", encoding="utf-8")
    return ruta


def test_reconoce_cada_tipo_de_relacion(tmp_path):
    ruta = puml(tmp_path, 'A "1" *-- "0..*" B : contiene\nB "1" o-- "0..*" C : asocia\n'
                          'A --> "1" E : clasifica\nA ..> C : usa\nC .up.|> I : implementa\nB --|> I')
    assert relaciones(ruta) == {("A", "B"): ("composición", "contiene"), ("B", "C"): ("agregación", "asocia"),
                                ("A", "E"): ("asociación", "clasifica"), ("A", "C"): ("dependencia", "usa"),
                                ("C", "I"): ("realización", "implementa"), ("B", "I"): ("herencia", "")}


def test_flecha_al_reves_se_normaliza(tmp_path):
    assert relaciones(puml(tmp_path, "I <|.. C"))[("C", "I")][0] == "realización"


def test_ignora_flechas_ocultas_y_el_diagrama_de_paquetes(tmp_path):
    rel = relaciones(puml(tmp_path, "A -[hidden]down-> B\nA ..> C : usa"))
    assert list(rel) == [("A", "C")]


def test_sin_relaciones_lanza_error(tmp_path):
    with pytest.raises(ValueError, match="No relationship"):
        relaciones(puml(tmp_path, ""))


def test_comparar_detecta_nuevas_eliminadas_y_cambiadas():
    antes = {("A", "B"): ("dependencia", "crea"), ("A", "C"): ("asociación", ""), ("B", "C"): ("dependencia", "")}
    despues = {("A", "B"): ("dependencia", "asocia"), ("A", "C"): ("asociación", ""), ("C", "B"): ("dependencia", "")}
    cambios = comparar(antes, despues)
    assert [k for k, _ in cambios["eliminadas"]] == [("B", "C")]
    assert [k for k, _ in cambios["nuevas"]] == [("C", "B")]
    assert [k for k, _, _ in cambios["cambiadas"]] == [("A", "B")]
    assert cambios["iguales"] == [("A", "C")]


def test_diagramas_reales_no_eliminan_ninguna_relacion_de_p1():
    from analisis.relaciones_uml import P1, P2
    cambios = comparar(relaciones(P1), relaciones(P2))
    assert cambios["eliminadas"] == []
    assert len(relaciones(P1)) == 30
