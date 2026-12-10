# Informe técnico: refactor del backend de SmartHive

**Curso:** Sistemas Operativos, trabajo final
**Equipo:** _Carlos Forero_, _Karen Michelle Jimenez_, _Jose Luis Cruz_, _Jose David Mesa_, _Sara Galván O_
**Fecha:** diciembre de 2026
**Repositorio:** https://github.com/joseMesa1213/final_so (nuestro trabajo empieza después de la etiqueta `base-original`)

## 1. Problema y objetivo

SmartHive monitorea colmenas de forma remota. Un nodo en la colmena (Raspberry Pi 3B) mide temperatura y humedad y detecta plagas con visión por computador. Envía los resultados por MQTT a un servidor que los guarda, genera alertas y alimenta un panel web. El servidor es un monolito modular en Python que corre como nueve servicios en contenedores: broker MQTT, TimescaleDB, ingestor, worker, API, proxy, frontend, correo y simulador.

El proyecto ya funcionaba, pero tenía un problema de **mantenibilidad**: en el backend, cada archivo de rutas HTTP mezclaba los modelos de datos, las consultas SQL y las reglas del negocio. Además había seis módulos sueltos en la raíz del paquete, y el motor de alertas dependía de la capa HTTP.

**Objetivo:** refactorizar el backend con buenas prácticas **sin cambiar su comportamiento**, y **demostrar con mediciones** contra una línea base (el código original) que el comportamiento y el consumo de recursos se mantienen.

## 2. Fundamentación

### 2.1 Procesos, contenedores y cgroups

Cada servicio corre como un proceso aislado dentro de un contenedor. El aislamiento lo da el kernel con **namespaces**: cada contenedor tiene su propio árbol de procesos (PID), su red, sus puntos de montaje y sus usuarios. Los recursos se contabilizan y limitan con **cgroups v2**: cada contenedor es un grupo de control, y `podman stats` lee de ahí el consumo de CPU y de memoria. Por eso nuestras mediciones de recursos son por contenedor, es decir, por servicio, y no por máquina.

Los servicios se comunican por la red interna de la demo o a través de PostgreSQL. El ingestor avisa al worker con **LISTEN/NOTIFY**, un mecanismo de notificación entre procesos de PostgreSQL. El worker evalúa las reglas cuando recibe un aviso, agrupando ráfagas de avisos en ventanas de 0,5 s, y como mínimo cada 15 s en la demo. Este ciclo explica buena parte de las latencias medidas (sección 4.3).

### 2.2 Contenedores sin privilegios (rootless)

Usamos **Podman rootless**: los contenedores los lanza un usuario normal, sin demonio con permisos de root. Gracias a un *user namespace*, el usuario root dentro del contenedor corresponde a un usuario sin privilegios en el host. Una consecuencia práctica es que el socket de control del motor no está en `/var/run/docker.sock` sino en `$XDG_RUNTIME_DIR/podman/podman.sock`, un directorio en RAM propio del usuario. El verificador de la demo necesita ese socket para detener y arrancar servicios durante las pruebas de resiliencia. Para eso escribimos un archivo de ajuste (`trabajo-so/compose/verify.podman.yml`).

### 2.3 Concurrencia y transacciones en la API

La API usa **asyncio**: un solo proceso con un bucle de eventos atiende muchas peticiones a la vez, alternando entre ellas mientras esperan E/S de la base de datos. Cada petición abre **una transacción** la primera vez que necesita la base de datos. Si la ruta termina bien se confirma, y si lanza una excepción se revierte.

El refactor preserva ese límite transaccional: los servicios y repositorios reciben la misma sesión de la petición y nunca abren otra. Para que esas capas no dependan de la capa HTTP, definimos un **protocolo** `Executor`, que solo exige "ejecutar SQL en la transacción abierta". La transacción de la API (`db/transaction.py`) lo cumple sin declararlo, por **tipado estructural**. Con eso aplicamos la **inversión de dependencias**: las capas internas dependen de una abstracción y no de la implementación HTTP. La misma abstracción permite probar los servicios con una base de datos falsa, sin PostgreSQL.

Las descargas son la excepción al límite transaccional, y ya lo eran antes: el archivo se sigue enviando después de que la ruta termina, así que no puede usar la transacción de la petición. Para ellas definimos un segundo protocolo, `Streamer` ("entregar las filas de una consulta por partes"). Su implementación abre una conexión propia con un **cursor del lado del servidor**, de modo que un rango largo nunca está completo en la memoria del proceso.

### 2.4 Tiempo y orden de eventos

Los identificadores **UUIDv7** empiezan con una marca de tiempo en **milisegundos**, así que se ordenan por momento de creación. Dentro de un mismo milisegundo, el resto del identificador es aleatorio. Una prueba creaba dos fotos seguidas, normalmente en el mismo milisegundo, y luego el filtro las procesaba **en orden de nombre**. El resultado dependía del azar: es una **condición de carrera** causada por la resolución finita del reloj. Lo arreglamos imponiendo el orden: cada foto se procesa antes de crear la siguiente.

### 2.5 Lo que el proyecto ya traía (contexto)

El nodo aplica otros conceptos del curso, que mantuvimos sin cambios:

- **Servicio systemd** con usuario sin privilegios, `MemoryMax=60M` (límite de memoria en su cgroup), `Restart=always` y un `RuntimeDirectory` en RAM para no desgastar la microSD.
- **Apagado limpio**: atiende `SIGTERM` y `SIGINT` para vaciar su cola antes de terminar.
- **Cola persistente en SQLite en modo WAL** con `synchronous=NORMAL`: un commit sobrevive a la muerte del proceso, y un corte de energía puede perder los últimos segundos sin corromper el archivo, a cambio de escribir mucho menos en la tarjeta SD.
- **Reintentos con espera exponencial** en el ingestor (1, 2, 4… hasta 30 s) cuando la base de datos no responde.

## 3. Metodología

Comparamos tres estados del mismo repositorio, en la misma máquina y con el mismo procedimiento:

| Etiqueta | Estado |
|---|---|
| `base` | código original (`base-original`) |
| `refactor` | después del refactor del backend (commit `e087d18`) |
| `final` | después del arreglo de la condición de carrera (commit `7dce6db`), arrancando como un clon recién descargado |
| `completo` | refactor terminado: 11 de 12 grupos de rutas en capas, pruebas de servicios y de arquitectura (commit `6a7bb07`) |

**Entorno:** Fedora 44 (kernel 7.2), Podman 5.8 rootless, 16 CPU, 30 GiB de RAM, Python 3.14.

**Mediciones:**

1. **Contrato HTTP.** Un script (`trabajo-so/scripts/openapi.py`) genera el esquema OpenAPI completo de la API: 38 rutas y 39 modelos, con parámetros, tipos y respuestas. El de antes y el de después se comparan con `diff`. Si son idénticos, ningún cliente puede notar el cambio.
2. **Calidad.** Linter y formato (`ruff`), tipos estáticos en modo estricto (`mypy --strict`), pruebas unitarias (113 en el original, 155 al final) y 124 pruebas de integración contra PostgreSQL y Mosquitto reales en contenedores.
3. **Sistema completo.** El verificador de la demo hace 138 comprobaciones de punta a punta: ingesta, alertas, correo, caída del broker, caída del ingestor, reinicio de la API, backup y restauración, *rate limit* y límite de subida. Mientras tanto, `trabajo-so/scripts/medir.sh` muestrea cada 5 s la CPU y la memoria del cgroup de cada contenedor.
4. **Repetición.** 11 corridas completas en tres tandas: 5 del código original y 6 del nuevo. La segunda y la tercera tanda se hicieron intercaladas (original, nuevo, original, nuevo) con `trabajo-so/scripts/corrida.sh`: stack limpio, 300 s de espera y verificador. La tercera compara el original con el refactor completo. Se resumen con media, desviación estándar y rango (`agrupar.py`).
5. **Intermitencia.** Las pruebas sospechosas se corrieron 10 veces sobre el código original y 10 sobre el corregido.

## 4. Resultados

### 4.1 El refactor

| Cambio | Detalle |
|---|---|
| Módulos sueltos → paquetes | `demo/` (datos de demostración), `jobs/` (trabajo en segundo plano), `media/` (miniaturas y almacenamiento de imágenes) |
| Capas en 11 de 12 grupos de rutas | `routes` (HTTP) → `services` (reglas) → `repositories` (SQL) → `Executor`. Solo `health` queda como está, a propósito: es un `SELECT 1` de diagnóstico con su propia conexión, sin reglas que separar |
| Errores sin HTTP | los servicios lanzan `Unauthorized`, `Forbidden`, `NotFound`, `Conflict`, `TooLarge`, `UnsupportedMedia` e `Invalid`, y la capa API los traduce a la misma respuesta de antes (401, 403, 404, 409, 413, 415 o 422) |
| Dependencia invertida eliminada | nada fuera de la capa API la importa: el motor de alertas, el ingestor y los servicios dependen de `Executor`, y las funciones de hash pasaron a `security.py` |
| Pruebas unitarias de los servicios | 35 pruebas con una base de datos falsa que cumple `Executor`: visibilidad por rol, transiciones de alertas, rotación y reutilización del token de refresco, subida idempotente de imágenes. Corren en un segundo |
| Prueba de arquitectura | lee los imports con `ast` y falla, con archivo y línea, si una capa importa hacia arriba |

| | original | después |
|---|---|---|
| Líneas en los archivos de rutas (`api/routes/`) | 1756 | **743** |
| Llamadas a SQL (`text()`) en las rutas | 51 | **1** (`health`) |
| Pruebas unitarias | 113 | **155** |

Por ejemplo, el archivo de rutas de colmenas pasó de 197 líneas con todo mezclado a 58, y el de imágenes, de 258 a 103 líneas que solo manejan HTTP.

### 4.2 Comportamiento y calidad

| | base | refactor | final | completo |
|---|---|---|---|---|
| Esquema OpenAPI | referencia | **idéntico byte a byte** | idéntico | **idéntico** |
| ruff, mypy --strict | sin errores | sin errores | sin errores | sin errores |
| Pruebas unitarias | 113/113 | 113/113 | 113/113 | **155/155** |
| Pruebas de integración | — | — | — | 123 pasan, 1 omitida |
| Verificador de punta a punta | 138/138 | 138/138 | **138/138** | **138/138** (2 de 2) |
| Prueba de imágenes, 10 repeticiones | falla 1 de 10 | — | **pasa 10 de 10** | — |

La prueba de imágenes fallaba al azar por la condición de carrera de la sección 2.4.

### 4.3 Recursos (cgroups durante el verificador)

| Servicio | RAM máx. base (MiB) | RAM máx. refactor (MiB) | CPU media base | CPU media refactor |
|---|---|---|---|---|
| api | 93 | 76 | 2,8 % | 5,0 % |
| db (TimescaleDB) | 249 | 248 | 3,0 % | 3,0 % |
| simulator | 198 | 197 | 22,0 % | 21,6 % |
| worker | 73 | 74 | 2,0 % | 1,8 % |
| ingest | 49 | 49 | 0,7 % | 0,8 % |
| **Suma de picos de RAM (9 servicios)** | **728** | **708** | | |

El porcentaje de CPU es sobre un núcleo. La tabla completa está en `trabajo-so/resultados/README.md`.

**Análisis de la CPU de la API.** La media sube de 2,8 % a 5,0 %, y no lo dejamos pasar sin explicación. Toda la diferencia sale de **dos muestras** de los últimos 15 s del verificador. En esa fase se reinicia la API, con lo que Python vuelve a cargar todos los módulos, y se prueban seis inicios de sesión fallidos. Cada uno calcula un hash **Argon2id**, un algoritmo diseñado a propósito para consumir mucha CPU y memoria y así frenar los ataques de fuerza bruta. Los picos aparecen en las dos corridas en ese mismo momento: 30,5 % y 23,9 % en la base, 84,5 % y 131,1 % en el refactor.

Como el muestreo toma una foto cada 5 s, la altura del pico depende de en qué instante cae la foto: es un efecto de **muestreo**, no un cambio de comportamiento. **Sin esa fase**, en esa primera corrida la API consume 2,19 % en la base y 2,39 % en el refactor: 0,2 puntos sobre un núcleo. Las corridas repetidas (abajo) confirman que es ruido. Era lo esperable, porque el SQL es el mismo y el refactor solo agrega unas pocas llamadas a funciones por petición.

**Corridas repetidas: dos tandas y comparación controlada.** Al repetir, la CPU de *todos* los servicios bajó más o menos a la mitad entre la primera tanda (3 corridas) y la segunda (4 corridas), en las dos versiones por igual. Por ejemplo, el simulador pasó de ~22 % a ~11 %, y su código es idéntico en ambas. Lo que cambió fue el entorno de la máquina, probablemente la frecuencia de la CPU o el perfil de energía, porque el porcentaje que reporta el cgroup es tiempo de CPU sobre tiempo real. Por eso la comparación válida es dentro de la segunda tanda, intercalada y con el mismo protocolo:

| Métrica (2.ª tanda) | Original (n=2) | Nuevo (n=2) |
|---|---|---|
| CPU media de la API sin la fase final | **1,16 ± 0,04 %** | **1,13 ± 0,01 %** |
| CPU media total de los servicios | 17,7 ± 0,3 % | 16,9 ± 0,7 % |
| Suma de picos de RAM | 693,5 ± 0,4 MiB | 692,1 ± 3,9 MiB |

**El refactor no cambia el consumo de recursos**: la diferencia es menor que la variación entre corridas de una misma versión.

**Tercera tanda: el refactor completo.** Con las 11 rutas en capas repetimos la comparación con el mismo protocolo, intercalada (original, completo, original, completo):

| Métrica (3.ª tanda) | Original (n=2) | Completo (n=2) |
|---|---|---|
| CPU media de la API sin la fase final | **1,14 ± 0,01 %** | **1,14 ± 0,02 %** |
| CPU media total de los servicios | 16,0 ± 0,2 % | 16,9 ± 0,7 % |
| Suma de picos de RAM sin la fase final | 711,4 ± 0,2 MiB | 703,1 ± 4,1 MiB |
| Verificador | 138 y 138 | 138 y 138 |

La CPU de la API es la misma hasta el segundo decimal. Medimos la RAM sin la fase final porque en una corrida del refactor completo la suma de picos dio 738 MiB. Ese valor sale de **una sola muestra**: la última, durante los inicios de sesión fallidos, en la que la API pasó de 72 a 109 MiB. Cada hash Argon2id reserva 64 MiB por diseño, y si la foto cae a mitad de un hash, la API aparece con esa memoria de más. Es el mismo efecto de muestreo que el pico de CPU de la primera corrida; sin esa fase, la suma de esa corrida es la más baja de las cuatro (700 MiB). El detalle de las 11 corridas está en `trabajo-so/resultados/README.md`.

**Latencias.** La alerta de Varroa tardó 36 s en la base, 68 s en el refactor y 52 s en la versión final. En otra corrida de la línea base había tardado 161 s. Estas latencias no miden la API: las dominan el ciclo de 15 s del worker y el azar del simulador, que decide cuándo aparece cada plaga. La imagen del avispón tardó en aparecer 2 y 4 s en el original y 8 y 8 s en el nuevo, en la segunda tanda, y el correo, que la adjunta, sigue la misma tendencia. No la atribuimos al refactor por tres razones:
- la ruta de imágenes no cambió: `images.py` solo cambió un import y la miniatura se movió de carpeta sin tocar su contenido;
- el verificador mide en saltos de 2 s;
- con todas las corridas, los rangos se solapan (2–10 s y 8–14 s).

Era una diferencia observada y **no concluyente**, y la tercera tanda la resolvió: con la ruta de imágenes ya en capas, la imagen tardó 2 y 12 s en el original y 2 y 12 s en el refactor completo. Depende de cuándo el simulador genera el avispón, no del código de la API.

**Una comprobación intermitente del verificador.** En una corrida del código original, el verificador dio 137/138 al comprobar que «el broker conserva la cola mientras el ingestor está caído». **No se perdieron datos.** Los logs de mosquitto muestran que restauró la sesión persistente del ingestor y le entregó los mensajes que se acumularon mientras estuvo caído, y las lecturas están en la base. La causa está en el verificador: cuenta las lecturas de una ventana de 28 s y exige 3, pero los nodos envían cada 10 s, así que según la fase entran 3 o solo 2. Esta vez la tercera quedó fuera por 27 ms. Lo arreglamos después de terminar las mediciones, para no cambiar el instrumento a mitad de la comparación: la ventana pasa a 30 s, que con un ciclo de 10 s siempre contiene 3 lecturas, y se sigue exigiendo 3.

## 5. Limitaciones

- **Pocas repeticiones.** Cada comparación controlada usa 2 corridas por versión. Alcanza para descartar diferencias grandes, no para detectar diferencias muy pequeñas. Las 11 corridas se hicieron en tres tandas, y entre la primera y la segunda cambiaron las condiciones de la máquina.
- **Muestreo cada 5 s.** No captura bien los picos cortos, como el de Argon2, ni en CPU ni en memoria.
- **Hardware.** Todo corre en un portátil con nodos simulados, no en una Raspberry Pi real. El proyecto original plantea una prueba de estabilidad de 48 h que no hicimos: nuestras corridas duran unos 7 min.
- **Pruebas de los servicios con una base falsa.** Comprueban las decisiones de cada servicio, no el SQL: que una transición de estado de una alerta esté permitida lo decide la cláusula `WHERE` de la consulta, y eso lo cubren las pruebas de integración.
- **Una prueba sigue siendo intermitente.** `test_anomalies` fija la hora al importar el archivo y falló 1 de 10 veces, igual en la base y en el refactor. No capturamos la traza de esa falla y preferimos no adivinar la causa.

## 6. Conclusiones

1. **El refactor no cambió el comportamiento.** El contrato HTTP es idéntico byte a byte, las 138 comprobaciones de punta a punta pasan y el consumo de recursos queda dentro del ruido, tanto con 4 rutas en capas como con 11. El backend quedó organizado por responsabilidades, con dependencias en un solo sentido que una prueba comprueba en cada corrida.
2. **Medir obliga a explicar.** El aumento aparente de CPU de la API, y después uno de RAM, resultaron ser efectos de muestreo sobre un pico que ya existía (Argon2). Al repetir, apareció además un efecto del entorno que afectaba a todos los servicios por igual. Solo las comparaciones intercaladas y controladas permitieron concluir que el consumo es el mismo (CPU de la API: 1,16 % contra 1,13 % y, con el refactor completo, 1,14 % contra 1,14 %).
3. **Las pruebas intermitentes suelen ser problemas de tiempo.** Las tres que encontramos dependían del reloj: la resolución de milisegundos de UUIDv7, una hora fijada al importar el archivo y una ventana de 28 s que contiene 2 o 3 lecturas de un ciclo de 10 s según la fase.

**Trabajo futuro:**
- correr varias repeticiones de cada medición y muestrear más rápido;
- aplicar límites de cgroups parecidos a los de una Raspberry Pi 3B (1 GB de RAM, 4 núcleos) para estimar el comportamiento en el hardware real;
- hacer la prueba de estabilidad de 48 h.

## Reproducción

Todas las instrucciones están en [`trabajo-so/README.md`](README.md), y los datos y la comparación completa en [`trabajo-so/resultados/`](resultados/).
