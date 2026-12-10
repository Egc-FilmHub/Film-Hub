# Entornos de Despliegue - Film-Hub

Este documento define los entornos en los que desarrollamos, probamos y desplegamos **Film-Hub**, así como nuestros criterios de aislamiento, configuración y recuperación ante fallos. Hemos diseñado esta arquitectura buscando un enfoque **realista y asumible para un equipo de cuatro estudiantes**, aprovechando la infraestructura ya presente en el repositorio y servicios gratuitos en la nube.

> Este documento se complementa con la [Metodología de CI/CD y Estrategia de Pruebas](Metodologia_CI-CD.md) y la [Política de Ramas y Flujo de Trabajo (EGCFlow)](politica_ramas_y_flujo_trabajo.md).

---

## 1. Cadena de Entornos de Despliegue

Para reducir errores antes de exponer cambios a usuarios reales (o al profesorado durante las evaluaciones), separamos claramente el momento de tener una versión lista para entregar (*release*) del acto de instalarla y ejecutarla en un entorno concreto (*deploy*). Con ese objetivo, organizamos el recorrido del código en **cuatro entornos** que aumentan progresivamente nuestra confianza sobre cada cambio:

```text
+-------------------+     +---------------------+     +----------------------+     +--------------------+
|  1. DESARROLLO    |     |  2. PRUEBAS / CI    |     |  3. PREPRODUCCIÓN    |     |   4. PRODUCCIÓN    |
|     (Local)       | --> |  (GitHub Actions)   | --> |     (Staging)        | --> |   (Render.com)     |
| Docker Compose    |     | Runner ubuntu-24.04 |     | Imagen render + BD   |     | Imagen render + BD |
| Flask debug/seed  |     | efímero y hermético |     | de pruebas separada  |     | externa (filess.io)|
+-------------------+     +---------------------+     +----------------------+     +--------------------+
   ramas de tarea            cada push / rama            rama de integración            rama main
```

### 1.1. Resumen Comparativo de Entornos

| Característica | Desarrollo (Local) | Pruebas / Integración (CI) | Preproducción (*Staging*) | Producción |
| :--- | :--- | :--- | :--- | :--- |
| **Propósito** | Programar, depurar rápido y pasar tests locales | Validar cada cambio en un entorno limpio y aislado | Probar la aplicación integrada antes de hitos/entregas | Servicio accesible en vivo para demostración y uso real |
| **Infraestructura** | Docker Compose en el portátil de cada integrante (o Dev Container) | Runners efímeros `ubuntu-24.04` en GitHub Actions | Servicio web gratuito en Render.com (o comprobación local de `Dockerfile.render`) | Servicio web PaaS en **Render.com** (plan gratuito) |
| **Rama asociada** | Ramas de tarea (`feature/*`, `bugfix/*`, `chore/*`, `docs/*`) | Todas las ramas (Nivel 1) y rama de integración / `main` (Nivel 2) | Rama de integración (`trunk`) | Rama `main` (estados estables y etiquetados) |
| **`FLASK_ENV`** | `development` | `testing` | `production` | `production` |
| **Servidor web** | Flask dev server (`--reload --debug`, puerto `5000`) tras Nginx (`80`) | Cliente de pruebas Flask / servidor temporal en Selenium | Gunicorn (`0.0.0.0:${PORT:-80}`) vía `render_entrypoint.sh` | Gunicorn (`0.0.0.0:${PORT:-80}`) vía `render_entrypoint.sh` |
| **Base de datos** | MariaDB 12.0.2 en contenedor (`uvlhubdb` + `uvlhubdb_test`) | Contenedor de servicio `mariadb:12.0.2` (`uvlhubdb_test`) efímero | MariaDB externa independiente de producción (plan gratuito en `filess.io`) | MariaDB externa en `filess.io` con datos estables |
| **Servicio Zenodo** | `fakenodo` en local | `fakenodo` / dobles de prueba | `fakenodo` | `fakenodo` (o Zenodo Sandbox si se requiere validar integración real) |
| **Activación** | Manual por cada desarrollador | Automática con cada `git push` | Automática / bajo demanda tras integrar cambios en `trunk` | **Entrega Continua**: aprobación manual en GitHub (`CD_render.yml`) |

---

## 2. Descripción Detallada de Cada Entorno

### 2.1. Entorno de Desarrollo (Local)

Es el espacio de trabajo diario de los cuatro miembros del equipo. Para evitar el clásico problema de *"en mi máquina funciona"*, hemos decidido no configurar el entorno a mano ni depender de instrucciones de memoria, sino reproducirlo a partir de ficheros declarativos versionados en el repositorio.

* **Opción principal elegida — Docker Compose (`docker/docker-compose.dev.yml`)**:
  * Levanta de forma aislada la aplicación Flask con Python 3.13 (`Dockerfile.dev`), la base de datos MariaDB 12.0.2 (`Dockerfile.mariadb`), el proxy inverso Nginx (`nginx:1.29.1` en el puerto `80`) y los contenedores de Selenium Grid (`selenium-hub`, `selenium-chrome`, `selenium-firefox`) para pruebas E2E.
  * El script `docker/entrypoints/development_entrypoint.sh` espera a que MariaDB esté lista, crea la base de datos de pruebas (`uvlhubdb_test`), aplica las migraciones de Alembic (`flask db upgrade`), siembra datos iniciales (`rosemary db:seed -y`) si la base de datos está vacía y arranca Flask con recarga automática (`--reload --debug`).
  * La gestión cotidiana (linters, tests, migraciones, consola de BD) se realiza mediante la CLI del proyecto **`rosemary`**.
* **Opción integrada con el editor — Dev Containers (`.devcontainer/devcontainer.json`)**:
  * Quien trabaje con Visual Studio Code puede abrir el proyecto dentro del *Dev Container* configurado en el repositorio.
  * Esto unifica automáticamente el intérprete de Python (`/opt/venv/bin/python`), el formateador (`black`), el linter (`flake8`) y las extensiones esenciales, manteniendo el entorno local homogéneo independientemente de que cada integrante use Windows, macOS o Linux.
* **Alternativas descartadas para el día a día**:
  * **Instalación directa / `venv` (`.env.local.example`)**: aísla únicamente las dependencias de Python, pero no MariaDB ni utilidades del sistema, lo que aumenta el riesgo de diferencias entre máquinas. Solo se contempla de forma puntual si alguien no puede ejecutar Docker.
  * **Máquina virtual con Vagrant + Ansible (`vagrant/Vagrantfile`)**: aunque el repositorio base incluye esta configuración con Ubuntu 24.04 sobre VirtualBox (2 GB RAM, 4 vCPU), su consumo de disco y memoria y sus tiempos de arranque resultan excesivos para trabajar a diario en nuestros portátiles. Por ello optamos por contenedores Docker como mejor equilibrio entre aislamiento y agilidad.

---

### 2.2. Entorno de Pruebas e Integración Continua (CI)

Es un entorno **efímero, limpio y hermético** ejecutado en **GitHub Actions** (`ubuntu-24.04`) sin coste para el equipo. Al ejecutarse siempre sobre una máquina recién creada que se destruye al finalizar, evitamos la deriva de entornos (*environment drift*) y detectamos de inmediato dependencias no declaradas, ficheros olvidados o configuraciones locales ocultas.

* **Nivel 1 — CI rápida (en cada `push` a cualquier rama)**:
  * `CI_commits.yml`: valida el formato Conventional Commits (ignorando *merge commits*).
  * `CI_lint.yml`: ejecuta `flake8`, `black --check` e `isort --check-only` sobre `app` y `rosemary`.
  * `CI_pytest.yml`: levanta un servicio limpio `mariadb:12.0.2` con `healthcheck`, instala `requirements.txt` y `rosemary`, y ejecuta `pytest -m "not e2e" --cov=app` exigiendo cobertura mínima.
* **Nivel 2 — CI completa (al integrar en la rama de integración y en `main`)**:
  * `CI_full.yml`: ejecuta la suite E2E con Selenium (`pytest -v -m e2e`) contra MariaDB y realiza una compilación de comprobación (*dry-run*) de `docker/images/Dockerfile.render` para asegurar que el artefacto desplegable sigue construyéndose sin errores.
* **Pruebas de carga (Locust)**:
  * Por coste y tiempo de ejecución, hemos decidido no ejecutar las pruebas de carga (`rosemary locust`) en la CI automática; se lanzan de forma manual en local antes de hitos relevantes.

---

### 2.3. Entorno de Preproducción (*Staging*)

El objetivo de preproducción es validar los cambios integrados en condiciones **lo más parecidas posible a producción** antes de llevarlos a `main` y exponerlos en el entorno final.

Como somos un equipo de estudiantes sin presupuesto para alquilar servidores VPS ni infraestructuras dedicadas, adoptamos una solución pragmática con dos mecanismos complementarios:

1. **Instancia de *Staging* en Render.com (opción principal en nube)**:
   * Un servicio web independiente en Render.com (plan gratuito) apuntando a la rama de integración (`trunk`) y construido con el **mismo** `docker/images/Dockerfile.render` y el **mismo** `docker/entrypoints/render_entrypoint.sh` que producción (escuchando en el puerto dinámico `${PORT:-80}` inyectado por Render).
   * Utiliza `FLASK_ENV=production`, Gunicorn en una única instancia y el módulo `fakenodo` habilitado en `features_prod` (`pyproject.toml`) para que los depósitos simulados funcionen sin depender de Zenodo externo, conectado a una **base de datos MariaDB PRE independiente** (en `filess.io`) para no contaminar la base de datos de producción.
   * **Variables de entorno obligatorias en Render PRE:**
     * `FLASK_ENV=production`
     * `FLASK_APP_NAME="Film-Hub (Staging)"`
     * `SECRET_KEY` (clave aleatoria segura)
     * `DOMAIN=film-hub-pre.onrender.com` (dominio asignado por Render PRE, sin esquema ni barra final)
     * `MARIADB_HOSTNAME`, `MARIADB_PORT`, `MARIADB_DATABASE`, `MARIADB_USER`, `MARIADB_PASSWORD` (credenciales de la BD MariaDB PRE)
     * `ZENODO_API_URL=https://film-hub-pre.onrender.com/fakenodo/api/deposit/depositions`
     * `AUTO_SEED_DEMO` (opcional, por defecto activo en dominios `*-pre.*` para poblar de forma idempotente los datasets de demostración y restaurar sus CSV en disco efímero mediante `python -m app.features.filmdataset.seeders`)
     * `GUNICORN_THREADS` (opcional, valor por defecto `4` en `render_entrypoint.sh` para evitar bloqueos al invocar `/fakenodo` dentro del propio contenedor)
   * **Inicialización automática de datos demo en PRE (`#35`):** tras aplicar las migraciones (`flask db upgrade`), `render_entrypoint.sh` ejecuta `python -m app.features.filmdataset.seeders` sin depender de `rosemary` (que no se incluye en `Dockerfile.render`). En PRE puebla de forma idempotente los usuarios base y los datasets cinematográficos sincronizados (`tmdb_scifi_classics.csv`, `tmdb_drama_crime.csv`, `tmdb_animation_collection.csv`) para que aparezcan listados en `/explore` con sus badges `/doi/<doi>/badge.svg` operativos, restaurando los CSV si el disco efímero se reinicia. Para promover otra cuenta registrada manualmente sigue aplicando `rosemary user:promote <email>`.
   * **Integración con imagen inmutable (`CD_dockerhub.yml`, `#25`):** una vez configurado el servicio PRE en Render, el secreto de repositorio `RENDER_PRE_DEPLOY_HOOK_URL` y la variable de repositorio `RENDER_PRE_URL` permiten disparar automáticamente el despliegue de la imagen `:trunk-<short_sha>` y ejecutar el *smoke test* sobre `/health`.
   * **Estado de aprovisionamiento PRE (`#17` / `T6`):**
     * **URL pública operativa:** `https://film-hub-pre.onrender.com` (servicio web `film-hub-pre` en Render.com, región Frankfurt, plan gratuito).
     * **Base de datos:** instancia MariaDB PRE independiente en `filess.io` (región Düsseldorf).
     * **Automatización en GitHub Actions:** secreto `RENDER_PRE_DEPLOY_HOOK_URL` y variable `RENDER_PRE_URL` configurados en el repositorio.
     * **Verificación en vivo (`05/12/2026`):** migraciones aplicadas y respuestas HTTP verificadas (`GET /` -> `200`, `GET /filmdataset` -> `200`, `GET /admin/users` -> `302`, `GET /fakenodo/api/deposit/depositions` -> `200`).
     * **Nota operativa:** desplegado inicialmente desde `ci/verify-render-pre-prod` durante la revisión pre-merge y apuntando a `trunk` tras su integración.
   * Nos sirve para que QA, Frontend y PM realicen pruebas de aceptación manuales, comprueben migraciones de base de datos en un contenedor real y validen la integración de los Work Items antes de cada seguimiento oficial.
2. **Validación local del contenedor de producción (respaldo ante límites del plan gratuito)**:
   * Si en algún momento las cuotas del plan gratuito (límite de horas o de bases de datos gratuitas) impiden mantener activa la instancia *staging* en la nube, el responsable de DevOps valida localmente la imagen construida con `Dockerfile.render` apuntando a una MariaDB local limpia antes de autorizar el paso a `main`.
   * Así garantizamos en todo caso que se prueban la imagen multi-etapa, Gunicorn, la carga de módulos de producción (`features_prod` en `pyproject.toml`) y las migraciones de Alembic antes de desplegar.

---

### 2.4. Entorno de Producción

Es el entorno accesible públicamente donde se ejecuta la versión estable de **Film-Hub** para usuarios finales y para la evaluación del proyecto.

* **Plataforma PaaS — Render.com**:
  * Elegimos Render frente a administrar un servidor VPS propio (con Nginx, certificados TLS, Watchtower y webhooks manuales) porque evita mantener máquinas configuradas a mano difíciles de reproducir (*servidores copo de nieve*), gestiona HTTPS automáticamente y el repositorio ya incluye `Dockerfile.render` y `render_entrypoint.sh` preparados para ello.
* **Empaquetado reproducible y despliegue mediante imagen inmutable (`CD_dockerhub.yml` + `CD_render.yml`)**:
  * `docker/images/Dockerfile.render` construye la imagen en dos etapas sobre `python:3.13-slim`: una etapa `builder` que compila las dependencias necesarias dentro de un entorno virtual `/opt/venv` y una etapa final ligera que solo incluye el runtime, `mariadb-client`, el código de `app/`, `migrations/`, `pyproject.toml` y los scripts de arranque.
  * Tras finalizar `CI_full.yml` en verde sobre `main` (o al publicar una etiqueta SemVer `v*`), `CD_dockerhub.yml` construye y publica la imagen inmutable en Docker Hub (`docker.io/<usuario>/film-hub`) con las etiquetas `sha-<short_sha>`, `main-<short_sha>` (o `vX.Y.Z`) y el alias `prod`.
  * El servicio web de PROD en Render se aprovisiona en modo **Existing Image** (desplegando desde Docker Hub en lugar de recompilar desde el repositorio Git), con **Auto-Deploy desactivado** y *Health Check Path* en `/health`.
  * `CD_render.yml` ejecuta primero el *CI Gate* completo (comprobando los 6 checks de Nivel 1 y Nivel 2 sobre el commit), queda a la espera de aprobación manual en el entorno protegido `production`, dispara el *Deploy Hook* de Render fijando la imagen inmutable mediante `?imgURL=docker.io/<usuario>/film-hub:sha-<short_sha>` y valida la puesta en marcha con el *smoke test* automático contra `${RENDER_PROD_URL}/health` (`HTTP 200`, `{"status": "ok", "database": "ok"}`).
* **Base de datos externa e inicialización en PROD**:
  * MariaDB alojada en un proveedor gestionado con capa gratuita (**filess.io**), totalmente independiente de la instancia de PRE (`#17`), conectada mediante variables de entorno (`MARIADB_HOSTNAME`, `MARIADB_PORT`, `MARIADB_DATABASE`, `MARIADB_USER`, `MARIADB_PASSWORD`). El arranque de la aplicación (`app/__init__.py`) respeta explícitamente puertos personalizados mediante `MARIADB_PORT`.
  * Al arrancar el contenedor, `render_entrypoint.sh` espera a la disponibilidad de MariaDB (`scripts/wait-for-db.sh`), aplica automáticamente las migraciones pendientes con `flask db upgrade`, omite `python -m app.features.filmdataset.seeders` mientras `AUTO_SEED_DEMO` permanezca desactivada por defecto en dominios de producción y lanza **Gunicorn** con hilos (`--threads ${GUNICORN_THREADS:-4}`) en el puerto dinámico `${PORT:-80}` (exponiendo `80` por defecto en `Dockerfile.render`). De este modo no se introducen datos de prueba en PROD automáticamente; si se requiere promocionar un usuario administrador tras registrarlo en la web, se aplica `rosemary user:promote <email>`.
* **Variables de entorno obligatorias en Render PROD**:
  * `FLASK_ENV=production`
  * `FLASK_APP_NAME="Film-Hub"`
  * `SECRET_KEY` (clave aleatoria segura)
  * `DOMAIN=film-hub-prod.onrender.com` (dominio asignado por Render PROD)
  * `MARIADB_HOSTNAME`, `MARIADB_PORT`, `MARIADB_DATABASE`, `MARIADB_USER`, `MARIADB_PASSWORD` (credenciales de la BD MariaDB PROD)
* **Estado de aprovisionamiento PROD (`#20`)**:
  * **URL pública operativa:** `https://film-hub-prod.onrender.com` (servicio web en Render.com sobre imagen inmutable de Docker Hub, plan gratuito, Auto-Deploy desactivado y *Health Check* en `/health`).
  * **Base de datos:** instancia MariaDB PROD independiente de PRE en `filess.io`.
  * **Entorno protegido en GitHub (`production`):** configurado en `Egc-FilmHub/Film-Hub` con revisores obligatorios (`@LuisLucena5` y `@CGD5709`), restricción de despliegue a la rama `main`, secreto `RENDER_DEPLOY_HOOK_URL` y variable `RENDER_PROD_URL=https://film-hub-prod.onrender.com`.
  * **Verificación en vivo (`06/12/2026`):** primer despliegue continuo real desde `main` aprobado manualmente mediante `CD_render.yml`, con migraciones (`flask db upgrade`) aplicadas sin errores, *smoke test* `/health` en verde y navegación pública operativa en `https://film-hub-prod.onrender.com`.
* **Limitaciones conocidas y asumidas**:
  * **Arranque en frío (*cold start*)**: el plan gratuito de Render suspende el servicio tras periodos de inactividad, por lo que la primera petición puede tardar unos segundos en responder.
  * **Sistema de ficheros efímero**: al redesplegar o reiniciar el contenedor en el plan gratuito, los archivos guardados únicamente en disco local del contenedor pueden perderse; los metadatos persistentes viven siempre en MariaDB y los depósitos simulados se apoyan en `fakenodo`.
  * **Sin alta disponibilidad ni escalado horizontal**: una única instancia es suficiente para el volumen de tráfico de nuestro proyecto.

---

## 3. Gestión de Configuración, Módulos y Secretos

Para mantener la trazabilidad y la seguridad en todos los entornos, aplicamos las siguientes reglas:

1. **Separación entre código y configuración**:
   * El comportamiento específico de cada entorno (nombre de la app, modo de Flask, credenciales de base de datos, dominio, `SECRET_KEY`) nunca se codifica en el código fuente, sino que se inyecta mediante variables de entorno.
   * En el repositorio solo se versionan plantillas de ejemplo sin datos reales: `.env.docker.example`, `.env.local.example`, `.env.docker.production.example` y `.env.vagrant.example`.
2. **Protección de secretos**:
   * El fichero `.env` real está excluido explícitamente en `.gitignore`.
   * En GitHub Actions, el secreto `RENDER_DEPLOY_HOOK_URL` y la variable `RENDER_PROD_URL` se almacenan exclusivamente en el entorno protegido `production` de GitHub, mientras que `DOCKERHUB_USERNAME` y `DOCKERHUB_TOKEN` se gestionan como secretos de repositorio para la publicación de imágenes inmutables.
   * En Render (tanto *staging* como producción), `SECRET_KEY` (obligatoria en `ProductionConfig`) y las credenciales de MariaDB se configuran desde el panel de variables de entorno de la plataforma.
3. **Activación declarativa de funcionalidades por entorno**:
   * El archivo `pyproject.toml` (`[tool.splent]`) declara de forma explícita qué módulos (`features`, `features_dev`, `features_prod`) se cargan según el entorno (`dev` frente a `prod`).
   * Adicionalmente, `app/feature_flags.py` proporciona un registro ligero de *feature flags* gobernadas por variables de entorno (expuestas en `GET /feature-flags` y como global de Jinja `is_feature_enabled`) para separar el despliegue de la activación (*deploy* frente a *rollout*) sin añadir dependencias SaaS externas. En Render, actualizar una variable de entorno provoca el reinicio automático del contenedor reutilizando la misma imagen inmutable.
4. **Migraciones de base de datos**:
   * Cualquier cambio en el modelo de datos se gestiona siempre mediante migraciones versionadas en `migrations/` (Alembic / Flask-Migrate), nunca modificando tablas a mano en la base de datos de *staging* o producción.

---

## 4. Estrategia de Entrega, Despliegue y Recuperación

### 4.1. Por qué elegimos Entrega Continua y no Despliegue Continuo Automático

En Film-Hub hemos optado por **Entrega Continua (*Continuous Delivery*)** con aprobación manual para pasar a producción:

* Como trabajamos con **EGCFlow sin Pull Requests internas** (integraciones por `git merge` en local), un despliegue automático inmediato tras cada `push` a `main` podría publicar un error humano sin filtro previo.
* Con `CD_dockerhub.yml` y `CD_render.yml`, tras finalizar en verde `CI_full.yml` sobre `main` y publicarse la imagen inmutable en Docker Hub, el flujo valida el *CI Gate* completo y queda en espera en el entorno `production` de GitHub hasta que uno de los revisores autorizados aprueba explícitamente el disparo del *Deploy Hook* de Render y la ejecución del *smoke test* sobre `/health`.
* Asimismo, descartamos estrategias de *rollout* progresivo (*canary releases*, despliegue *blue-green* o balanceo de tráfico por porcentajes), ya que requieren múltiples instancias y observabilidad avanzada que no se justifican para el alcance y recursos de nuestro equipo.

### 4.2. Recuperación ante Fallos: *Rollback* y *Rollforward*

Asumiendo que incluso con CI/CD y preproducción puede llegar un fallo a producción, hemos definido dos respuestas según la naturaleza del problema:

* ***Rollback* por etiqueta inmutable (vuelta atrás rápida sin recompilar)**:
  * **Cuándo usarlo**: si el fallo aparece justo tras un despliegue y **no** ha habido migraciones destructivas en MariaDB (cuando la versión anterior sigue siendo compatible con el esquema y datos actuales).
  * **Procedimiento operativo validado (`CD_render.yml` + Docker Hub)**:
    1. **Verificar compatibilidad de migraciones**: comprobar `migrations/versions/` y `flask db heads` para confirmar que el último despliegue no aplicó cambios destructivos de esquema incompatibles con la versión previa.
    2. **Seleccionar la etiqueta inmutable objetivo**: localizar en Docker Hub o en las GitHub Releases la etiqueta inmutable de la última versión estable anterior (por ejemplo `:v1.0.0`, `:sha-ea7a650` u otra `:sha-<short_sha>` publicada previamente por `CD_dockerhub.yml`).
    3. **Lanzar el despliegue dirigido en GitHub Actions**: ejecutar `CD_render.yml` mediante `workflow_dispatch` sobre `main` indicando `image_tag` (por interfaz web o vía CLI: `gh workflow run "CD Deploy to Render" --ref main -f image_tag=v1.0.0`), esperar el verde del *CI Gate* (los 6 checks obligatorios) y aprobar manualmente el paso en el entorno protegido `production`. El workflow envía `POST ${RENDER_DEPLOY_HOOK_URL}?imgURL=docker.io/<usuario>/film-hub:<image_tag>` y valida el servicio mediante el *smoke test* automático contra `https://film-hub-prod.onrender.com/health` (`HTTP 200`, `{"status": "ok", "database": "ok"}`), complementado con la comprobación de `GET /feature-flags`.
    4. **Alternativa de emergencia en Render**: si GitHub Actions no estuviera disponible, usar la acción **Rollback** directamente desde el historial del servicio en el panel de **Render.com**.
  * **Reflejo en Git**: registrar la incidencia en [Gestión de Bugs e Incidencias](gestion_bugs_e_incidencias.md) y, si procede revertir el código en la historia compartida, utilizar `git revert` sobre `main`/`trunk` sin reescribir historial (`--force` prohibido).
* ***Rollforward* (corrección hacia delante)**:
  * **Cuándo usarlo**: si el despliegue introdujo una migración de esquema o un cambio de formato de datos incompatible con la versión anterior, donde volver atrás provocaría más errores.
  * **Cómo ejecutarlo**:
    1. Crear una rama `hotfix/<resumen>` desde `main`.
    2. Añadir una prueba de regresión que reproduzca el fallo y aplicar la corrección mínima.
    3. Validar en local y en CI, fusionar en `main` (y sincronizar de vuelta a `trunk`), y aprobar el nuevo despliegue en Render mediante `CD_render.yml`.

| Situación observada en PROD | Mecanismo recomendado | Motivo |
| :--- | :--- | :--- |
| Regresión funcional en versión recién desplegada con esquema compatible | ***Rollback* por `image_tag` (`CD_render.yml`)** | Restaura la imagen inmutable anterior en minutos sin recompilar artefactos. |
| Incidencia aislada en una capacidad no crítica controlada por flag | ***Feature flag* (`FEATURE_*`)** | Permite desactivar la funcionalidad afectada (`HTTP 503` controlado) conservando el resto del despliegue activo. |
| Fallo acompañado de migración Alembic destructiva o cambio incompatible de esquema | ***Rollforward* (`hotfix/<version>-*`)** | Evita desajustes entre código antiguo y esquema nuevo de MariaDB. |

### 4.3. Separación entre *Deploy* y *Rollout* (*Feature Flags*)

Para desacoplar la publicación de código (*deploy*) de su activación operativa (*rollout*), el módulo `app/feature_flags.py` centraliza banderas booleanas leídas de variables de entorno con comportamiento *fail-safe* (valores vacíos o no reconocidos retornan al valor por defecto sin lanzar excepciones) y diagnóstico en `GET /feature-flags`:

| Variable de entorno | Valor por defecto | Propósito y efecto |
| :--- | :--- | :--- |
| `FEATURE_FILM_CATALOG_ENABLED` | `true` | Controla la disponibilidad operativa del catálogo cinematográfico de Film-Hub. |
| `FEATURE_EMBED_BADGE_ENABLED` | `true` | Activa las insignias SVG dinámicas (`/doi/<doi>/badge.svg`); al fijarse a `false`, `off`, `0` o `no`, el endpoint responde de forma controlada con `HTTP 503` sin afectar al resto de rutas. |
| `FEATURE_MAINTENANCE_BANNER_ENABLED` | `false` | Permite habilitar avisos de mantenimiento desde plantilla (`is_feature_enabled(...)`) sin reconstruir la imagen. |
