# Acta de Reunión

**Fecha**: 2 de diciembre de 2026  
**Hora**: Sesión de revisión de propuestas técnicas y ajuste de planificación pre-Seguimiento 3  

## Asistentes
- José Vicente Sánchez Montilla - josevi585@gmail.com - Project Manager
- Juan Felipe Pardo Carrillo - jfpardo05@gmail.com - Responsable de Calidad (QA)
- Luis Lucena Prieto - luislucenap05@gmail.com - Responsable de Despliegue (DevOps) y Desarrollador Backend
- Adrián Muñoz Aradilla - adrmunara@gmail.com - Diseñador UI/UX / Frontend

---

## 1. Orden del Día
- Revisión del diagnóstico consolidado frente a la auditoría del **Seguimiento 3** (`EGC_2026-27_Seguimiento_3_Film-Hub.pptx`) y al material oficial de la asignatura *Evolución y Gestión de la Configuración (2026/2027)*.
- Evaluación técnica del catálogo de propuestas de mejora (`P1`–`P6`), su encaje sin saturación de carga ni cuellos de botella de revisiones, y verificación de restricciones en Rulesets, Render y suite de pruebas (`app/features/auth/tests/test_roles.py`).
- Acuerdo formal de secuenciación entre el cierre del bloque base de **CI/CD + Render (`#17`, `#20`, `T5`)** junto con la propuesta **`P1`**, y la activación posterior del resto de nuevas propuestas (`P2`–`P6`) una vez completado el bloque de CI/CD.

---

## 2. ¿Qué hemos hecho desde la última reunión?
- Se han integrado en `trunk`:
  - **#18 (`T14`)** (`8a826c9`): acta de diagnóstico del `30/11/2026` y ampliación del plan maestro (`T11`-`T16`), separando Render PRE (`#17` / `T6`) y Render PROD (`#20` / `T16`).
  - **#22 (`T13`)** (`d979639`): pruebas E2E Selenium para `#188` (`/admin/users`) y `#213` (modal `Embed badge`), junto con la mejora de `app/features/filmdataset/tests/locustfile.py` (`catch_response=True` y flujo dinámico sobre películas).
  - **#16 (`T4`)** (`1f085eb`): validación automática de ramas (`CI_branches.yml`), actualización de `CI_commits.yml` y corrección de configuración Selenium en `CI_full.yml`.
- Se han abierto en el tablero las tareas **#23 (`T9`)** y **#24 (`T10`)**, quedando cerrado el trabajo previo de **#13** y aprobado **#16**.
- **Diagnóstico consolidado y brechas detectadas (`02/12/2026`)**:
  1. **Artefactos y despliegue continuo (`Slides 8, 9, 13, 22, 23`):**
     - El workflow heredado `CD_dockerhub.yml` fue eliminado el `21/11` y sustituido por `CD_render.yml` mediante *Deploy Hook*, reconstruyendo Render la imagen desde Git en lugar de desplegar un artefacto inmutable ya publicado.
     - `CD_render.yml` depende únicamente de `CI Full` (`workflow_run`), por lo que podría ejecutarse incluso con `Python Lint`, `Pytest` o `CI Security` en rojo (Lección 3, `Slide 13`).
     - Los workflows de Nivel 1 se ejecutan también en cambios solo de documentación (`docs/**`, `*.md`). **Restricción crítica de Rulesets:** los workflows declarados como *required status checks* en `Protect main` (o `trunk`) **no deben** usar `on.push.paths-ignore`, ya que al omitirse la creación del workflow en commits documentales (`#23`, `#21`, `P6`) GitHub deja el check colgado en `Expected — Waiting for status to be reported` y bloquea el push o merge.
     - En `README.md` y la documentación todavía no constan las URLs públicas reales de PRE y PROD (`Slide 22`).
  2. **Brechas en pruebas automatizadas (`Slides 11, 18, 19`):**
     - **Test a mejorar (`Slide 19`):** `app/features/filmdataset/tests/test_unit.py::test_validator_rejects_invalid_title_year_and_genre` agrupa 6 casos inválidos en una sola aserción (`assert len(result.errors) == 6`), sin parametrización ni comprobación de mensaje exacto.
     - **Valores límite exactos (`Slide 18`):** faltan casos explícitos en los bordes (`year`: `1887`/`1888` y `año_actual + 2`/`+3`; `rating`: `0`/`10`; `duration`: `1`/`1499`; `title`: `255`/`256`).
     - **Regresiones de `#188` verificadas en `app/features/auth/tests/test_roles.py` (`Slide 11`):**
       - `BUG-01`: falta prueba de rechazo CSRF (`400`) en `POST /admin/users` sin token. Dado que `TestingConfig` establece `WTF_CSRF_ENABLED = False`, esta prueba debe activar explícitamente `WTF_CSRF_ENABLED = True` en su contexto de prueba además de verificar la presencia de `csrf_token` en el HTML.
       - `BUG-02`: `test_admin_cannot_demote_themselves` (líneas 190-216) comprueba `status_code == 200`, `reloaded.role == "admin"` y `reloaded.is_admin is True`, pero todavía no aserta el texto de la alerta `flash` en `response.data`.
       - `BUG-03`: el commit `7136c71` ya incorporó `test_admin_users_post_error_handling` (líneas 422-429) cubriendo `user_id="not_an_int"` para evitar `HTTP 500`, por lo que ese caso no debe duplicarse; únicamente queda por cubrir en HTML que `GET /admin/users` no emita inputs `name="user_id"` duplicados por formulario.
     - **Locust en endpoints críticos (`Slide 18`):** faltan escenarios de carga para `/doi/<doi>/badge.svg` y para la API de `fakenodo`.
     - **Módulo heredado sin uso en CD (`Slide 11`):** `app/features/webhook/` conserva 29 tests de un workflow (`CD_webhook.yml`) eliminado el `21/11`, sin decisión arquitectónica documentada sobre su mantenimiento o retirada.
  3. **Oportunidades de mejora según el material oficial EGC (2026/2027):**
     - **Artefactos inmutables con Docker Hub -> Render (`Cap. 2.1.6, 2.2.1, 2.2.4, 2.3.1, 2.3.3 y 6.3`):** distinguir **build**, **release** y **deploy** publicando `Dockerfile.render` con etiquetas inmutables (`:vX.Y.Z`, `:sha-<commit>`) en Docker Hub y configurando Render con **"Deploy an existing image from a registry"** (`?imgURL=docker.io/<org>/film-hub:<tag>` o etiqueta móvil `:pre`/`:prod` junto a las inmutables) más `GET /health` y *smoke test* automático post-despliegue.
     - **Higiene declarativa del entorno y dependencias (`Cap. 2.1.1, 2.1.2, 6.2.1 y 6.4.1`):** `.editorconfig`, `.dockerignore`, `.github/dependabot.yml` (`pip` y `github-actions`) y actualizar `.devcontainer/devcontainer.json` (`"Film-Hub Dev"`).
     - **Métricas DORA, resumen de cobertura y pruebas combinatorias (`Cap. 2.2.2, 4.4.3 y 4.4.6`):** exportar resumen en `GITHUB_STEP_SUMMARY`, aplicar diseño **pair-wise** y recopilar las 5 métricas DORA.
     - **Activación progresiva y seguridad de reversión (`Apéndice A.1–A.4`):** validar el `rollback` por etiqueta de Docker Hub en Render junto a `#17`/`#20` y separar `deploy` de `rollout` mediante *feature flag* ligera.
     - **Trazabilidad de asistencia con IA en ADRs (`Cap. 2.4, 3.6, 4.6, 5.5 p. 112 y 6.5`):** patrón `mod_exelearning` para documentar opciones, fuentes, uso de IA y decisión humana final.

---

## 3. ¿Qué haremos a continuación?

### Acuerdo de Secuenciación Adoptado (`02/12/2026`)
- **Priorizar el cierre del bloque CI/CD + `P1` junto con Render (`#20` / `#17`):** a propuesta de `@CGD5709`, el equipo acuerda centrar primero el esfuerzo en dejar terminado todo el bloque base de CI/CD y despliegue en Render, ejecutando **`P1`** (imagen inmutable en Docker Hub -> Render, `/health`, *smoke test* y gate CI completo) en coordinación directa con **`#20` (`T16` Render PROD y `CD_render.yml`)**, **`#17` (`T6` Render PRE)** y **`T5` (workflow reutilizable, SBOM y `v1.0.0`)**.
- **Posponer el resto de nuevas propuestas (`P2`–`P6`) hasta tener terminado CI/CD:** se acuerda esperar a que el bloque de CI/CD + `P1` + Render quede cerrado y validado antes de abrir o iniciar la ejecución de las propuestas adicionales (`P2`, `P3`, `P4`, `P5` y `P6`), protegiendo así la finalización de los Work Items pendientes (`#5`, `#8`, `#9`) dentro de la ventana objetivo del **sábado 05/12/2026**.

### Catálogo Resumen y Encaje de Propuestas (`P1`–`P6`)

| ID | Propuesta y encaje acordado | Estado / Prioridad | Responsable | Revisor pre-merge | Ventana |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **P1** | Imagen inmutable Docker Hub -> Render + `/health` + *smoke test* + gate CI (sin `paths-ignore` bloqueante) | **Priorizada (P0)** dentro del cierre CI/CD y `#20` | Adrián Muñoz (`@adriaradillam`) | Luis Lucena (`@LuisLucena5`) | Mié 02/12 - Jue 03/12 |
| **P2** | `.editorconfig`, `.dockerignore`, `.github/dependabot.yml` y ajuste `Film-Hub Dev` en `devcontainer.json` | **En espera hasta cerrar CI/CD** (fusionable en `#24`) | Adrián Muñoz (`@adriaradillam`) | Juan Felipe Pardo (`@jfpaardoo`) | Tras cierre CI/CD |
| **P3** | Brechas Seg. 3 (`test_unit.py`, límites, `BUG-01`/`02`/`03` HTML, `pair-wise`), resumen cobertura y DORA | **En espera hasta cerrar CI/CD** (sin dependencia de `T11`) | Juan Felipe Pardo (`@jfpaardoo`) | Adrián Muñoz (`@adriaradillam`) | Tras cierre CI/CD |
| **P4** | Locust para `GET /doi/<doi>/badge.svg` y API de `fakenodo` | **En espera hasta cerrar CI/CD** (fusionable en `#24`) | Adrián Muñoz (`@adriaradillam`) | Juan Felipe Pardo (`@jfpaardoo`) | Tras cierre CI/CD |
| **P5** | Rollback por tag en Render (en `#17`/`#20`) + *feature flag* ligera en código | **En espera hasta cerrar CI/CD** (rollback en `#17`/`#20`; flag condicional) | Adrián Muñoz (`@adriaradillam`) | Luis Lucena (`@LuisLucena5`) | Tras cierre CI/CD (solo si hay margen) |
| **P6** | `ADR-003` (Docker Hub -> Render y decisión `webhook`) + plantilla ADR con trazabilidad IA | **En espera hasta cerrar CI/CD** (solo Markdown) | Juan Felipe Pardo (`@jfpaardoo`) | Adrián Muñoz (`@adriaradillam`) | Tras cierre CI/CD |

### Especificación Técnica de Referencia de las Propuestas
1. **`P1` — Imagen Docker Inmutable en Docker Hub para Render, `/health` y Gate Completo de CI** (rama `ci/dockerhub-immutable-release`):
   - Workflow de publicación en Docker Hub (`docker/build-push-action`) activado tras `CI Full` en `trunk`, al crear tags `vX.Y.Z` en `main` y mediante `workflow_dispatch`.
   - Publicación de etiquetas inmutables (`:vX.Y.Z`, `:sha-<short_sha>`, `:trunk-<short_sha>`). En `CD_render.yml`, invocar el *Deploy Hook* con `?imgURL=docker.io/<org>/film-hub:<tag>` (o publicar además etiquetas móviles `:pre`/`:prod` junto a las inmutables).
   - Añadir `GET /health` en Flask (`200 OK` verificando conexión a BD) y *smoke test* automático con reintentos contra `<RENDER_URL>/health`.
   - Reforzar `CD_render.yml` validando por API de GitHub que todos los checks de Nivel 1 del commit estén en `success`, sin añadir `on.push.paths-ignore` en workflows obligatorios de Rulesets (en caso de filtrar documentación, hacerlo en un step interno que termine en `success`).
   - Integración en `trunk`/`main` coordinada antes de cerrar `#17` (`T6`), etiquetar `v1.0.0` (`T5`) y cerrar `#20` (`T16`).
2. **`P2` — Higiene Declarativa de Entorno y Dependencias** (integrable en `#24 / T10` tras cerrar CI/CD): `.editorconfig`, `.dockerignore`, `.github/dependabot.yml` y `"name": "Film-Hub Dev"` en `.devcontainer/devcontainer.json`.
3. **`P3` — Remediación de Brechas de Pruebas del Seguimiento 3 y Métricas DORA** (desacoplada de `T11`, activable tras CI/CD): parametrización de `test_validator_rejects_invalid_title_year_and_genre`, valores límite exactos en `filmdataset`, regresión `BUG-01` con `WTF_CSRF_ENABLED = True`, aserción de alerta `flash` en `test_admin_cannot_demote_themselves` (`BUG-02`), verificación HTML sin `name="user_id"` duplicado para `BUG-03` (sin duplicar `test_admin_users_post_error_handling`), casos combinatorios `pair-wise`, resumen de cobertura en `GITHUB_STEP_SUMMARY` y cálculo de las 5 métricas DORA para `#21` (`T15`).
4. **`P4` — Cobertura de Carga Locust para `badge.svg` y API de `fakenodo`** (integrable en `#24 / T10` tras cerrar CI/CD): escenarios con `catch_response=True` validando código `200`, `image/svg+xml` y `<svg>` en `/doi/<doi>/badge.svg` y ciclo de `fakenodo`.
5. **`P5` — Protocolo de `Rollback` por Tag y `Feature Flag` Condicional**: validación/documentación del `rollback` por etiqueta Docker Hub en Render dentro de `#17`/`#20`, dejando la *feature flag* en código estrictamente condicional a tener margen tras cerrar CI/CD y los Work Items.
6. **`P6` — `ADR-003` + Plantilla ADR con Trazabilidad de IA** (activable tras CI/CD): documentar en `docs/adrs/ADR-003-artefactos-inmutables-dockerhub-render.md` la arquitectura Docker Hub -> Render y la decisión sobre los 29 tests heredados de `app/features/webhook/`, y añadir plantilla ADR con trazabilidad IA siguiendo `Cap. 5.5` (`mod_exelearning`).

### Reparto Equilibrado de Revisiones Pre-Merge y Cronograma Ajustado

| Revisor pre-merge | Tareas asignadas para revisar (bloque activo + eventuales propuestas) | Carga total |
| :--- | :--- | :--- |
| **`@jfpaardoo`** | `T11`, `#24` (`T10`), `T5` | **3** revisiones |
| **`@adriaradillam`** | `#5`, `#9`, `#21` (`T15`) (+ `P3`, `P6` si se activan) | **3** (+2) |
| **`@LuisLucena5`** | `#19`, `P1`, `#20` (`T16`) (+ `P5` si se activa) | **3** (+1) |
| **`@CGD5709`** | `#26` (esta acta), `#17` (`T6`), `#8`, `#23` (`T9`) | **4** |

- **Fase 1 — Miércoles `02/12` y Jueves `03/12` (Bloque crítico CI/CD + `P1` + Render + Work Items base):**
  - Cierre de `#13` y `#19` (`T12`), avance/cierre de `T11`, `#24` (`T10`), `#5` y `#8`.
  - Ejecución e integración de **`P1`** (Docker Hub + `/health` + gate CI, `@adriaradillam`, revisa `@LuisLucena5`) coordinada con **`#17` (`T6` PRE)**, **`T5` (`v1.0.0`)** y **`#20` (`T16` PROD + `CD_render.yml`)**.
- **Fase 2 — Viernes `04/12` (Cierre de WIs, documentación y activación selectiva de `P2`–`P6` tras terminar CI/CD):**
  - Cierre de `#20` (`T16` PROD), `#8` (2FA), `#9` (Sesiones, coordinando cadena lineal Alembic) y `#23` (`T9` `Metodologia_CI-CD.md` + URLs reales en `README.md`).
  - Con el bloque CI/CD terminado, valoración y ejecución de las propuestas pendientes en orden de retorno (`P3`, `P6` y, si `#24` sigue abierta o se reabre ampliación, `P2`+`P4`; `P5` solo si hay margen).
  - Arranque de `#21` (`T15` Dossier Seguimiento 3 — `@jfpaardoo`).
- **Fase 3 — Sábado `05/12` (Cierre global y contingencia):**
  - Revisión (`@adriaradillam`) y cierre de `#21` (`T15`), cierre de la épica `#2` y verificación final de CI en `trunk` y `main`.

### Impacto Documental Previsible
- `docs/Metodologia_CI-CD.md` (`#23`): incorporación de Docker Hub como registro de artefactos inmutables (`P1`), distinción `build`/`release`/`deploy` y criterios ejecutados tras cierre CI/CD.
- `docs/entornos_despliegue_cicd.md` (`#17`, `#20`, `#23`): configuración Render desde imagen Docker Hub (`P1`), `/health`, URLs reales de PRE/PROD y protocolo de `rollback`/`rollforward` por tag.
- `docs/README.md` y `README.md` (`#23`): enlace a esta acta y publicación de URLs reales de PRE/PROD (`Slide 22`).
- `docs/seguimiento_3_evidencias.md` (`#21`): evidencias de imagen Docker Hub, ratios CI/CD, métricas disponibles y trazabilidad de decisiones.

---

## 4. Conclusiones
- El equipo valida técnicamente los ajustes sobre `P1`–`P6` (eliminación de `paths-ignore` en workflows protegidos por Rulesets, estrategia explícita de etiquetas con `?imgURL=` y `/health`, matices verificados de `BUG-01`/`BUG-02`/`BUG-03` y reparto equilibrado de revisiones), y acuerda **concentrar el esfuerzo inmediato en terminar CI/CD junto con `P1` y Render (`#17`/`#20`)**.
- Las propuestas `P2`–`P6` quedan documentadas en esta acta como hoja de ruta aprobada para su activación progresiva **una vez finalizado el bloque de CI/CD**, garantizando la calidad del despliegue y el cierre global el sábado `05/12/2026`.
- Esta acta (`#26`) se tramita mediante rama efímera `docs/acta-reunion-propuestas-seguimiento-3` con revisión pre-merge asignada a `@CGD5709` conforme a EGCFlow.
