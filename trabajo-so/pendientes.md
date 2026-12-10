# Pendientes para la sustentación

Trabajo final de Sistemas Operativos: SmartHive. La sustentación es el **10 de diciembre de 2026 en la tarde** y dura 15 minutos.

## Estado actual

Lo técnico está terminado y en el repositorio.

| Entregable | Estado | Dónde |
|---|---|---|
| Refactor del backend (4 de 12 recursos en capas) | Hecho | `backend/src/smarthive/` |
| Mediciones contra la línea base (7 corridas) | Hecho | `trabajo-so/resultados/` |
| Informe técnico | Hecho | `trabajo-so/INFORME.md` |
| Guion de la sustentación | Hecho, **falta repartir las partes** | `trabajo-so/GUION.md` |
| Diapositivas (18): contexto del proyecto, equipo original y nuestro trabajo | Hechas | `trabajo-so/SmartHive-SO.pptx` (generador en `trabajo-so/diapositivas/`) |
| GitHub Actions | Pasan | pestaña *Actions* del repositorio |

## Lo que falta (lo hace el equipo)

### 1. Nombres y reparto

- [ ] Reemplazar `Carlos Forero`, `Karen Michelle Jimenez` `Jose Luis Cruz` `Jose David Mesa` `Sara Galván O.` en:
  - `INFORME.md`;
  - `GUION.md`;
  - la portada de `SmartHive-SO.pptx`.
- [ ] Asignar las partes P1–P5 del guion. **Todos deben hablar.**

| Parte | Diapositivas | Tema |
|---|---|---|
| P1 | 1–4 | Qué es SmartHive: el problema y la solución |
| P2 | 5–8 | Cómo funciona y demo en vivo |
| P3 | 9–12 | Lo que hizo el equipo original |
| P4 | 13–15 | El SO dentro de SmartHive y el refactor |
| P5 | 16–18 | Resultados y conclusiones |
| Todos | 18 | Preguntas (cada uno responde las de su parte) |

### 2. Ensayo

- [ ] Hacer al menos un ensayo completo, con la demo en vivo.
- [ ] Repasar las preguntas probables que están al final de `GUION.md`.

### 3. Plan B

- [ ] Sacar capturas de pantalla por si la demo falla en vivo:
  - el panel con las cinco colmenas;
  - la alerta del avispón con la foto y la caja de detección;
  - el correo en Mailpit;
  - el reporte de `verify` con 138/138.
- La diapositiva 7 ya tiene capturas del panel, del avispón y del correo.
- [ ] Tener a mano `trabajo-so/resultados/` por si hay que mostrar los datos sin ejecutar nada.

### 4. Antes de presentar (el mismo día)

- [ ] Reiniciar la demo desde cero:

  ```bash
  cd demo && docker compose down -v && docker compose up -d
  ```

- [ ] Esperar unos 5 minutos a que los simuladores generen datos antes de abrir el panel.
- [ ] Tener abiertos: la terminal, el panel web, las diapositivas y `GUION.md`.

## Lo que no se hizo (ya está documentado como limitación)

No hace falta hacerlo para presentar. Si preguntan, se responde como trabajo futuro.

- 8 rutas siguen sin capas: images, exports, management, auth, me, ws, readings y health.
- El motor de alertas (`engine`, `rules`, `delivery`) todavía importa `Db` de la capa HTTP.
- Las funciones de hash de `api/security` se usan fuera de la API.
- Queda SQL en `api/deps`.
- No hay pruebas unitarias de los servicios con un `Executor` falso.
- `test_anomalies` sigue siendo intermitente (falla más o menos 1 de cada 10 veces).
- Solo 2 corridas por versión en la comparación controlada, en un portátil con nodos simulados, no en la Raspberry Pi.

## Reglas que se mantienen

- No se toca nada del repositorio ni de la base de datos del equipo original. Todo vive en `joseMesa1213/final_so`.
- El archivo `env` tiene secretos reales: no se sube ni se muestra en pantalla.
