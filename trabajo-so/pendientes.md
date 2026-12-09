# Pendientes para la sustentación

Trabajo final de Sistemas Operativos: SmartHive. La sustentación es el **10 de diciembre de 2026 en la tarde** y dura 15 minutos.

## Estado actual

Lo técnico está terminado y en el repositorio.

| Entregable | Estado | Dónde |
|---|---|---|
| Refactor del backend (4 de 12 recursos en capas) | Hecho | `backend/src/smarthive/` |
| Reproducible con Podman rootless y SELinux | Hecho | `demo/`, `infra/`, `trabajo-so/compose/` |
| Mediciones contra la línea base (7 corridas) | Hecho | `trabajo-so/resultados/` |
| Informe técnico | Hecho, **faltan los nombres** | `trabajo-so/INFORME.md` |
| Guion de la sustentación | Hecho, **falta repartir las partes** | `trabajo-so/GUION.md` |
| Diapositivas (7) | Hechas, **faltan los nombres en la portada** | `trabajo-so/SmartHive-SO.pptx` |
| GitHub Actions | Pasan | pestaña *Actions* del repositorio |

## Lo que falta (lo hace el equipo)

### 1. Nombres y reparto

- [ ] Reemplazar `[Integrante 1]` … `[Integrante 5]` en:
  - `INFORME.md`;
  - `GUION.md`;
  - la portada de `SmartHive-SO.pptx`.
- [ ] Asignar las partes P1–P5 del guion. **Todos deben hablar.**

| Parte | Minutos | Tema |
|---|---|---|
| P1 | 0:00–1:30 | Problema y objetivo |
| P2 | 1:30–3:00 | Fundamentación: conceptos de SO |
| P3 | 3:00–5:30 | Demo 1: el sistema funcionando |
| P4 | 5:30–8:00 | Demo 2: resiliencia, SELinux y refactor |
| P5 | 8:00–11:00 | Resultados y conclusiones |
| Todos | 11:00–15:00 | Preguntas (cada uno responde las de su parte) |

### 2. Ensayo

- [ ] Hacer al menos un ensayo completo de 15 minutos, con la demo en vivo y cronómetro.
- [ ] Repasar las preguntas probables que están al final de `GUION.md`.

### 3. Plan B

- [ ] Sacar capturas de pantalla por si la demo falla en vivo:
  - `ls -Z` del archivo de prueba, antes y después;
  - el `Permission denied` sin `z` y la lectura correcta con `z`;
  - el `diff` del OpenAPI con la salida `IDÉNTICO`;
  - el reporte de `verify` con 138/138.
- [ ] Tener a mano `trabajo-so/resultados/` por si hay que mostrar los datos sin ejecutar nada.

### 4. Antes de presentar (el mismo día)

- [ ] Reiniciar la demo desde cero:

  ```bash
  cd demo && docker compose down -v && docker compose up -d
  ```

- [ ] Devolver la etiqueta original al archivo de la demo de SELinux:

  ```bash
  restorecon -F ~/so-demo-selinux.txt
  ls -Z ~/so-demo-selinux.txt   # debe decir user_home_t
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
