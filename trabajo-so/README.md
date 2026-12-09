# SmartHive: trabajo final de Sistemas Operativos

Este repositorio es una **copia de trabajo** de [SmartHive](https://github.com/endlessconflict/SmartHive), un sistema de monitoreo de colmenas con visión en el borde. Lo usamos como proyecto final del curso de Sistemas Operativos.

> **Alcance:** todo lo que se agrega aquí es solo para la materia y la sustentación. No se contribuye al proyecto original ni se toca su repositorio, su base de datos ni su despliegue. El historial hasta la etiqueta `base-original` pertenece al equipo de SmartHive. Nuestro trabajo empieza después.

## Objetivo

1. **Refactor del backend** (`backend/src/smarthive`) para aplicar buenas prácticas, sin cambiar el comportamiento.
2. **Completar lo que faltaba** para que el sistema se pueda reproducir y demostrar en Linux con Podman sin privilegios y SELinux activo.
3. **Medir** el sistema antes y después, y comparar.

## Qué hicimos

| Commit | Cambio |
|---|---|
| `13c8844` | Los seis módulos sueltos de la raíz del paquete pasan a `demo/`, `jobs/` y `media/` |
| `3ea399c` | Apiarios y colmenas: capas `schemas/` → `services/` → `repositories/`, con rutas solo HTTP |
| `e087d18` | Alertas y nodos en capas; errores de servicio sin HTTP; el motor de alertas deja de depender de la capa API |
| `cca8cc0` | Opción `z` de SELinux en los montajes de la demo, `infra/` y las pruebas |
| `7dce6db` | Arreglo de la condición de carrera de `test_node_images` (UUIDv7 en el mismo milisegundo) |

### Arquitectura del backend después del refactor

```
smarthive/
  api/routes/     HTTP: parámetros, cursores y códigos de respuesta
  services/       reglas: quién ve qué, transiciones de estado, validaciones
  repositories/   todo el SQL de cada recurso
  schemas/        modelos Pydantic de petición y respuesta (el contrato OpenAPI)
  db/executor.py  protocolo Executor: "algo que ejecuta SQL en la transacción abierta"
  alerts/ ingest/ contracts/   (sin cambios de estructura)
  demo/ jobs/ media/           (antes, módulos sueltos)
```

Las dependencias van en un solo sentido: `routes → services → repositories → Executor`. Los servicios no conocen HTTP: lanzan `NotFound`, `Conflict` o `Invalid`, y `api/errors.py` los traduce a la misma respuesta `problem+json` de antes.

## Conceptos de Sistemas Operativos presentes en el proyecto

| Concepto | Dónde aparece |
|---|---|
| Procesos aislados, *namespaces* y *cgroups* | Cada servicio de `demo/docker-compose.yml` es un contenedor; sus límites y consumo se leen de su cgroup (`podman stats`) |
| Control de acceso obligatorio (SELinux) | Los contenedores corren en el dominio `container_t` y solo pueden leer archivos con la etiqueta `container_file_t` (de ahí la opción `z`) |
| Contenedores sin privilegios (rootless) | Podman corre como usuario normal; el socket está en `$XDG_RUNTIME_DIR` |
| Señales y apagado limpio | El nodo atiende `SIGTERM` y vacía su cola antes de salir (`edge/raspberry/pi_node`) |
| Servicios del sistema | Unidad systemd del nodo con `MemoryMax`, `Restart=always` y `RuntimeDirectory` en RAM |
| Persistencia y E/S | Cola local en SQLite (*outbox*) que sobrevive a reinicios; `tmpfs` para no desgastar la microSD |
| Tiempo y orden de eventos | Condición de carrera por la resolución de milisegundos de UUIDv7; reloj sin RTC en la Pi |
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
- Diapositivas: [`SmartHive-SO.pptx`](SmartHive-SO.pptx)
