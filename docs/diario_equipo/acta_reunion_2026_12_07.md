# Acta de Reunión

**Fecha**: 7 de diciembre de 2026  
**Hora**: Sesión de seguimiento técnico, reasignación de tareas y planificación de cierre pre-Seguimiento 3  

## Asistentes
- José Vicente Sánchez Montilla - josevi585@gmail.com - Project Manager
- Juan Felipe Pardo Carrillo - jfpardo05@gmail.com - Responsable de Calidad (QA)
- Luis Lucena Prieto - luislucenap05@gmail.com - Responsable de Despliegue (DevOps) y Desarrollador Backend
- Adrián Muñoz Aradilla - adrmunara@gmail.com - Diseñador UI/UX / Frontend

---

## 1. Orden del Día
- Balance de entregas integradas en `trunk` y `main` desde la reunión del `02/12/2026`.
- Registro formal de las reasignaciones de tareas y revisiones pre-merge aplicadas para equilibrar la carga y desbloquear CI/CD.
- Revisión de hallazgos técnicos observados en CI/CD, Render, Selenium E2E, Alembic y apariencia visual de la aplicación.
- Acuerdo de apertura de una issue específica de frontend para retocar la interfaz y dotar a **Film-Hub** de identidad visual propia, junto con la hoja de ruta de cierre de tareas abiertas.

---

## 2. ¿Qué hemos hecho desde la última reunión?
- Se han integrado en `trunk` (y publicado el primer release estable `v1.0.0` desde `main`) las siguientes tareas entre el `02/12/2026` y el `07/12/2026`:
  - **#26** (`780b85c`, `02/12`): registro del acta de reunión del `02/12/2026` con catálogo de propuestas `P1`–`P6` y acuerdo de secuenciación (`@adriaradillam`, revisión `@CGD5709`).
  - **#24 (`T10` + `P2` + `P4`)** (`7ef26c7`, `03/12`): validación del DevContainer `"Film-Hub Dev"`, `.editorconfig`, `.dockerignore`, `.github/dependabot.yml` y escenarios de carga Locust para `/doi/<doi>/badge.svg` y la API de `fakenodo` (`@adriaradillam`, revisión `@jfpaardoo`).
  - **#19 (`T12`)** (`e7a43b6`, `03/12`): actualización de enlaces hacia `Egc-FilmHub/Film-Hub`, unificación de identidades Git y documentación de Rulesets (`@CGD5709`, revisión `@LuisLucena5`).
  - **#27 (`P3`)** (`443edb7`, `04/12`): parametrización de `test_validator_rejects_invalid_title_year_and_genre`, valores límite exactos en `filmdataset`, casos combinatorios `pair-wise`, regresiones `BUG-01`/`BUG-02`/`BUG-03` en `app/features/auth/tests/test_roles.py` y resumen de cobertura en `GITHUB_STEP_SUMMARY` (`@jfpaardoo`, revisión `@adriaradillam`).
  - **#25 (`P1`)** (`583fc94`, `05/12`): workflow `CD_dockerhub.yml` con publicación de etiquetas inmutables, endpoint `GET /health`, *smoke test* post-despliegue y gate completo de CI Nivel 1 + Nivel 2 en `CD_render.yml` (`@CGD5709`).
  - **#17 (`T6`)** (`ea7a650`, `05/12`): adaptación de `docker/entrypoints/render_entrypoint.sh` a puerto dinámico `${PORT:-80}`, habilitación de `fakenodo` en `features_prod`, creación de la BD MariaDB PRE y verificación en vivo de Render PRE (`https://film-hub-pre.onrender.com`, `/health` en `200 OK`) (`@adriaradillam`, revisión `@jfpaardoo`).
  - **#28 (`T5`)** (`8db2b0d`, `05/12`): workflow reutilizable `_reusable_setup.yml` y acción `.github/actions/setup-python-env`, workflow `CD_release.yml` (SBOM con Syft `sbom.spdx.json`, informe de licencias `licenses.md` y GitHub Release SemVer inmutable), sincronización `trunk -> main` y publicación del release `v1.0.0` en GitHub Releases y Docker Hub (`@adriaradillam`, revisión `@jfpaardoo`).
  - **#29 (`P6`)** (`72027fd`, `05/12`): redacción de `docs/adrs/ADR-003-artefactos-inmutables-dockerhub-render.md` (Docker Hub -> Render y decisión sobre `app/features/webhook/`) y plantilla ADR con trazabilidad de asistencia con IA (`@jfpaardoo`, revisión `@adriaradillam`).
  - **#31 (`BUG-04`)** (`9ac10cd`, `05/12`): resolución del `TimeoutException` intermitente en envíos de formularios Selenium E2E (`auth` y `profile`) mediante `form.requestSubmit(element)` determinista y volcado de `flask.log` ante fallos en `CI_full.yml`, verificando `57/57` pruebas E2E en verde (`@adriaradillam`, revisión `@jfpaardoo`).
- Asimismo, en la rama de **#20 (`T16`)** ya figura preparada desde el `06/12` (`d4e04f8`) la documentación de Render PROD con imágenes inmutables de Docker Hub, quedando pendiente completar la validación en el entorno protegido `production` e integrar en `trunk`.

### Reasignaciones de tareas y revisiones pre-merge

Para evitar cuellos de botella durante la puesta en marcha de Docker Hub, Render PRE/PROD y la publicación de `v1.0.0`, el equipo ejecutó y formaliza los siguientes ajustes respecto a la planificación del `30/11` y `02/12`:

| Issue / Tarea | Planificación inicial | Reasignación ejecutada | Motivo |
| :--- | :--- | :--- | :--- |
| **#25 (`P1`)** | `@adriaradillam` (rev. `@LuisLucena5`) | Asumida por **`@CGD5709`** | Coordinar directamente el pipeline Docker Hub + `CD_render.yml` con la configuración de Render PROD (`#20`). |
| **#17 (`T6` Render PRE)** | `@LuisLucena5` / `@adriaradillam` (rev. `@CGD5709`) | Ejecución **`@adriaradillam`**, revisión **`@jfpaardoo`** | Liberar a `@LuisLucena5` para avanzar en `[WI-202]` (`#9`) y a `@CGD5709` para cerrar `#25` y `#20`. |
| **#28 (`T5` Release `v1.0.0`)** | `@LuisLucena5` (rev. `@jfpaardoo`) | Ejecución **`@adriaradillam`**, revisión **`@jfpaardoo`** | Desbloquear el workflow reutilizable, `CD_release.yml` y la etiqueta `v1.0.0` sin retrasar Render PROD. |
| **#29 (`P6` ADR-003)** | `@jfpaardoo` (rev. `@adriaradillam` condicional) | Confirmada en `@jfpaardoo`, revisión consolidada en **`@adriaradillam`** (`813c41d`) | Validar tras el cierre del bloque CI/CD con trazabilidad hacia `#25`, `#28` y `webhook`. |
| **#9 (`[WI-202]` Sesiones)** | `@LuisLucena5` (rev. `@adriaradillam`) | Ejecución `@LuisLucena5`, revisión asumida por **`@jfpaardoo`** | Equilibrar carga de revisiones mientras `@adriaradillam` cerraba `#17`, `#28`, `#31`, `#29` y `#23`. |

### Observaciones técnicas y riesgos detectados (`07/12/2026`)
1. **Despliegue en Render PRE operativo y cierre pendiente de PROD (`#20`):** `https://film-hub-pre.onrender.com` responde en producción previa con `GET /health` en `200 OK`; la documentación y enlace de PROD (`#20`) están encaminados para validación final del entorno protegido `production`.
2. **Estabilidad E2E Selenium consolidada (`#31` / `BUG-04`):** tras corregir el disparo de envíos de formularios en headless Chrome y añadir diagnóstico de `flask.log` en `CI_full.yml`, las 57 pruebas Selenium pasan de forma estable (`57 passed`).
3. **Registro de workflows en GitHub Actions (`main`):** al liberar `v1.0.0` se comprobó que los workflows con disparador `workflow_run` o `workflow_dispatch` (como `CD_dockerhub.yml`) deben existir previamente en la rama por defecto (`main`) antes de empujar etiquetas `vX.Y.Z` para que GitHub los registre y dispare automáticamente.
4. **Riesgo de colisión en Alembic y `base_template.html` entre `#8` y `#9`:** tanto `#8` (`[WI-200]` 2FA) como `#9` (`[WI-202]` sesiones activas) parten de la revisión `ac0193c9dea6` en Alembic y añaden enlaces en la sección `Options` del menú lateral de `app/templates/base_template.html`. Al integrar la segunda rama en `trunk` será obligatorio encadenar `down_revision` y verificar `flask db heads` con una única cabeza lineal.
5. **Identidad visual heredada de `uvlhub.io`:** al revisar la aplicación desplegada en Render PRE se constata que la interfaz conserva prácticamente intacta la identidad de `uvlhub.io` (logotipo `logo-dark.svg`, paleta de colores, título HTML, pie de página y enlaces hacia `diverso-lab/uvlhub`), restando diferenciación propia a **Film-Hub**.

---

## 3. ¿Qué haremos a continuación?

### Acuerdo de nueva issue de retoque y branding del frontend
- Se acuerda abrir una **nueva issue dedicada** (`type: chore`, rama `chore/filmhub-frontend-branding`, asignada a `@adriaradillam`) para aplicar un **rediseño parcial y branding propio de Film-Hub** en la interfaz web que diferencie visualmente la aplicación del `uvlhub.io` base:
  - Logotipo SVG y favicon propios de Film-Hub sustituyendo los recursos heredados de `uvlhub.io`.
  - Actualización de paleta CSS en `app/static/css/own.css`, títulos HTML, metadatos, tarjeta de bienvenida, tarjeta informativa y enlaces de pie de página hacia `Egc-FilmHub/Film-Hub`.
  - **Restricciones de no-regresión y no-colisión:** mantener intactos todos los selectores y textos verificados por las 57 pruebas Selenium E2E (`Hub statistics`, `Latest datasets`, `card-welcome`, enlaces de navbar/sidebar) y no tocar el bloque `Options` del menú lateral para evitar conflictos con `#8` y `#9`.
- **Condición de apertura:** esta issue de frontend se creará en el backlog una vez revisada y aceptada la presente acta de seguimiento (`#32`), manteniendo `#23` estrictamente en el ámbito documental conforme a EGCFlow.

### Estado y cierre de tareas abiertas

| Issue | Título / Alcance | Responsable | Revisor pre-merge | Estado acordado al 07/12 |
| :--- | :--- | :--- | :--- | :--- |
| **#20 (`T16`)** | Render PROD (`main`), BD PROD, Environment `production` y `CD_render.yml` | `@CGD5709` | `@LuisLucena5` | Validación final en entorno `production` e integración en `trunk` |
| **#23 (`T9`)** | Alineación de `docs/Metodologia_CI-CD.md`, `docs/README.md` y `README.md` | `@adriaradillam` | `@CGD5709` | En ejecución/cierre estrictamente documental |
| **#32** | Esta acta de seguimiento (`07/12/2026`), reasignaciones y acuerdo de frontend | `@adriaradillam` | `@CGD5709` | En revisión pre-merge antes de abrir la issue de frontend |
| **#8 (`WI-200`)** | Autenticación de doble factor (2FA / TOTP) | `@jfpaardoo` | `@CGD5709` | Cierre de implementación, verificación y revisión pre-merge |
| **#9 (`WI-202`)** | Gestión y revocación de sesiones activas en servidor | `@LuisLucena5` | `@jfpaardoo` | Cierre, revisión y coordinación de migración lineal con `#8` |
| **#5 (`WI-178-Filters`)** | Explorador, filtros cinematográficos y seeders TMDB | `@CGD5709` | `@adriaradillam` | Cierre pendiente del Work Item obligatorio |
| **#30 (`P5`)** | Protocolo de `rollback` por tag en Render y evaluación de *feature flag* | `@adriaradillam` | `@LuisLucena5` | Condicional a margen tras cierre de CI/CD y WIs |
| **#21 (`T15`)** | Dossier consolidado de métricas, DORA, ratios CI/CD e incongruencias | `@jfpaardoo` | `@adriaradillam` | Cierre global una vez integrados WIs y pipeline final |
| **#2 (`WI-178`)** | Épica `Evolución a Film-Hub (WI-newdataset)` | `@jfpaardoo` | `@CGD5709` | Se cierra al completar `#5` |
| *Pendiente (tras aceptar acta)* | `[CHORE] Rediseño parcial y branding propio de Film-Hub en el frontend` | `@adriaradillam` | `@CGD5709` / `@jfpaardoo` | Se crea en backlog y ejecuta al aprobarse esta acta (`#32`) |

---

## 4. Conclusiones
- El equipo consolida en `trunk` y `main` el bloque base de CI/CD (imagen inmutable en Docker Hub, `CD_release.yml` con SBOM y `v1.0.0`, Render PRE en línea, `ADR-003` y estabilidad E2E `57/57` tras `BUG-04`) dejando constancia transparente de las reasignaciones aplicadas (`#25`, `#17`, `#28`, `#29` y `#9`).
- Se establece como medida preventiva obligatoria coordinar la cadena lineal de Alembic (`flask db heads`) y `base_template.html` entre `#8` y `#9`, así como evitar la mezcla de cambios de interfaz en `#23`.
- Se aprueba crear una issue específica de frontend para dotar a **Film-Hub** de identidad visual diferenciada una vez aceptada la presente acta (`#32`), tramitada en la rama `docs/acta-reunion-seguimiento-2026-12-07` con revisión pre-merge de `@CGD5709`.
