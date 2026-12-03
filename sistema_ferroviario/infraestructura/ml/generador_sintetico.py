"""Generador de incidencias sintéticas (decisión D14, bloques 2 y 3).

El dataset real tiene pocas incidencias y ninguna en el 20 % de prueba. El
profesor indica añadir incidencias artificiales en entrenamiento y en prueba,
con la misma estructura que los datos reales.

Versión 2 (D16: el modelo debe PREDECIR). Las incidencias sintéticas deben
tener el mismo contexto temporal que las reales. Por eso:

- SALTO_FRECUENCIA: se trasplanta un EPISODIO REAL completo (todas sus ráfagas,
  desde 2 ráfagas antes del primer salto hasta 2 después del último). Las
  líneas se copian tal cual; solo la hora se desplaza en bloque. El tramo de
  destino, en reposo, se borra. Ningún episodio real se usa a la vez en
  entrenamiento y en prueba.
- BLOQUEO_PROLONGADO: se BORRAN de 1 a 4 ráfagas reales en reposo (hueco de
  ~119-298 s). Un bloqueo es ausencia de datos: no tiene episodio que copiar.

Solo se toca el reposo (todo LIBRE, sin 0 V, con los dos canales, latido
normal y voltaje estable). Nunca se toca un tren ni una anomalía real.
TTC_4.csv no se modifica: se escribe un CSV nuevo y un manifiesto JSON.
"""

import json
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV
from sistema_ferroviario.infraestructura.ml.etiquetado import UMBRAL_BLOQUEO_S, etiquetar_saltos

VARIACION_MAX_REPOSO_V = 0.3     # rango máximo de voltaje en una ventana "en reposo"
LATIDO_MIN_S, LATIDO_MAX_S = 50.0, 70.0
SEPARACION_RAFAGA_S = 2.0
RAFAGAS_BORRADAS = (1, 4)
RAFAGAS_ENTRE_SALTOS_EPISODIO = 5   # saltos a <= 5 ráfagas (~5 min) = mismo episodio
RAFAGAS_CONTEXTO_EPISODIO = 2       # reposo copiado antes y después del episodio
HUECO_MIN_TRAS_EPISODIO_S = 25.0    # con latido de ~60 s, el hueco queda en [25, 86) s
_MEDIDAS = ("status", "voltageReceiver1", "voltageReceiver2")
_PARTES = ("entrenamiento", "prueba")


@dataclass(frozen=True)
class ConfiguracionSintetica:
    semilla: int = 2026
    bloqueos_entrenamiento: int = 30
    bloqueos_prueba: int = 8
    episodios_entrenamiento: int = 8
    episodios_prueba: int = 8
    fraccion_entrenamiento: float = 0.8
    margen_corte: timedelta = timedelta(hours=2)


@dataclass(frozen=True)
class _Lectura:
    canal: str
    voltajes: tuple[float, float]       # R1, R2
    libre: bool


@dataclass(frozen=True)
class _Grupo:
    """Líneas consecutivas con la misma hora. `lectura` es None si es irregular
    (p. ej. una lectura fusionada a+b): se puede copiar, pero nunca se toca."""
    hora: datetime
    desde: int                          # índice de línea (0 = cabecera)
    hasta: int                          # exclusivo
    lectura: _Lectura | None


@dataclass(frozen=True)
class _Episodio:
    id: int
    rafagas: list[list[_Grupo]]
    saltos: list                        # SaltoEtiquetado del original

    @property
    def inicio(self) -> datetime:
        return self.rafagas[0][0].hora

    @property
    def fin(self) -> datetime:
        return self.rafagas[-1][-1].hora


def generar_dataset_sintetico(
    ruta_original: str | Path,
    ruta_salida: str | Path,
    ruta_manifiesto: str | Path,
    config: ConfiguracionSintetica = ConfiguracionSintetica(),
) -> dict:
    ruta_original = Path(ruta_original)
    texto = ruta_original.read_bytes().decode("utf-8")
    fin_linea = "\r\n" if "\r\n" in texto else "\n"
    termina_en_salto = texto.endswith(fin_linea)
    lineas = (texto[: -len(fin_linea)] if termina_en_salto else texto).split(fin_linea)

    mediciones = AdaptadorLecturaCSV().leer_mediciones(str(ruta_original))
    corte = mediciones[int(len(mediciones) * config.fraccion_entrenamiento)].hora
    saltos_reales = etiquetar_saltos(mediciones)
    if not saltos_reales:
        raise ValueError("No hay saltos reales de los que copiar episodios")

    rafagas = _agrupar_rafagas(lineas)
    episodios = _episodios_reales(rafagas, mediciones, saltos_reales)
    pedidos = config.episodios_entrenamiento + config.episodios_prueba
    if len(episodios) < pedidos:
        raise ValueError(f"Hay {len(episodios)} episodios reales válidos y se piden {pedidos}: "
                         "cada episodio solo puede usarse una vez")

    plan = _Planificador(lineas, rafagas, corte, config)
    origenes = list(episodios)
    plan.rng.shuffle(origenes)
    # Prueba primero: tiene menos sitio y es la que más importa.
    episodios_hechos = (
        plan.colocar_episodios("prueba", origenes[: config.episodios_prueba])
        + plan.colocar_episodios("entrenamiento", origenes[config.episodios_prueba: pedidos]))
    bloqueos = (plan.colocar_bloqueos("entrenamiento", config.bloqueos_entrenamiento)
                + plan.colocar_bloqueos("prueba", config.bloqueos_prueba))

    salida = []
    for i, linea in enumerate(lineas):
        salida.extend(plan.insertar.get(i, []))
        if i not in plan.borrar:
            salida.append(linea)
    Path(ruta_salida).write_bytes(
        (fin_linea.join(salida) + (fin_linea if termina_en_salto else "")).encode("utf-8"))

    def por_parte(items):
        return {p: sum(x["parte"] == p for x in items) for p in _PARTES}

    manifiesto = {
        "origen": ruta_original.name,
        "version": 2,
        "semilla": config.semilla,
        "corte_entrenamiento_prueba": corte.isoformat(),
        "margen_corte_s": config.margen_corte.total_seconds(),
        "episodios_reales_validos": len(episodios),
        "totales": {
            "bloqueos": por_parte(bloqueos),
            "episodios": por_parte(episodios_hechos),
            "saltos_en_episodios": {
                p: sum(len(e["saltos_esperados"]) for e in episodios_hechos if e["parte"] == p)
                for p in _PARTES},
            "lineas_borradas": len(plan.borrar),
            "lineas_insertadas": sum(e["lineas_insertadas"] for e in episodios_hechos),
            "mediciones_borradas": sum(x["mediciones_borradas"] for x in bloqueos + episodios_hechos),
            "mediciones_insertadas": sum(e["mediciones_insertadas"] for e in episodios_hechos),
        },
        "bloqueos": sorted(bloqueos, key=lambda b: b["desde"]),
        "episodios": sorted(episodios_hechos, key=lambda e: e["desde"]),
    }
    Path(ruta_manifiesto).write_text(
        json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifiesto


# --- Lectura del CSV en bruto ------------------------------------------------

def _agrupar_rafagas(lineas: list[str]) -> list[list[_Grupo]]:
    grupos: list[_Grupo] = []
    i = 1
    while i < len(lineas):
        if not lineas[i].strip():
            i += 1  # línea vacía (el CSV real tiene una al final): se copia tal cual
            continue
        hora_txt = lineas[i].split(",")[1]
        j = i
        while j < len(lineas) and lineas[j].strip() and lineas[j].split(",")[1] == hora_txt:
            j += 1
        grupos.append(_Grupo(datetime.fromisoformat(hora_txt), i, j, _lectura(lineas, i, j)))
        i = j

    rafagas: list[list[_Grupo]] = []
    for grupo in grupos:
        if rafagas and (grupo.hora - rafagas[-1][-1].hora).total_seconds() <= SEPARACION_RAFAGA_S:
            rafagas[-1].append(grupo)
        else:
            rafagas.append([grupo])
    return rafagas


def _lectura(lineas: list[str], desde: int, hasta: int) -> _Lectura | None:
    if hasta - desde != 3:
        return None
    campos = {c[0]: c for n in range(desde, hasta) for c in [lineas[n].split(",")]}
    if set(campos) != set(_MEDIDAS):
        return None
    status, r1, r2 = (campos[m] for m in _MEDIDAS)
    if r1[2] != r2[2] or r1[2] not in ("a", "b"):
        return None
    return _Lectura(r1[2], (float(r1[5]), float(r2[5])), status[5] == "1")


def _en_reposo(rafaga: list[_Grupo]) -> bool:
    lecturas = [g.lectura for g in rafaga]
    return (all(l is not None and l.libre and min(l.voltajes) > 0 for l in lecturas)
            and {l.canal for l in lecturas} == {"a", "b"})


def _formatear_hora(hora: datetime) -> str:
    """Mismo formato que el CSV: UTC con "Z" y de 0 a 3 decimales sin ceros sobrantes."""
    ms = f"{hora.microsecond // 1000:03d}".rstrip("0")
    return hora.strftime("%Y-%m-%dT%H:%M:%S") + (f".{ms}" if ms else "") + "Z"


def _extremo(rafaga: list[_Grupo], canal: str, ultimo: bool) -> tuple[float, float]:
    lecturas = [g.lectura for g in rafaga if g.lectura and g.lectura.canal == canal]
    return (lecturas[-1] if ultimo else lecturas[0]).voltajes


# --- Episodios reales de saltos ----------------------------------------------

def _episodios_reales(rafagas, mediciones, saltos) -> list[_Episodio]:
    """Agrupa los saltos reales en episodios y devuelve los que se pueden copiar."""
    indice = {g.hora: k for k, r in enumerate(rafagas) for g in r}
    con_salto = sorted({indice[s.hora] for s in saltos})
    tramos = [[con_salto[0], con_salto[0]]]
    for k in con_salto[1:]:
        if k - tramos[-1][1] <= RAFAGAS_ENTRE_SALTOS_EPISODIO:
            tramos[-1][1] = k
        else:
            tramos.append([k, k])

    episodios = []
    for n, (primera, ultima) in enumerate(tramos):
        desde = primera - RAFAGAS_CONTEXTO_EPISODIO
        hasta = ultima + RAFAGAS_CONTEXTO_EPISODIO
        if desde < 0 or hasta >= len(rafagas):
            continue
        copia = rafagas[desde: hasta + 1]
        grupos = [g for r in copia for g in r]
        huecos = [(b.hora - a.hora).total_seconds() for a, b in zip(grupos, grupos[1:])]
        # Bordes en reposo (para empalmar) y sin huecos de bloqueo dentro.
        if not (_en_reposo(copia[0]) and _en_reposo(copia[-1]) and max(huecos) <= LATIDO_MAX_S):
            continue
        inicio, fin = grupos[0].hora, grupos[-1].hora
        propias = [m for m in mediciones if inicio <= m.hora <= fin]
        episodios.append(_Episodio(n, copia, etiquetar_saltos(propias)))
    return episodios


# --- Colocación --------------------------------------------------------------

class _Planificador:
    def __init__(self, lineas, rafagas, corte, config: ConfiguracionSintetica) -> None:
        self._lineas = lineas
        self._rafagas = rafagas
        self._corte = corte
        self._margen = config.margen_corte
        self.rng = random.Random(config.semilla)
        self._reservadas: set[int] = set()
        self.borrar: set[int] = set()
        self.insertar: dict[int, list[str]] = {}

    def _candidatas(self) -> list[int]:
        candidatas = list(range(1, len(self._rafagas) - 1))
        self.rng.shuffle(candidatas)
        return candidatas

    def colocar_episodios(self, parte: str, origenes: list[_Episodio]) -> list[dict]:
        hechos = []
        for episodio in origenes:
            colocado = next((r for j in self._candidatas()
                             if (r := self._episodio(j, episodio, parte)) is not None), None)
            if colocado is None:
                raise ValueError(f"Solo caben {len(hechos)} episodios en {parte} "
                                 f"de los {len(origenes)} pedidos")
            hechos.append(colocado)
        return hechos

    def colocar_bloqueos(self, parte: str, cantidad: int) -> list[dict]:
        hechos: list[dict] = []
        for j in self._candidatas():
            if len(hechos) == cantidad:
                break
            if (resultado := self._bloqueo(j, parte)) is not None:
                hechos.append(resultado)
        if len(hechos) < cantidad:
            raise ValueError(f"Solo caben {len(hechos)} bloqueos en {parte} de los {cantidad} pedidos")
        return hechos

    def _ventana_valida(self, desde: int, hasta: int, parte: str) -> bool:
        if desde < 0 or hasta >= len(self._rafagas):
            return False
        if any(k in self._reservadas for k in range(desde - 1, hasta + 2)):
            return False
        ventana = self._rafagas[desde: hasta + 1]
        if not all(_en_reposo(r) for r in ventana):
            return False
        for a, b in zip(ventana, ventana[1:]):
            if not LATIDO_MIN_S <= (b[0].hora - a[-1].hora).total_seconds() <= LATIDO_MAX_S:
                return False
        for canal in ("a", "b"):
            for receptor in (0, 1):
                valores = [g.lectura.voltajes[receptor] for r in ventana for g in r
                           if g.lectura.canal == canal]
                if max(valores) - min(valores) >= VARIACION_MAX_REPOSO_V:
                    return False
        inicio, fin = ventana[0][0].hora, ventana[-1][-1].hora
        if parte == "entrenamiento":
            return fin < self._corte - self._margen
        return inicio >= self._corte + self._margen

    def _borrar_rafagas(self, desde: int, hasta: int) -> tuple[list[int], int]:
        grupos = [g for r in self._rafagas[desde:hasta] for g in r]
        lineas = [n for g in grupos for n in range(g.desde, g.hasta)]
        self.borrar.update(lineas)
        return [n + 1 for n in lineas], len(grupos)

    # --- Bloqueo: borrar ráfagas ----------------------------------------------

    def _bloqueo(self, j: int, parte: str) -> dict | None:
        k = self.rng.randint(*RAFAGAS_BORRADAS)
        if not self._ventana_valida(j - 1, j + k, parte):
            return None
        antes, despues = self._rafagas[j - 1][-1].hora, self._rafagas[j + k][0].hora
        duracion = (despues - antes).total_seconds()
        if duracion <= UMBRAL_BLOQUEO_S:
            return None
        lineas, mediciones = self._borrar_rafagas(j, j + k)
        self._reservadas.update(range(j - 1, j + k + 1))
        return {
            "parte": parte,
            "desde": antes.isoformat(),
            "hasta": despues.isoformat(),
            "duracion_s": round(duracion, 3),
            "rafagas_borradas": k,
            "mediciones_borradas": mediciones,
            "lineas_borradas": lineas,
        }

    # --- Salto: trasplantar un episodio real ----------------------------------

    def _episodio(self, j: int, episodio: _Episodio, parte: str) -> dict | None:
        destino = self._rafagas[j][0].hora
        desplazamiento = destino - episodio.inicio
        ultima_copiada = episodio.fin + desplazamiento
        # Primera ráfaga que se conserva después de la copia.
        m = j
        while m < len(self._rafagas) and (
                (self._rafagas[m][0].hora - ultima_copiada).total_seconds() < HUECO_MIN_TRAS_EPISODIO_S):
            m += 1
        if m >= len(self._rafagas) or not self._ventana_valida(j - 1, m, parte):
            return None
        if (self._rafagas[m][0].hora - ultima_copiada).total_seconds() >= UMBRAL_BLOQUEO_S:
            return None
        # Empalme sin saltos falsos: niveles parecidos en los dos bordes.
        for canal in ("a", "b"):
            pares = ((_extremo(self._rafagas[j - 1], canal, True), _extremo(episodio.rafagas[0], canal, False)),
                     (_extremo(episodio.rafagas[-1], canal, True), _extremo(self._rafagas[m], canal, False)))
            if any(abs(x - y) >= VARIACION_MAX_REPOSO_V for a, b in pares for x, y in zip(a, b)):
                return None

        lineas_borradas, mediciones_borradas = self._borrar_rafagas(j, m)
        grupos = [g for r in episodio.rafagas for g in r]
        copia = []
        for n in range(grupos[0].desde, grupos[-1].hasta):
            campos = self._lineas[n].split(",")
            campos[1] = _formatear_hora(datetime.fromisoformat(campos[1]) + desplazamiento)
            copia.append(",".join(campos))
        self.insertar[self._rafagas[j][0].desde] = copia
        self._reservadas.update(range(j - 1, m + 1))
        return {
            "parte": parte,
            "episodio_origen": episodio.id,
            "origen_desde": episodio.inicio.isoformat(),
            "origen_hasta": episodio.fin.isoformat(),
            "desde": destino.isoformat(),
            "hasta": ultima_copiada.isoformat(),
            "desplazamiento_s": desplazamiento.total_seconds(),
            "lineas_origen": [grupos[0].desde + 1, grupos[-1].hasta],
            "lineas_insertadas": len(copia),
            "mediciones_insertadas": len(grupos),
            "lineas_borradas": lineas_borradas,
            "mediciones_borradas": mediciones_borradas,
            "saltos_esperados": [
                {"hora": (s.hora + desplazamiento).isoformat(), "canal": s.canal.value, "receptor": s.receptor}
                for s in episodio.saltos],
        }
