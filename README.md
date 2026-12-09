# Film-Hub

Repositorio de conjuntos de datos cinematográficos en formato `.csv` bajo principios de Ciencia Abierta, desarrollado para la asignatura **Evolución y Gestión de la Configuración (EGC 2026/2027)** en la ETSII (Universidad de Sevilla) a partir de UVLHub y `splent_framework`, manteniendo compatibilidad completa con datasets `.uvl`.

---

## Entornos en Vivo y Releases

* **Producción (`main`):** https://film-hub-prod.onrender.com
* **Preproducción / Staging (`trunk`):** https://film-hub-pre.onrender.com
* **Releases oficiales (SemVer, SBOM y licencias):** https://github.com/Egc-FilmHub/Film-Hub/releases

---

## Funcionalidades Principales

* **Datasets de películas (`.csv`):** validación estructural y semántica RFC 4180 (`title`, `year`, `genre`, `rating`, `duration`), métricas agregadas y tabla paginada de previsualización (`app/features/filmdataset/`).
* **Simulador Zenodo (`fakenodo`):** depósito, versionado por DOI y publicación simulada para desarrollo y despliegues en Render (`app/features/fakenodo/`).
* **Control de acceso por roles (RBAC):** gestión de roles `admin`, `curator` y `user` desde `/admin/users` (`app/features/auth/`).
* **Insignias dinámicas embebibles:** generación de insignias SVG y fragmentos Markdown/HTML en `/doi/<doi>/badge.svg` (`app/features/dataset/`).
* **Retrocompatibilidad UVL:** soporte íntegro de los datasets y modelos de características `.uvl` heredados.

---

## Desarrollo Local Rápido

```bash
# Levantar el entorno de desarrollo con Docker Compose
docker compose -f docker/docker-compose.dev.yml up -d

# Comprobar estilo y formato (flake8, black, isort)
rosemary linter

# Ejecutar pruebas rápidas y pruebas E2E Selenium
rosemary test
rosemary selenium

# Ejecutar pruebas de carga con Locust
rosemary locust
```

También se incluye configuración lista para VS Code Dev Containers en [`.devcontainer/devcontainer.json`](.devcontainer/devcontainer.json).

---

## Documentación y Gobernanza

* **[Índice Maestro de Documentación (`docs/README.md`)](docs/README.md)**
* **[Reglas de Desarrollo y Operación (`AGENTS.md`)](AGENTS.md)**
* **[Metodología de CI/CD y Estrategia de Pruebas](docs/Metodologia_CI-CD.md)**
* **[Entornos de Despliegue y Recuperación](docs/entornos_despliegue_cicd.md)**
* **[Política de Ramas y Flujo de Trabajo (EGCFlow)](docs/politica_ramas_y_flujo_trabajo.md)**
