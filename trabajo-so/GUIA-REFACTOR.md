# Guía de estudio: el refactor del backend de SmartHive

> Para el equipo. Explica **qué** hicimos, **cómo** lo hicimos y **por qué**, paso a paso, para que cualquiera pueda explicarlo y responder preguntas en la sustentación.
> Los detalles técnicos y las tablas completas están en [`INFORME.md`](INFORME.md) y [`resultados/README.md`](resultados/README.md). Esta guía es la versión "para estudiar".

---

## 0. Resumen en un minuto

- **Qué es SmartHive:** un sistema IoT que monitorea colmenas. Un nodo (Raspberry Pi) mide temperatura, humedad y peso y detecta plagas con visión por computador (Varroa, avispón). Manda todo por **MQTT** a un servidor que lo guarda, genera **alertas** (en la app y por correo) y alimenta un **panel web**.
- **Qué nos pidieron:** un **refactor del backend con buenas prácticas** y dejar el proyecto listo para sustentar.
- **Qué problema tenía el backend:** cada archivo de rutas HTTP mezclaba tres cosas: los **modelos de datos**, el **SQL** y las **reglas del negocio**. Además había módulos sueltos en la raíz del paquete, y el motor de alertas dependía de la capa HTTP.
- **Qué hicimos:** separamos el backend en **capas** (rutas → servicios → repositorios → base de datos) en **11 de 12** grupos de rutas.
- **Cómo demostramos que no rompimos nada:**
  1. El **contrato de la API (OpenAPI) es idéntico byte a byte** antes y después.
  2. Todas las pruebas pasan: **155 unitarias** (antes 113) y **123 de integración**.
  3. El verificador de punta a punta da **138/138**.
  4. Medimos CPU y RAM de cada contenedor (vía **cgroups**) en **11 corridas**: **el consumo es el mismo** (CPU de la API: 1,14 % contra 1,14 %).
- **Cifras para recordar:**

| | Original | Después |
|---|---|---|
| Líneas en los archivos de rutas | 1756 | **743** |
| Llamadas a SQL dentro de las rutas | 51 | **1** (solo `health`) |
| Pruebas unitarias | 113 | **155** |
| Contrato OpenAPI | 38 rutas, 39 modelos | **idéntico** |
| Verificador de punta a punta | 138/138 | **138/138** |
| CPU media de la API (3.ª tanda) | 1,14 % | **1,14 %** |

---

## 1. Contexto y reglas del trabajo

### 1.1 De dónde sale el código
SmartHive lo construyó otro equipo de estudiantes. Nosotros **no tocamos nada de ellos**: ni sus repositorios, ni sus ramas, ni su base de datos en la nube.

- Hicimos una **copia propia** en `github.com/joseMesa1213/final_so`.
- La etiqueta git **`base-original`** marca el estado exacto en que recibimos el código (commit `f78d907`). **Todo lo que viene después es trabajo nuestro.** Así cualquiera puede ver la diferencia con `git diff base-original..main`.

**Por qué:** separar claramente lo que ya existía de lo que aportamos, y no afectar el proyecto real del otro equipo.

### 1.2 Primeros ajustes a la copia (commits `151b9a4` y `e84d755`)
- Se **dejó de versionar un token de nodo** (`infra/data/token-node-0001.txt`) que estaba en el repo por error. Un token es una credencial: no debe estar en git.
- Se quitaron archivos que apuntaban al equipo original (CODEOWNERS, dependabot) y la insignia de pruebas ahora apunta a nuestro CI.

### 1.3 El objetivo, en una frase
> Refactorizar el backend **sin cambiar su comportamiento**, y **demostrarlo con mediciones** contra una línea base (el código original).

La rúbrica del curso pide comparar contra una línea base y analizar resultados con métricas. Por eso no bastaba con "reorganizar el código": había que **probar** que todo sigue igual.

---

## 2. Línea de tiempo

| Paso | Qué se hizo | Commit(s) |
|---|---|---|
| 1. Preparación | Copia propia, etiqueta `base-original`, token fuera del repo | `151b9a4`, `e84d755` |
| 2. Línea base | Medir el original **antes** de tocar nada | `11b98fa` |
| 3. Refactor inicial | Módulos sueltos a paquetes; capas en apiarios, colmenas, alertas y nodos; script del OpenAPI | `13c8844`, `3ea399c`, `4fde629`, `e087d18`, `1e829c4` |
| 4. Arreglos | Condición de carrera en `test_node_images`; montajes de contenedores | `7dce6db`, `cca8cc0` |
| 5. Informe y guion | `INFORME.md`, `GUION.md` | `67210de`, `e2e99cc` |
| 6. Mediciones repetidas | 2.ª tanda intercalada; arreglo del verificador | `6375927`, `d10c657` |
| 7. Refactor completo | Fases 0 a 7 (abajo) | `a533845` … `13438d2` |
| 8. Fusión | PR #5 a `main`, GitHub Actions en verde | `a75c592` |

**La regla de oro del orden:** primero se mide el original (línea base), después se cambia el código, y al final se vuelve a medir con **el mismo procedimiento**. Si se mide después de cambiar, no hay con qué comparar.

---

## 3. Paso 2: la línea base

**Objetivo:** tener una "foto" del sistema original para comparar después.

**Qué medimos:**
1. **Calidad del código:** `ruff` (estilo y errores comunes), `mypy --strict` (tipos estáticos), pruebas unitarias e integración.
2. **Sistema completo:** el **verificador** de la demo (`demo/verify`) hace **138 comprobaciones** de punta a punta: llegan las lecturas, se generan las alertas, se envía el correo, el sistema aguanta la caída del broker y del ingestor, el reinicio de la API, el backup y su restauración, el límite de intentos de login (429) y el límite de tamaño de subida (413).
3. **Recursos:** mientras corre el verificador, el script `trabajo-so/scripts/medir.sh` toma cada 5 s la CPU y la RAM **de cada contenedor** con `podman stats`.
4. **Contrato de la API:** `trabajo-so/scripts/openapi.py` genera el esquema OpenAPI (la descripción formal de todas las rutas, parámetros y respuestas) y lo guarda en `resultados/base/openapi.json`.

**Resultado de la base:** ruff y mypy sin errores, 113/113 unitarias, verificador 138/138, suma de picos de RAM 728 MiB.

**Por qué medir por contenedor:** cada servicio (API, base de datos, worker, ingestor…) es un proceso aislado en su contenedor, y el kernel lleva la cuenta de su consumo en su **cgroup**. Así sabemos exactamente qué servicio consume qué, y si el refactor afectó a la API (el único que cambia) o no.

---

## 4. Paso 3 y 7: el refactor

### 4.1 El problema, con un ejemplo real

Así era la ruta que lista los apiarios en el código original (`api/routes/apiaries.py`, recortado):

```python
class Apiary(BaseModel):          # ← modelo de datos, dentro del archivo de rutas
    id: UUID
    owner_id: UUID
    name: str
    ...

@router.get("")
async def list_apiaries(conn: Conn, user: CurrentUser, limit: Limit = 50, cursor: Cursor = None):
    after = decode_uuid_cursor(cursor)
    rows = (await conn.execute(text(                      # ← SQL, dentro de la ruta
        "SELECT id, owner_id, name, lat, lon, timezone FROM apiaries "
        "WHERE (:admin OR owner_id = :me) ..."
    ), {"admin": user.role == "admin", ...})).all()      # ← regla de negocio: quién ve qué
    page = rows[:limit]                                   # ← lógica de paginación
    return ApiaryPage(items=[...], next_cursor=...)
```

Todo junto: HTTP, modelo, SQL y reglas. Problemas:
- **Difícil de probar:** para probar la regla "un apicultor solo ve sus apiarios" hacía falta levantar PostgreSQL.
- **Difícil de cambiar:** cambiar una consulta obliga a tocar el archivo de HTTP, y viceversa.
- **Código repetido:** la paginación y la visibilidad por rol se repetían en varias rutas.
- **Dependencias al revés:** el motor de alertas (que no tiene nada que ver con HTTP) importaba cosas de la capa API.

### 4.2 La solución: arquitectura en capas

```
  api/routes/      HTTP: parámetros, cursores, códigos de estado, cookies
       │
       ▼
  services/        Reglas del negocio: quién ve qué, validaciones, estados
       │
       ▼
  repositories/    SQL: una función por consulta
       │
       ▼
  db/              Executor (protocolo) y Transaction (la conexión real)

  schemas/         Modelos Pydantic (los usan routes y services)
```

**Regla fundamental: las dependencias van en un solo sentido, de arriba hacia abajo.** Una capa de abajo nunca importa una de arriba.

El mismo ejemplo, después del refactor:

```python
# api/routes/apiaries.py  — solo HTTP
@router.get("", response_model=ApiaryPage)
async def list_apiaries(conn: Conn, user: CurrentUser, limit: Limit = 50, cursor: Cursor = None):
    page = await service.list_visible(conn, user, after=decode_uuid_cursor(cursor), limit=limit)
    next_cursor = encode_cursor(str(page.items[-1].id)) if page.has_more else None
    return ApiaryPage(items=page.items, next_cursor=next_cursor)

# services/apiaries.py  — la regla: un admin ve todo, un apicultor solo lo suyo
async def list_visible(db: Executor, caller: Caller, *, after, limit) -> Page[Apiary]:
    rows = await repo.list_visible(db, admin=is_admin(caller), owner_id=caller.id,
                                   after=after, limit=limit + 1)
    return paginate([Apiary(**r._mapping) for r in rows], limit)

# repositories/apiaries.py  — solo el SQL (el mismo de antes, sin cambiar)
async def list_visible(db: Executor, *, admin, owner_id, after, limit):
    return (await db.execute(text("SELECT ... FROM apiaries WHERE (:admin OR owner_id = :me) ..."),
                             {...})).all()
```

**Importante:** el SQL es **exactamente el mismo**. Solo se movió de lugar. Por eso el comportamiento y el rendimiento no cambian.

### 4.3 Las piezas clave (hay que saber explicarlas)

#### `Executor` — el protocolo (`db/executor.py`)
```python
class Executor(Protocol):
    async def execute(self, statement, params=None) -> CursorResult: ...
```
- Es una **interfaz**: dice "lo único que necesito es algo que ejecute SQL en la transacción abierta".
- Servicios y repositorios dependen de `Executor`, **no** de FastAPI ni de la conexión real.
- **Por qué:** esto es **inversión de dependencias** (la "D" de SOLID). Las capas internas dependen de una abstracción, no de un detalle concreto. Ventaja directa: en las pruebas le pasamos una **base de datos falsa** que cumple el mismo protocolo.
- Python lo resuelve con **tipado estructural** (`Protocol`): cualquier clase que tenga un método `execute` con esa firma lo cumple, sin heredar de nada. `mypy --strict` lo comprueba.

#### `Transaction` (`db/transaction.py`)
- Es la implementación real de `Executor`. La API abre **una transacción por petición**: si la ruta termina bien, `commit`; si lanza una excepción, `rollback`.
- **Detalle de SO/recursos:** la conexión se pide al pool **solo cuando se ejecuta el primer SQL**. Una petición que falla antes (sin token, cuerpo inválido) nunca ocupa una conexión, así el tráfico no autenticado no puede agotar el pool.
- Antes se llamaba `Db` y vivía en la capa API; se movió a `db/` en la fase 0 para que el motor de alertas no dependiera de HTTP.

#### `Streamer` (`db/executor.py` + `db/stream.py`)
- Las **descargas** (CSV/JSONL de lecturas) siguen enviándose **después** de que la ruta terminó, así que no pueden usar la transacción de la petición.
- `Streamer` entrega las filas **por partes** con un **cursor del lado del servidor**: un rango largo nunca está entero en la memoria del proceso. Ya funcionaba así antes; lo formalizamos como un segundo protocolo.

#### Errores sin HTTP (`services/errors.py` → `api/errors.py`)
- Los servicios **no saben de HTTP**: no devuelven "404", lanzan `NotFound`. Hay 7 tipos:

| Error del servicio | Código HTTP |
|---|---|
| `Unauthorized` | 401 |
| `Forbidden` | 403 |
| `NotFound` | 404 |
| `Conflict` | 409 |
| `TooLarge` | 413 |
| `UnsupportedMedia` | 415 |
| `Invalid` | 422 |

- La capa API tiene **un solo traductor** que convierte cada error en la misma respuesta JSON de antes (formato *problem+json*, RFC 9457), con el mismo título y detalle.
- **Por qué:** el servicio se puede reutilizar desde cualquier lado (el worker, la CLI, una prueba) sin arrastrar HTTP.

#### `Caller` y `Page` (`services/__init__.py`)
- `Caller`: otro protocolo, "el usuario autenticado, con `id` y `role`". El servicio no necesita más.
- `Page` + `paginate()`: la lógica de paginación que antes se repetía en cada ruta, escrita una sola vez.

### 4.4 Las fases del refactor completo (2026-12-10)

| Fase | Qué se hizo | Por qué |
|---|---|---|
| **0. Fundamentos** (`a533845`) | `Db` → `db/transaction.Transaction`; motor de alertas tipado con `Executor`; `api/security.py` → `smarthive/security.py`; el SQL de `api/deps` → `repositories/users` y `repositories/access` | Que **nada fuera de la API dependa de la capa HTTP** antes de seguir |
| **1. Lecturas, manejo y perfil** (`fa1b22d`) | `readings`, `management`, `me` en capas; ventana de fechas compartida (`services.window`) | Rutas más usadas por el panel |
| **2. Imágenes** (`e9310cb`) | `images` en capas; almacenamiento en `media/storage.py`; errores `Forbidden`, `TooLarge`, `UnsupportedMedia` | Mismo orden de validaciones que antes, para dar los mismos códigos |
| **3. Autenticación** (`527ddeb`) | `auth` en capas (login, refresh, logout); error `Unauthorized` | La cookie, la IP y el limitador de intentos se quedan en la ruta, porque son HTTP |
| **4. Descargas y WebSocket** (`d1faae0`) | `exports` con `Streamer`; `ws` usa los servicios de usuarios y acceso | Con esto **la capa API ya no tiene SQL** (salvo `health`) |
| **5. Pruebas unitarias de servicios** (`2d2b060`) | `FakeDb` + 35 pruebas nuevas | Probar las reglas **sin PostgreSQL** |
| **6. Prueba de arquitectura** (`6a7bb07`) | `test_architecture.py` con `ast` | Que nadie rompa las capas en el futuro |
| **7. Mediciones y documentación** (`13438d2`) | 3.ª tanda de corridas, informe, diapositivas, guion | Demostrar que el refactor completo tampoco cambia nada |

Antes de las fases 0–7 ya se habían hecho (paso 3): los **módulos sueltos a paquetes** (`demo/`, `jobs/`, `media/`) y las capas en **apiarios, colmenas, alertas y nodos**.

Después de **cada fase** se comprobó: ruff, mypy strict, OpenAPI idéntico, unitarias e integración. Si algo fallaba, no se pasaba a la siguiente.

### 4.5 ¿Por qué `health` no se pasó a capas?
Es un `SELECT 1` de diagnóstico con su propia conexión: sirve para que Docker/Podman sepa si la API está viva (*healthcheck*). No tiene reglas de negocio que separar, y meterle capas solo agregaría código sin beneficio. **Es una decisión documentada, no algo que se olvidó.** Por eso decimos "11 de 12".

---

## 5. Cómo demostramos que no rompimos nada

Esta es la parte más importante para la sustentación: **un refactor sin pruebas es solo una opinión.**

### 5.1 Contrato de la API idéntico (OpenAPI)
- `trabajo-so/scripts/openapi.py` genera el esquema completo: 38 rutas y 39 modelos, con tipos, parámetros y respuestas.
- Se compara con `diff` contra el de la base: **idéntico byte a byte** en cada fase.
- **Qué significa:** ningún cliente (el frontend, el nodo, Postman) puede notar el cambio.

### 5.2 Las pruebas que ya existían
- **Unitarias** (113 originales) y **de integración** (123, contra PostgreSQL y Mosquitto reales en contenedores, con *testcontainers*): todas pasan igual que antes.
- `mypy --strict` y `ruff`: sin errores.

### 5.3 Pruebas nuevas de los servicios con una base falsa (`tests/unit/fakes.py`)
- `FakeDb` cumple el protocolo `Executor`. Se le dice "si te preguntan algo que contenga este fragmento de SQL, responde estas filas", y **registra** cada consulta que le hacen.
- Ejemplo real:
  ```python
  async def test_a_beekeeper_is_asked_about_as_an_owner():
      me, hive = uuid4(), uuid4()
      db = FakeDb().on("FROM hives h", {"id": hive})
      assert await access.hive(db, Who(me), hive) == hive
      (call,) = db.calls
      assert call.params == {"id": hive, "admin": False, "me": me}   # se preguntó como dueño, no como admin
  ```
- 35 pruebas: visibilidad por rol, transiciones de alertas, rotación y reutilización del token de refresco, subida idempotente de imágenes. **Corren en ~1 segundo** (las de integración tardan ~77 s).
- **Prueba de mutación manual:** se borró a propósito una línea importante (por ejemplo, `revoke_all` en el refresh) y se comprobó que las pruebas fallaban. Luego se restauró. Esto demuestra que las pruebas **sí detectan errores**, no solo que "pasan".
- **Límite:** estas pruebas comprueban las **decisiones** del servicio, no el SQL. El SQL lo cubren las de integración.

### 5.4 Prueba de arquitectura (`tests/unit/test_architecture.py`)
- Lee los `import` de todos los archivos con el módulo **`ast`** de Python (analiza el código sin ejecutarlo) y aplica 5 reglas, por ejemplo:
  - nada fuera de `api/` puede importar `smarthive.api`;
  - las rutas no pueden importar `repositories` directamente (deben pasar por un servicio);
  - `repositories`, `db` y `schemas` no pueden importar `services`.
- Si alguien rompe una regla, la prueba falla diciendo **archivo, línea e import prohibido**.
- Se probó con mutación: agregar un import de `smarthive.api.errors` en `services/readings.py` hace fallar la prueba.
- **Por qué:** las capas se degradan con el tiempo si nada las protege. Esta prueba corre en CI en cada push.

### 5.5 Verificador de punta a punta
El sistema completo levantado (9 servicios) y las 138 comprobaciones: **138/138** en todas las corridas del código nuevo.

---

## 6. Las pruebas intermitentes: tres problemas de tiempo

Durante el trabajo aparecieron pruebas que **a veces** fallaban. Investigarlas fue parte del aporte, y las tres resultaron tener la misma raíz: **el tiempo**.

### 6.1 `test_node_images` — condición de carrera (arreglada, `7dce6db`)
- Las fotos se nombran con **UUIDv7**, que empieza con la hora en **milisegundos**; dentro del mismo milisegundo, el resto es aleatorio.
- La prueba tomaba dos fotos seguidas (mismo milisegundo) y después las procesaba **en orden de nombre**. Según el azar, procesaba primero las abejas o primero el avispón, y el resultado cambiaba.
- Eso es una **condición de carrera** causada por la resolución finita del reloj.
- **Arreglo:** procesar cada foto antes de tomar la siguiente (imponer el orden). Original: falla 1 de 10. Arreglado: pasa 10 de 10.
- Nota: al principio creímos que la prueba estaba desactualizada; al investigar vimos que era intermitente. **Corregimos el diagnóstico**, y eso también está documentado.

### 6.2 El verificador y la ventana de 28 s (arreglado, `d10c657`)
- En una corrida del original, el verificador dio **137/138**: decía que se habían perdido lecturas al caerse el ingestor.
- Investigamos los logs de Mosquitto: **no se perdió nada.** El broker guardó la sesión del ingestor y le entregó todo al volver; las lecturas estaban en la base.
- La causa: el verificador contaba lecturas en una ventana de **28 s** y exigía 3, pero los nodos mandan cada **10 s**. Según en qué momento empieza la ventana, entran 3 o solo 2 (esa vez la tercera quedó fuera por **27 ms**).
- **Arreglo:** ventana de 30 s (con un ciclo de 10 s siempre contiene 3). **Se arregló después de terminar las mediciones**, para no cambiar el instrumento de medida a mitad de la comparación.

### 6.3 `test_anomalies` (no arreglada, documentada como limitación)
- Fija la hora al importar el archivo y falló 1 de 10 veces, **igual en el original y en el refactor**. No capturamos la traza y preferimos no adivinar la causa.

---

## 7. Las mediciones de recursos

### 7.1 Protocolo
- Script `trabajo-so/scripts/corrida.sh <etiqueta> [ref-git]`:
  1. Levanta la demo **desde cero** (`down -v`, sin datos anteriores). Con `ref` (por ejemplo `base-original`), construye el código original desde una copia temporal (*git worktree*).
  2. Espera **300 s** fijos con la API sana, para que todas las corridas tengan el mismo calentamiento.
  3. Corre el verificador mientras `medir.sh` muestrea CPU y RAM cada 5 s.
- `agrupar.py` resume las corridas con **media ± desviación estándar [rango]**.
- **Intercaladas:** original, nuevo, original, nuevo. Así, si la máquina cambia de condiciones durante la tanda, afecta a las dos versiones por igual.

### 7.2 Tres tandas, 11 corridas

| Tanda | Corridas | Qué compara |
|---|---|---|
| 1.ª | `base`, `refactor`, `final` | Original contra el refactor inicial (4 grupos de rutas) |
| 2.ª | `base-2`, `final-2`, `base-3`, `final-3` | Igual, pero intercalada y controlada |
| 3.ª | `base-4`, `completo`, `base-5`, `completo-2` | Original contra el **refactor completo** (11 grupos) |

### 7.3 Resultados clave

**3.ª tanda (la definitiva):**

| Métrica | Original (n=2) | Refactor completo (n=2) |
|---|---|---|
| CPU media de la API (sin la fase final) | **1,14 ± 0,01 %** | **1,14 ± 0,02 %** |
| Suma de picos de RAM (sin la fase final) | 711,4 ± 0,2 MiB | 703,1 ± 4,1 MiB |
| Verificador | 138 y 138 | 138 y 138 |

**Conclusión: el refactor no tiene costo medible.** Es lo esperable: el SQL es el mismo y solo se agregan unas pocas llamadas a funciones por petición.

### 7.4 Las "sorpresas" y cómo las explicamos (esto suele preguntarse)

1. **En la 1.ª tanda la CPU de la API subió de 2,8 % a 5,0 %.**
   - Toda la diferencia salía de **dos muestras** de los últimos 15 s del verificador. En esa fase se reinicia la API y se prueban 6 logins fallidos.
   - Cada login calcula un hash **Argon2id**, un algoritmo **diseñado para gastar mucha CPU y memoria** (64 MiB por hash), para frenar ataques de fuerza bruta.
   - Como `medir.sh` toma una foto cada 5 s, la altura del pico depende de si la foto cae justo en un hash o no: es un **efecto de muestreo**, no del código.
   - Sin esa fase: 2,19 % contra 2,39 %. Las repeticiones confirmaron que era ruido.

2. **Entre la 1.ª y la 2.ª tanda, la CPU de *todos* los servicios bajó a la mitad** (el simulador pasó de ~22 % a ~11 %), en las dos versiones, aunque el código del simulador es idéntico.
   - Cambió el **entorno** (probablemente la frecuencia de la CPU o el perfil de energía del portátil). El porcentaje del cgroup es tiempo de CPU sobre tiempo real, así que depende de lo rápido que vaya el procesador.
   - Por eso **solo se comparan corridas de la misma tanda**, intercaladas.

3. **Una corrida del refactor completo marcó 738 MiB de RAM.**
   - Salía de **una sola muestra**: la última foto cayó a mitad de un hash Argon2id y la API pasó de 72 a 109 MiB. Mismo efecto de muestreo que el punto 1.

4. **La imagen del avispón tardaba más en el nuevo (2.ª tanda: 2/4 s contra 8/8 s).**
   - Se reportó como **no concluyente**: la ruta de imágenes no había cambiado y el verificador mide en saltos de 2 s.
   - La 3.ª tanda lo resolvió: **2 y 12 s en ambas versiones**. Depende de cuándo el simulador genera el avispón.

**Lección:** medir obliga a explicar. Cada diferencia rara se investigó hasta encontrar la causa, en lugar de ignorarla o de atribuirla al refactor sin pruebas.

---

## 8. Conceptos de Sistemas Operativos (la conexión con el curso)

| Concepto | Dónde aparece en el trabajo |
|---|---|
| **Procesos y aislamiento (namespaces)** | Cada servicio es un proceso en su contenedor, con su propio árbol de PIDs, red, montajes y usuarios |
| **cgroups v2** | Contabilizan y limitan CPU y RAM por contenedor; de ahí salen todas nuestras mediciones (`podman stats`) |
| **Contenedores sin privilegios (rootless)** | Podman lanza los contenedores como usuario normal; el root del contenedor es un usuario sin privilegios en el host (*user namespace*). El socket está en `$XDG_RUNTIME_DIR/podman/podman.sock` (en RAM), por eso escribimos `compose/verify.podman.yml` |
| **Comunicación entre procesos** | MQTT entre nodo y servidor; `LISTEN/NOTIFY` de PostgreSQL entre el ingestor y el worker |
| **Concurrencia (asyncio)** | Un solo proceso de la API atiende muchas peticiones alternando mientras esperan E/S |
| **Transacciones y recursos compartidos** | Una transacción por petición; la conexión del pool se pide solo cuando hace falta |
| **Memoria** | Cursor del lado del servidor en las descargas: los datos no se cargan enteros en RAM |
| **Tiempo y orden de eventos** | UUIDv7 con resolución de ms → condición de carrera; ventanas de muestreo frente a ciclos periódicos |
| **Planificación / muestreo** | El porcentaje de CPU es tiempo de CPU sobre tiempo real; depende de la frecuencia y del instante en que se mide |
| **Lo que el nodo ya traía** | Servicio **systemd** con `MemoryMax=60M` (límite en su cgroup), `Restart=always`, `RuntimeDirectory` en RAM para no gastar la microSD; apagado limpio con **SIGTERM**; cola persistente en **SQLite (WAL)**; reintentos con **espera exponencial** |

---

## 9. Limitaciones (decirlas antes de que las pregunten)

- **Pocas repeticiones:** 2 corridas por versión en cada comparación controlada. Alcanza para descartar diferencias grandes, no muy pequeñas.
- **Muestreo cada 5 s:** no captura bien picos cortos como Argon2.
- **Hardware:** todo corre en un portátil con nodos simulados, no en una Raspberry Pi real. No hicimos la prueba de estabilidad de 48 h que plantea el proyecto original (nuestras corridas duran ~7 min).
- **Pruebas con base falsa:** comprueban decisiones, no SQL.
- **`test_anomalies`** sigue siendo intermitente (1 de 10, igual que en el original).

**Trabajo futuro:** más repeticiones con muestreo más rápido; aplicar límites de cgroups como los de una Pi 3B (1 GB de RAM, 4 núcleos); la prueba de 48 h.

---

## 10. Preguntas probables y cómo responderlas

**¿Por qué un refactor es relevante para Sistemas Operativos?**
El refactor es el cambio; lo de SO es **cómo lo medimos y lo explicamos**: consumo por proceso con cgroups, contenedores aislados, concurrencia y transacciones, y problemas de tiempo (relojes, muestreo, condiciones de carrera).

**¿Cómo saben que no cambiaron el comportamiento?**
Cuatro evidencias: OpenAPI idéntico byte a byte, todas las pruebas pasan (unitarias e integración), verificador 138/138, y consumo de recursos igual dentro del ruido.

**¿Qué es una "capa" y por qué sirve?**
Una parte del código con una sola responsabilidad (HTTP, reglas o SQL) que solo depende de las de abajo. Sirve para probar cada parte por separado, cambiar una sin tocar las otras y no repetir lógica.

**¿Qué es el `Executor` y por qué es un protocolo?**
Es la interfaz "ejecuta SQL en la transacción abierta". Los servicios dependen de ella y no de la conexión real (inversión de dependencias). Por eso en las pruebas podemos pasarles una base falsa.

**¿Las capas no hacen más lenta la API?**
No de forma medible: CPU de la API 1,14 % contra 1,14 %. El SQL es el mismo; solo se agregan unas llamadas a funciones, que cuestan microsegundos frente a los milisegundos de una consulta.

**¿Por qué la CPU de la API pareció subir al principio?**
Por el muestreo cada 5 s sobre los picos de Argon2id en los logins fallidos del final del verificador. Sin esa fase, no hay diferencia, y las repeticiones lo confirmaron.

**¿Por qué intercalaron las corridas?**
Porque las condiciones de la máquina cambian (vimos la CPU de todo bajar a la mitad entre tandas). Intercalando, cualquier cambio del entorno afecta a las dos versiones por igual.

**¿Por qué `health` no está en capas?**
Es un `SELECT 1` para el *healthcheck* del contenedor; no tiene reglas que separar. Decisión documentada.

**¿Qué es una condición de carrera? Den un ejemplo del proyecto.**
Cuando el resultado depende del orden en que ocurren eventos que no controlamos. En `test_node_images`, dos fotos con UUIDv7 del mismo milisegundo se ordenaban al azar. Lo arreglamos imponiendo el orden.

**¿Cómo evitan que alguien vuelva a mezclar las capas?**
Con `test_architecture.py`: lee los imports con `ast` y falla en CI si una capa importa hacia arriba, diciendo archivo y línea.

**¿Qué es Argon2id y por qué gasta tanto?**
Un algoritmo para guardar contraseñas, diseñado para ser caro en CPU y memoria (64 MiB por hash) y así hacer muy lentos los ataques de fuerza bruta.

---

## 11. Glosario rápido

- **Refactor:** cambiar la estructura del código sin cambiar lo que hace.
- **Línea base:** la medición del sistema original, contra la que se compara.
- **OpenAPI:** descripción formal (JSON) de todas las rutas, parámetros y respuestas de una API.
- **Repositorio (capa):** el código que solo contiene SQL. No confundir con el repositorio git.
- **Servicio (capa):** el código con las reglas del negocio.
- **Schema:** modelo de datos Pydantic (qué campos y tipos tiene un objeto de la API).
- **Protocolo (`typing.Protocol`):** interfaz por tipado estructural: la cumple quien tenga los métodos, sin heredar.
- **Inversión de dependencias:** depender de abstracciones (interfaces) y no de implementaciones concretas.
- **Transacción:** grupo de operaciones en la base que se confirma entero (`commit`) o se deshace entero (`rollback`).
- **Paginación por cursor (keyset):** pedir "los siguientes N después de este id" en lugar de "la página 5".
- **cgroup:** mecanismo del kernel que agrupa procesos para contar y limitar su CPU, memoria, etc.
- **Namespace:** mecanismo del kernel que da a un proceso su propia vista aislada (PIDs, red, montajes, usuarios).
- **Rootless:** contenedores lanzados sin privilegios de root.
- **Condición de carrera:** resultado que depende del orden no controlado de eventos.
- **Prueba intermitente (flaky):** prueba que a veces pasa y a veces falla con el mismo código.
- **Prueba de mutación:** romper el código a propósito para comprobar que las pruebas lo detectan.
- **`ast`:** módulo de Python que convierte el código fuente en un árbol para analizarlo sin ejecutarlo.
- **MQTT:** protocolo de mensajería ligero para IoT (publicar/suscribir a través de un broker, aquí Mosquitto).

---

## 12. Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Código original (para comparar) | etiqueta `base-original` → `git diff base-original..main` |
| Capas del backend | `backend/src/smarthive/{api/routes,services,repositories,schemas,db}` |
| Protocolos `Executor` y `Streamer` | `backend/src/smarthive/db/executor.py` |
| Errores de servicio y su traducción | `services/errors.py` y `api/errors.py` |
| Base de datos falsa para pruebas | `backend/tests/unit/fakes.py` |
| Pruebas de servicios | `backend/tests/unit/test_services_*.py` |
| Prueba de arquitectura | `backend/tests/unit/test_architecture.py` |
| Scripts de medición | `trabajo-so/scripts/` (`medir.sh`, `corrida.sh`, `agrupar.py`, `openapi.py`) |
| Datos de las 11 corridas | `trabajo-so/resultados/<etiqueta>/` |
| Informe técnico | `trabajo-so/INFORME.md` |
| Guion de la sustentación | `trabajo-so/GUION.md` |
| Cómo reproducir todo | `trabajo-so/README.md` |

### Comandos para comprobarlo uno mismo

```bash
# Ver todo lo que cambiamos respecto al original
git diff --stat base-original..main

# Pruebas del backend
cd backend
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/mypy
.venv/bin/pytest -q tests/unit          # 155 pruebas

# Contrato de la API: si el diff no imprime nada, es idéntico
.venv/bin/python ../trabajo-so/scripts/openapi.py | diff ../trabajo-so/resultados/base/openapi.json -

# Demo y verificador (con Podman rootless, ver trabajo-so/README.md)
cd ../demo && docker compose up -d --build
docker compose -f docker-compose.yml -f ../trabajo-so/compose/verify.podman.yml run --rm verify
```

(Los comandos exactos de instalación y de las pruebas de integración están en `trabajo-so/README.md`, sección "Cómo reproducir".)
