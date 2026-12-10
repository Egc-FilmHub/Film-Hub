# Film-Hub - Documentación Técnica y Gestión de Configuración

Repositorio documental del proyecto **Film-Hub**, desarrollado para la asignatura **Evolución y Gestión de la Configuración (EGC 2026/2027)** en la Escuela Técnica Superior de Ingeniería Informática (ETSII) de la Universidad de Sevilla.

Film-Hub constituye la adaptación de la plataforma base UVLHub a la gestión, indexación, validación y exploración de conjuntos de datos cinematográficos bajo principios de Ciencia Abierta.

---

## Estructura de la Documentación

La carpeta `docs/` organiza los procedimientos, especificaciones y registros que rigen el ciclo de vida del proyecto:

### 1. Guías Técnicas y Procedimientos Operativos
- **[Reglas de Desarrollo y Operación (`AGENTS.md`)](../AGENTS.md)**: Normas obligatorias de arquitectura, EGCFlow, Conventional Commits, estilo, migraciones Alembic y uso responsable de IA.
- **[Política de Ramas y Flujo de Trabajo (EGCFlow)](politica_ramas_y_flujo_trabajo.md)**: Modelo de ramas (`main` y `trunk`), integración con Git CLI en terminal (prohibición de PRs internas), estándar Conventional Commits, releases SemVer y uso exclusivo de PRs entre equipos.
- **[Metodología de Trabajo, Revisiones de Código y Ciclo de Issues](metodologia_trabajo_y_revision.md)**: Procedimiento de revisión por pares sin PRs internas, flujo Kanban, responsabilidades por rol en cada issue y criterios de finalización (*Definition of Done*).
- **[Guía Operativa de Gestión de Issues, Tablero y Reglas Git](guia_gestion_issues_y_tablero.md)**: Plantillas oficiales, catálogo cerrado de etiquetas, criterios de priorización, flujo del tablero y formatos de comentarios estructurados.
- **[Entornos de Despliegue](entornos_despliegue_cicd.md)**: Especificación de los cuatro entornos del proyecto (Desarrollo local con Docker/DevContainer, Pruebas/CI en GitHub Actions, Preproducción y Producción en Render.com), variables, secretos y planes de Rollback/Rollforward.
- **[Metodología de CI/CD y Estrategia de Pruebas](Metodologia_CI-CD.md)**: Flujos en GitHub Actions (CI Nivel 1, CI Nivel 2 con Selenium, Releases SemVer con SBOM y CD con imágenes inmutables), criterios de diseño de pruebas del Cap. 4 y auditoría base del fork.
- **[Dossier Técnico de Evidencias — Seguimiento 3](seguimiento_3_evidencias.md)**: Métricas reales de pruebas (570 tests, 82.79% cobertura), ratios de CI/CD, diagrama del pipeline, métricas DORA, incongruencias y lecciones aprendidas (`#21`, `#34`).
- **[Descomposición de Work Items](descomposicion_work_items.md)**: Estructura de descomposición de los 6 Work Items asignados al equipo de 4 integrantes (#177, #178, #188, #213, #200, #202), mapa conjunto `T0`-`T16` y balance de revisiones.
- **[Plan de Acción y Reparto de Mejoras (`T0`-`T16`)](plan_accion_mejoras.md)**: Especificación detallada de tareas técnicas, calendario, dependencias, procedimiento de limpieza del fork y balance de carga del equipo.
- **[Gestión de Bugs e Incidencias](gestion_bugs_e_incidencias.md)**: Procedimiento ágil, ciclo de depuración en 4 fases (Cap. 5) y tabla centralizada de registro de defectos (`BUG-01`–`BUG-04`).
- **[Registro y Toma de Decisiones](toma_de_decisiones.md)**: Marco de gobernanza del equipo con requisito de acuerdo unánime (4 de 4) y tabla viva de decisiones (`DEC-001`–`DEC-007`).

### 2. Diario de Equipo y Actas (`docs/diario_equipo/`)
- **[Acta Fundacional del Equipo](diario_equipo/acta_fundacional.md)**: Documento de constitución del equipo con asignación de perfiles y Work Items.
- **[Acta de Reunión - 09/11/2026](diario_equipo/acta_reunion_2026_11_09.md)**: Acta de la sesión inicial de planificación, CI/CD y reparto documental.
- **[Acta de Reunión - 17/11/2026](diario_equipo/acta_reunion_2026_11_17.md)**: Acta de la sesión de reparto de Work Items y definición de metodología.
- **[Acta de Reunión - 23/11/2026](diario_equipo/acta_reunion_2026_11_23.md)**: Acta de la sesión de revisión en clase y definición del plan unificado (`T0`-`T10`).
- **[Acta de Reunión - 30/11/2026](diario_equipo/acta_reunion_2026_11_30.md)**: Acta de diagnóstico técnico pre-Seguimiento 3 y ampliación del plan (`T11`-`T16`).
- **[Acta de Reunión - 02/12/2026](diario_equipo/acta_reunion_2026_12_02.md)**: Acta de revisión técnica de propuestas (`P1`-`P6`), secuenciación CI/CD y reparto pre-Seguimiento 3.
- **[Acta de Reunión - 07/12/2026](diario_equipo/acta_reunion_2026_12_07.md)**: Acta de reasignaciones, seguimiento técnico y acuerdo de identidad visual del frontend (`#32`).
- **[Acta de Reunión - 10/12/2026](diario_equipo/acta_reunion_2026_12_10.md)**: Acta de cierre del proyecto, repaso final de calidad, organización del vídeo de entrega y de la defensa (`#34`).

### 3. Plantillas Operativas (`docs/plantillas/`)
- **[Plantilla de Decisión Arquitectónica (ADR)](plantillas/plantilla_decision_tecnica_ADR.md)**: Modelo para justificar y documentar decisiones técnicas y de diseño relevantes, incluyendo trazabilidad de asistencia con IA (Cap. 5.5).

### 4. Registros de Decisiones Arquitectónicas (`docs/adrs/`)
- **[ADR-001: Control de Acceso Basado en Roles (RBAC)](adrs/ADR-001-control-acceso-rbac.md)**: Modelo de tres roles (`admin`, `curator`, `user`) sobre `User` (`#188`).
- **[ADR-002: Arquitectura Polimórfica de Datasets para Film-Hub](adrs/ADR-002-arquitectura-polimorfica-datasets.md)**: Herencia *Joined Table* sobre `DataSet` + `FilmDataset` y validador CSV (`#178`).
- **[ADR-003: Artefactos Inmutables Docker Hub -> Render y Módulo Webhook](adrs/ADR-003-artefactos-inmutables-dockerhub-render.md)**: Publicación de imágenes inmutables en Docker Hub, gate completo CI, endpoint `/health` y conservación pasiva de `webhook` (`#25`, `#29`).

---

## Entornos Desplegados y Releases

- **Producción (`main`):** https://film-hub-prod.onrender.com
- **Preproducción / Staging (`trunk`):** https://film-hub-pre.onrender.com
- **Releases oficiales SemVer (SBOM y licencias):** https://github.com/Egc-FilmHub/Film-Hub/releases

---

## Integrantes del Equipo

| Nombre | UVUS | Correo Institucional US | GitHub | Rol Asignado |
| :--- | :---: | :---: | :---: | :--- |
| José Vicente Sánchez Montilla | CGD5709 | jossanmon1@alum.us.es | @CGD5709 | Project Manager (PM) |
| Luis Lucena Prieto | RRH9770 | luilucpri@alum.us.es | @LuisLucena5 | DevOps Lead / Backend |
| Juan Felipe Pardo Carrillo | HHX3170 | juaparpar@alum.us.es | @jfpaardoo | Quality Assurance (QA) / Backend |
| Adrián Muñoz Aradilla | QYQ5444 | adrmunara@alum.us.es | @adriaradillam | Frontend Lead / UI-UX |
