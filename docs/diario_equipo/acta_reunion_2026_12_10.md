# Acta de Reunión

**Fecha**: 10 de diciembre de 2026  
**Hora**: Sesión de cierre del proyecto, repaso final de calidad y preparación de la entrega y la defensa  

## Asistentes
- José Vicente Sánchez Montilla - josevi585@gmail.com - Project Manager
- Juan Felipe Pardo Carrillo - jfpardo05@gmail.com - Responsable de Calidad (QA)
- Luis Lucena Prieto - luislucena05@gmail.com - Responsable de Despliegue (DevOps) y Desarrollador Backend
- Adrián Muñoz Aradilla - adrmunara@gmail.com - Diseñador UI/UX / Frontend

---

## 1. Orden del Día
- Balance de las entregas integradas en `trunk` y `main` desde la reunión del `07/12/2026`.
- Repaso final de calidad (QA) de todo el proyecto: documentación, registro de bugs, ADRs, cobertura y diseño de pruebas (parametrización, valores límite y particiones equivalentes).
- Organización del vídeo de entrega (máximo 10 minutos, con participación de todos los integrantes) y de la defensa del proyecto.

---

## 2. ¿Qué hemos hecho desde la última reunión?
- Se han integrado en `trunk` las siguientes tareas entre el `07/12/2026` y el `10/12/2026`:
  - **#32** (`49b3f02`): acta de la reunión del `07/12/2026` con reasignaciones y acuerdo de frontend.
  - **#8 (`WI-200`)** (`04bf3d4`): autenticación de doble factor TOTP con QR, códigos de rescate hasheados de un solo uso, *remember me* y desactivación protegida.
  - **#9 (`WI-202`)** (`6ca0352`): gestión y revocación de sesiones activas en servidor con invalidación inmediata de la cookie *remember me* y cadena lineal de Alembic.
  - **#23 (`T9`)** (`be44df0`): alineación de `Metodologia_CI-CD.md` y del índice documental.
  - **#33** (`f635065`): rediseño parcial y branding propio de Film-Hub en el frontend.
  - **#30 (`P5`)** (`a971cd1`): protocolo de *rollback* por tag en Render y *feature flags* ligeras.
  - **#5 (`WI-178-Filters`)** (`e8b4a47`): filtros cinematográficos extensibles y *seeders* TMDB, que completa la épica **#2 (`WI-178`)**.
  - **#21 (`T15`)** (`51451dc`): dossier de evidencias del Seguimiento 3 con 530 pruebas automatizadas, 82.72% de cobertura, ratios de CI/CD, métricas DORA, incongruencias y lecciones aprendidas.
- Se han publicado las releases SemVer `v1.1.0` (`08/12`), `v1.2.0` (`09/12`) y `v1.3.0` (`10/12`, `e61d8b3`) en `main`, todas con SBOM e informe de licencias, que se suman a `v1.0.0` (`05/12`). El estado de `main` y `trunk` y los despliegues en Render PRE y PROD han quedado en verde.
- No quedan issues abiertas del plan `T0`-`T16` ni de las propuestas `P1`-`P6` del acta del `02/12/2026`.

---

## 3. ¿Qué haremos a continuación?

### Repaso final de calidad (QA)
- Se acuerda abrir una última issue de repaso que revise la coherencia de todos los documentos del repositorio, el registro de bugs, los ADRs y las actas, y que refuerce el diseño de pruebas con más parametrización, valores límite y particiones equivalentes (alcanzando **570 pruebas** y **82.79%** de cobertura), sin reducir el umbral del `80%`.
- Al tratarse únicamente de documentación y refuerzo de pruebas sin nueva funcionalidad de producto, la versión de cierre tras integrar esta issue corresponderá según SemVer al parche **`v1.3.1`**.
- Esta acta se incorpora al diario del equipo en esa misma issue, que será revisada antes de la fecha límite de entrega.

### Vídeo de entrega
- Duración máxima de 10 minutos, con participación de todas las personas del equipo.
- Cada integrante mostrará en el vídeo los Work Items de los que es responsable:

| Integrante | Work Items a mostrar en el vídeo |
| :--- | :--- |
| José Vicente Sánchez (`@CGD5709`) | 1 Work Item (`#188`, roles RBAC) y explicación de la dinámica de trabajo del equipo y de todo lo visto para el cierre |
| Adrián Muñoz (`@adriaradillam`) | 1 Work Item (`#213`, insignias embebibles) |
| Juan Felipe Pardo (`@jfpaardoo`) | 2 Work Items (`#178` núcleo de Film-Hub y `#200`, 2FA / TOTP) |
| Luis Lucena (`@LuisLucena5`) | 2 Work Items (`#177`, `fakenodo` y `#202`, sesiones activas) |

- José Vicente explicará en el vídeo la dinámica de trabajo (EGCFlow sin Pull Requests internas, CI/CD, releases SemVer y despliegue continuo en Render) y el cierre del proyecto.
- El enlace al vídeo se entrega en el formulario de inscripción antes del **viernes 11/12/2026 a las 15:00**. A partir de ese momento no se pueden realizar cambios en el repositorio.

### Defensa del proyecto
- Fecha y lugar acordados: **miércoles 16/12/2026 a las 08:40, aula A4.33** (franja de 35 minutos estrictos).
- **Presentación de resultados**: la realizará **Adrián Muñoz** en un máximo de 5 minutos.
- Estructura de la defensa y preparativos acordados:
  - Primeros 5 minutos: cada persona muestra su sistema instalado y funcionando en local o en contenedor (`docker compose -f docker/docker-compose.dev.yml up -d`). Cada integrante lo dejará preparado antes del día de la defensa.
  - Cambio pequeño solicitado por el tutor (10 minutos): se ensayará el flujo completo con rama efímera desde `trunk`, revisión cruzada, integración con `git merge --no-ff`, despliegue en PRE (`trunk`) y promoción a PROD (`main`) con aprobación en el entorno `production`, repartiendo el trabajo entre las cuatro personas.
  - Preguntas individuales y grupales (15 minutos): cada integrante repasará el código de sus Work Items, sus pruebas y las decisiones documentadas (`ADR-001`, `ADR-002` y `ADR-003`).
  - La hoja de evaluación se llevará impresa, rellena y firmada por todos los miembros del equipo.

### Estado de las tareas
| Issue | Título / Alcance | Responsable | Revisor pre-merge | Estado acordado al 10/12 |
| :--- | :--- | :--- | :--- | :--- |
| **#34** | Repaso final de calidad (documentación, bugs, ADRs, cobertura y diseño de pruebas) y acta del 10/12/2026 | `@jfpaardoo` | `@adriaradillam` | En ejecución antes del `11/12` a las 15:00 |

---

## 4. Conclusiones
- El equipo da por cerrado el plan de tareas del proyecto: todos los Work Items (`#177`, `#178`, `#188`, `#200`, `#202`, `#213`), el bloque de CI/CD, los entornos PRE y PROD en Render y las releases `v1.0.0`-`v1.3.0` están integrados y verificados.
- Se acuerda que la presentación de la defensa la realiza Adrián, que el vídeo reparte los Work Items entre los cuatro integrantes (1, 1, 2 y 2) con José Vicente explicando la dinámica y el cierre, y que se congela el repositorio tras la entrega del viernes `11/12/2026` a las 15:00.
- Esta acta (`#34`) se tramita mediante rama efímera `chore/final-qa-review-and-closing-minutes` con revisión pre-merge de `@adriaradillam` conforme a EGCFlow.
