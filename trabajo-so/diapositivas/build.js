// Genera trabajo-so/SmartHive-SO.pptx.
// Uso: cd trabajo-so/diapositivas && npm install && node build.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");

const OUT = process.env.OUT || path.join(__dirname, "..", "SmartHive-SO.pptx");
const IMG = (f) => path.join(__dirname, "img", f);

// Paleta: miel sobre negro cálido
const K = {
  ink: "1C1712", // fondo oscuro, texto
  brown: "4A3F33", // tarjetas sobre fondo oscuro
  sand: "F3EEE6", // tarjetas sobre fondo claro
  amber: "E59A0B",
  rust: "B4351C",
  green: "2E7D4F",
  taupe: "7A6E62",
  teal: "264653",
  gold: "F6C453",
  cream: "FFF4D6",
  white: "FFFFFF",
};
const HEAD = "Cambria";
const BODY = "Calibri";
const CODE = "Courier New";

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.title = "SmartHive: monitoreo de colmenas y refactor del backend";
pres.subject = "Trabajo final de Sistemas Operativos";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

// ---------- Layouts ----------
const SECCIONES = {
  P1: "1 · ¿Qué es SmartHive?",
  P2: "2 · Lo que hizo el equipo original",
  P3: "3 · Nuestro trabajo de Sistemas Operativos",
};
for (const [key, label] of Object.entries(SECCIONES)) {
  pres.defineSlideMaster({
    title: "CLARO_" + key,
    background: { color: K.white },
    objects: [
      {
        placeholder: {
          options: {
            name: "title", type: "title", x: 0.4, y: 0.28, w: 9.2, h: 0.75,
            fontFace: HEAD, fontSize: 28, bold: true, color: K.ink, align: "center", valign: "middle",
          },
          text: "",
        },
      },
      { text: { text: label, options: { x: 0.4, y: 5.22, w: 6, h: 0.28, fontFace: BODY, fontSize: 9, color: K.taupe, margin: 0 } } },
    ],
    slideNumber: { x: 9.1, y: 5.22, w: 0.5, h: 0.28, fontFace: BODY, fontSize: 9, color: K.taupe, align: "right" },
  });
}
pres.defineSlideMaster({
  title: "OSCURO",
  background: { color: K.ink },
  objects: [
    {
      placeholder: {
        options: {
          name: "title", type: "title", x: 0.4, y: 0.28, w: 9.2, h: 0.75,
          fontFace: HEAD, fontSize: 28, bold: true, color: K.white, align: "center", valign: "middle",
        },
        text: "",
      },
    },
  ],
  slideNumber: { x: 9.1, y: 5.22, w: 0.5, h: 0.28, fontFace: BODY, fontSize: 9, color: K.gold, align: "right" },
});

// ---------- Ayudas ----------
const T = (s, text, o) => s.addText(text, { isTextBox: true, fontFace: BODY, color: K.ink, margin: 0, ...o });
const card = (s, x, y, w, h, color = K.sand) =>
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color }, line: { color, width: 0 }, rectRadius: 0.08 });
const hex = (s, x, y, d, label, fill = K.amber, color = K.ink, size = 12) => {
  s.addShape(pres.shapes.HEXAGON, { x, y, w: d, h: d * 0.88, fill: { color: fill }, line: { color: fill, width: 0 } });
  if (label !== undefined && label !== "")
    T(s, String(label), { x, y, w: d, h: d * 0.88, align: "center", valign: "middle", bold: true, fontSize: size, color });
};
const arrow = (s, x1, y1, x2, y2, color = K.taupe, w = 1.5, head = true) => {
  const o = {
    x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    line: { color, width: w, ...(head ? { endArrowType: "triangle" } : {}) },
  };
  if (x2 < x1) o.flipH = true;
  if (y2 < y1) o.flipV = true;
  s.addShape(pres.shapes.LINE, o);
};
const bullets = (items, o = {}) =>
  items.map((t, i) => ({
    text: t,
    options: { bullet: { indent: 12 }, paraSpaceAfter: o.gap ?? 5, breakLine: i < items.length - 1, ...(o.run || {}) },
  }));
const slide = (master, title, notes) => {
  const s = pres.addSlide({ masterName: master });
  if (title) s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
};

// =====================================================================
// PARTE 1 · ¿QUÉ ES SMARTHIVE?
// =====================================================================

// 1 · Portada
{
  const s = slide("OSCURO", null,
    "P1. Saludar y presentar al equipo. En una frase: SmartHive es un sistema que vigila colmenas a distancia para que el apicultor detecte problemas sin abrirlas. Vamos a contar qué es, qué hizo el equipo que lo construyó y qué hicimos nosotros desde Sistemas Operativos.");
  // Panal decorativo
  // Teselado de hexágonos con puntas a los lados: paso horizontal = ancho - punta, columnas impares media fila abajo
  const d = 1.0, hh = d * 0.88, tip = hh * 0.25, gap = 0.05;
  const stepX = d - tip + gap, stepY = hh + gap, x0 = 6.35, y0 = 0.55;
  const pattern = [ // [columna, fila, tipo]
    [0, 1, "f"], [0, 2, "o"], [1, 0, "o"], [1, 1, "d"], [1, 2, "o"],
    [2, 0, "f"], [2, 1, "f"], [2, 2, "o"], [3, 0, "o"], [3, 1, "o"],
  ];
  const cells = pattern.map(([c, r, k]) => [x0 + c * stepX, y0 + r * stepY + (c % 2) * stepY / 2, k]);
  for (const [x, y, k] of cells) {
    const fill = k === "f" ? { color: K.amber } : k === "d" ? { color: "A36F0A" } : { type: "none" };
    s.addShape(pres.shapes.HEXAGON, { x, y, w: d, h: hh, fill, line: { color: K.gold, width: 1 } });
  }
  T(s, "SmartHive", { x: 0.6, y: 1.35, w: 6.2, h: 0.9, fontFace: HEAD, fontSize: 44, bold: true, color: K.white });
  T(s, "Monitoreo de colmenas y refactor del backend", { x: 0.6, y: 2.25, w: 6.0, h: 0.5, fontFace: HEAD, fontSize: 20, color: K.white });
  T(s, "Trabajo final · Sistemas Operativos · Diciembre 2026", { x: 0.6, y: 3.05, w: 6, h: 0.35, fontSize: 14, color: K.gold });
  T(s, "Carlos Forero · Karen Michelle Jimenez · Jose Luis Cruz · Jose David Mesa · Sara Galván O.",
    { x: 0.6, y: 3.45, w: 6.4, h: 0.5, fontSize: 11, color: K.white });
}

// 2 · Agenda
{
  const s = slide("CLARO_P1", "De qué vamos a hablar",
    "P1. Tres partes. Primero, qué es SmartHive y qué hace, con una demo en vivo, para que todos entendamos el sistema. Segundo, quiénes lo construyeron y cómo. Tercero, lo que hicimos nosotros: dónde aparece el sistema operativo, el refactor del backend y las mediciones.");
  const cols = [
    ["1", "¿Qué es SmartHive?", ["El problema del apicultor", "La solución y sus tres piezas", "Cómo viaja un dato", "Demo en vivo"]],
    ["2", "El equipo original", ["El cambio de alcance", "De la idea a la beta", "El proyecto en cifras", "En qué estado lo recibimos"]],
    ["3", "Nuestro trabajo de SO", ["Conceptos de SO en SmartHive", "Refactor del backend en capas", "Mediciones contra una línea base", "Conclusiones"]],
  ];
  cols.forEach(([n, t, items], i) => {
    const x = 0.5 + i * 3.08;
    card(s, x, 1.35, 2.9, 3.45);
    hex(s, x + 0.25, 1.6, 0.6, n, K.amber, K.ink, 16);
    T(s, t, { x: x + 0.25, y: 2.25, w: 2.45, h: 0.45, fontSize: 16, bold: true });
    T(s, bullets(items, { gap: 7 }), { x: x + 0.25, y: 2.8, w: 2.5, h: 1.8, fontSize: 12.5, valign: "top" });
  });
}

// 3 · El problema
{
  const s = slide("CLARO_P1", "El problema",
    "P1. Contexto para quien no sabe de apicultura. Hoy, para saber cómo está una colonia hay que abrir la colmena: es lento, cuesta desplazarse y cada apertura estresa a las abejas. La Varroa es un ácaro parásito y el avispón caza abejas en la entrada; cuando se notan, el daño ya está hecho. Y los apiarios están lejos, sin electricidad ni buena señal. El cliente fue ESRI con apicultores de Panamá; el usuario es el apicultor.");
  T(s, "Para saber cómo está una colonia, hoy hay que abrir la colmena", { x: 0.5, y: 1.05, w: 9, h: 0.35, fontSize: 14, color: K.taupe, align: "center", italic: true });
  const items = [
    ["Inspecciones manuales", "Se revisa abriendo la colmena en el sitio: es lento, costoso y cada apertura enfría y estresa a la colonia."],
    ["Plagas detectadas tarde", "La Varroa (un ácaro parásito) y los avispones pueden debilitar o destruir una colonia antes de la siguiente inspección."],
    ["Condiciones difíciles", "Apiarios remotos, sin red eléctrica, con conexión intermitente y mucha humedad: los equipos deben ser autónomos y robustos."],
  ];
  items.forEach(([t, d], i) => {
    const x = 0.5 + i * 3.08;
    card(s, x, 1.6, 2.9, 2.6);
    hex(s, x + 0.25, 1.82, 0.55, i + 1, K.rust, K.white, 14);
    T(s, t, { x: x + 0.25, y: 2.45, w: 2.45, h: 0.4, fontSize: 15, bold: true });
    T(s, d, { x: x + 0.25, y: 2.9, w: 2.45, h: 1.2, fontSize: 12.5, valign: "top" });
  });
  card(s, 0.5, 4.4, 9.0, 0.6, K.cream);
  T(s, [
    { text: "Cliente: ", options: { bold: true } }, { text: "ESRI y apicultores de Panamá     " },
    { text: "Usuario: ", options: { bold: true } }, { text: "el apicultor, que vigila sus colmenas y responde a las alertas" },
  ], { x: 0.75, y: 4.4, w: 8.6, h: 0.6, fontSize: 12.5, valign: "middle" });
}

// 4 · La solución
{
  const s = slide("CLARO_P1", "La solución: tres piezas",
    "P1. Un nodo vigila la colmena entre inspecciones y avisa al apicultor. Tres piezas: el nodo en la colmena, el servidor que guarda y decide, y el panel donde el apicultor mira y recibe alertas. Importante: no construyen el gateway (es un router o un PC que ya existe), ni la colmena, ni una app nativa.");
  T(s, "Un nodo vigila la colmena entre inspecciones y avisa al apicultor", { x: 0.5, y: 1.05, w: 9, h: 0.35, fontSize: 14, color: K.taupe, align: "center", italic: true });
  const cols = [
    ["Nodo en la colmena", K.amber, ["Mide temperatura, humedad y peso", "Fotografía la entrada", "Detecta plagas en el propio nodo", "Guarda los datos si no hay red"]],
    ["Servidor", K.green, ["Recibe los datos por MQTT", "Guarda el historial (series de tiempo)", "Aplica las reglas de alerta", "Ofrece una API REST"]],
    ["Panel y alertas", K.teal, ["Estado e historial de cada colmena", "Última foto de la entrada", "Alertas en la app y por correo", "Registro de lo que hizo el apicultor"]],
  ];
  cols.forEach(([t, c, items], i) => {
    const x = 0.5 + i * 3.2;
    card(s, x, 1.6, 2.75, 2.65);
    hex(s, x + 0.22, 1.8, 0.5, i + 1, c, K.white, 13);
    T(s, t, { x: x + 0.85, y: 1.8, w: 1.8, h: 0.44, fontSize: 15, bold: true, valign: "middle" });
    T(s, bullets(items, { gap: 6 }), { x: x + 0.22, y: 2.45, w: 2.4, h: 1.7, fontSize: 12.5, valign: "top" });
    if (i < 2) arrow(s, x + 2.8, 2.92, x + 3.15, 2.92, K.amber, 2.25);
  });
  T(s, [
    { text: "Fuera del alcance: ", options: { bold: true } },
    { text: "el gateway (un router o PC que ya existe), el hardware de la colmena, una app nativa, SMS o WhatsApp y el enlace de largo alcance." },
  ], { x: 0.5, y: 4.45, w: 9, h: 0.5, fontSize: 11.5, color: K.taupe });
}

// 5 · El viaje de un dato
{
  const s = slide("CLARO_P1", "El viaje de un dato",
    "P2. Seguir una lectura de izquierda a derecha. El nodo publica por MQTT con TLS mutuo: cada nodo tiene su certificado y solo puede publicar en sus propios temas. El broker Mosquitto la entrega al ingestor, que la guarda en PostgreSQL con TimescaleDB y avisa al worker con LISTEN/NOTIFY. El worker evalúa las reglas y, si hay alerta, manda el correo con la foto. El panel lee todo por la API, también en tiempo real por WebSocket. Las fotos van aparte, por HTTPS, y solo las relevantes. Cada caja es un proceso en su propio contenedor.");
  const X = [0.45, 2.95, 5.45, 7.95], W = 1.75, R1 = 1.3, R2 = 2.85, H = 0.95;
  const box = (x, y, t, sub, c) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: W, h: H, fill: { color: c }, line: { color: c, width: 0 }, rectRadius: 0.08 });
    T(s, [{ text: t, options: { bold: true, fontSize: 13, breakLine: true } }, { text: sub, options: { fontSize: 10.5 } }],
      { x: x + 0.1, y, w: W - 0.2, h: H, align: "center", valign: "middle", color: K.white });
  };
  box(X[0], R1, "Nodo", "Raspberry Pi: mide, detecta y guarda", K.amber);
  box(X[1], R1, "Broker MQTT", "Mosquitto", K.teal);
  box(X[2], R1, "Ingestor", "valida y guarda", K.teal);
  box(X[3], R1, "Base de datos", "PostgreSQL + TimescaleDB", K.brown);
  box(X[3], R2, "Worker de alertas", "evalúa las reglas", K.teal);
  box(X[2], R2, "API", "REST y WebSocket", K.teal);
  box(X[1], R2, "Panel web", "detrás del proxy Caddy", K.green);
  box(X[0], R2, "Apicultor", "mira el panel y recibe correos", K.rust);
  const my1 = R1 + H / 2, my2 = R2 + H / 2;
  const lab = (x, y, w, t, align = "center") => T(s, t, { x, y, w, h: 0.25, fontSize: 9.5, color: K.taupe, align, italic: true });
  const g = X[1] - X[0] - W; // hueco entre cajas
  arrow(s, X[0] + W, my1, X[1], my1); lab(X[0] + W, my1 - 0.3, g, "MQTT+TLS");
  arrow(s, X[1] + W, my1, X[2], my1); lab(X[1] + W, my1 - 0.3, g, "entrega");
  arrow(s, X[2] + W, my1, X[3], my1); lab(X[2] + W, my1 - 0.3, g, "INSERT");
  arrow(s, X[3] + W / 2, R1 + H, X[3] + W / 2, R2); lab(X[3] + W / 2 + 0.08, R1 + H + 0.15, 1.2, "LISTEN/NOTIFY", "left");
  arrow(s, X[3] + 0.25, R1 + H, X[2] + W - 0.25, R2); lab(X[2] + W - 0.35, R1 + H + 0.12, 0.9, "consultas");
  arrow(s, X[2], my2, X[1] + W, my2); lab(X[1] + W, my2 - 0.3, g, "JSON");
  arrow(s, X[1], my2, X[0] + W, my2);
  // correo: del worker al apicultor por debajo
  const yb = 4.2;
  arrow(s, X[3] + W / 2, R2 + H, X[3] + W / 2, yb, K.rust, 1.5, false);
  arrow(s, X[3] + W / 2, yb, X[0] + W / 2, yb, K.rust, 1.5, false);
  arrow(s, X[0] + W / 2, yb, X[0] + W / 2, R2 + H, K.rust, 1.5, true);
  T(s, "correo con la foto de la plaga", { x: 3.6, y: yb + 0.03, w: 2.8, h: 0.25, fontSize: 9.5, color: K.rust, align: "center", italic: true });
  T(s, "Cada caja es un proceso en su propio contenedor: 9 servicios en total. Las fotos viajan aparte, por HTTPS, y solo las relevantes.",
    { x: 0.5, y: 4.6, w: 9, h: 0.4, fontSize: 11.5, color: K.ink, align: "center" });
}

// 6 · El nodo por dentro
{
  const s = slide("CLARO_P1", "El nodo por dentro",
    "P2. El nodo es una Raspberry Pi 3B con sensores baratos. Dos ideas clave del diseño. Una: la detección de plagas se hace en el nodo con un modelo YOLO11n; por la red viaja solo el resultado y las fotos que importan, lo que ahorra tráfico y energía. Dos: nada se pierde sin red. Cada mensaje se escribe primero en una cola SQLite en la microSD y solo se marca como enviado cuando el broker confirma con un PUBACK. Si el mensaje llega dos veces, el servidor descarta el repetido por su identificador.");
  const hw = [
    ["Raspberry Pi 3B", "el computador del nodo"],
    ["DHT11", "temperatura y humedad"],
    ["HX711 y celda de carga", "peso"],
    ["Cámara", "fotos de la entrada"],
    ["microSD", "sistema y cola de mensajes"],
    ["Batería Li-ion 3S2P", "no hay red eléctrica"],
  ];
  T(s, "Hardware", { x: 0.5, y: 1.15, w: 4, h: 0.35, fontSize: 15, bold: true, color: K.taupe });
  hw.forEach(([t, d], i) => {
    const y = 1.55 + i * 0.57;
    card(s, 0.5, y, 4.1, 0.49);
    hex(s, 0.65, y + 0.1, 0.33, "", K.amber);
    T(s, [{ text: t, options: { bold: true } }, { text: "  ·  " + d, options: { color: K.taupe } }],
      { x: 1.15, y, w: 3.4, h: 0.49, fontSize: 12, valign: "middle" });
  });
  const hl = [
    ["Detección en el borde", "El modelo YOLO11n corre en el nodo y distingue abeja, Varroa y avispa. Solo viajan el resultado y las fotos relevantes: menos tráfico y menos energía.", K.green],
    ["Nada se pierde sin red", "Cada mensaje se guarda primero en una cola SQLite en la microSD y se marca como enviado solo cuando el broker confirma (PUBACK). Si llega repetido, el servidor lo descarta por su id.", K.teal],
  ];
  hl.forEach(([t, d, c], i) => {
    const y = 1.55 + i * 1.83;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.0, y, w: 4.5, h: 1.55, fill: { color: c }, line: { color: c, width: 0 }, rectRadius: 0.08 });
    T(s, t, { x: 5.25, y: y + 0.15, w: 4.0, h: 0.38, fontSize: 15, bold: true, color: K.white });
    T(s, d, { x: 5.25, y: y + 0.55, w: 4.05, h: 0.98, fontSize: 12, color: K.white, valign: "top" });
  });
}

// 7 · Lo que ve el apicultor
{
  const s = slide("CLARO_P1", "Lo que ve el apicultor",
    "P2. Así se ve del lado del apicultor. Uno: el panel del apiario con las cinco colmenas y su estado. Dos: cuando el nodo detecta un avispón, la alerta trae la foto con la caja que dibujó el modelo. Tres: si la alerta es crítica, llega un correo con la foto. Ahora lo vemos en vivo.");
  const imgs = [
    ["panel.png", 1140, 782, "1. Panel del apiario: cinco colmenas y su estado"],
    ["avispon.png", 842, 724, "2. Avispón detectado: la caja la dibuja el modelo"],
    ["correo.png", 740, 538, "3. Correo de alerta crítica con la foto"],
  ];
  const colW = 2.9, gap = 0.15, top = 1.3, maxH = 3.0;
  imgs.forEach(([f, pw, ph, cap], i) => {
    const x0 = 0.5 + i * (colW + gap);
    let w = colW, h = (colW * ph) / pw;
    if (h > maxH) { h = maxH; w = (maxH * pw) / ph; }
    const x = x0 + (colW - w) / 2, y = top + (maxH - h) / 2;
    s.addImage({ path: IMG(f), x, y, w, h, altText: cap });
    s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { type: "none" }, line: { color: "D9D1C4", width: 0.75 } });
    T(s, cap, { x: x0, y: y + h + 0.12, w: colW, h: 0.5, fontSize: 11.5, align: "center", valign: "top" });
  });
}

// 8 · Demo en vivo
{
  const s = slide("OSCURO", "Demo: el sistema funcionando",
    "P2 narra; una sola persona maneja el teclado. Seguir el guion (GUION.md). Mientras llega la alerta, explicar el camino: nodo, MQTT, ingestor, NOTIFY, worker. Si algo falla, pasar a la diapositiva anterior con las capturas.");
  const steps = [
    ["docker compose ps", "los nueve servicios en marcha"],
    ["Panel", "cinco colmenas; la colmena 3 con una anomalía de humedad"],
    ["Panel de simulación", "llega un avispón a la colmena 2"],
    ["Alerta", "aparece en unos 15 s, con la foto y la caja de detección"],
    ["Correo", "la alerta crítica llega con la foto"],
    ["Apicultor", "reconoce la alerta y la resuelve con una nota"],
  ];
  steps.forEach(([t, d], i) => {
    const y = 1.25 + i * 0.6;
    hex(s, 0.6, y, 0.48, i + 1, K.amber, K.ink, 12);
    T(s, [{ text: t, options: { bold: true, color: K.gold } }, { text: "   " + d, options: { color: K.white } }],
      { x: 1.25, y, w: 5.2, h: 0.42, fontSize: 13, valign: "middle" });
  });
  card(s, 6.75, 1.25, 2.85, 3.45, K.brown);
  [
    ["Qué es real", "El software del nodo, el modelo de detección, el broker, el servidor y el panel."],
    ["Qué es simulado", "Los sensores y la cámara: fotos reales, grabadas."],
    ["Qué se acorta", "Las ventanas de las alertas: minutos en vez de horas."],
  ].forEach(([t, d], i) => {
    const y = 1.4 + i * 1.08;
    T(s, t, { x: 7.0, y, w: 2.4, h: 0.3, fontSize: 13.5, bold: true, color: K.gold });
    T(s, d, { x: 7.0, y: y + 0.32, w: 2.4, h: 0.7, fontSize: 11.5, color: K.white, valign: "top" });
  });
}

// =====================================================================
// PARTE 2 · EL EQUIPO ORIGINAL
// =====================================================================

// 10 · El cambio de alcance
{
  const s = slide("CLARO_P2", "El cambio de alcance",
    "P3. SmartHive lo construyó un equipo de seis estudiantes para su curso de desarrollo de software, con un cliente real, trabajando con Scrum en sprints de dos semanas (sus nombres están en la última diapositiva). La propuesta inicial era muy ambiciosa: tres sistemas de inteligencia artificial, un microcontrolador ESP32 y radio de largo alcance LoRaWAN. En el sprint 2 chocaron con dos realidades: no había datos reales etiquetados, porque los apicultores no registran pesos, cosechas ni audio, y era demasiado trabajo para un semestre. Decidieron entregar una sola capacidad de IA de punta a punta: la detección de plagas.");
  const cols = [
    ["Propuesta inicial", K.taupe, ["Predicción de la producción de miel", "Detección de enjambrazón por sonido", "Detección de plagas", "ESP32 y radio LoRaWAN", "Todo con la misma prioridad"]],
    ["Por qué cambió", K.rust, ["No había datos reales: los apicultores no registran pesos, cosechas ni audio", "Demasiado para un semestre: tres sistemas de IA, cada uno con datos, entrenamiento e integración"]],
    ["MVP", K.green, ["Nodo de sensores", "Detección de plagas", "Panel y alertas", "Condicional: predicción de miel", "Fuera: enjambrazón"]],
  ];
  cols.forEach(([t, c, items], i) => {
    const x = 0.5 + i * 3.2;
    card(s, x, 1.25, 2.75, 3.3);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.2, y: 1.45, w: 2.35, h: 0.45, fill: { color: c }, line: { color: c, width: 0 }, rectRadius: 0.06 });
    T(s, t, { x: x + 0.2, y: 1.45, w: 2.35, h: 0.45, fontSize: 14, bold: true, color: K.white, align: "center", valign: "middle" });
    T(s, bullets(items, { gap: 8 }), { x: x + 0.2, y: 2.1, w: 2.4, h: 2.35, fontSize: 13, valign: "top" });
    if (i < 2) arrow(s, x + 2.8, 2.9, x + 3.15, 2.9, K.amber, 2.25);
  });
}

// 11 · Cronología
{
  const s = slide("CLARO_P2", "De la idea a la versión beta",
    "P3. En unas seis semanas pasaron de redefinir el alcance a tener todo el flujo funcionando de punta a punta. El repositorio arranca el 6 de octubre; el primer componente integrado fue el ingestor; luego la plataforma del backend, el modelo de detección y el panel. A mediados de noviembre ya tenían la demo de un solo comando que usamos hoy.");
  const ev = [
    ["Sprint 2", "Alcance redefinido; backlog de 21 historias de usuario"],
    ["6 oct", "Repositorio de código y comienzo del sprint 3"],
    ["13 oct", "Primer PR integrado: el ingestor de telemetría"],
    ["18 oct", "Backend: API, alertas y tiempo real (17 PR)"],
    ["23 oct", "Modelo de detección v1 y v2 (YOLO11n)"],
    ["27 oct", "Panel web en el repositorio"],
    ["6–8 nov", "Peso, sincronización sin red, fotos y anomalías"],
    ["15 nov", "Bandeja de alertas y demo de un solo comando"],
  ];
  const y0 = 3.1, x0 = 1.2, step = 1.09;
  s.addShape(pres.shapes.LINE, { x: 0.55, y: y0, w: 8.9, h: 0, line: { color: K.amber, width: 2.5 } });
  ev.forEach(([d, t], i) => {
    const cx = x0 + i * step;
    hex(s, cx - 0.17, y0 - 0.15, 0.34, "", i === ev.length - 1 ? K.rust : K.amber);
    const up = i % 2 === 0;
    const bx = cx - 0.85, bw = 1.7;
    if (up) {
      T(s, d, { x: bx, y: 1.6, w: bw, h: 0.3, fontSize: 13, bold: true, align: "center", color: K.rust });
      T(s, t, { x: bx + 0.05, y: 1.92, w: bw - 0.1, h: 0.75, fontSize: 11, align: "center", valign: "top" });
      s.addShape(pres.shapes.LINE, { x: cx, y: 2.65, w: 0, h: 0.28, line: { color: "D9D1C4", width: 1 } });
    } else {
      s.addShape(pres.shapes.LINE, { x: cx, y: y0 + 0.17, w: 0, h: 0.28, line: { color: "D9D1C4", width: 1 } });
      T(s, d, { x: bx, y: 3.55, w: bw, h: 0.3, fontSize: 13, bold: true, align: "center", color: K.rust });
      T(s, t, { x: bx + 0.05, y: 3.87, w: bw - 0.1, h: 0.75, fontSize: 11, align: "center", valign: "top" });
    }
  });
}

// 12 · En cifras
{
  const s = slide("CLARO_P2", "El proyecto en cifras",
    "P3. Algunas cifras de la presentación beta del equipo original. 132 commits entre tres repositorios: el principal, el de visión y el del modelo. 27 pull requests integrados. 187 pruebas del backend, más 87 del software del nodo, y 5 flujos de integración continua. Registraban las horas por persona y por categoría: unas 340 horas entre los sprints 2 y 5.");
  const stats = [
    ["132", "commits", "en 3 repositorios"],
    ["27", "pull requests", "integrados en el principal"],
    ["187", "pruebas del backend", "más 87 del nodo y 5 flujos de CI"],
    ["≈ 340 h", "de trabajo registradas", "sprints 2 a 5, seis personas"],
  ];
  stats.forEach(([n, l, sub], i) => {
    const x = 0.5 + i * 2.3;
    card(s, x, 1.2, 2.1, 1.45);
    T(s, n, { x, y: 1.28, w: 2.1, h: 0.6, fontSize: 28, bold: true, color: K.amber, align: "center", valign: "middle" });
    T(s, l, { x, y: 1.9, w: 2.1, h: 0.3, fontSize: 12, bold: true, align: "center" });
    T(s, sub, { x: x + 0.1, y: 2.2, w: 1.9, h: 0.35, fontSize: 10, color: K.taupe, align: "center" });
  });
  s.addChart(pres.charts.BAR, [{ name: "Horas", labels: ["Sprint 2", "Sprint 3", "Sprint 4", "Sprint 5"], values: [71, 83.5, 100, 83] }], {
    x: 0.5, y: 2.85, w: 4.7, h: 2.2, barDir: "col", chartColors: [K.amber],
    showTitle: true, title: "Horas del equipo por sprint", titleFontSize: 11, titleColor: K.ink, titleFontFace: BODY,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "General", dataLabelFontSize: 10, dataLabelColor: K.ink, dataLabelFontFace: BODY,
    catAxisLabelFontSize: 10, catAxisLabelColor: K.taupe, catAxisLabelFontFace: BODY,
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, barGapWidthPct: 60,
  });
  card(s, 5.45, 3.0, 4.05, 1.75, K.cream);
  T(s, "Cómo medían su trabajo", { x: 5.65, y: 3.13, w: 3.7, h: 0.32, fontSize: 13, bold: true });
  T(s, bullets([
    "Horas por persona y por categoría: reuniones, investigación, implementación, pruebas",
    "Burndown y backlog revisados en cada sprint",
    "Retrospectiva del equipo y otra sobre el uso de IA",
  ], { gap: 4 }), { x: 5.65, y: 3.5, w: 3.7, h: 1.2, fontSize: 11.5, valign: "top" });
}

// 13 · Estado en que lo recibimos
{
  const s = slide("CLARO_P2", "En qué estado lo recibimos",
    "P3. Lo recibimos como una versión beta que funciona de punta a punta, con nodos simulados que corren el código real del nodo. Quedaban pendientes del lado del hardware: elegir la cámara, medir el modelo en la Pi real y calibrar el peso. El equipo decidió no instalarlo en campo: la finca ofrecida estaba a seis o siete horas, en época de exámenes. A cambio, entregan la documentación para que el cliente lo instale. Nuestro trabajo parte de este estado, marcado en el repositorio con la etiqueta base-original.");
  const H = { bold: true, color: K.white, fill: { color: K.teal }, fontSize: 11.5 };
  const real = { text: "Real", options: { bold: true, color: K.green } };
  const sim = { text: "Simulado", options: { bold: true, color: K.rust } };
  const rows = [
    [{ text: "Parte", options: H }, { text: "En la demo", options: H }],
    ["Software del nodo (cola, MQTT, envío de fotos)", real],
    ["Modelo de detección YOLO11n", real],
    ["Broker, servidor, base de datos, panel, correo", real],
    ["Sensores (DHT11, HX711)", sim],
    ["Cámara (fotos reales grabadas)", sim],
  ];
  s.addTable(rows, {
    x: 0.5, y: 1.2, w: 4.6, colW: [3.5, 1.1], fontFace: BODY, fontSize: 11, color: K.ink,
    border: { type: "solid", pt: 0.5, color: "D9D1C4" }, fill: { color: K.white }, rowH: 0.42, valign: "middle", margin: 0.06,
  });
  T(s, "Nuestro punto de partida: la etiqueta base-original del repositorio.", { x: 0.5, y: 4.15, w: 4.6, h: 0.5, fontSize: 11, color: K.taupe, italic: true });
  card(s, 5.35, 1.2, 4.15, 1.6);
  T(s, "Quedó pendiente", { x: 5.55, y: 1.3, w: 3.8, h: 0.33, fontSize: 13.5, bold: true });
  T(s, bullets([
    "Elegir la cámara y capturar fotos reales",
    "Medir el modelo en la Raspberry Pi real",
    "Calibrar el peso con la celda de carga",
    "Detectar el escarabajo (no hay datos)",
  ], { gap: 3 }), { x: 5.55, y: 1.66, w: 3.8, h: 1.1, fontSize: 11.5, valign: "top" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.35, y: 2.95, w: 4.15, h: 1.5, fill: { color: K.brown }, line: { color: K.brown, width: 0 }, rectRadius: 0.08 });
  T(s, "Decisión: no instalar en campo", { x: 5.55, y: 3.07, w: 3.8, h: 0.33, fontSize: 13.5, bold: true, color: K.gold });
  T(s, "La finca ofrecida estaba a 6–7 horas, en época de exámenes. A cambio, entregan la arquitectura y la guía para que el cliente instale el hardware.",
    { x: 5.55, y: 3.43, w: 3.8, h: 0.95, fontSize: 11.5, color: K.white, valign: "top" });
}

// =====================================================================
// PARTE 3 · NUESTRO TRABAJO DE SO
// =====================================================================

// 14 · El SO dentro de SmartHive
{
  const s = slide("CLARO_P3", "El sistema operativo dentro de SmartHive",
    "P4. Antes de hablar de lo que cambiamos, dónde aparece el sistema operativo en el proyecto. Procesos aislados: cada servicio es un contenedor, que el kernel aísla con namespaces y contabiliza con cgroups; de ahí sacamos nuestras mediciones. Comunicación entre procesos: MQTT entre nodo y servidor, y LISTEN/NOTIFY de PostgreSQL entre ingestor y worker. E/S asíncrona en la API. Durabilidad con SQLite en modo WAL. El DHT11 se lee con un driver del kernel. Y en la Pi, el nodo es un servicio de systemd con límite de memoria.");
  const items = [
    ["Procesos aislados", "Cada servicio es un proceso en un contenedor. Namespaces: su propia vista de PIDs, red y montajes. Cgroups: cuentan y limitan su CPU y memoria. De ahí medimos."],
    ["Comunicación (IPC)", "MQTT (publicar y suscribir) entre el nodo y el servidor. LISTEN/NOTIFY de PostgreSQL: el worker duerme hasta que el ingestor lo despierta."],
    ["E/S asíncrona", "La API es un solo proceso con asyncio: un bucle de eventos alterna entre peticiones mientras esperan a la base de datos. Una transacción por petición."],
    ["Durabilidad", "La cola del nodo es SQLite en modo WAL: un mensaje confirmado sobrevive a que el proceso muera, y se escribe menos en la microSD."],
    ["Drivers del kernel", "El DHT11 se lee con el driver IIO del kernel, en /sys/bus/iio: el kernel maneja la temporización del sensor, no el programa."],
    ["Servicio del sistema", "En la Pi, el nodo es un servicio systemd: usuario sin privilegios, MemoryMax=60M (su cgroup) y apagado limpio con SIGTERM."],
  ];
  items.forEach(([t, d], i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = 0.5 + col * 3.08, y = 1.25 + row * 1.85;
    card(s, x, y, 2.9, 1.7);
    hex(s, x + 0.18, y + 0.17, 0.36, "", [K.amber, K.teal, K.green, K.rust, K.brown, K.taupe][i]);
    T(s, t, { x: x + 0.65, y: y + 0.12, w: 2.15, h: 0.45, fontSize: 13, bold: true, valign: "middle" });
    T(s, d, { x: x + 0.18, y: y + 0.62, w: 2.6, h: 1.02, fontSize: 11, valign: "top" });
  });
}

// 15 · Problema y objetivo
{
  const s = slide("CLARO_P3", "Nuestro problema y objetivo",
    "P4. El proyecto funcionaba, pero el backend era difícil de mantener: cada archivo de rutas HTTP mezclaba los modelos de datos, el SQL y las reglas del negocio; había módulos sueltos, y el motor de alertas dependía de la capa HTTP. El profesor nos pidió un refactor con buenas prácticas. Nuestro objetivo: hacerlo sin cambiar el comportamiento, y demostrarlo midiendo contra el código original.");
  card(s, 0.5, 1.25, 4.3, 3.3);
  hex(s, 0.75, 1.5, 0.55, "!", K.rust, K.white, 16);
  T(s, "Mantenibilidad", { x: 1.45, y: 1.5, w: 3.2, h: 0.48, fontSize: 16, bold: true, valign: "middle" });
  T(s, bullets([
    "Cada archivo de rutas mezclaba modelos, consultas SQL y reglas del negocio",
    "Seis módulos sueltos en la raíz del paquete",
    "El motor de alertas dependía de la capa HTTP",
  ], { gap: 8 }), { x: 0.75, y: 2.2, w: 3.85, h: 1.6, fontSize: 12.5, valign: "top" });
  T(s, "El profesor pidió un refactor del backend con buenas prácticas.", { x: 0.75, y: 3.85, w: 3.85, h: 0.5, fontSize: 11.5, italic: true, color: K.taupe });
  T(s, "Objetivo", { x: 5.2, y: 1.25, w: 4, h: 0.4, fontSize: 16, bold: true, color: K.amber });
  const goals = [
    "Refactorizar el backend con buenas prácticas sin cambiar su comportamiento",
    "Demostrarlo con mediciones contra una línea base: el código original",
  ];
  goals.forEach((g, i) => {
    const y = 1.95 + i * 1.25;
    hex(s, 5.2, y, 0.55, i + 1, K.amber, K.ink, 14);
    T(s, g, { x: 5.95, y: y - 0.1, w: 3.55, h: 0.75, fontSize: 13.5, valign: "middle" });
  });
}

// 16 · Capas
{
  const s = slide("CLARO_P3", "Backend: de un archivo a cuatro capas",
    "P4. Antes: modelos, SQL y reglas en un mismo archivo. Después: dependencias en un solo sentido. Las rutas solo manejan HTTP; los servicios tienen las reglas y no conocen HTTP (lanzan NotFound, Conflict o Invalid); los repositorios tienen todo el SQL. Executor es un protocolo que solo dice «algo que ejecuta SQL»: es la inversión de dependencias. El contrato de la API no cambió ni un byte.");
  T(s, "Antes", { x: 0.5, y: 1.2, w: 3, h: 0.3, fontSize: 13, bold: true, color: K.taupe });
  card(s, 0.5, 1.55, 3.6, 2.35);
  T(s, "routes/hives.py · 197 líneas", { x: 0.7, y: 1.72, w: 3.3, h: 0.3, fontFace: CODE, fontSize: 11, bold: true });
  const blk = (x, y, t, c) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 1.0, h: 0.52, fill: { color: c }, line: { color: c, width: 0 }, rectRadius: 0.05 });
    T(s, t, { x, y, w: 1.0, h: 0.52, fontSize: 10.5, bold: true, color: K.white, align: "center", valign: "middle" });
  };
  blk(0.7, 2.25, "Modelos", K.teal); blk(1.6, 2.7, "SQL", K.rust); blk(2.55, 2.2, "Reglas", K.amber);
  T(s, "Todo en el mismo archivo", { x: 0.7, y: 3.45, w: 3.2, h: 0.3, fontSize: 10.5, italic: true });
  s.addShape(pres.shapes.RIGHT_ARROW, { x: 4.3, y: 2.5, w: 0.55, h: 0.45, fill: { color: K.amber }, line: { color: K.amber, width: 0 } });
  T(s, "Después", { x: 5.1, y: 1.2, w: 3, h: 0.3, fontSize: 13, bold: true, color: K.green });
  const layers = [
    ["routes/", "solo HTTP · 58 líneas", K.teal],
    ["services/", "reglas: quién ve qué, estados", K.green],
    ["repositories/", "todo el SQL", K.amber],
    ["Executor", "protocolo: ejecutar SQL", K.brown],
  ];
  layers.forEach(([c, d, col], i) => {
    const y = 1.55 + i * 0.6;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.1, y, w: 4.4, h: 0.5, fill: { color: col }, line: { color: col, width: 0 }, rectRadius: 0.05 });
    T(s, [{ text: c, options: { fontFace: CODE, bold: true, fontSize: 12 } }, { text: "   " + d, options: { fontSize: 11 } }],
      { x: 5.25, y, w: 4.2, h: 0.5, color: K.white, valign: "middle" });
  });
  card(s, 0.5, 4.15, 9.0, 0.8, K.cream);
  T(s, [
    { text: "OpenAPI idéntico byte a byte", options: { bold: true } },
    { text: "  ·  38 rutas, 39 modelos  ·  4 de 12 recursos en capas: apiarios, colmenas, nodos y alertas" },
  ], { x: 0.75, y: 4.15, w: 8.6, h: 0.8, fontSize: 12, valign: "middle" });
}

// 17 · Resultados
{
  const s = slide("CLARO_P3", "Igual comportamiento, igual consumo",
    "P5. Cuatro evidencias de que el refactor no cambió nada visible: el esquema OpenAPI es idéntico byte a byte; el verificador de punta a punta da 138 de 138; la RAM total es la misma; y de paso arreglamos una prueba que fallaba al azar por una condición de carrera con UUIDv7. Sobre la CPU: en la primera corrida pareció subir. Era el pico del final del verificador: se reinicia la API y se prueban seis logins fallidos con Argon2, que gasta CPU a propósito. Con muestras cada 5 s, su altura depende del azar. Además, entre tandas cambió la CPU de todos los servicios por igual: era la máquina. En la tanda controlada e intercalada: 1,16 % contra 1,13 %.");
  const stats = [
    ["IDÉNTICO", "esquema OpenAPI", "38 rutas, 39 modelos, byte a byte"],
    ["138/138", "verify de punta a punta", "6 de 7 corridas; la otra falla fue del verificador"],
    ["693 → 692", "RAM total (MiB)", "suma de picos por servicio"],
    ["10/10", "prueba intermitente arreglada", "antes fallaba 1 de cada 10"],
  ];
  stats.forEach(([n, l, sub], i) => {
    const x = 0.5 + i * 2.3;
    card(s, x, 1.15, 2.1, 1.45);
    T(s, n, { x, y: 1.22, w: 2.1, h: 0.6, fontSize: 24, bold: true, color: K.amber, align: "center", valign: "middle" });
    T(s, l, { x, y: 1.83, w: 2.1, h: 0.3, fontSize: 11.5, bold: true, align: "center" });
    T(s, sub, { x: x + 0.1, y: 2.12, w: 1.9, h: 0.42, fontSize: 9.5, color: K.taupe, align: "center", valign: "top" });
  });
  s.addChart(pres.charts.BAR, [
    { name: "Original (n=2)", labels: ["Toda la corrida", "Sin la fase final"], values: [2.78, 1.16] },
    { name: "Nuevo (n=2)", labels: ["Toda la corrida", "Sin la fase final"], values: [2.42, 1.13] },
  ], {
    x: 0.5, y: 2.8, w: 4.5, h: 2.3, barDir: "col", chartColors: [K.taupe, K.amber],
    showTitle: true, title: "CPU media de la API (% de un núcleo)", titleFontSize: 11, titleColor: K.ink, titleFontFace: BODY,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 10, dataLabelColor: K.ink, dataLabelFontFace: BODY,
    catAxisLabelFontSize: 10, catAxisLabelColor: K.taupe, catAxisLabelFontFace: BODY,
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "b", legendFontSize: 10, legendFontFace: BODY, legendColor: K.ink, barGapWidthPct: 40,
  });
  T(s, "¿La API gasta más CPU?", { x: 5.3, y: 2.9, w: 4.2, h: 0.35, fontSize: 14, bold: true });
  T(s, "El pico al final de verify es el hash Argon2 de seis logins fallidos más el reinicio de la API; con muestras cada 5 s, su altura depende del azar. Entre tandas, la CPU de todos los servicios cambió por igual (la máquina), así que comparamos una tanda controlada e intercalada: 1,16 % contra 1,13 %.",
    { x: 5.3, y: 3.3, w: 4.2, h: 1.75, fontSize: 11.5, valign: "top" });
}

// 18 · Conclusiones
{
  const s = slide("OSCURO", "Conclusiones y limitaciones",
    "P5. Tres conclusiones. El refactor no cambió el comportamiento. Medir contra una línea base nos evitó atribuirle un costo que no tiene. Y las fallas intermitentes que encontramos eran problemas de tiempo: la resolución del reloj de UUIDv7 y una ventana de medición mal ajustada. Limitaciones: pocas repeticiones, un portátil con nodos simulados y no la Pi, y solo 4 de 12 recursos en capas.");
  T(s, "Conclusiones", { x: 0.5, y: 1.2, w: 4, h: 0.35, fontSize: 15, bold: true, color: K.gold });
  const c = [
    "El refactor no cambió el comportamiento: contrato idéntico, 138/138 y consumo dentro del ruido",
    "Medir contra una línea base evitó atribuirle al refactor un costo que no tiene",
    "Las fallas intermitentes eran problemas de tiempo: la resolución del reloj y una ventana de medición",
  ];
  c.forEach((t, i) => {
    const y = 1.75 + i * 0.95;
    hex(s, 0.55, y, 0.5, i + 1, K.amber, K.ink, 12);
    T(s, t, { x: 1.3, y: y - 0.12, w: 4.6, h: 0.7, fontSize: 13, color: K.white, valign: "middle" });
  });
  card(s, 6.2, 1.2, 3.3, 3.1, K.brown);
  T(s, "Limitaciones", { x: 6.45, y: 1.38, w: 2.9, h: 0.35, fontSize: 14, bold: true, color: K.gold });
  T(s, bullets([
    "Pocas repeticiones: 2 por versión en la tanda controlada",
    "Portátil y nodos simulados, no la Raspberry Pi",
    "4 de 12 recursos en capas",
    "Una prueba sigue siendo intermitente",
  ], { gap: 8 }), { x: 6.45, y: 1.85, w: 2.9, h: 2.3, fontSize: 12, color: K.white, valign: "top" });
}

// 19 · Preguntas
{
  const s = slide("OSCURO", null, "Todos. Cada uno responde las preguntas de su parte (ver GUION.md).");
  T(s, "¿Preguntas?", { x: 0.5, y: 1.5, w: 9, h: 1.0, fontFace: HEAD, fontSize: 44, bold: true, color: K.white, align: "center" });
  T(s, "Gracias", { x: 0.5, y: 2.5, w: 9, h: 0.5, fontSize: 20, color: K.gold, align: "center" });
  T(s, "SmartHive fue construido por James Tack, Ricardo Villarreal, Adrien Cubilla, Diego A. Vásquez, Karen Jimenez y María de los Ángeles Agudelo.",
    { x: 1.2, y: 3.7, w: 7.6, h: 0.6, fontSize: 11.5, color: K.white, align: "center" });
  [3.9, 4.6, 5.3].forEach((x, i) => hex(s, x, 0.55, 0.6, "", i === 1 ? K.amber : K.brown));
}

// ---------- Escribir y fijar el tema ----------
async function fixTheme(file) {
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  const name = Object.keys(zip.files).find((f) => /^ppt\/theme\/theme\d+\.xml$/.test(f));
  let xml = await zip.file(name).async("string");
  const scheme = {
    dk1: K.ink, lt1: K.white, dk2: K.brown, lt2: K.sand, accent1: K.amber, accent2: K.rust,
    accent3: K.green, accent4: K.taupe, accent5: K.teal, accent6: K.gold, hlink: K.teal, folHlink: K.taupe,
  };
  for (const [k, v] of Object.entries(scheme)) {
    xml = xml.replace(new RegExp(`<a:${k}>[\\s\\S]*?</a:${k}>`), `<a:${k}><a:srgbClr val="${v}"/></a:${k}>`);
  }
  xml = xml.replace(/<a:clrScheme name="[^"]*"/, '<a:clrScheme name="SmartHive"');
  xml = xml.replace(/(<a:majorFont>\s*<a:latin typeface=")[^"]*"/, `$1${HEAD}"`);
  xml = xml.replace(/(<a:minorFont>\s*<a:latin typeface=")[^"]*"/, `$1${BODY}"`);
  zip.file(name, xml);
  const out = new JSZip(); // solo archivos, sin entradas de carpeta
  for (const [f, e] of Object.entries(zip.files)) if (!e.dir) out.file(f, await e.async("nodebuffer"), { createFolders: false });
  fs.writeFileSync(file, await out.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

pres.writeFile({ fileName: OUT }).then(async () => {
  await fixTheme(OUT);
  console.log("Escrito:", OUT);
});
