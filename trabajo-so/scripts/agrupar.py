#!/usr/bin/env python3
"""Compara grupos de corridas repetidas: media, desviación estándar y rango de cada métrica.

Uso:
  python3 trabajo-so/scripts/agrupar.py original=base,base-2,base-3 nuevo=refactor,final,final-2,final-3

Por corrida se calcula, a partir de recursos.csv (cgroups) y report.json (verify):
  - checks de verify aprobados y duración de la corrida;
  - CPU media de la API, con y sin los últimos 20 s (reinicio de la API y logins con Argon2);
  - CPU media total (suma de las medias de los servicios) y suma de los picos de RAM;
  - las latencias que reporta verify.
"""

import csv
import json
import re
import statistics
import sys
from pathlib import Path

RESULTADOS = Path(__file__).resolve().parent.parent / "resultados"
FASE_FINAL_S = 20
UNIDADES = {"b": 1 / 2**20, "kb": 1e3 / 2**20, "kib": 1 / 2**10, "mb": 1e6 / 2**20, "mib": 1,
            "gb": 1e9 / 2**20, "gib": 2**10}


def mib(texto: str) -> float:
    m = re.match(r"\s*([\d.]+)\s*([a-zA-Z]+)", texto.split("/")[0])
    return float(m.group(1)) * UNIDADES[m.group(2).lower()] if m else 0.0


def corrida(etiqueta: str) -> dict[str, float]:
    carpeta = RESULTADOS / etiqueta
    filas = []
    with open(carpeta / "recursos.csv") as f:
        for fila in csv.DictReader(f):
            nombre = fila["contenedor"]
            if not nombre.startswith("smarthive-demo") or "verify" in nombre:
                continue  # solo los servicios de la demo, no buildkit ni el propio verificador
            servicio = re.sub(r"^smarthive-demo[-_]|[-_]\d+$", "", nombre)
            filas.append((int(fila["ts"]), servicio, float(fila["cpu_pct"].rstrip("%") or 0), mib(fila["mem_uso"])))
    fin = max(t for t, *_ in filas)
    api = [(t, c) for t, s, c, _ in filas if s == "api"]
    servicios = {s for _, s, _, _ in filas}
    reporte = json.loads((carpeta / "report.json").read_text())
    duracion = re.search(r"(\d+) s", (carpeta / "resumen.txt").read_text())
    datos = {
        "verify aprobados": reporte["passed"],
        "verify total": reporte["total"],
        "duración de verify (s)": float(duracion.group(1)) if duracion else float("nan"),
        "CPU media api (%)": statistics.mean(c for _, c in api),
        f"CPU media api sin últimos {FASE_FINAL_S} s (%)": statistics.mean(c for t, c in api if t < fin - FASE_FINAL_S),
        "CPU máx api (%)": max(c for _, c in api),
        "CPU media total servicios (%)": sum(statistics.mean(c for _, s, c, _ in filas if s == x) for x in servicios),
        "suma de picos de RAM (MiB)": sum(max(m for _, s, _, m in filas if s == x) for x in servicios),
    }
    for clave, valor in reporte["latency_s"].items():
        datos[f"latencia: {clave} (s)"] = valor
    return datos


def resumen(valores: list[float]) -> str:
    media = statistics.mean(valores)
    de = statistics.stdev(valores) if len(valores) > 1 else 0.0
    return f"{media:.2f} ± {de:.2f} [{min(valores):.1f}–{max(valores):.1f}]"


def main() -> None:
    grupos = {}
    for arg in sys.argv[1:]:
        nombre, etiquetas = arg.split("=")
        grupos[nombre] = {e: corrida(e) for e in etiquetas.split(",")}
    metricas = list(next(iter(next(iter(grupos.values())).values())))

    print("## Por corrida\n")
    for nombre, corridas in grupos.items():
        print(f"| {nombre} | " + " | ".join(corridas) + " |")
        print("|---|" + "---|" * len(corridas))
        for m in metricas:
            print(f"| {m} | " + " | ".join(f"{c.get(m, float('nan')):.1f}" for c in corridas.values()) + " |")
        print()

    print("## Por grupo: media ± desviación estándar [mín–máx]\n")
    print("| Métrica | " + " | ".join(f"{g} (n={len(c)})" for g, c in grupos.items()) + " |")
    print("|---|" + "---|" * len(grupos))
    for m in metricas:
        celdas = [resumen([c[m] for c in corridas.values() if m in c]) for corridas in grupos.values()]
        print(f"| {m} | " + " | ".join(celdas) + " |")


if __name__ == "__main__":
    main()
