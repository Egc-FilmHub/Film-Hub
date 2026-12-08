# Registro de Decisión Arquitectónica (ADR)

## ADR-003: Adoptar artefactos inmutables en Docker Hub para Render y conservar el módulo webhook como legado inactivo

- **Estado**: Aceptado (validación unánime 4/4)
- **Fecha**: 05/12/2026
- **Autor(es)**: Juan Felipe Pardo Carrillo (`@jfpaardoo`)
- **Revisor(es)**: Adrián Muñoz Aradilla (`@adriaradillam`) (revisor pre-merge), José Vicente Sánchez Montilla (`@CGD5709`), Luis Lucena Prieto (`@LuisLucena5`)
- **Issues Asociadas**: `#25`, `#17`, `#20`, `#26`, `#29`

---

## 1. Contexto y Descripción del Problema

Durante la evolución de **Film-Hub** desde el repositorio base UVLHub surgieron dos necesidades arquitectónicas directamente vinculadas al ciclo de entrega y despliegue continuo (**Capítulos 2.2.4, 2.3.1, 2.3.3 y 6.3** del material oficial de EGC 2026/2027 y diapositivas 8, 9, 11, 13 y 23 de la auditoría del Seguimiento 3):

1. **Trazabilidad e inmutabilidad del artefacto desplegado en Render**:
   - Tras eliminar los workflows heredados `CD_dockerhub.yml` y `CD_webhook.yml` el `21/11/2026`, el primer `CD_render.yml` se limitaba a invocar el *Deploy Hook* de Render cuando terminaba `CI Full`.
   - Ese esquema presentaba tres carencias: i) Render reconstruía la imagen Docker desde código fuente en sus propios servidores en lugar de desplegar un artefacto inmutable ya verificado; ii) no existía garantía explícita de que los checks de Nivel 1 (`Conventional Commits`, `lint`, `pytest`, `Secrets Scan (Gitleaks)`) hubiesen pasado sobre el mismo commit antes del despliegue; y iii) faltaba una comprobación automática post-despliegue de salud de la aplicación y la base de datos.
2. **Situación del módulo heredado `app/features/webhook/`**:
   - El módulo `webhook` heredado de UVLHub aporta un endpoint `POST /webhook/deploy` (controlado mediante `WEBHOOK_TOKEN`) y conserva **29 tests unitarios, de repositorio, de servicio y de integración** (`test_unit.py`, `test_repository.py`, `test_service.py`, `test_integration.py`) además de su declaración en `pyproject.toml` (`features_dev` y `features_prod`).
   - Al haberse sustituido el despliegue en VPS propio + webhook por **Render.com**, su workflow asociado (`CD_webhook.yml`) ya no existe en `.github/workflows/`, por lo que debía quedar registrada una decisión explícita sobre si eliminar `app/features/webhook/` o mantenerlo como legado inactivo.

---

## 2. Factores de Decisión y Requisitos de Calidad

- **Inmutabilidad y trazabilidad de releases (Cap. 2.2.4 y 6.3)**: PRE (`trunk`) y PROD (`main`) deben ejecutar exactamente la misma imagen Docker construida una única vez en CI y etiquetada por commit y versión SemVer, permitiendo reversiones deterministas (*rollback*).
- **Seguridad del pipeline (Gate completo + entorno protegido)**: El despliegue en producción no puede ejecutarse si alguno de los checks de CI Nivel 1 o Nivel 2 del commit ha fallado, ni sin aprobación humana explícita.
- **Verificabilidad post-despliegue (Cap. 2.3.3)**: Tras disparar Render, el pipeline debe comprobar que el servicio responde sano y conectado a MariaDB mediante un endpoint `/health`.
- **Estabilidad de la base de pruebas y cero regresiones antes de la entrega**: No romper la suite actual (`399 passed`, cobertura `80.55%`) ni abrir riesgos innecesarios en código heredado sin impacto operativo.

---

## 3. Alternativas Consideradas

### Eje A — Arquitectura de entrega y despliegue en Render

#### Alternativa A1: Publicación de imagen inmutable en Docker Hub (`CD_dockerhub.yml`) + despliegue por tag en Render (`CD_render.yml`) con gate CI y `/health`
- **Descripción**: Construir `docker/images/Dockerfile.render` una única vez tras `CI Full` en verde mediante `.github/workflows/CD_dockerhub.yml`, publicarla en Docker Hub (`docker.io/<usuario>/film-hub`) con etiquetas inmutables (`:sha-<short7>`, `:trunk-<short7>`, `:main-<short7>`, `:vX.Y.Z`) y móviles (`:pre`, `:prod`). En `.github/workflows/CD_render.yml`, verificar por API de GitHub los 6 checks requeridos (Nivel 1 + Nivel 2) en el job `verify-ci-gate`, exigir aprobación manual en el entorno `production`, invocar el *Deploy Hook* pasando `?imgURL=<imagen_inmutable>` (con `input.image_tag` para *rollback* manual) y ejecutar un *smoke test* automático contra `GET /health`.
- **Ventajas**:
  - (+) Garantiza artefactos inmutables y trazables entre commit, imagen en Docker Hub y contenedor en Render.
  - (+) Evita reconstrucciones en los runners de Render (ahorro de tiempo y memoria en el plan gratuito).
  - (+) Permite *rollback* instantáneo en producción re-ejecutando `CD_render.yml` (`workflow_dispatch`) hacia una etiqueta `:sha-<short7>` o `:vX.Y.Z` anterior.
  - (+) Bloquea despliegues si falló `lint`, `pytest`, `Gitleaks`, `Conventional Commits`, `e2e-selenium` o `docker-build-check`.
- **Desventajas**:
  - (-) Requiere gestionar los secretos `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `RENDER_DEPLOY_HOOK_URL` y la variable `RENDER_PROD_URL`.

#### Alternativa A2: Mantener reconstrucción directa desde Git en Render mediante Deploy Hook simple
- **Descripción**: Dejar que Render clone `trunk` o `main` y construya `Dockerfile.render` cada vez que recibe una petición `POST` al *Deploy Hook*.
- **Ventajas**:
  - (+) No necesita cuenta ni credenciales de registro externo en Docker Hub.
- **Desventajas**:
  - (-) Rompe el principio de artefacto único e inmutable (el contenedor en PROD no coincide bit a bit con el validado en CI).
  - (-) Dificulta el *rollback* rápido por etiqueta y consume tiempo/cuota de build en Render.

#### Alternativa A3: VPS propio con Watchtower y `POST /webhook/deploy`
- **Descripción**: Administrar un servidor virtual propio con Nginx, TLS, Watchtower y el endpoint heredado `app/features/webhook/`.
- **Ventajas**:
  - (+) Control absoluto del host y reutilización directa de `CD_webhook.yml`.
- **Desventajas**:
  - (-) Alto coste de mantenimiento manual (*servidores copo de nieve*), gestión de certificados y dependencia de infraestructura no gratuita para un equipo de cuatro estudiantes.

### Eje B — Tratamiento del módulo heredado `app/features/webhook/`

#### Alternativa B1: Conservar `app/features/webhook/` como legado inactivo en producción y documentar su situación
- **Descripción**: Mantener `app/features/webhook/` y sus 29 tests heredados en `trunk`/`main` sin modificar la configuración actual, dado que `app/features/webhook/routes.py` devuelve HTTP `503` de forma segura si `WEBHOOK_TOKEN` no está definida, y diferir su retirada a una refactorización posterior fuera de la entrega del Seguimiento 3.
- **Ventajas**:
  - (+) Cero riesgo de regresiones sobre `pyproject.toml`, `splent_framework` o la línea base de pruebas heredadas.
  - (+) Mantiene la transparencia en la auditoría de pruebas del Seguimiento 3 (se identifica explícitamente que esos 29 tests cubren un módulo legado heredado del fork sin workflow CD activo).
- **Desventajas**:
  - (-) Conserva temporalmente en el repositorio 29 tests de un canal de despliegue que el proyecto no utiliza en Render.

#### Alternativa B2: Eliminar inmediatamente `app/features/webhook/` del repositorio y de `pyproject.toml`
- **Descripción**: Borrar la carpeta `app/features/webhook/`, sus migraciones/modelos asociados si existiesen y eliminar `"webhook"` de `features_dev` y `features_prod`.
- **Ventajas**:
  - (+) Reduce la superficie de código muerto y deja exactamente las features activas en producción.
- **Desventajas**:
  - (-) Introduce cambios en `pyproject.toml` y en la batería de pruebas en paralelo al cierre de `#17`, `#20`, `#28` y `#21`, afectando los conteos históricos comparativos frente al fork UVLHub sin aportar valor funcional prioritario.

---

## 4. Decisión Adoptada

Se adoptan por consenso del equipo (**Alternativa A1 + Alternativa B1**):

1. **Pipeline de artefactos inmutables Docker Hub -> Render (Alternativa A1, implementada en `#25`)**:
   - `.github/workflows/CD_dockerhub.yml` publica en Docker Hub (`docker.io/<usuario>/film-hub`) tras completar `CI Full` en verde o al etiquetar `v*`, generando etiquetas inmutables (`:sha-<short7>`, `:trunk-<short7>`, `:main-<short7>`, `:vX.Y.Z`) y referencias por entorno (`:pre`, `:prod`).
   - `.github/workflows/CD_render.yml` ejecuta `verify-ci-gate` comprobando en la API de GitHub que los 6 checks requeridos (`Conventional Commits`, `lint`, `pytest`, `Secrets Scan (Gitleaks)`, `End-to-End Tests (Selenium)`, `Verify Render Docker Image Build`) han finalizado con `success` sobre el commit objetivo.
   - El job `deploy-render` opera dentro del entorno protegido `production`, pasa la referencia exacta a Render mediante `?imgURL=...` (permitiendo indicar un `image_tag` concreto vía `workflow_dispatch` para *rollback*) y valida la disponibilidad real con el *smoke test* contra `GET /health` (`app/features/public/routes.py`, respuesta `{"status": "ok", "database": "ok"}` HTTP `200`).
   - Los servicios PRE (`#17`) y PROD (`#20`) en Render se configuran en modo **"Deploy an existing image from a registry"** apuntando a Docker Hub, sin reconstruir desde código fuente en la plataforma PaaS.
2. **Módulo heredado `app/features/webhook/` (Alternativa B1)**:
   - Se conserva `app/features/webhook/` como legado pasivo heredado del fork UVLHub. Al no configurarse `WEBHOOK_TOKEN` ni `CD_webhook.yml` en los entornos de Render, `POST /webhook/deploy` rechaza toda invocación con HTTP `503` sin exponer superficie de ejecución no autenticada.
   - Sus 29 tests permanecen activos para preservar la línea base de compatibilidad con el fork durante el curso, registrando su carácter heredado en el dossier del Seguimiento 3 (`#21`) y posponiendo su eventual retirada a una iteración de limpieza posterior.

---

## 5. Consecuencias y Efectos Derivados

### Efectos Positivos:
- (+) Trazabilidad completa desde el commit Git hasta el contenedor en ejecución en PRE y PROD mediante etiquetas `:sha-<short7>` y SemVer `:vX.Y.Z`.
- (+) Eliminación de discrepancias por compilación en el servidor destino y reducción del tiempo de arranque en Render.
- (+) Capacidad real de *rollback* declarativo por etiqueta inmutable y verificación automática de base de datos tras cada despliegue vía `/health`.
- (+) Claridad organizativa sobre el origen de los 29 tests de `webhook` ante la auditoría de incongruencias del Seguimiento 3.

### Efectos Negativos o Deuda Técnica Asumida (Mitigación):
- (-) Dependencia de credenciales externas (`DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`) en GitHub Secrets. **Mitigación**: Validación temprana de presencia de secretos en el primer paso de `CD_dockerhub.yml` y protección del entorno `production` en `CD_render.yml`.
- (-) Permanencia temporal de código y 29 tests de `webhook` sin uso en el despliegue actual. **Mitigación**: El endpoint queda bloqueado con HTTP `503` sin `WEBHOOK_TOKEN` (`app/features/webhook/routes.py`) y la decisión queda trazada explícitamente en este ADR y en `#21` (`T15`).

---

## 6. Referencias y Trazabilidad
- Material oficial EGC (2026/2027): Capítulo 2 (`2.2.4`, `2.3.1`, `2.3.3`) y Capítulo 6 (`6.3`).
- Workflows y endpoints implementados: `.github/workflows/CD_dockerhub.yml`, `.github/workflows/CD_render.yml`, `app/features/public/routes.py` (`/health`), `app/features/webhook/routes.py`, `pyproject.toml`.
- Registro de decisiones del equipo: [toma_de_decisiones.md](../toma_de_decisiones.md) (`DEC-006`).
- Issues de GitHub vinculadas: `#25` (implementación Docker Hub -> Render + `/health`), `#17` (Render PRE), `#20` (Render PROD), `#26` (acta `02/12/2026`), `#29` (redacción de este ADR).

---

## 7. Trazabilidad de Asistencia con Inteligencia Artificial (Cap. 5.5)

- **Herramienta y modelo de IA utilizado**: Asistente de codificación integrado en el IDE (Antigravity / Gemini 4 Neon).
- **Alcance de la asistencia**: Análisis comparativo de alternativas frente a los workflows implementados en `trunk` (`583fc94`), redacción del borrador estructurado de `ADR-003` y actualización de la plantilla ADR siguiendo el patrón `mod_exelearning`.
- **Prompts o alternativas consultadas**: Contraste entre reconstrucción directa en Render, VPS + Watchtower con `webhook`, y publicación inmutable en Docker Hub con parámetro `?imgURL=` y `/health`; evaluación de conservar frente a eliminar `app/features/webhook/` antes del cierre de entregas.
- **Evidencias y fuentes contrastadas**: Código real en `origin/trunk` (`CD_dockerhub.yml`, `CD_render.yml`, `app/features/public/routes.py`, `app/features/webhook/routes.py`, `pyproject.toml`), acta de reunión del `02/12/2026` (`docs/diario_equipo/acta_reunion_2026_12_02.md`) y material oficial EGC 2026/2027 (Cap. 2, 5.5 y 6.3).
- **Verificación técnica realizada por el equipo**: Comprobación de coherencia exacta de nombres de jobs, checks requeridos, rutas (`/health`, `/webhook/deploy`), etiquetas Docker y validez de enlaces Markdown sin emojis.
- **Decisión humana final**: **Aceptado** tras revisión del equipo y aprobación pre-merge de `@adriaradillam` en la issue `#29`.
