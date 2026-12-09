# Resultados

Comparamos el sistema **antes** del refactor (`base`, etiqueta git `base-original`) y **después** (`refactor`), con el mismo procedimiento y en la misma máquina.

## Metodología

1. **Calidad del backend:** linter y formato (`ruff`), tipos (`mypy --strict`) y pruebas unitarias y de integración (`pytest`). Las de integración levantan TimescaleDB y Mosquitto reales en contenedores.
2. **Prueba de punta a punta:** se parte de un stack limpio (`docker compose down -v && docker compose up -d --build`) y se corre `trabajo-so/scripts/medir.sh <etiqueta>`, que:
   - ejecuta el verificador de la demo (`verify`): 138 comprobaciones de ingesta, alertas, correo, caída del broker, caída del ingestor, reinicio de la API, backup y restauración, *rate limit* y límite de subida;
   - mientras tanto, muestrea cada 5 s la CPU y la memoria de cada contenedor con `podman stats`. Los valores vienen de los **cgroups** de cada contenedor.
3. **Resumen:** `python3 trabajo-so/scripts/resumir.py base refactor`.

Entorno: Fedora 44 (kernel 7.2), Podman 5.8 rootless con SELinux en modo Enforcing, 16 CPU, 30 GiB de RAM, Python 3.14.

## Línea base (`base`, 2026-12-09)

**Calidad:** ruff, el formato y mypy pasan sin errores. Pruebas unitarias: 113/113. Pruebas de integración: 112 pasan, 1 se omite y 11 fallan. El detalle está en [`base/pruebas.txt`](base/pruebas.txt):
- 10 fallan por **SELinux**: el contenedor de mosquitto no puede leer los archivos montados desde el host;
- 1 es una **prueba desactualizada** del proyecto original.

**Punta a punta:** `verify` dio **138/138** en 416 s.

| Contenedor | CPU media / máx (%) | RAM media / máx (MiB) |
|---|---|---|
| api | 2.8 / 30.5 | 70 / 93 |
| caddy | 0.1 / 0.1 | 15 / 18 |
| db | 3.0 / 3.1 | 239 / 249 |
| frontend | 0.0 / 0.1 | 26 / 31 |
| ingest | 0.7 / 18.7 | 49 / 49 |
| mailpit | 0.0 / 0.0 | 10 / 13 |
| mosquitto | 0.1 / 0.6 | 4 / 4 |
| simulator | 22.0 / 23.3 | 185 / 198 |
| worker | 2.0 / 2.1 | 71 / 73 |

Suma de los picos de RAM de los servicios: **728 MiB**. El porcentaje de CPU es sobre un núcleo (100 % = 1 CPU).

| Latencia medida por `verify` | s |
|---|---|
| Imagen del avispón visible en la API | 10.1 |
| Alerta del avispón abierta | 2.0 |
| Correo del avispón entregado | 30.4 |
| Alerta de Varroa abierta | 36.2 |
| Nodo de nuevo en línea | 2.0 |
| Hueco rellenado tras volver el broker | 20.1 |

## Limitaciones

- **Las latencias varían mucho entre corridas.** Dependen del azar del simulador y del ciclo de 15 s del worker. Por ejemplo, la alerta de Varroa tardó 161 s en una corrida del 2026-11-20 y 36 s en esta. Comparamos órdenes de magnitud, no décimas de segundo.
- Todo corre en un portátil con simuladores, no en una Raspberry Pi real.
- Las corridas son cortas (unos 7 min), no la prueba de 48 h que plantea el proyecto (BE10).
