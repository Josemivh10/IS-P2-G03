"""Autenticación de la API REST con tokens Bearer.

Actores del diagrama de clases de P1: Usuario y Gestor. Los tokens se
configuran al arrancar el servidor (nunca en el código fuente).
"""

import hmac
from dataclasses import dataclass
from enum import Enum


class Rol(Enum):
    USUARIO = "usuario"
    GESTOR = "gestor"


@dataclass(frozen=True)
class Credencial:
    """Quién hace la petición: su id y su rol."""

    id_usuario: str
    rol: Rol


class Autenticador:
    def __init__(self, tokens: dict[str, Credencial]) -> None:
        if any(not isinstance(t, str) or not t for t in tokens):
            raise ValueError("Los tokens deben ser textos no vacíos")
        self._tokens = dict(tokens)

    def autenticar(self, token: str | None) -> Credencial | None:
        """Credencial del token, o None si no es válido.

        Compara en tiempo constante para no dar pistas por el tiempo de respuesta.
        """
        if not token:
            return None
        encontrado = None
        for conocido, credencial in self._tokens.items():
            if hmac.compare_digest(conocido.encode(), token.encode()):
                encontrado = credencial
        return encontrado
