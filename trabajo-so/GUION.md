# Guion de la sustentación: SmartHive (15 min)

El docente corta cuando se acaba el tiempo y todos deben hablar. Cada bloque tiene **un dueño**, que habla y responde las preguntas de su tema. Cambien los nombres en la tabla.

| Persona | Bloque | Tiempo | Responde preguntas sobre |
|---|---|---|---|
| **P1** _[nombre]_ | Problema y objetivo | 0:00 – 1:30 | qué es SmartHive, alcance, por qué este proyecto |
| **P2** _[nombre]_ | Fundamentación | 1:30 – 3:00 | SELinux, cgroups, namespaces, rootless |
| **P3** _[nombre]_ | Demo 1: el sistema funcionando | 3:00 – 5:30 | arquitectura, MQTT, alertas, worker, LISTEN/NOTIFY |
| **P4** _[nombre]_ | Demo 2: resiliencia, SELinux y refactor | 5:30 – 8:00 | outbox, reintentos, `:z`, capas, `Executor`, OpenAPI |
| **P5** _[nombre]_ | Resultados y conclusiones | 8:00 – 11:00 | métricas, línea base, Argon2, condición de carrera, limitaciones |
| Todos | Preguntas | 11:00 – 15:00 | cada uno, lo suyo |

Una sola persona maneja el teclado durante la demo (se sugiere P4). Los demás narran.

---

## Antes de entrar (30 min antes)

Sin esta preparación, la demo puede fallar.

```bash
cd <carpeta-del-repo>/demo                          # donde cada uno haya clonado final_so
docker compose down -v && docker compose up -d      # stack limpio: sin los datos de pruebas anteriores
docker compose ps -a                                # api healthy; pki, migrate y bootstrap en Exited (0)
ls ~/so-demo-selinux.txt                            # archivo para la demo de SELinux (si no existe, crearlo)
restorecon -F ~/so-demo-selinux.txt                 # que vuelva a tener user_home_t
```

- Si no existe el archivo: `echo "hola desde el host" > ~/so-demo-selinux.txt`.
- **Pestañas abiertas en el navegador:**
  - http://localhost:8080 con la sesión iniciada (`demo@smarthive.dev` / `SmartHive-Demo-2026`);
  - http://localhost:8090 (panel de la simulación);
  - http://localhost:8025 (mailpit);
  - `trabajo-so/resultados/README.md` en GitHub, para mostrar las tablas.
- **Terminal** con letra grande, abierta en la carpeta del repo.
- **Plan B**, si algo no arranca: abrir `trabajo-so/resultados/final/report.html` (138/138) y narrar con las capturas. Tener 3 o 4 capturas hechas de antemano: el dashboard, la alerta del avispón con la imagen, el correo en mailpit y la terminal con `Permission denied`.
- Cargar el portátil: la demo usa unos 6 GB de RAM y bastante CPU.

---

## 0:00 – 1:30 · P1 · Problema y objetivo

> SmartHive monitorea colmenas a distancia. Un nodo, una Raspberry Pi, mide temperatura y humedad, fotografía la entrada y detecta plagas como el avispón o la Varroa. Envía los resultados por MQTT a un servidor que los guarda, genera alertas por correo y alimenta un panel web. El servidor son nueve servicios en contenedores.
>
> Es un proyecto de una compañera del equipo, y el profesor nos lo aprobó como trabajo final. Funcionaba, pero tenía dos problemas. Primero, el backend era difícil de mantener: cada archivo de rutas mezclaba modelos, SQL y reglas del negocio. Segundo, en Linux con SELinux, como Fedora, la demo no arrancaba sin comandos manuales y 10 pruebas fallaban.
>
> Nuestro objetivo tenía tres partes: refactorizar el backend **sin cambiar el comportamiento**, hacerlo reproducible con Podman y SELinux, y **demostrarlo con mediciones** contra una línea base.

## 1:30 – 3:00 · P2 · Fundamentación

> Tres conceptos del curso sostienen el trabajo.
>
> **Uno: contenedores = namespaces + cgroups.** Cada servicio es un proceso aislado por namespaces: tiene su propio árbol de procesos, su red y sus montajes. Sus recursos se cuentan en un cgroup. De ahí medimos la CPU y la memoria de cada servicio.
>
> **Dos: Podman rootless.** Los contenedores los lanza un usuario normal, sin demonio con permisos de root. Por eso el socket de control no está en `/var/run/docker.sock` sino en el directorio del usuario, y tuvimos que adaptar el verificador.
>
> **Tres: SELinux, control de acceso obligatorio.** Los permisos Unix son discrecionales: el dueño decide. SELinux agrega etiquetas: el proceso del contenedor es `container_t` y solo puede leer archivos `container_file_t`. Los archivos del home son `user_home_t`. Aunque los permisos Unix digan que sí, SELinux dice que no.
>
> Para el refactor aplicamos separación en capas e **inversión de dependencias**: las capas internas dependen de una interfaz mínima, "algo que ejecuta SQL", y no de la capa HTTP.

## 3:00 – 5:30 · P3 · Demo 1: el sistema funcionando

1. **Terminal:** `docker compose ps`
   > Estos son los nueve servicios: broker MQTT, base de datos, ingestor, worker, API, proxy, frontend, correo y cinco nodos simulados que ejecutan el código real del nodo.
2. **Dashboard (8080):** mostrar las cinco colmenas y abrir la colmena 3.
   > La colmena 3 tiene una anomalía de humedad: el sistema la compara con sus propios días anteriores.
3. **Panel (8090):** botón **Hornet attack** sobre `sim-0002`.
   > Simulamos un avispón en la entrada. El nodo lo detecta, publica por MQTT, el ingestor lo guarda y avisa al worker con LISTEN/NOTIFY de PostgreSQL, y el worker abre la alerta.
4. **Dashboard:** la alerta aparece en unos 2 a 10 s. Abrirla y mostrar **la foto con la caja de detección**.
5. **Mailpit (8025):** el correo llega en unos 30 s.
   > Mientras llega, comento: el worker revisa cada 15 s o cuando le avisan.
6. **Dashboard:** reconocer y después resolver la alerta (botones en el detalle de la alerta).

## 5:30 – 8:00 · P4 · Demo 2: resiliencia, SELinux y refactor

**a) Resiliencia (unos 70 s):**

```bash
docker compose stop mosquitto       # se cae el broker
```

> Los nodos no pierden datos: los guardan en una cola SQLite en disco, en modo WAL, y los reenvían cuando el broker vuelve. El ingestor reintenta con espera exponencial.

Hablar unos 30 s y después:

```bash
docker compose start mosquitto
```

En la gráfica de una colmena, el hueco se rellena en unos 20 s, sin duplicados, porque cada mensaje tiene un id único.

**b) SELinux en 20 segundos:**

```bash
ls -Z ~/so-demo-selinux.txt                                            # user_home_t
podman run --rm -v ~/so-demo-selinux.txt:/archivo.txt:ro eclipse-mosquitto:2 cat /archivo.txt
#   -> Permission denied   (los permisos Unix lo permiten; SELinux no)
podman run --rm -v ~/so-demo-selinux.txt:/archivo.txt:ro,z eclipse-mosquitto:2 cat /archivo.txt
#   -> hola desde el host
ls -Z ~/so-demo-selinux.txt                                            # container_file_t
```

> Esto le pasaba a mosquitto y a caddy con su configuración. La opción `z` le pide al motor que reetiquete el archivo. Queda escrita en el repositorio, mantiene el confinamiento y se ignora donde no hay SELinux. Descartamos el `chcon` manual porque no queda en el repositorio, y `label=disable` porque apaga la protección.

**c) El refactor no cambió el contrato:**

```bash
cd backend && .venv/bin/python ../trabajo-so/scripts/openapi.py | diff ../trabajo-so/resultados/base/openapi.json - && echo IDÉNTICO
```

> Este es el esquema completo de la API: 38 rutas y 39 modelos. Comparado con el original, no cambia ni un byte. Ningún cliente puede notar el refactor.

Si sobra tiempo, abrir `backend/src/smarthive/api/routes/hives.py`: pasó de 197 líneas con todo mezclado a 58 que solo manejan HTTP.

## 8:00 – 11:00 · P5 · Resultados y conclusiones

Mostrar las tablas de `trabajo-so/resultados/README.md` o del informe.

> **Calidad.** Las pruebas de integración pasaron de 112 a **123 de 123**, y tardan **80 s en lugar de 296**: las del broker esperaban 120 s a un mosquitto que nunca arrancaba. El verificador de punta a punta da **138 de 138** en las tres versiones.
>
> **Recursos.** Hicimos 7 corridas completas. En la primera, la CPU de la API pareció subir de 2,8 % a 5 %, y lo investigamos. Era el pico del final del verificador: se reinicia la API y se prueban seis inicios de sesión fallidos, cada uno con un hash **Argon2**, que gasta CPU a propósito para frenar la fuerza bruta. Como medimos una foto cada 5 s, la altura del pico depende de cuándo cae la foto. Al repetir apareció otra cosa: la CPU de *todos* los servicios bajó a la mitad entre una tanda y otra, en las dos versiones por igual. Era el entorno de la máquina, no el código. Por eso comparamos en una tanda controlada e intercalada: la API consume **1,16 % contra 1,13 %** y la RAM **693 contra 692 MiB**. El refactor no cambia el consumo.
>
> **Hallazgo.** El verificador del original falló una vez al decir que «se perdieron datos» cuando el ingestor se reinicia. Revisamos los logs del broker y la base: no se perdió nada. Contaba lecturas de un ciclo de 10 s en una ventana de 28 s, y según la fase entran 3 o 2. Esta vez la tercera quedó fuera por 27 ms. Lo arreglamos ampliando la ventana a 30 s, que siempre contiene 3 lecturas: la comprobación no se relaja, solo deja de depender del azar. Otro hallazgo: una prueba fallaba al azar. Las fotos se nombran con UUIDv7, que se ordena por milisegundo, pero dentro de un mismo milisegundo el orden es aleatorio. Dos fotos en el mismo milisegundo salían en cualquier orden: una condición de carrera por la resolución del reloj. Antes fallaba 1 de cada 10 veces; ahora pasa 10 de 10.
>
> **Limitaciones.** Hicimos pocas repeticiones (2 por versión en la tanda controlada), en un portátil y no en la Raspberry Pi. Pasamos a capas 4 de los 12 grupos de rutas. Queda una prueba intermitente cuya causa no confirmamos.
>
> **Conclusión.** El refactor no cambió el comportamiento. El problema de reproducibilidad era de control de acceso, no de código. Y medir con línea base evitó que le atribuyéramos al refactor un costo que no tiene.

---

## 11:00 – 15:00 · Preguntas probables

**P1 (proyecto y alcance)**
- *¿Qué aportaron ustedes si el proyecto ya existía?* El refactor del backend en capas (4 recursos, más la reorganización de módulos), los arreglos de SELinux y de la condición de carrera, los scripts de medición y la comparación con línea base. Todo está en commits después de la etiqueta `base-original`.
- *¿Por qué no pasaron todas las rutas a capas?* Por tiempo. Demostramos el patrón completo en los recursos más representativos: alertas y nodos son los que más consultas y reglas tienen. Las otras 8 quedan como trabajo futuro.

**P2 (fundamentación)**
- *¿Diferencia entre `z` y `Z`?* `z` etiqueta el archivo para que lo compartan varios contenedores. `Z` lo hace privado para un solo contenedor, con una categoría MCS propia. Usamos `z` porque mosquitto, caddy y las pruebas montan los mismos archivos.
- *¿Por qué no desactivar SELinux?* Porque protege al host si un contenedor queda comprometido: el proceso no puede leer archivos que no fueron preparados para contenedores. `label=disable` lo usamos solo en el verificador, que necesita el socket del motor.
- *¿Qué es un cgroup?* Un mecanismo del kernel que agrupa procesos para contabilizar y limitar CPU, memoria y E/S. Cada contenedor es un cgroup, y el nodo usa uno con `MemoryMax=60M` vía systemd.
- *¿Namespaces?* Le dan al proceso su propia vista de PIDs, red, montajes y usuarios. Con un user namespace, root dentro del contenedor rootless es tu usuario normal fuera de él.

**P3 (arquitectura y demo)**
- *¿Cómo se entera el worker de un mensaje nuevo?* Por LISTEN/NOTIFY de PostgreSQL: el ingestor hace NOTIFY y el worker despierta. Agrupa ráfagas en 0,5 s y, si no llega nada, igual evalúa cada 15 s en la demo.
- *¿La API es multihilo?* No. Es un proceso con asyncio: un bucle de eventos que alterna entre peticiones mientras esperan E/S. Cada petición usa una transacción.

**P4 (resiliencia y refactor)**
- *¿Cómo garantizan que no se pierdan datos?* El nodo guarda primero en SQLite en modo WAL y marca el mensaje como enviado solo cuando el broker confirma (PUBACK). Si el broker se cae, la cola espera. Al volver, el backend descarta duplicados por el id del mensaje.
- *¿Qué es el `Executor` y por qué?* Es un protocolo de Python: "algo con un método `execute` de SQL". Los repositorios dependen de eso y no de la clase HTTP. Es inversión de dependencias, y la sesión de la API lo cumple por tipado estructural.
- *¿Cómo saben que el refactor no cambió nada?* Por cuatro evidencias: el esquema OpenAPI es idéntico byte a byte, las mismas pruebas pasan, el verificador da 138/138 y el consumo está dentro del ruido.

**P5 (resultados)**
- *¿Por qué compararon solo la segunda tanda?* Porque entre tandas la CPU de todos los servicios cambió por igual, incluido el simulador, cuyo código es idéntico: era el entorno de la máquina. Dentro de la segunda tanda las corridas se intercalaron (original, nuevo, original, nuevo) con el mismo protocolo, así que la diferencia que quede es atribuible al código. Y no quedó ninguna.
- *¿Por qué varían tanto las latencias?* No miden la API: las domina el ciclo de 15 s del worker y el azar del simulador, que decide cuándo aparece cada plaga.
- *¿Qué es Argon2 y por qué gasta tanta CPU?* Es una función de hash de contraseñas diseñada para ser lenta y usar mucha memoria. Así, probar millones de contraseñas cuesta muchísimo. Seis intentos fallidos generan un pico visible.

---

## Ensayo

- Ensayar **con cronómetro** al menos una vez completo. Si Demo 1 pasa de 2:30, recortar los pasos 2 y 6.
- El correo tarda unos 30 s: hablar mientras tanto, no quedarse esperando en silencio.
- Si el ataque de avispón no muestra la alerta en 15 s, seguir con la narración y volver al dashboard al final del bloque.
