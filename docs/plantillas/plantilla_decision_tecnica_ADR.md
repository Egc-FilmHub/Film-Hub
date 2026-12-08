# Registro de Decisión Arquitectónica (ADR)

## ADR-[Número]: [Título de la Decisión en Modo Imperativo]

- **Estado**: [Propuesto | Aceptado | Rechazado | Deprecado | Superado por ADR-XXX]
- **Fecha**: DD/MM/AAAA
- **Autor(es)**: [Nombre(s)]
- **Revisor(es)**: [Nombre(s)]
- **Work Item(s) Asociado(s)**: [ej: #178, #200]

---

## 1. Contexto y Descripción del Problema
[Describe el contexto tecnológico, las restricciones del proyecto y la necesidad que motiva tomar esta decisión. ¿Qué problema específico estamos resolviendo?]

---

## 2. Factores de Decisión y Requisitos de Calidad
- Factor 1: [ej: Mantenibilidad y acoplamiento con la plataforma base].
- Factor 2: [ej: Cobertura y hermeticidad en pruebas automatizadas de Pytest].
- Factor 3: [ej: Reproducibilidad de artefactos y seguridad en despliegue].
- Factor 4: [ej: Compatibilidad con los contenedores Docker existentes].

---

## 3. Alternativas Consideradas

### Alternativa 1: [Nombre de la Alternativa 1]
- **Descripción**: [Resumen de la propuesta técnica].
- **Ventajas**:
  - (+) [Ventaja 1]
  - (+) [Ventaja 2]
- **Desventajas**:
  - (-) [Inconveniente 1]
  - (-) [Inconveniente 2]

### Alternativa 2: [Nombre de la Alternativa 2]
- **Descripción**: [Resumen de la propuesta técnica].
- **Ventajas**:
  - (+) [Ventaja 1]
- **Desventajas**:
  - (-) [Inconveniente 1]

---

## 4. Decisión Adoptada
Se adopta la **Alternativa [X]** debido a [justificación técnica objetiva fundamentada en los factores de decisión y en la teoría de la asignatura].

---

## 5. Consecuencias y Efectos Derivados

### Efectos Positivos:
- (+) [Impacto favorable en arquitectura, rendimiento o trazabilidad].

### Efectos Negativos o Deuda Técnica Asumida (Mitigación):
- (-) [Riesgo identificado y plan de mitigación mediante pruebas o documentación].

---

## 6. Referencias y Trazabilidad
- Documentación externa o estándares: [Enlace o referencia bibliográfica]
- Registro de decisiones del equipo: [toma_de_decisiones.md](../toma_de_decisiones.md) (`DEC-XXX`)
- Issue de GitHub vinculada: `#[ID]`

---

## 7. Trazabilidad de Asistencia con Inteligencia Artificial (Cap. 5.5)

> Patrón adaptado del proyecto `mod_exelearning` citado en el Capítulo 5.5 del material oficial de EGC (2026/2027): la IA puede acelerar el análisis de opciones o la redacción inicial, pero la verificación empírica y la decisión final recaen siempre bajo criterio humano.

- **Herramienta y modelo de IA utilizado**: [Ninguno | Nombre de la herramienta / modelo, o N/A si fue 100% manual]
- **Alcance de la asistencia**: [Análisis de alternativas / Redacción de borrador / Revisión documental / N/A]
- **Prompts o alternativas consultadas**: [Resumen conciso de las preguntas o enfoques contrastados]
- **Evidencias y fuentes contrastadas**: [Ficheros del repositorio, workflows de CI/CD, logs o documentación oficial verificada]
- **Verificación técnica realizada por el equipo**: [Comandos ejecutados, pruebas en entorno real, revisión pre-merge]
- **Decisión humana final**: [Estado definitivo (`Aceptado` / `Rechazado`) y responsables de la aprobación]
