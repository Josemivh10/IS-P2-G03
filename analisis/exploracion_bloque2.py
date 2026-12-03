"""Exploración para las decisiones D8-D11 del bloque 2 (etiquetado).

Lee TTC_4.csv con el AdaptadorLecturaCSV del proyecto y mide:
  1. Saltos >= 0,5 V: cuántos coinciden con la entrada o salida de un tren.
  2. Voltajes a 0 (D8).
  3. Estado frente a voltaje cuando se contradicen (D9).
  4. Huecos de datos (D10, D11).

Uso:  .venv\\Scripts\\python -m analisis.exploracion_bloque2
"""

from collections import Counter
from pathlib import Path

from sistema_ferroviario.dominio.medicion import Canal, EstadoOcupacion
from sistema_ferroviario.infraestructura.adaptador_lectura_csv import AdaptadorLecturaCSV

CSV = Path(__file__).resolve().parents[1] / "TTC_4.csv"
UMBRAL_SALTO_V = 0.5
UMBRAL_BLOQUEO_S = 120
UMBRAL_R1_BAJO_V = 1.0
VENTANA_TRANSICION_S = 5.0
OCUPADO = EstadoOcupacion.OCUPADO


def main() -> None:
    mediciones = AdaptadorLecturaCSV().leer_mediciones(str(CSV))
    print(f"Mediciones: {len(mediciones)}")

    # Instantes en los que cambia el estado (entra o sale un tren).
    transiciones = [
        b.hora for a, b in zip(mediciones, mediciones[1:]) if a.estado != b.estado
    ]
    print(f"Cambios de estado: {len(transiciones)}")

    def cerca_de_transicion(hora) -> bool:
        return any(abs((hora - t).total_seconds()) <= VENTANA_TRANSICION_S for t in transiciones)

    # 1. Saltos por receptor y canal --------------------------------------
    print("\n1. SALTOS >= 0,5 V (lecturas consecutivas del mismo canal)")
    total = Counter()
    for canal in Canal:
        serie = [m for m in mediciones if m.canal is canal]
        for receptor in ("voltaje_receptor1", "voltaje_receptor2"):
            for a, b in zip(serie, serie[1:]):
                delta = getattr(b, receptor) - getattr(a, receptor)
                if abs(delta) < UMBRAL_SALTO_V:
                    continue
                clave = (receptor[-1], canal.value)
                total[clave] += 1
                if a.estado != b.estado:
                    total[clave + ("cambia_estado",)] += 1
                elif cerca_de_transicion(b.hora):
                    total[clave + ("cerca_transicion",)] += 1
                else:
                    total[clave + ("en_reposo",)] += 1
                if 0.0 in (getattr(a, receptor), getattr(b, receptor)):
                    total[clave + ("hacia_o_desde_0",)] += 1
    for (r, c) in sorted({k[:2] for k in total}):
        t = total[(r, c)]
        print(f"  R{r}-{c}: {t:3d} | cambia estado {total[(r, c, 'cambia_estado')]:3d}"
              f" | a <= {VENTANA_TRANSICION_S:.0f} s de un cambio {total[(r, c, 'cerca_transicion')]:3d}"
              f" | lejos de trenes {total[(r, c, 'en_reposo')]:3d}"
              f" | hacia/desde 0 V {total[(r, c, 'hacia_o_desde_0')]:3d}")

    # 2. Voltajes a 0 ----------------------------------------------------------
    print("\n2. VOLTAJES A 0 V")
    ceros = [m for m in mediciones if 0.0 in (m.voltaje_receptor1, m.voltaje_receptor2)]
    print(f"  Mediciones con algún 0: {len(ceros)}")
    print(f"  Estado: {Counter(m.estado.name for m in ceros)}")
    print(f"  Qué receptor: {Counter(('R1' if m.voltaje_receptor1 == 0 else '') + ('R2' if m.voltaje_receptor2 == 0 else '') for m in ceros)}")
    print(f"  Días: {Counter(m.hora.date().isoformat() for m in ceros)}")
    r2_ocupado = [m.voltaje_receptor2 for m in mediciones if m.estado is OCUPADO]
    print(f"  R2 con tren: {len(r2_ocupado)} lecturas, {sum(v == 0 for v in r2_ocupado)} a 0, "
          f"mín. no nulo {min(v for v in r2_ocupado if v > 0):.3f}")

    # 3. Estado frente a voltaje --------------------------------------------
    print("\n3. ESTADO FRENTE A R1")
    libre_bajo = [m for m in mediciones if m.estado is not OCUPADO and m.voltaje_receptor1 < UMBRAL_R1_BAJO_V]
    ocup_alto = [m for m in mediciones if m.estado is OCUPADO and m.voltaje_receptor1 >= UMBRAL_R1_BAJO_V]
    for nombre, grupo in (("LIBRE con R1 < 1 V", libre_bajo), ("OCUPADO con R1 >= 1 V", ocup_alto)):
        cerca = sum(cerca_de_transicion(m.hora) for m in grupo)
        print(f"  {nombre}: {len(grupo)} | a <= {VENTANA_TRANSICION_S:.0f} s de un cambio de estado: {cerca}")

    # 4. Huecos ----------------------------------------------------------------
    print("\n4. HUECOS ENTRE MEDICIONES CONSECUTIVAS")
    huecos = sorted(
        ((b.hora - a.hora).total_seconds(), a.hora) for a, b in zip(mediciones, mediciones[1:])
    )
    tramos = [(0, 1), (1, 30), (30, 58), (58, 62), (62, 90), (90, UMBRAL_BLOQUEO_S), (UMBRAL_BLOQUEO_S, 1e9)]
    for lo, hi in tramos:
        print(f"  [{lo:>4}, {hi if hi < 1e9 else 'inf':>4}) s: {sum(lo <= h < hi for h, _ in huecos)}")
    for h, desde in huecos[-3:]:
        print(f"  Mayor: {h:.1f} s desde {desde.isoformat()}")


if __name__ == "__main__":
    main()
