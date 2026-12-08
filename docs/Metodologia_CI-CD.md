# Metodología de CI/CD y Estrategia de Pruebas — Film-Hub

**Asignatura:** Evolución y Gestión de la Configuración (EGC 2026/2027)  
**Fecha:** 08/12/2026 | **Proyecto:** Film-Hub (fork de UVLHub)  
**Integrantes:** José Vicente Sánchez Montilla (PM), Juan Felipe Pardo Carrillo (QA), Adrián Muñoz Aradilla (UI/UX), Luis Lucena Prieto (DevOps / Lead Dev)

> Documentos relacionados: [Guía Operativa (`AGENTS.md`)](../AGENTS.md), [Entornos de Despliegue](entornos_despliegue_cicd.md), [Política de Ramas (EGCFlow)](politica_ramas_y_flujo_trabajo.md) y [ADR-003 (Artefactos Inmutables Docker Hub -> Render)](adrs/ADR-003-artefactos-inmutables-dockerhub-render.md).

---

## 1. Contexto y forma de trabajo en el repositorio (EGCFlow)

En este documento recogemos cómo organizamos la integración continua, la entrega/despliegue continuo, las releases y las pruebas automatizadas en **Film-Hub**, nuestro fork de UVLHub adaptado a datasets tabulares de películas en `.csv` (`#178` / `WI-newdataset`), con servicio simulado `fakenodo` (`#177`), roles RBAC (`#188`), insignias embebibles (`#213`), 2FA (`#200`) y sesiones activas (`#202`).

Trabajamos con **EGCFlow** sobre dos ramas permanentes y protegidas mediante **GitHub Rulesets** (`Protect main` y `Protect trunk`):

* **`trunk` (línea de integración continua):** tronco común del equipo. De aquí nacen todas las ramas efímeras (`feature/WI-<id>-<desc>`, `bugfix/issue-<id>-<desc>`, `chore/<desc>`, `docs/<desc>`, `ci/<desc>`, `test/<desc>`) y aquí se integran mediante `git merge --no-ff` en local tras revisión por pares pre-merge.
* **`main` (línea de entregas estables y producción):** solo recibe código estable y verificado desde `trunk` mediante `git merge --ff-only` (o `hotfix/<version>-<desc>` en emergencias) para publicar **Releases SemVer (`vX.Y.Z`)** inmutables.

Trabajar sin Pull Requests internas (prohibidas por EGCFlow) implica estas reglas operativas en CI/CD:

* **Disparadores en `push`:** todos los workflows rápidos se disparan en `push` (sin `pull_request` y sin `paths-ignore` en workflows obligatorios de Rulesets, evitando checks bloqueados en commits solo de documentación).
* **CI en verde antes de fusionar:** nadie ejecuta `git merge` hacia `trunk` (ni de `trunk` a `main`) sin verificar antes que el último `push` ha superado todos los workflows de Nivel 1 y la revisión cruzada del par asignado.
* **Prioridad absoluta al build roto en `trunk` (Cap. 2.1.7 y 2.2):** si `trunk` falla en CI Nivel 1 o Nivel 2, reparar la causa raíz tiene prioridad inmediata sobre cualquier nueva funcionalidad.
* **Merge commits permitidos:** `CI_commits.yml` valida todos los commits de trabajo (`git log --no-merges`) exigiendo el formato Conventional Commits con referencia explícita `(#<id>)`, e ignora los commits de fusión `--no-ff`.

---

## 2. Entornos, Artefactos Inmutables y Política de Releases SemVer

Separamos explícitamente las fases de **build** (construcción y validación), **release** (empaquetado inmutable, SBOM y licencias) y **deploy** (puesta en marcha en un entorno concreto):

1. **Desarrollo (Local):** Docker Compose ([`docker/docker-compose.dev.yml`](../docker/docker-compose.dev.yml)) o DevContainer ([`.devcontainer/devcontainer.json`](../.devcontainer/devcontainer.json)) con Flask (Python 3.13), MariaDB 12.0.2, Nginx y Selenium Grid.
2. **Integración Continua (GitHub Actions):** runners efímeros `ubuntu-24.04` con MariaDB 12.0.2 limpia y Chrome headless.
3. **Preproducción / Staging (`trunk`):** servicio Docker en Render.com (`https://film-hub-pre.onrender.com`) con BD MariaDB PRE independiente en `filess.io`, puerto dinámico `${PORT:-80}` y `fakenodo` habilitado en `features_prod`. Se actualiza automáticamente tras `CI Full` en `trunk` mediante `CD_dockerhub.yml` (`:pre` / `:trunk-<short>` + *smoke test* contra `GET /health`).
4. **Producción (`main`):** servicio Docker en Render.com (`https://film-hub-prod.onrender.com`) con `Auto-Deploy = Off`, BD MariaDB PROD separada en `filess.io` y entorno protegido `production` en GitHub Actions con revisores obligatorios.

### 2.1. Artefactos inmutables y Entrega Continua (CD)

En producción aplicamos **Entrega Continua (*Continuous Delivery*)** con aprobación manual:

* Al finalizar `CI Full` en verde sobre `trunk`/`main` o al publicar un tag `v*`, `.github/workflows/CD_dockerhub.yml` construye una única vez `docker/images/Dockerfile.render` y publica la imagen en Docker Hub con etiquetas inmutables (`:sha-<short>`, `:trunk-<short>`, `:main-<short>`, `:vX.Y.Z`) y referencias de entorno (`:pre`, `:prod`).
* En `main`, `.github/workflows/CD_render.yml` ejecuta primero `verify-ci-gate` (verificando vía API de GitHub que los 6 checks de Nivel 1 y Nivel 2 del commit están en `success`), solicita aprobación humana en el entorno `production`, dispara el *Deploy Hook* pasando `?imgURL=...` (con soporte de `image_tag` manual para *rollback* determinista) y verifica la salud real de la aplicación y la BD con un *smoke test* sobre `GET /health` (`{"status": "ok", "database": "ok"}`).

### 2.2. Política de Releases SemVer, SBOM y Licencias

Film-Hub aplica **Semantic Versioning 2.0.0 (`vMAJOR.MINOR.PATCH`)** sobre `main`:

* Cada hito estable se integra con `git merge --ff-only trunk` sobre `main` y se etiqueta con `git tag -a vX.Y.Z -m "..."` (la primera release oficial publicada es `v1.0.0`).
* **Regla de inmutabilidad:** una etiqueta publicada jamás se sobrescribe ni reutiliza; cualquier corrección posterior incrementa el número de versión (`v1.0.1`, `v1.1.0`, etc.).
* Al subir un tag `v*.*.*`, `.github/workflows/CD_release.yml` valida la inmutabilidad del tag, genera el **SBOM** con **Syft** (`anchore/sbom-action`, formato `spdx-json` en `sbom.spdx.json`) y el **informe de licencias** de dependencias (`pip-licenses --format=markdown` en `licenses.md`), sube ambos ficheros como artefactos de Actions y los adjunta automáticamente a la **GitHub Release**.

---

## 3. Comprobaciones obligatorias y flujo local

Antes de integrar cambios en `trunk`, nuestro pipeline y la rutina local verifican seis aspectos:

* **Nomenclatura de ramas (`CI_branches.yml`):** validación automática de patrones EGCFlow (`main`, `trunk`, `feature/WI-*`, `bugfix/issue-*`, `chore/*`, `docs/*`, `ci/*`, `test/*`, `hotfix/*`).
* **Conventional Commits (`CI_commits.yml`):** formato `<tipo>(<alcance>): <descripción> (#<id_issue>)` en commits no-merge.
* **Estilo y formato (`CI_lint.yml`):** `flake8`, `black --check` e `isort --check-only` sobre `app` y `rosemary` (longitud máxima 120 caracteres según `pyproject.toml`).
* **Seguridad y dependencias (`CI_security.yml`):** detección de secretos con **Gitleaks** (`gitleaks detect`) y auditoría de vulnerabilidades en dependencias Python con **`pip-audit`** (subiendo informe JSON como artefacto).
* **Tests automatizados y cobertura (`CI_pytest.yml`):** ejecución de `pytest -m "not e2e" --cov=app --cov-report=term-missing --cov-fail-under=80` contra MariaDB 12.0.2 limpia, publicando la tabla resumen en `$GITHUB_STEP_SUMMARY`.
* **Pruebas E2E y empaquetado (`CI_full.yml`):** ejecución de la suite Selenium en Chrome headless (`pytest -v -m e2e`, con volcado automático de `flask.log` si falla) y comprobación de compilación de `docker/images/Dockerfile.render`.

En local, antes de hacer `git push`, cada integrante ejecuta `rosemary linter:fix`, `rosemary linter` y `rosemary test` (y `rosemary selenium` cuando hay cambios en vistas/plantillas o flujos de navegador).

---

## 4. Estrategia y Criterios de Diseño de Pruebas (Capítulo 4)

### 4.1. Auditoría base del fork y evolución en Film-Hub

Al iniciar el proyecto auditamos la línea base heredada del fork, compuesta por **306 funciones de test** (263 pruebas rápidas de `pytest` y 43 pruebas E2E con Selenium) además de **8 ficheros `locustfile.py`**:

| Módulo | Unit/Cfg | Repo | Service | Integr. | Selenium | Total Base | Locust |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `tests/` (global) | 5 | 0 | 0 | 0 | 0 | 5 | No |
| `auth` | 2 | 2 | 2 | 4 | 2 | 12 | Sí |
| `dataset` | 10 | 9 | 12 | 14 | 7 | 52 | Sí |
| `explore` | 0 | 13 | 5 | 6 | 9 | 33 | Sí |
| `featuremodel` | 4 | 5 | 5 | 3 | 4 | 21 | No |
| `flamapy` | 8 | 0 | 7 | 11 | 0 | 26 | Sí |
| `hubfile` | 6 | 7 | 9 | 10 | 0 | 32 | Sí |
| `profile` | 5 | 7 | 8 | 9 | 7 | 36 | Sí |
| `public` | 0 | 0 | 3 | 5 | 6 | 14 | Sí |
| `team` | 0 | 0 | 0 | 2 | 4 | 6 | Sí |
| `webhook` | 12 | 4 | 4 | 9 | 0 | 29 | No |
| `zenodo` | 7 | 6 | 19 | 4 | 4 | 40 | No |
| **Total base** | **59** | **53** | **74** | **77** | **43** | **306** | **8** |

Sobre esa base hemos añadido cobertura propia para los nuevos módulos y requisitos de Film-Hub (`fakenodo`, `filmdataset`, roles RBAC de `auth`, insignias embebibles de `dataset`, `/health` en `public`, pruebas unitarias de configuración Render/workflows y pruebas de carga Locust para `filmdataset`, `badge.svg` y `fakenodo`), superando las **400 pruebas rápidas de `pytest`** (cobertura global superior al 80 %) y las **57 pruebas E2E de Selenium** estables en CI. Tal y como documenta [ADR-003](adrs/ADR-003-artefactos-inmutables-dockerhub-render.md), los 29 tests heredados de `webhook` se conservan para evitar regresiones mientras el endpoint permanece inactivo (HTTP `503` sin `WEBHOOK_TOKEN`).

### 4.2. Criterios de diseño de pruebas (Capítulo 4)

Seguimos los criterios de calidad y diseño del Capítulo 4 del material oficial de EGC:

* **Pirámide de pruebas:** mantenemos una base amplia de pruebas unitarias rápidas (sin BD ni servidor web, marcador `@pytest.mark.unit`), una capa intermedia de pruebas de repositorio/servicio e integración HTTP contra MariaDB y una cúspide selectiva de pruebas E2E con Selenium (`-m e2e`) y carga con `rosemary locust` bajo demanda antes de releases.
* **Particiones equivalentes y valores límite exactos:** cada validador o formulario se prueba con clases válidas e inválidas parametrizadas (`@pytest.mark.parametrize`) y valores en los bordes exactos (por ejemplo en `FilmCSVValidator`: `year` en `1887`/`1888` y `año_actual + 2`/`+3`, `rating` en `-0.1`/`0.0`/`10.0`/`10.1`, `duration` en `0`/`1`/`1499`/`1500` y `title` de `255`/`256` caracteres).
* **Pruebas combinatorias (*pair-wise*) y cobertura CRUD:** en entradas con múltiples parámetros combinados (validador CSV, roles y filtros) aplicamos diseño *pair-wise* para detectar interacciones sin explosión combinatoria, asegurando operaciones de creación, consulta, actualización, borrado y control de errores/permisos (`403`, `404`, CSRF `400`).
* **Oráculos precisos frente a falsa sensación de seguridad de `--cov-fail-under=80`:** un umbral mínimo de cobertura ayuda a detectar módulos sin probar, pero no garantiza calidad por sí mismo si las pruebas tienen aserciones débiles. Por ello evitamos aserciones genéricas y exigimos oráculos concretos (código de estado HTTP, persistencia real en BD, mensajes exactos de validación o alerta `flash`, ausencia de campos duplicados en HTML y formato SVG/JSON esperado). Ante cualquier defecto detectado seguimos el ciclo de 4 fases de [Gestión de Bugs e Incidencias](gestion_bugs_e_incidencias.md): reproducir primero con una prueba de regresión que falle y corregir después la causa raíz.

---

## 5. Pipeline de CI/CD en GitHub Actions

### 5.1. Catálogo de workflows y acciones activas

| Fichero en `.github/` | Estado | Responsabilidad principal |
| :--- | :--- | :--- |
| `actions/setup-python-env/action.yml` | **Activo** | Acción compuesta que configura Python 3.13, caché `pip`, `requirements.txt` y `rosemary` opcional. |
| `workflows/_reusable_setup.yml` | **Activo** | Workflow reutilizable (`on: workflow_call`) invocado por `CI_pytest.yml` y `CI_full.yml`. |
| `workflows/CI_branches.yml` | **Activo** | Valida nombres de rama EGCFlow en cada `push`. |
| `workflows/CI_commits.yml` | **Activo** | Valida formato Conventional Commits con `(#id)` (`--no-merges`). |
| `workflows/CI_lint.yml` | **Activo** | Ejecuta `flake8`, `black --check` e `isort --check-only` sobre `app` y `rosemary`. |
| `workflows/CI_security.yml` | **Activo** | Ejecuta escaneo de secretos con Gitleaks y auditoría con `pip-audit`. |
| `workflows/CI_pytest.yml` | **Activo** | Llama a `_reusable_setup.yml` y ejecuta `pytest -m "not e2e" --cov-fail-under=80` con MariaDB 12.0.2 y resumen en `GITHUB_STEP_SUMMARY`. |
| `workflows/CI_full.yml` | **Activo** | Llama a `_reusable_setup.yml`, ejecuta los tests Selenium E2E (con volcado de `flask.log` en fallo) y construye `Dockerfile.render` (*dry-run*) en `trunk` y `main`. |
| `workflows/CD_dockerhub.yml` | **Activo** | Publica la imagen inmutable en Docker Hub tras `CI Full` en `trunk`/`main` o tag `v*` y despliega PRE con *smoke test* `/health`. |
| `workflows/CD_release.yml` | **Activo** | Valida inmutabilidad SemVer en tags `v*.*.*`, genera SBOM (`sbom.spdx.json`), licencias (`licenses.md`) y crea la GitHub Release. |
| `workflows/CD_render.yml` | **Activo** | Verifica el *CI Gate* completo en `main`, espera aprobación manual en `production`, despliega en Render PROD vía `?imgURL=` y valida `/health`. |
| `workflows/CD_webhook.yml` | **Eliminado** | Heredado para VPS por webhook; sustituido por el flujo Docker Hub + Render (`ADR-003`). |

### 5.2. Arquitectura por niveles (CI Nivel 1 / Nivel 2 + CD Nivel 3)

| Nivel / Workflows | Cuándo se ejecuta | Qué hace | Objetivo |
| :--- | :--- | :--- | :--- |
| **Nivel 1 — CI Rápida**<br>`CI_branches.yml`<br>`CI_commits.yml`<br>`CI_lint.yml`<br>`CI_security.yml`<br>`CI_pytest.yml` | En cada `push` a cualquier rama. | 1. Valida rama EGCFlow y Conventional Commits (`#id`).<br>2. Pasa `flake8`, `black --check` e `isort --check-only`.<br>3. Escanea secretos (`Gitleaks`) y dependencias (`pip-audit`).<br>4. Ejecuta pruebas rápidas con MariaDB 12.0.2 exigiendo cobertura >= 80 %. | Dar feedback rápido y seguro antes de hacer `git merge` hacia `trunk`. |
| **Nivel 2 — CI Completa**<br>`CI_full.yml` | Al integrar en `trunk` o `main` (o `workflow_dispatch`). | 1. Prepara entorno reutilizable y siembra BD.<br>2. Ejecuta toda la suite E2E Selenium en Chrome headless.<br>3. Compila `docker/images/Dockerfile.render`. | Validar flujos reales de navegador y empaquetado tras integrar cambios. |
| **Nivel 3 — Releases y CD**<br>`CD_dockerhub.yml`<br>`CD_release.yml`<br>`CD_render.yml` | Tras `CI Full` en `trunk`/`main` o al subir tag `v*.*.*`. | 1. Publica imagen Docker inmutable y actualiza PRE (`/health`).<br>2. Genera SBOM + licencias y publica GitHub Release.<br>3. Verifica CI Gate, pide aprobación en `production`, despliega PROD y pasa *smoke test* `/health`. | Entregar artefactos trazables, verificados y reversibles en PRE y PROD. |

### 5.3. Flujo diario de trabajo

En el día a día: crear rama efímera desde `trunk`, implementar código y pruebas con buenos oráculos, pasar `rosemary linter:fix`, `rosemary linter` y `rosemary test` en local, subir la rama y comprobar los 5 workflows de Nivel 1 en verde. Tras revisión cruzada por pares sin PR interna, integrar con `git merge --no-ff` en `trunk`, borrar la rama efímera, verificar `CI Full` en `trunk` (y el despliegue automático en PRE) y, en cada hito estable, fusionar `trunk -> main` con `git merge --ff-only`, etiquetar `vX.Y.Z` y aprobar `CD_render.yml` en `production`.
