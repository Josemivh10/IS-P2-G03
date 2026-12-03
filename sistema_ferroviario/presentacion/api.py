"""Aplicación web HTTP/REST (FastAPI).

Conecta las rutas HTTP con IncidenciasController y VisualizacionController.
Aquí se resuelven la autenticación, los códigos de estado y los errores.

| Método | Ruta                                  | Controlador                                | Rol       |
|--------|---------------------------------------|--------------------------------------------|-----------|
| POST   | /dispositivos/{id}/cargas             | IncidenciasController.cargar_datos_csv     | cualquiera|
| POST   | /dispositivos/{id}/procesamiento      | IncidenciasController.procesar_dispositivo | cualquiera|
| POST   | /dispositivos/{id}/incidencias        | IncidenciasController.publicar_incidencia  | cualquiera|
| POST   | /suscripciones                        | IncidenciasController.suscribir_gestor     | gestor    |
| GET    | /dispositivos/{id}/grafica?minuto=... | VisualizacionController.obtener_datos_grafica | cualquiera|
"""

import logging
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from sistema_ferroviario.aplicacion.servicio_visualizacion import SinMediciones
from sistema_ferroviario.dominio.suscripcion import SuscripcionNoEncontrada
from sistema_ferroviario.dominio.via import DispositivoNoEncontrado
from sistema_ferroviario.presentacion.autenticacion import Autenticador, Credencial, Rol
from sistema_ferroviario.presentacion.incidencias_controller import IncidenciasController
from sistema_ferroviario.presentacion.visualizacion_controller import VisualizacionController

logger = logging.getLogger(__name__)

MAX_DESCRIPCION = 1000


class PeticionCarga(BaseModel):
    ruta_fichero: str = Field(min_length=1)


class PeticionIncidencia(BaseModel):
    tipo: str
    descripcion: str = Field(max_length=MAX_DESCRIPCION)


class PeticionSuscripcion(BaseModel):
    tipo: str


def _error(codigo: int, detalle: str, cabeceras: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=codigo, content={"detalle": detalle}, headers=cabeceras)


def crear_app(
    incidencias_controller: IncidenciasController,
    visualizacion_controller: VisualizacionController,
    autenticador: Autenticador,
) -> FastAPI:
    app = FastAPI(title="Sistema ferroviario - Grupo 3")

    app.mount("/web", StaticFiles(directory=Path(__file__).parent / "web"), name="web")

    @app.get("/", include_in_schema=False)
    def inicio():
        return RedirectResponse("/web/index.html")

    # --- Autenticación ---------------------------------------------------

    def credencial_actual(authorization: str | None = Header(default=None)) -> Credencial:
        esquema, _, token = (authorization or "").partition(" ")
        credencial = autenticador.autenticar(token) if esquema.lower() == "bearer" else None
        if credencial is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token ausente o no válido",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return credencial

    def solo_gestor(credencial: Credencial = Depends(credencial_actual)) -> Credencial:
        if credencial.rol is not Rol.GESTOR:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Solo los gestores pueden suscribirse")
        return credencial

    # --- Errores ---------------------------------------------------------

    @app.exception_handler(HTTPException)
    async def _http(request: Request, exc: HTTPException):
        return _error(exc.status_code, str(exc.detail), exc.headers)

    @app.exception_handler(RequestValidationError)
    async def _validacion(request: Request, exc: RequestValidationError):
        campos = ", ".join(".".join(str(p) for p in e["loc"][1:]) or "cuerpo" for e in exc.errors())
        return _error(status.HTTP_400_BAD_REQUEST, f"Petición inválida: revisa {campos}")

    @app.exception_handler(DispositivoNoEncontrado)
    @app.exception_handler(SuscripcionNoEncontrada)
    @app.exception_handler(SinMediciones)
    async def _no_encontrado(request: Request, exc: LookupError):
        return _error(status.HTTP_404_NOT_FOUND, str(exc))

    @app.exception_handler(FileNotFoundError)
    async def _fichero_no_encontrado(request: Request, exc: FileNotFoundError):
        # No se devuelve la ruta absoluta del servidor.
        return _error(status.HTTP_404_NOT_FOUND, "Fichero no encontrado en el directorio de datos")

    @app.exception_handler(ValueError)
    async def _valor_invalido(request: Request, exc: ValueError):
        return _error(status.HTTP_400_BAD_REQUEST, str(exc))

    @app.exception_handler(Exception)
    async def _interno(request: Request, exc: Exception):
        logger.exception("Error interno en %s %s", request.method, request.url.path)
        return _error(status.HTTP_500_INTERNAL_SERVER_ERROR, "Error interno del servidor")

    # --- Rutas -----------------------------------------------------------

    @app.post("/dispositivos/{id_dispositivo}/cargas")
    def cargar_csv(id_dispositivo: str, peticion: PeticionCarga,
                   credencial: Credencial = Depends(credencial_actual)) -> dict:
        total = incidencias_controller.cargar_datos_csv(id_dispositivo, peticion.ruta_fichero)
        return {"mediciones_cargadas": total}

    @app.post("/dispositivos/{id_dispositivo}/procesamiento")
    def procesar(id_dispositivo: str, credencial: Credencial = Depends(credencial_actual)) -> dict:
        return {"registradas": incidencias_controller.procesar_dispositivo(id_dispositivo)}

    @app.post("/dispositivos/{id_dispositivo}/incidencias", status_code=status.HTTP_201_CREATED)
    def publicar(id_dispositivo: str, peticion: PeticionIncidencia,
                 credencial: Credencial = Depends(credencial_actual)) -> dict:
        # El autor es siempre el del token, aunque el cuerpo diga otra cosa.
        id_incidencia = incidencias_controller.publicar_incidencia(
            peticion.tipo, peticion.descripcion, credencial.id_usuario, id_dispositivo)
        return {"id_incidencia": id_incidencia}

    @app.post("/suscripciones", status_code=status.HTTP_201_CREATED)
    def suscribir(peticion: PeticionSuscripcion, credencial: Credencial = Depends(solo_gestor)) -> dict:
        return {"id_suscripcion": incidencias_controller.suscribir_gestor(credencial.id_usuario, peticion.tipo)}

    @app.get("/dispositivos/{id_dispositivo}/grafica")
    def grafica(id_dispositivo: str, minuto: str | None = None,
                credencial: Credencial = Depends(credencial_actual)) -> dict:
        instante = None
        if minuto is not None:
            try:
                instante = datetime.fromisoformat(minuto)
            except ValueError as error:
                raise ValueError(f"minuto no es ISO 8601: {minuto!r}") from error
        return visualizacion_controller.obtener_datos_grafica(id_dispositivo, instante)

    return app
