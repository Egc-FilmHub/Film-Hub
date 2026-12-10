# Dossier Técnico de Evidencias — Seguimiento 3 (Pruebas y CI/CD)

**Proyecto:** Film-Hub (`Egc-FilmHub/Film-Hub`)  
**Asignatura:** Evolución y Gestión de la Configuración (EGC 2026/2027)  
**Fecha de corte:** 10/12/2026  
**Ramas verificadas:** `trunk` (cierre `#34`, `Pytest` run `48580138945`) y `main` (`e61d8b3` / `v1.3.0`, despliegue PROD `48563079121`)  
**Responsable de consolidación:** Juan Felipe Pardo Carrillo (`@jfpaardoo`) — QA

> Documentos relacionados: [Metodología de CI/CD y Estrategia de Pruebas](Metodologia_CI-CD.md), [Entornos de Despliegue](entornos_despliegue_cicd.md), [ADR-003 (Docker Hub -> Render y webhook)](adrs/ADR-003-artefactos-inmutables-dockerhub-render.md), [Gestión de Bugs e Incidencias](gestion_bugs_e_incidencias.md) y [Descomposición de Work Items](descomposicion_work_items.md).

---

## 1. Bloque 1 — Estrategia, Inventario y Cobertura de Pruebas

### 1.1. Resumen Global Verificado en `trunk` (`#34`, run `48580138945`)

- **Suite rápida (`Pytest`):** `510 passed, 60 deselected` (verificado en local y CI Nivel 1).
- **Suite E2E (`CI Full`, run `48553926481`):** `60 passed, 510 deselected` en `88.63s` sobre Chrome headless + MariaDB 12.0.2.
- **Total de pruebas automatizadas:** **570 pruebas** (`510` no-E2E + `60` E2E Selenium).
- **Cobertura global (`--cov=app --cov-fail-under=80`):** **82.79%** (`8.725` sentencias totales, `1.502` sin cubrir).
- **Pruebas de carga (Locust):** **10 ficheros `locustfile.py`** en `auth`, `dataset`, `explore`, `fakenodo`, `filmdataset`, `flamapy`, `hubfile`, `profile`, `public` y `team`.

### 1.2. Recuento Final por Módulo y Tipo

| Módulo / Raíz | Unitarias | Repositorio | Servicio | Integración | Config / CI / BD / UI | E2E (Selenium) | Total |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `dataset` | 26 | 10 | 15 | 18 | 0 | 11 | **80** |
| `filmdataset` | 40 | 4 | 6 | 5 | 5 (`test_seeders`) | 4 | **64** |
| `auth` | 21 | 2 | 2 | 28 (`4` + `17` roles + `7` 2FA) | 0 | 6 | **59** |
| `profile` | 5 | 7 | 8 | 50 (`9` + `10` sesiones + `31` forms) | 0 | 10 | **80** |
| `explore` | 0 | 21 | 6 | 8 | 0 | 11 | **46** |
| `zenodo` | 7 | 6 | 19 | 4 | 0 | 4 | **40** |
| `fakenodo` | 17 | 0 | 4 | 16 | 0 | 0 | **37** |
| `hubfile` | 6 | 7 | 9 | 10 | 0 | 0 | **32** |
| `tests/` (raíz) | 0 | 0 | 0 | 0 | 32 | 0 | **32** |
| `webhook` (legado) | 12 | 4 | 6 | 9 | 0 | 0 | **31** |
| `flamapy` | 8 | 0 | 7 | 11 | 0 | 0 | **26** |
| `featuremodel` | 4 | 5 | 5 | 3 | 0 | 4 | **21** |
| `public` | 0 | 0 | 3 | 7 | 0 | 6 | **16** |
| `team` | 0 | 0 | 0 | 2 | 0 | 4 | **6** |
| **Total** | **146** | **66** | **90** | **171** | **37** | **60** | **570** |

### 1.3. Recuento por Work Item e Integrante Responsable (Aportación Film-Hub)

El repositorio base heredado de UVLHub partía de la suite base de módulos heredados (`dataset`, `featuremodel`, `flamapy`, `hubfile`, `public`, `team`, `zenodo`, `webhook` y la base de `auth`/`profile`/`explore`/`fakenodo`). Sobre esa base, las aportaciones nuevas del equipo en **Film-Hub** se distribuyen así:

| Bloque / Issue | Integrante | Pruebas nuevas o refactorizadas | Cobertura / Alcance principal |
| :--- | :--- | :--- | :--- |
| **`#177` (`WI-fakenodo`)** | `@LuisLucena5` | `fakenodo` (`test_unit`, `test_service`, `test_integration`) + `locustfile.py` | Simulación completa de depósitos Zenodo en desarrollo y producción |
| **`#178` Core + `#27` (`WI-newdataset`)** | `@jfpaardoo` | `filmdataset` (`test_unit` 40 con parametrización, bordes y *pair-wise*; `test_repository` 4; `test_service` 6; `test_integration` 5) + `test_roles` (`BUG-01/02/03`) | Herencia *Joined Table*, validador CSV, métricas de película y regresiones RBAC/CSRF |
| **`#178` UI + `#213` + `#22` + `#33`** | `@adriaradillam` | `filmdataset/tests/test_selenium.py` (4), `test_integration` badge/embed, `locustfile.py` (`badge.svg`, `fakenodo`), `tests/test_frontend_branding.py` (2) | Flujos E2E de subida CSV, insignias SVG/MD/HTML, branding y carga |
| **`#188` + `#178-Filters` (`#5`)** | `@CGD5709` | `auth/tests/test_roles.py` + `test_selenium.py` RBAC, `explore` (`test_repository` +7, `test_integration` +2, `test_selenium` +5), `filmdataset/tests/test_seeders.py` (5) | RBAC (`admin`, `curator`, `user`), filtros cinematográficos extensibles y seeders TMDB |
| **`#200` (`#8`) + `#34`** | `@jfpaardoo` | `auth/tests/test_unit.py` (21 con parametrización y bordes TOTP), `auth/tests/test_2fa.py` (7), `auth/tests/test_selenium.py` (`test_two_factor_auth_full_lifecycle`) y `profile/tests/test_forms.py` (31 bordes en formularios) | TOTP (RFC 6238), QR, 8 códigos de rescate hasheados, *remember me*, desactivación y validación de formularios |
| **`#202` (`#9`)** | `@LuisLucena5` | `auth/tests/test_unit.py` (+7 casos parametrizados), `profile/tests/test_sessions.py` (10) | Persistencia `UserSession`, tokens alternativos, revocación inmediata e IDOR |
| **Infraestructura CI/CD (`#25`, `#17`, `#28`, `#30`)** | `@CGD5709`, `@adriaradillam` | `tests/test_ci_release_workflows.py` (3), `tests/test_render_config.py` (3), `tests/test_rollback_and_feature_flags.py` (18), `tests/test_database_port.py` (6) | Configuración Render, cadena lineal Alembic, workflows YAML, rollback y *feature flags* |

### 1.4. Momento de Ejecución y Técnicas de Diseño Aplicadas

- **Momento de ejecución:**
  - **Local (desarrollo):** `rosemary linter` y `pytest -m "not e2e"` antes de hacer `push`; `rosemary test <módulo> --e2e` bajo demanda con Docker Compose.
  - **CI Nivel 1 (cada `push` a cualquier rama):** `Pytest` ejecuta las **510** pruebas rápidas (`not e2e`) con umbral mínimo `--cov-fail-under=80` y publica la tabla resumen en `$GITHUB_STEP_SUMMARY`.
  - **CI Nivel 2 (`push` a `trunk`/`main` y `workflow_dispatch`):** `CI Full` ejecuta las **60** pruebas E2E de Selenium contra Flask + MariaDB 12.0.2 + Chrome headless y verifica la construcción de `Dockerfile.render`.
  - **Pruebas de carga (Locust):** ejecución manual controlada sobre entorno local o PRE (`locust -f ...`) para evitar saturar el plan gratuito de Render.
- **Técnicas de diseño aplicadas:**
  - **Particiones equivalentes y valores límite exactos (`#27`):** en `app/features/filmdataset/tests/test_unit.py` (`year`: `1887`/`1888` y `año_actual + 2`/`+3`; `rating`: `-0.1`/`0.0` y `10.0`/`10.1`; `duration`: `0`/`1` y `1499`/`1500`; `title`: `255`/`256` caracteres).
  - **Diseño combinatorio *pair-wise* (`#27`):** matriz ortogonal de 9 combinaciones cubriendo pares `(rating, duration, year)` sobre el validador CSV y `FilmMetricsService.compute`.
  - **Pruebas de regresión y seguridad (`#188`, `#27`, `#8`, `#9`, `#31`):** rechazo CSRF activando explícitamente `WTF_CSRF_ENABLED = True` (`BUG-01`), aserción de alertas `flash` (`BUG-02`), verificación HTML sin `user_id` duplicado (`BUG-03`), protección IDOR en revocación de sesiones (`404`), bloqueo de códigos de rescate reutilizados y estabilización E2E con `requestSubmit` (`BUG-04`).
- **Ejemplo de mejor test y de test mejorado:**
  - **Mejor test:** `app/features/auth/tests/test_2fa.py::test_login_blocks_access_until_valid_totp_and_respects_remember_me` y `app/features/filmdataset/tests/test_unit.py` (parametrización con `ids` descriptivos, bordes exactos y *pair-wise*): oráculos concretos, aislamiento de base de datos y verificación explícita de seguridad (`remember_token` ausente antes del reto TOTP).
  - **Test detectado a mejorar y remediado (`#27`):** `test_validator_rejects_invalid_title_year_and_genre` agrupaba inicialmente 6 errores en una única aserción (`assert len(result.errors) == 6`); fue refactorizado en `#27` mediante `@pytest.mark.parametrize` con casos individuales y aserciones sobre el mensaje exacto de error.

---

## 2. Bloque 2 — Integración Continua (Workflows y Ratios Reales)

### 2.1. Inventario, Ratios y Última Ejecución en GitHub Actions

Cifras extraídas directamente de la API de GitHub (`gh run list --limit 500`, fecha de corte `10/12/2026`):

| Workflow | Fichero | Disparadores | Total | Válidas (`success`) | Fallidas (`failure`) | Otras (`skipped` / `cancelled`) | Tasa de éxito | Última ejecución en verde |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Branch Name Checker** | `CI_branches.yml` | `push` (`**`) | 56 | 56 | 0 | 0 | **100.0%** | `48553926405` (`trunk`, `10/12`) |
| **Commits Syntax Checker** | `CI_commits.yml` | `push` (`**`) | 100 | 95 | 5 | 0 | **95.0%** | `48553926452` (`trunk`, `10/12`) |
| **Python Lint** | `CI_lint.yml` | `push` (`**`) | 100 | 98 | 2 | 0 | **98.0%** | `48553926469` (`trunk`, `10/12`) |
| **Pytest** | `CI_pytest.yml` | `push` (`**`) | 100 | 99 | 1 | 0 | **99.0%** | `48553926719` (`trunk`, `10/12`) |
| **CI Security** | `CI_security.yml` | `push` (`**`) + `schedule` | 63 | 62 | 1 | 0 | **98.4%** | `48553926484` (`trunk`, `10/12`) |
| **CI Full** | `CI_full.yml` | `push` (`trunk`, `main`) + `workflow_dispatch` | 35 | 23 | 12 | 0 | **65.7%** | `48553926481` (`trunk`, `10/12`) |
| **CD Docker Hub** | `CD_dockerhub.yml` | `workflow_run` (`CI Full`) + `push` tags `v*` + manual | 18 | 15 | 0 | 3 | **83.3%** | `48554555539` (`main`, `10/12`) |
| **CD Deploy to Render** | `CD_render.yml` | `workflow_run` (`CD Docker Hub`) + manual | 21 | 9 | 2 | 10 | **42.9%** | `48554805401` (`main`, `10/12`) |
| **CD Release and SBOM** | `CD_release.yml` | `push` tags `v*.*.*` + manual | 4 | 4 | 0 | 0 | **100.0%** | `48558018178` (`v1.3.0`, `10/12`) |
| **Reusable Python Setup** | `_reusable_setup.yml` | `workflow_call` (invocado por `Pytest` y `CI Full`) | — | — | — | — | **—** | Reutilizado en `48553926719` y `48553926481` |
| **Deploy on Webhook** *(eliminado `21/11`)* | `CD_webhook.yml` *(retirado)* | `workflow_run` | 4 | 0 | 4 | 0 | **0.0%** | Retirado y sustituido por Render (`ADR-003`) |

> [!NOTE]
> El ratio de `CD Deploy to Render` (`42.9%` `success`) refleja principalmente ejecuciones `skipped`/`cancelled` cuando `workflow_run` se disparaba en ramas distintas de `main` o antes de completar el aprovisionamiento de `production` (`#20`). Desde la integración de `#20`, todos los despliegues en `main` (`48260432782`, `48260439747`, `48554805401`) han concluido en `success`.

### 2.2. Evolución y Tecnologías Propias Incorporadas en CI

1. **Workflow reutilizable y acción compuesta (`#28`):** `.github/workflows/_reusable_setup.yml` (`workflow_call`) y `.github/actions/setup-python-env/action.yml` encapsulan Python 3.13, caché `pip`, `requirements.txt` y `rosemary` para `CI_pytest.yml` y `CI_full.yml`.
2. **Gobernanza de ramas y commits (`#16`):** `CI_branches.yml` valida el patrón EGCFlow de ramas y `CI_commits.yml` exige Conventional Commits con referencia `(#<id>)` en commits no-merge (`--no-merges`).
3. **Seguridad continua (`CI_security.yml`):** escaneo de secretos con **Gitleaks** (`gitleaks/gitleaks-action`) y auditoría de vulnerabilidades en dependencias con **`pip-audit`** (ejecución semanal + cada `push`).
4. **Visibilidad de cobertura (`#27`):** `CI_pytest.yml` exporta la tabla resumen de cobertura a `$GITHUB_STEP_SUMMARY` manteniendo `--cov-fail-under=80`.
5. **Estabilización de `CI_full.yml` (`#16`, `#31`):** corrección de `SELENIUM_BROWSER=chrome`, envío determinista `requestSubmit` y volcado automático de `flask.log` en caso de fallo.

---

## 3. Bloque 3 — Entrega Continua (CD), Entornos y Pipeline Completo

### 3.1. Estado de Entornos en Render y Cambios respecto al Fork Base

- **PRE / Staging (`trunk` — `#17`):** `https://film-hub-pre.onrender.com`, BD MariaDB PRE independiente en `filess.io`, despliegue automático con imagen inmutable `:trunk-<short>` / `:pre` desde `CD_dockerhub.yml` y *smoke test* sobre `GET /health`.
- **PROD (`main` — `#20`):** `https://film-hub-prod.onrender.com`, BD MariaDB PROD independiente en `filess.io`, `Auto-Deploy = Off`, entorno protegido `production` en GitHub con aprobación humana obligatoria (`@LuisLucena5` y `@CGD5709`) y *smoke test* sobre `GET /health`.
- **Releases SemVer publicadas en `main` (`#28`):** `v1.0.0` (`05/12/2026`), `v1.1.0` (`08/12/2026`), `v1.2.0` (`09/12/2026`) y `v1.3.0` (`10/12/2026`), todas con artefactos inmutables en Docker Hub y adjuntos **SBOM SPDX-JSON (`sbom.spdx.json`, Syft)** e **informe de licencias (`licenses.md`, `pip-licenses`)**. Tras el repaso final de documentación y pruebas (`#34`), la siguiente versión de cierre corresponde a **`v1.3.1`** (incremento *patch* según SemVer al no añadir nueva funcionalidad de producto).
- **Cambios en Docker respecto al fork base:**
  - `docker/entrypoints/render_entrypoint.sh`: enlace dinámico a `0.0.0.0:${PORT:-80}` y entrecomillado seguro de credenciales MariaDB (`#17`).
  - `app/__init__.py`: respeto explícito de `MARIADB_PORT` para proveedores externos como `filess.io`.
  - `pyproject.toml`: habilitación de `fakenodo` en `features_prod` para depósitos simulados en PRE/PROD (`#17`).
  - `app/features/public/routes.py`: endpoint `GET /health` verificando conectividad real a MariaDB (`#25`).
  - Protocolo de *rollback* por tag (`CD_render.yml` con `image_tag` en `workflow_dispatch`) y *feature flags* ligeras (`app/feature_flags.py`, `#30`).

### 3.2. Diagrama del Pipeline Completo CI/CD

```mermaid
flowchart LR
    B["Push a rama efimera / trunk / main"] --> B1["CI Nivel 1: Branches, Commits, Lint, Security, Pytest (510 tests, >=80%)"]
    B1 -->|"Push a trunk o main"| C["CI Nivel 2 (CI_full.yml): 60 E2E Selenium + Build Dockerfile.render"]
    C -->|"success"| D["CD Docker Hub (CD_dockerhub.yml): publica :sha-short, :pre/:prod, :vX.Y.Z"]
    D -->|"trunk -> PRE automatico"| E["Render PRE (film-hub-pre.onrender.com) + Smoke Test /health"]
    D -->|"main -> verify-ci-gate (6 checks)"| F["Aprobacion manual GitHub Environment production"]
    F -->|"Deploy Hook ?imgURL=..."| G["Render PROD (film-hub-prod.onrender.com) + Smoke Test /health"]
    H["Push tag SemVer vX.Y.Z en main"] --> I["CD Release (CD_release.yml): Syft SBOM + pip-licenses + GitHub Release"]
    H --> D
```

### 3.3. Cálculo Preliminar de Métricas DORA (`09/11/2026` – `10/12/2026`)

| Métrica DORA | Valor observado en Git / Actions | Evidencia / Interpretación |
| :--- | :--- | :--- |
| **Frecuencia de despliegue (*Deployment Frequency*)** | **4 releases SemVer** (`v1.0.0`, `v1.1.0`, `v1.2.0`, `v1.3.0`) + **9 despliegues `CD Deploy to Render` exitosos** en la última semana | Entregas incrementales continuas en PRE (`trunk`) y PROD (`main`) tras cerrar el bloque base de CI/CD (`05/12`–`10/12`) |
| **Tiempo de entrega de cambios (*Lead Time for Changes*)** | **< 1 día** en la fase final (media ~5–15 min de pipeline CI/CD desde merge a `trunk`/`main` hasta `/health` en verde) | `Pytest` (~2m 20s) + `CI Full` (~3m 20s) + `CD Docker Hub` (~1m 20s) + `CD Deploy to Render` (~1m 15s) |
| **Tasa de fallos en cambios (*Change Failure Rate*)** | **0%** en los despliegues de `main` desde la puesta en marcha de `production` (`#20`) | Ninguna release (`v1.0.0`–`v1.3.0`) ni despliegue tras `verify-ci-gate` rompió `/health` en PROD |
| **Tiempo medio de recuperación (*MTTR*)** | **~1–3 horas** en incidentes de CI (`CI_full` `#31`) / **< 2 min** por *rollback* declarativo en Render | `BUG-04` diagnosticado y resuelto en `#31`; *rollback* por tag inmutable validado en `#30` |
| **Tasa de retrabajo / *rollback* (*Rework Rate*)** | **Bajo** (1 bug de *flakiness* E2E `#31`, 0 *rollbacks* de emergencia en producción) | Los filtros previos de CI Nivel 1 (`98%`–`100%`) y revisión pre-merge contuvieron los fallos antes de `main` |

---

## 4. Bloque 4 — Registro Transparente de Incongruencias y Anomalías

1. **Inestabilidad inicial de `CI_full.yml` (`BUG-04`, `#16`, `#31`):**
   - *Anomalía:* `CI_full.yml` arrancó fallando (`12` fallos históricos en `35` ejecuciones) por variables de Selenium en el entorno de Actions y posteriormente por `TimeoutException` intermitentes en clics por coordenadas de Chrome headless.
   - *Resolución:* corregido `SELENIUM_BROWSER=chrome` (`#16`), sustituido `click()` por `form.requestSubmit` y añadido volcado automático de `flask.log` en fallo (`#31`).
2. **CVEs heredados en `pip-audit` (`CI_security.yml`):**
   - *Anomalía:* la auditoría inicial sobre dependencias heredadas del fork UVLHub reportó vulnerabilidades conocidas en paquetes base sin actualización trivial compatible.
   - *Resolución:* se mantuvo el workflow activo con visibilidad en CI y actualización/control de dependencias nuevas (`pyotp`, `qrcode`), documentando la deuda técnica heredada.
3. **Duplicidad de identidades Git en el historial de `trunk`:**
   - *Anomalía:* en `git shortlog -sn origin/trunk` (`141` commits totales) aparecen **3 variantes de autor** para un mismo integrante (`Jose Vicente`: 16, `CGD5709`: 13, `José Vicente Sánchez Montilla`: 2; frente a `adriaradillam`: 52, `jfpaardoo`: 42, `LuisLucena5`: 16) por configuración distinta entre terminal local, GitHub Codespaces/VS Code y equipo alternativo.
   - *Resolución:* unificada la norma explícita de identidad única en `AGENTS.md` para futuros commits y registrada aquí con total transparencia.
4. **Ajuste de `fakenodo` y puerto dinámico en Render (`#17`):**
   - *Anomalía:* `Dockerfile.render` / `render_entrypoint.sh` fijaba el puerto `80` y `pyproject.toml` excluía `fakenodo` de `features_prod`, impidiendo la coherencia con `ZENODO_API_URL` en Render.
   - *Resolución:* adaptado a `0.0.0.0:${PORT:-80}` y habilitado `fakenodo` en `features_prod` (`#17`).
5. **Módulo heredado `app/features/webhook/` sin workflow activo (`ADR-003`, `#29`):**
   - *Anomalía:* el módulo `webhook` heredado conservaba 31 tests (29 en la auditoría inicial más ajustes de contexto) tras retirar `CD_webhook.yml` (`21/11`).
   - *Resolución:* documentada en `ADR-003` su conservación como legado pasivo (HTTP `503` sin `WEBHOOK_TOKEN`) para no alterar la base de pruebas heredada antes de la entrega.
6. **Bloqueo potencial de Rulesets con `paths-ignore` (`#26`, `#23`):**
   - *Anomalía:* omitir workflows obligatorios en commits de documentación dejaba checks colgados en `Expected — Waiting for status to be reported`.
   - *Resolución:* prohibido `on.push.paths-ignore` en workflows protegidos por Rulesets (`Metodologia_CI-CD.md`).

---

## 5. Bloque 5 — Lecciones Aprendidas

1. **Separar *build*, *release* y *deploy* aporta determinismo real:** construir una única imagen inmutable en Docker Hub (`:sha-<short>`, `:vX.Y.Z`), comprobar los 6 checks de CI vía API (`verify-ci-gate`) y verificar `GET /health` en Render elimina sorpresas entre PRE y PROD.
2. **Los flujos sin PRs internas (EGCFlow) requieren disciplina automatizada:** la combinación de `CI_branches.yml`, `CI_commits.yml`, `CI_lint.yml`, `CI_pytest.yml` y revisión cruzada sobre `git diff` local mantuvo `trunk` estable en el tramo final.
3. **La calidad de los oráculos importa más que la cantidad de aserciones:** parametrizar tests, añadir valores límite exactos y diseño *pair-wise* (`#27`), y sustituir clics frágiles por `requestSubmit` (`#31`) convirtió pruebas ruidosas en señales fiables.
4. **Coordinación temprana de migraciones Alembic:** mantener una única cadena lineal (`001` -> `a78bb2f87d2c` -> `ac0193c9dea6` -> `c4e8a2f1d901` -> `b3f4a1c9d2e0`) evitó colisiones al trabajar en paralelo sobre `auth` (`#8` y `#9`).
