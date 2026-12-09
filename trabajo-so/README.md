# SmartHive: trabajo final de Sistemas Operativos

Este repositorio es una **copia de trabajo** de [SmartHive](https://github.com/endlessconflict/SmartHive), un sistema de monitoreo de colmenas con visión en el borde. Lo usamos como proyecto final del curso de Sistemas Operativos.

> **Alcance:** todo lo que se agrega aquí es solo para la materia y la sustentación. No se contribuye al proyecto original ni toca su repositorio, su base de datos ni su despliegue. El historial anterior a la etiqueta `base-original` pertenece al equipo de SmartHive. Nuestro trabajo empieza después.

## Objetivo

1. **Refactor del backend** (`backend/src/smarthive`) para aplicar buenas prácticas: separar rutas, servicios y acceso a datos, y organizar los módulos sueltos, sin cambiar el comportamiento.
2. **Completar lo que falta** para poder demostrarlo: que la demo se reproduzca en Linux con Podman sin privilegios y SELinux activo, y medir el sistema antes y después del refactor.

## Conceptos de Sistemas Operativos presentes en el proyecto

| Concepto | Dónde aparece |
|---|---|
| Procesos aislados, *namespaces* y *cgroups* | Cada servicio de `demo/docker-compose.yml` es un contenedor con sus propios límites |
| Señales y apagado limpio | El nodo atiende `SIGTERM` y vacía su cola antes de salir (`edge/raspberry/pi_node`) |
| Servicios del sistema | Unidad systemd del nodo con `MemoryMax`, `Restart=always` y `RuntimeDirectory` en RAM |
| Persistencia y E/S | Cola local en SQLite (*outbox*) que sobrevive a reinicios; `tmpfs` para no desgastar la microSD |
| Drivers y kernel | El sensor DHT11 se lee con el driver IIO del kernel (sysfs) |
| Concurrencia | `asyncio` en el backend, hilos de onnxruntime, cliente MQTT |
| Seguridad | TLS mutuo, ACL por nodo, etiquetas SELinux en los montajes |

## Estructura de esta carpeta

```
trabajo-so/
  README.md        este documento
  scripts/         scripts de medición
  resultados/      métricas de la línea base y del refactor
```

## Cómo reproducir

Requisitos: Linux con Docker o Podman (más Compose), unos 6 GB de RAM libres y los puertos 8080, 8090, 8025 y 8883 libres.

```bash
cd demo
docker compose up -d --build     # unos 40 s cuando las imágenes ya están construidas
docker compose ps -a             # api healthy; pki, migrate y bootstrap en Exited (0)
```

- Dashboard: http://localhost:8080 (`demo@smarthive.dev` / `SmartHive-Demo-2026`)
- Panel de control de la simulación: http://localhost:8090
- Correos de alerta (mailpit): http://localhost:8025

Las instrucciones específicas para Podman y SELinux, y las de la medición, se agregan en las secciones siguientes a medida que avanzamos.

## Línea base

Ver [`resultados/`](resultados/).
