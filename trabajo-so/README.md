# SmartHive: trabajo final de Sistemas Operativos

Este repositorio es una **copia de trabajo** de [SmartHive](https://github.com/endlessconflict/SmartHive), un sistema de monitoreo de colmenas con visión en el borde. Lo usamos como proyecto final del curso de Sistemas Operativos.

> **Alcance:** todo lo que se agrega aquí es solo para la materia y la sustentación. No se contribuye al proyecto original ni se toca su repositorio, su base de datos ni su despliegue. El historial hasta la etiqueta `base-original` pertenece al equipo de SmartHive. Nuestro trabajo empieza después.

## Objetivo

1. **Refactor del backend** (`backend/src/smarthive`) para aplicar buenas prácticas, sin cambiar el comportamiento.
2. **Medir** el sistema antes y después, contra una línea base (el código original), para demostrar que el comportamiento y el consumo no cambian.

## Qué hicimos

| Commit | Cambio |
|---|---|
| `13c8844` | Los seis módulos sueltos de la raíz del paquete pasan a `demo/`, `jobs/` y `media/` |
| `3ea399c` | Apiarios y colmenas: capas `schemas/` → `services/` → `repositories/`, con rutas solo HTTP |
| `e087d18` | Alertas y nodos en capas; errores de servicio sin HTTP; el motor de alertas deja de depender de la capa API |
| `7dce6db` | Arreglo de la condición de carrera de `test_node_images` (UUIDv7 en el mismo milisegundo) |
| `a533845` | Fase 0: nada fuera de la API depende de la capa HTTP (`db/transaction.py`, `security.py` a la raíz, acceso y usuarios como servicios) |
| `fa1b22d` | Fase 1: lecturas, registro del apicultor y perfil en capas |
| `e9310cb` | Fase 2: imágenes en capas; errores `Forbidden`, `TooLarge` y `UnsupportedMedia`; `media/storage.py` |
| `527ddeb` | Fase 3: autenticación en capas (rotación del refresh token y detección de reutilización en el servicio); error `Unauthorized` |
| `d1faae0` | Fase 4: exportaciones (protocolo `Streamer`) y WebSocket en capas |
| `2d2b060` | Fase 5: 35 pruebas unitarias de los servicios con una base de datos falsa (`FakeDb`) |
| `6a7bb07` | Fase 6: prueba de arquitectura que falla si una capa importa hacia arriba |

### Arquitectura del backend después del refactor

```
smarthive/
  api/routes/        HTTP: parámetros, cursores, cookies y códigos de respuesta (sin SQL, salvo health)
  services/          reglas: quién ve qué, transiciones de estado, validaciones, sesiones, subida de imágenes
  repositories/      todo el SQL de cada recurso
  schemas/           modelos Pydantic de petición y respuesta (el contrato OpenAPI)
  db/executor.py     protocolos Executor ("ejecuta SQL en la transacción abierta") y Streamer (filas por partes)
  db/transaction.py  la transacción por petición; db/stream.py, la conexión propia de una descarga
  security.py        hash de contraseñas y tokens (lo usan la API, el ingestor y la CLI)
  alerts/ ingest/ contracts/   (sin cambios de estructura; ya no importan la capa HTTP)
  demo/ jobs/ media/           (antes, módulos sueltos)
```

Las dependencias van en un solo sentido: `routes → services → repositories → Executor`. Los servicios no conocen HTTP: lanzan `Unauthorized`, `Forbidden`, `NotFound`, `Conflict`, `TooLarge`, `UnsupportedMedia` o `Invalid`, y `api/errors.py` los traduce a la misma respuesta `problem+json` de antes (401, 403, 404, 409, 413, 415 o 422). Una prueba unitaria (`tests/unit/test_architecture.py`) lee los imports con `ast` y falla si alguna capa importa hacia arriba.

11 de los 12 grupos de rutas están en capas. `health` se deja a propósito como está: es una sola consulta de diagnóstico (`SELECT 1`) sin reglas que separar.

## Conceptos de Sistemas Operativos presentes en el proyecto

| Concepto | Dónde aparece |
|---|---|
| Procesos aislados, *namespaces* y *cgroups* | Cada servicio de `demo/docker-compose.yml` es un contenedor; sus límites y consumo se leen de su cgroup (`podman stats`) |
| Contenedores sin privilegios (rootless) | Podman corre como usuario normal; el socket está en `$XDG_RUNTIME_DIR` |
| Señales y apagado limpio | El nodo atiende `SIGTERM` y vacía su cola antes de salir (`edge/raspberry/pi_node`) |
| Servicios del sistema | Unidad systemd del nodo con `MemoryMax`, `Restart=always` y `RuntimeDirectory` en RAM |
| Persistencia y E/S | Cola local en SQLite (*outbox*) que sobrevive a reinicios; `tmpfs` para no desgastar la microSD |
| Tiempo y orden de eventos | Condición de carrera por la resolución de milisegundos de UUIDv7; reloj sin RTC en la Pi |
| Comunicación entre procesos | MQTT entre el nodo y el servidor; LISTEN/NOTIFY de PostgreSQL entre el ingestor y el worker |
| Concurrencia | `asyncio` en el backend, una transacción por petición, hilos de onnxruntime, cliente MQTT |
| Drivers y kernel | El sensor DHT11 se lee con el driver IIO del kernel (sysfs) |

## Cómo reproducir

Requisitos: Linux con Docker o Podman (más Compose), unos 6 GB de RAM libres y los puertos 8080, 8090, 8025 y 8883 libres. Para las pruebas del backend: Python 3.11 o superior.

### 1. Levantar la demo

```bash
cd demo
docker compose up -d --build     # la primera vez descarga y construye imágenes; después tarda ~1 min
docker compose ps -a             # api healthy; pki, migrate y bootstrap en Exited (0)
```

- Dashboard: http://localhost:8080 (`demo@smarthive.dev` / `SmartHive-Demo-2026`)
- Panel de control de la simulación: http://localhost:8090
- Correos de alerta (mailpit): http://localhost:8025
- Documentación de la API: http://localhost:8080/api/v1/docs

Para empezar desde cero, sin datos de corridas anteriores: `docker compose down -v && docker compose up -d`.

### 2. Verificador de punta a punta

Con Docker:

```bash
cd demo
docker compose run --rm verify
```

Con **Podman rootless**: el verificador necesita el socket del motor de contenedores para detener y arrancar servicios. Con Podman rootless ese socket está en `$XDG_RUNTIME_DIR/podman/podman.sock`, no en `/var/run/docker.sock`:

```bash
systemctl --user enable --now podman.socket     # una sola vez
cd demo
docker compose -f docker-compose.yml -f ../trabajo-so/compose/verify.podman.yml run --rm verify
```

El informe queda en `demo/report/report.html`.

### 3. Pruebas del backend

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/mypy
.venv/bin/pytest -q tests/unit
# las de integración levantan TimescaleDB y Mosquitto en contenedores. Con Podman rootless:
DOCKER_HOST=unix://$XDG_RUNTIME_DIR/podman/podman.sock TESTCONTAINERS_RYUK_DISABLED=true \
  .venv/bin/pytest -q tests/integration
```

### 4. Medir y comparar

```bash
# con la demo levantada, desde la raíz del repo:
trabajo-so/scripts/medir.sh <etiqueta>                   # verify + muestreo de CPU y RAM cada 5 s
python3 trabajo-so/scripts/resumir.py base <etiqueta>    # tabla comparativa
cd backend && .venv/bin/python ../trabajo-so/scripts/openapi.py | diff ../trabajo-so/resultados/base/openapi.json -

# corrida completa desde cero (down -v, up --build, 5 min de calentamiento, medir.sh);
# con un ref de git la hace sobre ese commit en un worktree aparte
trabajo-so/scripts/corrida.sh final-4            # código actual
trabajo-so/scripts/corrida.sh base-4 base-original
python3 trabajo-so/scripts/agrupar.py base=base-2,base-3 final=final-2,final-3   # media ± desviación por grupo
```

## Informe y resultados

- Informe técnico: [`INFORME.md`](INFORME.md)
- Guion de la sustentación: [`GUION.md`](GUION.md)
- Datos y comparación completa: [`resultados/README.md`](resultados/README.md)
- Diapositivas: [`SmartHive-SO.pptx`](SmartHive-SO.pptx), generadas con [`diapositivas/build.js`](diapositivas/build.js) (`npm install && npm run build`)
