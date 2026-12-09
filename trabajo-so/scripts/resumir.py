#!/usr/bin/env python3
"""Resume una o varias mediciones de trabajo-so/resultados/<etiqueta>/.

Por contenedor: CPU media y máxima (%) y memoria media y máxima (MiB), sacadas de recursos.csv.
Además: resultado y latencias de verify (report.json).

Uso: python3 trabajo-so/scripts/resumir.py base [refactor]
"""

import csv
import json
import re
import statistics
import sys
from pathlib import Path

RESULTADOS = Path(__file__).resolve().parent.parent / "resultados"
UNIDADES = {"b": 1 / 2**20, "kb": 1e3 / 2**20, "kib": 1 / 2**10, "mb": 1e6 / 2**20, "mib": 1,
            "gb": 1e9 / 2**20, "gib": 2**10}


def mib(texto: str) -> float:
    """'123.4MB / 31.2GB' -> MiB usados."""
    m = re.match(r"\s*([\d.]+)\s*([a-zA-Z]+)", texto.split("/")[0])
    return float(m.group(1)) * UNIDADES[m.group(2).lower()] if m else 0.0


def recursos(etiqueta: str) -> dict[str, dict[str, float]]:
    muestras: dict[str, list[tuple[float, float]]] = {}
    with open(RESULTADOS / etiqueta / "recursos.csv") as f:
        for fila in csv.DictReader(f):
            if not fila["contenedor"].startswith("smarthive-demo"):
                continue  # p. ej. el contenedor de buildkit, que no es parte de la demo
            nombre = re.sub(r"^smarthive-demo[-_]|[-_]\d+$", "", fila["contenedor"])
            if nombre.startswith("verify-run"):
                nombre = "verify"
            cpu = float(fila["cpu_pct"].rstrip("%") or 0)
            muestras.setdefault(nombre, []).append((cpu, mib(fila["mem_uso"])))
    return {
        n: {
            "cpu_media": statistics.mean(c for c, _ in v),
            "cpu_max": max(c for c, _ in v),
            "mem_media": statistics.mean(m for _, m in v),
            "mem_max": max(m for _, m in v),
            "muestras": len(v),
        }
        for n, v in sorted(muestras.items())
    }


def verify(etiqueta: str) -> dict:
    return json.loads((RESULTADOS / etiqueta / "report.json").read_text())


def main() -> None:
    etiquetas = sys.argv[1:] or ["base"]
    tablas = {e: recursos(e) for e in etiquetas}
    contenedores = sorted({c for t in tablas.values() for c in t})
    print("| Contenedor | " + " | ".join(f"{e}: CPU media / máx (%) | {e}: RAM media / máx (MiB)" for e in etiquetas) + " |")
    print("|---|" + "---|---|" * len(etiquetas))
    for c in contenedores:
        celdas = []
        for e in etiquetas:
            r = tablas[e].get(c)
            celdas += [f"{r['cpu_media']:.1f} / {r['cpu_max']:.1f}", f"{r['mem_media']:.0f} / {r['mem_max']:.0f}"] if r else ["—", "—"]
        print(f"| {c} | " + " | ".join(celdas) + " |")
    for e in etiquetas:
        total = sum(r["mem_max"] for n, r in tablas[e].items() if n != "verify")
        v = verify(e)
        print(f"\n{e}: verify {v['passed']}/{v['total']} checks; suma de picos de RAM de los servicios = {total:.0f} MiB")
        print(f"{e}: latencias (s): {json.dumps(v['latency_s'], ensure_ascii=False)}")


if __name__ == "__main__":
    main()
