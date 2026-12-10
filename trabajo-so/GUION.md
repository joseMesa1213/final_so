# Guion de la sustentación: SmartHive

Las diapositivas están en `SmartHive-SO.pptx`, con notas del orador en cada una. Todos deben hablar. Cada bloque tiene **un dueño**, que lo presenta y responde las preguntas de su tema. Cambien los nombres en la tabla.

| Persona | Bloque | Diapositivas | Responde preguntas sobre |
|---|---|---|---|
| **P1** _[nombre]_ | Qué es SmartHive: el problema y la solución | 1 a 4 | apicultura, cliente, alcance |
| **P2** _[nombre]_ | Cómo funciona y demo en vivo | 5 a 8 | arquitectura, nodo, MQTT, alertas, worker, LISTEN/NOTIFY |
| **P3** _[nombre]_ | Lo que hizo el equipo original | 9 y 10 | equipo, Scrum, cambio de alcance, estado en que lo recibimos |
| **P4** _[nombre]_ | El SO en SmartHive y el refactor | 11 a 13 | namespaces, cgroups, IPC, asyncio, WAL, capas, `Executor` |
| **P5** _[nombre]_ | Resultados y conclusiones | 14 a 16 | mediciones, línea base, Argon2, condición de carrera, limitaciones |
| Todos | Preguntas | 16 | cada uno, lo suyo |

Una sola persona maneja el teclado durante la demo. P2 narra.

---

## Antes de entrar (30 min antes)

Sin esta preparación, la demo puede fallar.

```bash
cd <carpeta-del-repo>/demo                          # donde cada uno haya clonado final_so
docker compose down -v && docker compose up -d      # stack limpio: sin los datos de pruebas anteriores
docker compose ps -a                                # api healthy; pki, migrate y bootstrap en Exited (0)
```

- Esperar unos 5 minutos a que los simuladores generen datos.
- **Pestañas abiertas en el navegador:**
  - http://localhost:8080 con la sesión iniciada (`demo@smarthive.dev` / `SmartHive-Demo-2026`);
  - http://localhost:8090 (panel de la simulación);
  - http://localhost:8025 (Mailpit).
- **Terminal** con letra grande, abierta en `demo/`.
- **Plan B**, si algo no arranca: narrar con la diapositiva 7 (capturas del panel, del avispón y del correo) y abrir `trabajo-so/resultados/final/report.html` (138/138).
- Cargar el portátil: la demo usa unos 6 GB de RAM y bastante CPU.

---

## Parte 1 · ¿Qué es SmartHive?

### P1 · Diapositivas 1 a 4: el problema y la solución

**1. Portada.** Saludar y presentar al equipo.

> SmartHive es un sistema que vigila colmenas a distancia, para que el apicultor detecte los problemas sin tener que abrirlas. Vamos a contar qué es y qué hace, qué hizo el equipo que lo construyó, y qué hicimos nosotros desde Sistemas Operativos.

**2. Agenda.** Las tres partes.

**3. El problema.**

> Hoy, para saber cómo está una colonia hay que abrir la colmena. Eso tiene tres problemas. Es lento y costoso, y cada apertura enfría y estresa a las abejas. Las plagas se detectan tarde: la Varroa es un ácaro parásito y el avispón caza abejas en la entrada, y cuando se notan, el daño ya está hecho. Y los apiarios están lejos, sin electricidad, con mala señal y mucha humedad. El cliente fue ESRI, con apicultores de Panamá. El usuario es el apicultor.

**4. La solución.**

> SmartHive tiene tres piezas. Un **nodo** en la colmena mide temperatura, humedad y peso, fotografía la entrada, detecta plagas ahí mismo y guarda los datos si se cae la red. Un **servidor** recibe los datos, guarda el historial, aplica las reglas de alerta y ofrece una API. Y un **panel** web donde el apicultor ve el estado de cada colmena y recibe las alertas, también por correo. No construyen el gateway, que es un router o un PC que ya existe, ni la colmena, ni una app nativa.

### P2 · Diapositivas 5 a 7: cómo funciona

**5. El viaje de un dato.** Recorrer el diagrama de izquierda a derecha.

> El nodo publica sus lecturas por MQTT, un protocolo liviano de publicar y suscribir, cifrado con TLS mutuo: cada nodo tiene su propio certificado y solo puede publicar en sus propios temas. El broker, Mosquitto, se las entrega al ingestor, que las guarda en PostgreSQL con TimescaleDB, una extensión para series de tiempo. El ingestor avisa al worker de alertas con LISTEN/NOTIFY, un mecanismo de PostgreSQL para notificar a otro proceso. El worker evalúa las reglas y, si hay alerta, manda el correo con la foto. El panel lee todo a través de la API, también en tiempo real por WebSocket. Las fotos viajan aparte, por HTTPS, y solo las relevantes. Cada caja es un proceso en su propio contenedor: son nueve servicios.

**6. El nodo por dentro.**

> El nodo es una Raspberry Pi 3B con sensores baratos: un DHT11 para temperatura y humedad, una celda de carga para el peso y una cámara en la entrada. Hay dos ideas clave en el diseño. Primera: la detección de plagas se hace en el propio nodo, con un modelo YOLO11n que distingue abeja, Varroa y avispa. Por la red solo viaja el resultado, lo que ahorra tráfico y energía. Segunda: nada se pierde sin red. Cada mensaje se escribe primero en una cola SQLite en la microSD, y solo se marca como enviado cuando el broker confirma que lo recibió. Si llega dos veces, el servidor descarta el repetido por su identificador.

**7. Lo que ve el apicultor.**

> Así se ve del lado del apicultor: el panel con las cinco colmenas, la alerta del avispón con la caja que dibujó el modelo, y el correo con la foto. Ahora lo vemos en vivo.

### P2 · Diapositiva 8: demo en vivo

1. **Terminal:** `docker compose ps`
   > Estos son los nueve servicios: broker MQTT, base de datos, ingestor, worker, API, proxy, frontend, correo y el simulador, que corre cinco nodos con el código real del nodo.
2. **Dashboard (8080):** mostrar las cinco colmenas y abrir la colmena 3.
   > La colmena 3 tiene una anomalía de humedad: el sistema la compara con sus propios días anteriores.
3. **Panel (8090):** botón **Hornet attack** sobre `sim-0002`.
   > Simulamos un avispón en la entrada. El nodo lo detecta y publica por MQTT. El ingestor lo guarda y despierta al worker con LISTEN/NOTIFY, y el worker abre la alerta.
4. **Dashboard:** la alerta aparece en unos 15 s. Si tarda, seguir hablando. Abrirla y mostrar **la foto con la caja de detección**.
5. **Mailpit (8025):** el correo "[SmartHive] Hornet at the entrance" llega casi enseguida.
   > El worker revisa cada 15 s o cuando lo despiertan.
6. **Dashboard:** en el detalle de la alerta, pulsar **Reconocer** y después **Resolver**.

Decir en voz alta qué es real y qué es simulado (está en la diapositiva). La respuesta honesta es una fortaleza: solo se reemplaza el hardware.

---

## Parte 2 · Lo que hizo el equipo original

### P3 · Diapositivas 9 y 10

**9. El cambio de alcance.**

> SmartHive lo construyó un equipo de seis estudiantes para su curso de desarrollo de software, con un cliente real, trabajando con Scrum en sprints de dos semanas. Sus nombres están en la última diapositiva. La propuesta inicial era muy ambiciosa: predecir la producción de miel, detectar la enjambrazón por el sonido y detectar plagas, con un ESP32 y radio LoRaWAN. En el sprint 2 chocaron con dos realidades. No había datos reales etiquetados, porque los apicultores no registran pesos, cosechas ni audio. Y eran tres sistemas de IA para un semestre. Decidieron entregar una sola capacidad de IA de punta a punta, la detección de plagas, junto con el nodo y el panel.

**10. En qué estado lo recibimos.**

> Lo recibimos como una versión beta que funciona de punta a punta. Quedaban pendientes del lado del hardware: elegir la cámara, medir el modelo en la Pi real, calibrar el peso y detectar el escarabajo, del que no hay datos. El equipo decidió no instalarlo en campo, porque la finca estaba a seis o siete horas, en época de exámenes. A cambio, entregan la documentación para que el cliente lo instale. Nuestro trabajo parte de ese estado, marcado en el repositorio con la etiqueta `base-original`.

---

## Parte 3 · Nuestro trabajo de Sistemas Operativos

### P4 · Diapositivas 11 a 13

**11. El sistema operativo dentro de SmartHive.**

> Antes de contar lo que cambiamos, mostramos dónde aparece el sistema operativo en el proyecto.
>
> **Procesos aislados.** Cada servicio es un contenedor. El kernel lo aísla con **namespaces**, que le dan su propia vista de procesos, red y montajes, y lo contabiliza con **cgroups**. De ahí medimos la CPU y la memoria de cada servicio.
>
> **Comunicación entre procesos.** MQTT entre el nodo y el servidor. LISTEN/NOTIFY de PostgreSQL entre el ingestor y el worker: el worker duerme hasta que lo despiertan.
>
> **E/S asíncrona.** La API es un solo proceso con asyncio: un bucle de eventos que alterna entre peticiones mientras esperan a la base de datos.
>
> **Durabilidad.** La cola del nodo es SQLite en modo WAL: un mensaje confirmado sobrevive a que el proceso muera.
>
> **Drivers del kernel.** El DHT11 se lee con el driver IIO del kernel, en `/sys/bus/iio`: la temporización del sensor la maneja el kernel, no el programa.
>
> **Servicio del sistema.** En la Pi, el nodo corre como servicio de systemd: usuario sin privilegios, límite de memoria de 60 MB en su cgroup y apagado limpio al recibir `SIGTERM`.

**12. Nuestro problema y objetivo.**

> El proyecto funcionaba, pero el backend era difícil de mantener. Cada archivo de rutas HTTP mezclaba los modelos de datos, las consultas SQL y las reglas del negocio. Había módulos sueltos, y el motor de alertas dependía de la capa HTTP. Nuestro objetivo: hacerlo **sin cambiar el comportamiento**, y **demostrarlo con mediciones** contra el código original.

**13. Backend: de un archivo a cuatro capas.**

> Antes, todo estaba en el mismo archivo. Ahora las dependencias van en un solo sentido. Las rutas solo manejan HTTP. Los servicios tienen las reglas y no conocen HTTP: lanzan errores propios, como `NotFound`, y la capa HTTP los traduce a la misma respuesta 404 de antes. Los repositorios tienen todo el SQL. Y `Executor` es un protocolo que solo dice «algo que ejecuta SQL»: es la **inversión de dependencias**, porque las capas internas dependen de una abstracción y no de la clase HTTP.
>
> Lo hicimos en **11 de los 12 grupos de rutas**. El único que queda es `health`, a propósito: es un `SELECT 1` de diagnóstico, sin reglas que separar. Las rutas pasaron de 1756 a 743 líneas, y las consultas SQL dentro de ellas, de 51 a 1. Dos cosas más lo sostienen: 35 pruebas unitarias de las reglas con una base de datos falsa, que corren en un segundo, y una **prueba de arquitectura** que lee los imports del código y falla si una capa importa hacia arriba. La arquitectura ya no depende de que alguien la revise a mano.

### P5 · Diapositivas 14 a 16

**14. Resultados.**

> Tenemos cuatro evidencias de que el refactor no cambió el comportamiento. El esquema OpenAPI completo, con 38 rutas y 39 modelos, es **idéntico byte a byte**: ningún cliente puede notar el cambio. El verificador de punta a punta da **138 de 138**. La RAM total es la misma: 711 contra 703 MiB con el refactor completo. Y de paso arreglamos una prueba que fallaba al azar.
>
> **CPU.** Hicimos 11 corridas completas, en tres tandas. En la primera, la CPU de la API pareció subir de 2,8 % a 5 %, y lo investigamos. Era el pico del final del verificador: se reinicia la API y se prueban seis inicios de sesión fallidos, cada uno con un hash **Argon2**, que gasta CPU a propósito para frenar los ataques de fuerza bruta. Como medimos una foto cada 5 s, la altura del pico depende de cuándo cae la foto. Al repetir apareció otra cosa: la CPU de *todos* los servicios bajó a la mitad entre una tanda y otra, en las dos versiones por igual. Era el entorno de la máquina, no el código. Por eso comparamos dentro de tandas controladas e intercaladas, y lo hicimos dos veces: con 4 rutas en capas, la API consume **1,16 % contra 1,13 %**; con el refactor completo, **1,14 % contra 1,14 %**. En una de esas corridas la RAM pareció subir, y era lo mismo: una sola muestra tomada a mitad de un hash Argon2, que reserva 64 MiB a propósito.
>
> **Hallazgos.** El verificador del código original falló una vez diciendo que «se perdieron datos». Revisamos los logs del broker y la base de datos: no se perdió nada. El verificador contaba lecturas de un ciclo de 10 s en una ventana de 28 s, y según la fase entraban 3 o 2. Esa vez la tercera quedó fuera por 27 ms. Lo arreglamos ampliando la ventana a 30 s, que siempre contiene 3. La otra prueba fallaba por una **condición de carrera**: las fotos se nombran con UUIDv7, que se ordena por milisegundo, pero dentro de un mismo milisegundo el orden es aleatorio. Antes fallaba 1 de cada 10 veces; ahora pasa 10 de 10.

**15. Conclusiones y limitaciones.**

> El refactor no cambió el comportamiento. Medir contra una línea base evitó que le atribuyéramos un costo que no tiene. Y las fallas intermitentes que encontramos eran problemas de tiempo: la resolución del reloj y una ventana de medición mal ajustada.
>
> Limitaciones: hicimos pocas repeticiones (2 por versión en cada tanda controlada), en un portátil con nodos simulados y no en la Raspberry Pi. Muestreamos cada 5 s, así que los picos cortos de Argon2 salen al azar. Y queda una prueba intermitente cuya causa no confirmamos.

**16. Preguntas.** Agradecer y nombrar al equipo original.

---

## Preguntas probables

**P1 (proyecto y alcance)**
- *¿Por qué eligieron este proyecto?* Porque es de una compañera del equipo, es un sistema real con muchos procesos que se comunican, y el profesor lo aprobó como trabajo final.
- *¿Qué aportaron ustedes si el proyecto ya existía?* El refactor del backend en capas (11 de 12 grupos de rutas, la reorganización de módulos, pruebas unitarias de los servicios y una prueba de arquitectura), el arreglo de la condición de carrera, los scripts de medición y la comparación con línea base. Todo está en commits posteriores a la etiqueta `base-original`.

**P2 (arquitectura y demo)**
- *¿Por qué MQTT y no HTTP desde el nodo?* Es liviano, mantiene la conexión abierta, confirma la entrega (QoS 1 con PUBACK) y desacopla al nodo del servidor.
- *¿Cómo se entera el worker de un mensaje nuevo?* Por LISTEN/NOTIFY de PostgreSQL: el ingestor hace NOTIFY y el worker despierta. Agrupa ráfagas de avisos en 0,5 s y, si no llega nada, igual evalúa cada 15 s en la demo.
- *¿Cómo garantizan que no se pierdan datos?* El nodo guarda primero en SQLite en modo WAL y marca el mensaje como enviado solo cuando el broker confirma (PUBACK). Si el broker se cae, la cola espera. Al volver, el servidor descarta los duplicados por el id del mensaje.
- *¿El modelo es preciso?* La demo prueba que el flujo funciona con el modelo real, no su precisión en una colmena real: las fotos de la demo son del mismo conjunto con el que se entrenó.

**P3 (equipo original)**
- *¿Por qué no lo instalaron en una colmena real?* La finca ofrecida estaba a 6 o 7 horas, en época de exámenes. El equipo decidió, por unanimidad, entregar la documentación para que el cliente lo instale.
- *¿Por qué quitaron la predicción de miel y la enjambrazón?* No había datos reales para entrenar esos modelos, y tres sistemas de IA eran demasiado para un semestre.

**P4 (SO y refactor)**
- *¿Qué es un cgroup?* Un mecanismo del kernel que agrupa procesos para contabilizar y limitar CPU, memoria y E/S. Cada contenedor es un cgroup, y el nodo usa uno con `MemoryMax=60M` vía systemd.
- *¿Y los namespaces?* Le dan al proceso su propia vista de PIDs, red, montajes y usuarios.
- *¿La API es multihilo?* No. Es un proceso con asyncio: un bucle de eventos que alterna entre peticiones mientras esperan E/S. Cada petición usa una transacción.
- *¿Qué es el `Executor` y por qué?* Es un protocolo de Python: "algo con un método `execute` de SQL". Los repositorios dependen de eso y no de la clase HTTP. Es inversión de dependencias, y la transacción de la API (`Transaction`) lo cumple por tipado estructural. Por eso las pruebas unitarias le pasan a los servicios una base falsa (`FakeDb`) sin cambiar una línea del código.
- *¿Por qué `health` no está en capas?* Porque no tiene reglas: es un `SELECT 1` que debe abrir su propia conexión para responder 503 si la base está caída, no usar la transacción de la petición. Separarlo en tres capas no aportaría nada.
- *¿Cómo saben que nadie va a romper las capas después?* Hay una prueba de arquitectura (`test_architecture.py`) que lee los imports con `ast`. Si un servicio importa la capa HTTP, o una ruta usa un repositorio directamente, la prueba falla y dice el archivo y la línea.
- *¿Cómo manejan las descargas grandes si el servicio no conoce la conexión?* Con otro protocolo, `Streamer`: "algo que entrega las filas de una consulta por partes". La implementación abre su propia conexión con un cursor del lado del servidor, así que un rango largo nunca está completo en memoria.

**P5 (resultados)**
- *¿Cómo saben que el refactor no cambió nada?* Por cuatro evidencias: el esquema OpenAPI es idéntico byte a byte, las mismas pruebas pasan, el verificador da 138/138 y el consumo está dentro del ruido.
- *¿Por qué no compararon todas las corridas juntas?* Porque entre la primera y la segunda tanda la CPU de todos los servicios cambió por igual, incluido el simulador, cuyo código es idéntico: era el entorno de la máquina. Dentro de cada tanda controlada las corridas se intercalaron (original, nuevo, original, nuevo) con el mismo protocolo, así que una diferencia que quedara sería atribuible al código. Lo hicimos dos veces, con 4 rutas en capas y con 11, y no quedó ninguna.
- *¿Qué es Argon2 y por qué gasta tanta CPU?* Es una función de hash de contraseñas diseñada para ser lenta y usar mucha memoria. Así, probar millones de contraseñas cuesta muchísimo. Seis intentos fallidos generan un pico visible.

---

## Ensayo

- Ensayar al menos una vez completo, con la demo en vivo.
- Mientras llega la alerta del avispón, seguir narrando el camino del dato: no quedarse esperando en silencio.
- Si la alerta no aparece en 30 s, seguir con la narración y volver al dashboard al final del bloque.
