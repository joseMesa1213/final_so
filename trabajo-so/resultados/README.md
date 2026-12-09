# Resultados

Comparamos el sistema **antes** del refactor del backend (`base`, etiqueta git `base-original`) y **después** (`refactor`, commit `e087d18`), con el mismo procedimiento y en la misma máquina.

**Pregunta:** ¿el refactor cambió el comportamiento, la calidad o el consumo de recursos del sistema?

**Respuesta corta:** no. El contrato HTTP es idéntico byte a byte, el sistema completo pasa las mismas 138 comprobaciones y, en la comparación controlada de corridas repetidas, el consumo de CPU y memoria es igual (CPU de la API 1,16 % contra 1,13 %; RAM 693,5 contra 692,1 MiB).

## Metodología

1. **Contrato de la API:** `trabajo-so/scripts/openapi.py` genera el esquema OpenAPI (todas las rutas, parámetros, modelos y respuestas). Se compara el de antes con el de después con `diff`.
2. **Calidad del backend:** linter y formato (`ruff`), tipos (`mypy --strict`) y pruebas unitarias y de integración (`pytest`). Las de integración levantan TimescaleDB y Mosquitto reales en contenedores.
3. **Prueba de punta a punta:** se parte de un stack limpio (`docker compose down -v && docker compose up -d --build`) y se corre `trabajo-so/scripts/medir.sh <etiqueta>`, que:
   - ejecuta el verificador de la demo (`verify`): 138 comprobaciones de ingesta, alertas, correo, caída del broker, caída del ingestor, reinicio de la API, backup y restauración, *rate limit* y límite de subida;
   - mientras tanto, muestrea cada 5 s la CPU y la memoria de cada contenedor con `podman stats`. Los valores vienen de los **cgroups** de cada contenedor.
4. **Resumen:** `python3 trabajo-so/scripts/resumir.py base refactor`.

Entorno: Fedora 44 (kernel 7.2), Podman 5.8 rootless con SELinux en modo Enforcing, 16 CPU, 30 GiB de RAM, Python 3.14.

## Primera comparación (una corrida por versión)

### Contrato y calidad

| | base | refactor |
|---|---|---|
| OpenAPI (38 rutas, 39 esquemas) | referencia | **idéntico byte a byte** |
| ruff y formato | sin errores | sin errores |
| mypy --strict | sin errores (101 archivos) | sin errores (121 archivos) |
| Pruebas unitarias | 113/113 | 113/113 |
| Pruebas de integración | 112 pasan, 1 omitida, 11 fallan | 113 pasan, 1 omitida, 10 fallan |
| `verify` de punta a punta | **138/138** (416 s) | **138/138** (413 s) |

Las 10 fallas comunes son de SELinux: el contenedor de mosquitto no puede leer los archivos montados desde el host. La falla número 11 de la línea base es una prueba intermitente que no depende del refactor. Las dos se explican en [Hallazgos](#hallazgos).

### Recursos por contenedor (cgroups, durante `verify`)

| Contenedor | base: CPU media / máx (%) | base: RAM media / máx (MiB) | refactor: CPU media / máx (%) | refactor: RAM media / máx (MiB) |
|---|---|---|---|---|
| api | 2.8 / 30.5 | 70 / 93 | 5.0 / 131.1 | 71 / 76 |
| caddy | 0.1 / 0.1 | 15 / 18 | 0.1 / 0.1 | 14 / 17 |
| db | 3.0 / 3.1 | 239 / 249 | 3.0 / 3.1 | 239 / 248 |
| frontend | 0.0 / 0.1 | 26 / 31 | 0.0 / 0.1 | 26 / 30 |
| ingest | 0.7 / 18.7 | 49 / 49 | 0.8 / 25.0 | 49 / 49 |
| mailpit | 0.0 / 0.0 | 10 / 13 | 0.0 / 0.0 | 10 / 11 |
| mosquitto | 0.1 / 0.6 | 4 / 4 | 0.2 / 6.2 | 3 / 5 |
| simulator | 22.0 / 23.3 | 185 / 198 | 21.6 / 22.6 | 185 / 197 |
| worker | 2.0 / 2.1 | 71 / 73 | 1.8 / 1.9 | 71 / 74 |
| **Suma de picos de RAM** | | **728 MiB** | | **708 MiB** |

El porcentaje de CPU es sobre un núcleo (100 % = 1 CPU).

**Interpretación de la CPU de la API.** La media de la API sube de 2,8 % a 5,0 %, pero esa diferencia sale de **dos muestras** de los últimos 15 s de `verify`. En esa fase se reinicia la API (Python vuelve a cargar todos los módulos) y se prueban seis inicios de sesión fallidos. Cada intento calcula un hash **Argon2**, que por diseño consume mucha CPU para frenar los ataques de fuerza bruta. Los picos aparecen en las dos corridas en ese mismo momento:

| | base | refactor |
|---|---|---|
| Picos en la fase final | 30,5 % y 23,9 % | 84,5 % y 131,1 % |
| Media de la API **sin** la fase final (79 muestras) | 2,19 % | 2,39 % |
| Máximo de la API **sin** la fase final | 2,3 % | 2,5 % |

`podman stats` toma una foto cada 5 s. Que el pico de Argon2 salga en 30 % o en 131 % depende de en qué instante cae esa foto, es decir, de un efecto de muestreo. Fuera de esa fase, la diferencia es de 0,2 puntos sobre un núcleo, dentro del ruido de una sola corrida. **No hay evidencia de que el refactor cambie el consumo.** Era lo esperable: el SQL es el mismo y solo se agregan unas pocas llamadas a funciones de Python por petición.

### Latencias medidas por `verify` (s)

| | base | refactor |
|---|---|---|
| Imagen del avispón visible en la API | 10.1 | 14.1 |
| Alerta del avispón abierta | 2.0 | 0.0 |
| Correo del avispón entregado | 30.4 | 30.4 |
| Alerta de Varroa abierta | 36.2 | 68.3 |
| Nodo de nuevo en línea | 2.0 | 2.0 |
| Hueco rellenado tras volver el broker | 20.1 | 22.1 |

Estas latencias **no miden la API**. Están dominadas por los ciclos de los procesos:
- el worker revisa las reglas cada 15 s;
- el simulador genera las detecciones al azar;
- la alerta de Varroa espera a que el índice supere el 3 %.

Por eso varían mucho entre corridas: en una corrida de la línea base del 2026-11-20, la alerta de Varroa tardó 161 s. Ninguna está cerca de un umbral que haga fallar `verify`.

## Corridas repetidas (7 en total)

Para no depender de una sola corrida, se hicieron 4 más con `trabajo-so/scripts/corrida.sh`. Cada una parte de un stack limpio, espera 300 s tras quedar sana la API y luego corre `verify`. Se intercalaron versiones para que una deriva de la máquina no favoreciera a ninguna: `base-2`, `final-2`, `base-3`, `final-3`.

- **Original** (código `base-original`): `base`, `base-2`, `base-3`.
- **Nuevo** (backend refactorizado): `refactor`, `final`, `final-2`, `final-3`. `final` difiere de `refactor` solo en la opción `z` y en la prueba arreglada; el backend es el mismo.

Comparación: `python3 trabajo-so/scripts/agrupar.py original=base,base-2,base-3 nuevo=refactor,final,final-2,final-3`.

### Por corrida

| | base | base-2 | base-3 | refactor | final | final-2 | final-3 |
|---|---|---|---|---|---|---|---|
| verify aprobados | 138 | **137** | 138 | 138 | 138 | 138 | 138 |
| CPU media api (%) | 2.8 | 1.9 | 3.6 | 5.0 | 3.9 | 2.2 | 2.6 |
| CPU media api sin últimos 20 s (%) | 2.2 | 1.2 | 1.1 | 2.4 | 2.8 | 1.1 | 1.1 |
| CPU media total de los servicios (%) | 30.7 | 17.5 | 17.9 | 32.5 | 31.6 | 16.4 | 17.4 |
| Suma de picos de RAM (MiB) | 728 | 694 | 693 | 708 | 708 | 695 | 689 |
| Imagen del avispón visible (s) | 10.1 | 2.0 | 4.0 | 14.1 | 10.1 | 8.0 | 8.0 |
| Correo del avispón (s) | 30.4 | 24.2 | 14.2 | 30.4 | 28.4 | 28.2 | 26.2 |
| Alerta de Varroa (s) | 36.2 | 106.4 | 116.4 | 68.3 | 52.3 | 102.4 | 106.4 |

### Efecto del entorno: dos tandas distintas

La CPU de **todos** los servicios cae más o menos a la mitad entre las 3 primeras corridas (`base`, `refactor`, `final`) y las 4 siguientes, en las dos versiones por igual:

| Servicio | 1.ª tanda | 2.ª tanda |
|---|---|---|
| simulator | ~22 % | ~11 % |
| db | ~3,0 % | ~1,7 % |
| worker | ~2,0 % | ~0,9 % |

El código del simulador es idéntico en las dos versiones, así que lo que cambió fue el entorno de la máquina: probablemente la frecuencia de la CPU o el perfil de energía del portátil, ya que el porcentaje de `podman stats` es tiempo de CPU sobre tiempo real. Por eso **la comparación válida es dentro de la segunda tanda**, que se hizo intercalada y con el mismo protocolo.

### Comparación controlada (2.ª tanda, intercalada)

| Métrica | Original (`base-2`, `base-3`) | Nuevo (`final-2`, `final-3`) |
|---|---|---|
| CPU media api sin últimos 20 s (%) | **1,16 ± 0,04** | **1,13 ± 0,01** |
| CPU media total de los servicios (%) | 17,7 ± 0,3 | 16,9 ± 0,7 |
| Suma de picos de RAM (MiB) | 693,5 ± 0,4 | 692,1 ± 3,9 |
| verify aprobados | 137 y 138 | 138 y 138 |

**El refactor no cambia el consumo de recursos.** La diferencia en la CPU de la API es de 0,03 puntos, menor que la variación entre corridas de una misma versión.

**Latencia de la imagen del avispón.** Fue de 2 y 4 s en el original y de 8 y 8 s en el nuevo, y el correo, que adjunta esa imagen, sigue la misma tendencia. Hay tres razones para no atribuírsela al refactor:
- la ruta de imágenes **no cambió**: `images.py` solo cambió un import y `media/thumbnails.py` se movió sin tocar su contenido;
- `verify` consulta cada 2 s, así que estas latencias se miden en saltos de 2 s;
- con todas las corridas, los rangos se solapan: 2–10 s en el original y 8–14 s en el nuevo.

Lo reportamos como **diferencia observada, no concluyente**: habría que hacer más repeticiones para confirmarla o descartarla.

## Después del paso 4: SELinux y condición de carrera

Dos arreglos fuera del refactor (commits `cca8cc0` y `7dce6db`):

| | base | refactor | paso 4 |
|---|---|---|---|
| Pruebas de integración | 112 pasan, 11 fallan | 113 pasan, 10 fallan | **123 pasan, 0 fallan** (1 omitida) |
| Duración de la batería de integración | 296 s | 296 s | **80 s** |
| `test_node_images` (10 corridas) | falla al azar (1 de 10; 2 de 2 en la línea base) | — | 10 de 10 |
| Demo en un clon nuevo con SELinux | mosquitto y caddy en bucle de reinicios; hace falta `chcon` a mano | igual | arranca sola |

**Prueba final de reproducibilidad (`final/`):** se devolvieron las etiquetas por defecto a los archivos (`restorecon -F`) y se levantó la demo desde cero (`down -v`, `up -d`), sin ningún arreglo manual. Todos los servicios arrancaron y `verify` dio **138/138**. La suma de los picos de RAM fue de 708 MiB, igual que en `refactor`.

La batería tardaba 296 s porque cada una de las pruebas del broker esperaba 120 s a un mosquitto que nunca arrancaba. Con la opción `z`, el motor de contenedores reetiqueta los archivos montados como `container_file_t` y el broker los puede leer.

**Cómo se reprodujo el problema y su arreglo:**

```text
$ restorecon -F infra/caddy/Caddyfile infra/mosquitto/mosquitto.conf infra/mosquitto/acl
$ ls -Z ...                           -> user_home_t   (como en un clon recién descargado)
$ docker compose up -d                (sin la opción z)
caddy      | reading config from file: open /etc/caddy/Caddyfile: permission denied
mosquitto  | Error: Unable to open config file '/mosquitto/config/mosquitto.conf'.   -> Exited (3)
$ docker compose up -d                (con :ro,z en los montajes)
$ ls -Z ...                           -> container_file_t, puesto por el motor
caddy: Up, mosquitto: Up, dashboard HTTP 200
```

## Hallazgos

1. **SELinux y montajes de contenedores.** Con Podman rootless y SELinux en modo Enforcing, los archivos del repositorio tienen la etiqueta `user_home_t` y los temporales `user_tmp_t`. Un contenedor (con el dominio `container_t`) no puede leer ninguno de los dos. Esto afectaba a mosquitto y caddy en la demo y a 10 pruebas de integración. En el CI del proyecto (Ubuntu, sin SELinux) no se nota. **Arreglado** con la opción `z` (ver arriba).
2. **Condición de carrera en `test_node_images`.**
   - La cámara simulada nombra cada cuadro con un **UUIDv7**, que se ordena por milisegundo, pero dentro del mismo milisegundo el orden es aleatorio.
   - La prueba toma dos fotos seguidas (avispón y abejas) en el mismo milisegundo, y el filtro las procesa en orden de nombre.
   - Más o menos la mitad de las veces procesa primero la de abejas. Como todavía no se había guardado ninguna foto, la marca `periodic` en lugar de `sample`, y la prueba falla.
   - Falló en la línea base y pasó después del refactor sin que se tocara ese código.
   - **Arreglado**: cada foto se procesa antes de tomar la siguiente.
3. **Prueba dependiente de la hora en `test_anomalies`.** Fija `NOW = datetime.now()` al importar el archivo, mientras partes del sistema usan `now()` de la base de datos. Falló 1 de 10 veces, igual en la base y en el refactor. **Sin arreglar**: no se capturó el error de esa corrida y no se quiso adivinar la causa.
4. **Comprobación intermitente del propio verificador.** En `base-2` (código original), `verify` dio 137/138: «ingestor restarted: the broker kept its queue, nothing was lost (0 readings)». **No se perdieron datos.** Lo confirman los logs de mosquitto y la base de datos:
   - mosquitto guardó su base al detenerse y restauró la sesión persistente del ingestor (`Restored 1 clients`, `CONNACK (1, 0)`, es decir, sesión presente);
   - el broker le entregó al ingestor, al volver, las 4 publicaciones que hicieron los nodos mientras estuvo caído;
   - esas lecturas están en la base de datos.

   La causa está en el verificador. Cuenta las lecturas de una ventana de **28 s** y exige **al menos 3**, pero los nodos envían cada **10 s**. Según la fase, la ventana contiene 3 lecturas o solo 2 (más o menos 1 de cada 5 veces). En esta corrida la tercera lectura quedó fuera por **27 ms**. Con 2, el verificador espera 120 s y reporta «0».

   A eso se sumó que el ingestor reconectó al broker 18 s tarde, porque su espera exponencial ya iba en el máximo (30 s), y `verify` lo detuvo 2 s después.

   **Arreglo (después de las 7 corridas, para no cambiar el instrumento a mitad de la comparación):** la ventana pasa a 30 s (`t1+3 s` a `t1+33 s`) y se siguen exigiendo 3 lecturas. Con lecturas cada 10 s, una ventana de 30 s contiene 3 sin importar la fase, así que la comprobación no se relaja: solo deja de depender del azar. Corrida de control con el arreglo, desde cero: `verify-30s`, **138/138** («3 readings from 30 s while it was down»).
5. **Dependencia invertida en el original.** El motor de alertas (`alerts/store.py`) importaba `Db` de la capa HTTP (`api.deps`). Tras el refactor depende solo del protocolo `Executor`.

## Limitaciones

- **Siete corridas en dos tandas con condiciones distintas de la máquina.** La comparación controlada usa 2 corridas por versión. Alcanza para descartar diferencias grandes, no para detectar diferencias muy pequeñas.
- El muestreo cada 5 s no captura bien los picos cortos, como el de Argon2.
- Las latencias de `verify` se miden cada 2 s y dependen del azar del simulador y del ciclo del worker.
- Todo corre en un portátil con simuladores, no en una Raspberry Pi real. Las corridas son cortas (unos 7 min), no la prueba de 48 h que plantea el proyecto (BE10).
- El refactor en capas cubre 4 de los 12 grupos de rutas: apiarios, colmenas, nodos y alertas. El resto queda como trabajo futuro, con el patrón ya demostrado.
