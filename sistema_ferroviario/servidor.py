"""Arranque del servidor (bloque 4): monta todas las capas y sirve la API REST.

La configuración entra SOLO por variables de entorno. Los tokens nunca van en
el código ni en git.

| Variable              | Obligatoria | Formato / valor por defecto                         |
|-----------------------|-------------|-----------------------------------------------------|
| SF_TOKENS             | Sí          | token:id_usuario:rol;token2:id_usuario:rol          |
|                       |             | (rol = usuario | gestor)                            |
| SF_DIRECTORIO_DATOS   | No          | Raíz del proyecto (donde está TTC_4.csv)            |
| SF_MODELO             | No          | modelos/gru_incidencias.pt                          |
| SF_DISPOSITIVOS       | No          | TTC_4:0  (id:posición_en_metros;...)                |
| SF_HOST / SF_PUERTO   | No          | 127.0.0.1 / 8000                                    |

Uso (PowerShell):
    $env:SF_TOKENS = "<token>:USR-1:usuario;<token>:GES-1:gestor"
    .venv\\Scripts\\python -m sistema_ferroviario.servidor
"""

import os
from collections.abc import Mapping
from pathlib import Path

from fastapi import FastAPI

from sistema_ferroviario.aplicacion.servicio_adquisicion_datos import ServicioAdquisicionDatos
from sistema_ferroviario.aplicacion.servicio_incidencias import ServicioIncidencias
from sistema_ferroviario.aplicacion.servicio_suscripciones import ServicioSuscripciones
from sistema_ferroviario.aplicacion.servicio_visualizacion import ServicioVisualizacion
from sistema_ferroviario.dominio.via import DispositivoVia, ViaFerroviaria
from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV
from sistema_ferroviario.infraestructura.ml.componente_ml import ComponenteMachineLearning
from sistema_ferroviario.presentacion.api import crear_app
from sistema_ferroviario.presentacion.autenticacion import Autenticador, Credencial, Rol
from sistema_ferroviario.presentacion.incidencias_controller import IncidenciasController
from sistema_ferroviario.presentacion.visualizacion_controller import VisualizacionController

RAIZ = Path(__file__).resolve().parents[1]
MODELO_POR_DEFECTO = RAIZ / "modelos" / "gru_incidencias.pt"


def leer_tokens(texto: str) -> dict[str, Credencial]:
    """Convierte "token:id_usuario:rol;..." en el diccionario del Autenticador."""
    tokens: dict[str, Credencial] = {}
    entradas = [e.strip() for e in texto.split(";") if e.strip()]
    if not entradas:
        raise ValueError("SF_TOKENS no contiene ningún token")
    roles = {r.value: r for r in Rol}
    for numero, entrada in enumerate(entradas, start=1):
        partes = [p.strip() for p in entrada.split(":")]
        if len(partes) != 3 or not all(partes):
            # No se muestra la entrada: contiene un token secreto.
            raise ValueError(f"SF_TOKENS, entrada {numero}: el formato es token:id_usuario:rol")
        token, id_usuario, rol = partes
        if rol.lower() not in roles:
            raise ValueError(f"SF_TOKENS, entrada {numero}: rol {rol!r} desconocido; válidos: {', '.join(roles)}")
        if token in tokens:
            raise ValueError(f"SF_TOKENS, entrada {numero}: token repetido")
        tokens[token] = Credencial(id_usuario, roles[rol.lower()])
    return tokens


def leer_dispositivos(texto: str) -> list[tuple[str, int]]:
    dispositivos = []
    for numero, entrada in enumerate((e.strip() for e in texto.split(";") if e.strip()), start=1):
        id_dispositivo, _, posicion = entrada.partition(":")
        if not id_dispositivo.strip() or not posicion.strip().isdigit():
            raise ValueError(f"SF_DISPOSITIVOS, entrada {numero} ({entrada!r}): "
                             "el formato es id:posición en metros (entero)")
        dispositivos.append((id_dispositivo.strip(), int(posicion)))
    return dispositivos


def crear_app_desde_entorno(entorno: Mapping[str, str]) -> FastAPI:
    if not entorno.get("SF_TOKENS", "").strip():
        raise ValueError("Falta la variable de entorno SF_TOKENS (token:id_usuario:rol;...)")
    autenticador = Autenticador(leer_tokens(entorno["SF_TOKENS"]))
    directorio = Path(entorno.get("SF_DIRECTORIO_DATOS", RAIZ))
    modulo_ml = ComponenteMachineLearning.cargar(entorno.get("SF_MODELO", MODELO_POR_DEFECTO))

    via = ViaFerroviaria("V1", "Vía del circuito TTC_4")
    for id_dispositivo, posicion in leer_dispositivos(entorno.get("SF_DISPOSITIVOS", "TTC_4:0")):
        via.agregar_dispositivo(DispositivoVia(id_dispositivo, posicion))

    incidencias = IncidenciasController(
        ServicioAdquisicionDatos(AdaptadorLecturaCSV(), via),
        ServicioIncidencias(modulo_ml, via),
        ServicioSuscripciones(),
        directorio,
    )
    return crear_app(incidencias, VisualizacionController(ServicioVisualizacion(via)), autenticador)


def main() -> None:
    import uvicorn

    app = crear_app_desde_entorno(os.environ)
    uvicorn.run(app, host=os.environ.get("SF_HOST", "127.0.0.1"), port=int(os.environ.get("SF_PUERTO", "8000")))


if __name__ == "__main__":
    main()
