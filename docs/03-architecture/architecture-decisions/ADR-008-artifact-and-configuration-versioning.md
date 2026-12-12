# ADR-008: Versionado y aprobación de artefactos y configuraciones

- **Estado:** Accepted
- **Fecha:** 2026-12-06

## Contexto
Los agentes crearán y modificarán requisitos, diseños, código, documentos y configuraciones. Algunos artefactos serán revisados y aprobados como referencias válidas para continuar el proyecto. Es necesario evitar modificaciones accidentales o silenciosas de versiones aprobadas y conservar la relación entre aprobaciones y versiones concretas.

## Alternativas consideradas
1. Permitir que los agentes modifiquen directamente los artefactos compartidos.
2. Mantener copias independientes sin un mecanismo uniforme de integración.
3. Aislar los cambios, versionarlos, revisarlos y aplicar una integración controlada.

## Decisión
Se adopta un modelo de **versionado, aislamiento y aprobación controlada**:

- Los artefactos tendrán identidad y versión. Una versión aprobada no se modificará directamente.
- Los agentes trabajarán en espacios o ramas aisladas.
- Git será el mecanismo principal para versionar código, documentos, requisitos, diseños y configuraciones declarativas YAML/JSON.
- Cada proyecto generado tendrá su propio repositorio Git, independiente del repositorio de la plataforma.
- Los cambios se revisarán y validarán antes de integrarse.
- La rama `main` se mantendrá como referencia estable; inicialmente se utilizarán ramas por tarea modificadora.
- La integración será controlada y deberá detectar conflictos, evitando sobrescrituras silenciosas.
- Los cambios fallidos o rechazados podrán descartarse sin alterar la versión compartida estable.
- Los artefactos podrán utilizar los estados `DRAFT`, `UNDER_REVIEW`, `APPROVED`, `REJECTED` y `DEPRECATED`.
- Las configuraciones conservarán los estados definidos: `DRAFT`, `VALIDATED`, `APPROVED`, `ACTIVE` y `DEPRECATED`.
- Las aprobaciones quedarán asociadas a una versión concreta y registrarán quién aprobó, cuándo, qué artefacto y versión se aprobaron y los comentarios.
- El Director puede evaluar y recomendar cambios, pero no sustituye las aprobaciones humanas obligatorias.
- El Orquestador controla las autorizaciones y las operaciones de integración.
- Las configuraciones activas serán inmutables durante una ejecución. Los cambios se validarán y activarán para nuevas ejecuciones.
- Un cambio sobre un artefacto aprobado generará una nueva versión. Se identificarán los cambios, se analizará su impacto y se determinará si es necesario reabrir fases del ciclo de vida.
- Las aprobaciones históricas se conservarán vinculadas a las versiones que las recibieron.

Los artefactos que no sean adecuados para Git podrán utilizar otro mecanismo de almacenamiento y versionado, manteniendo las mismas garantías de identidad, trazabilidad y protección de versiones aprobadas.

## Justificación
El aislamiento evita que el trabajo en curso afecte a referencias aprobadas. El versionado y la asociación explícita de aprobaciones permiten conocer qué contenido fue aceptado y sobre qué versión se tomaron decisiones.

## Consecuencias
- Se requiere una política clara de ramas, revisión e integración.
- La plataforma debe relacionar versiones de artefactos, tareas, aprobaciones y fases del proyecto.
- Los cambios de requisitos o arquitectura pueden afectar al trabajo posterior y exigir análisis de impacto.
- Se conserva el historial de decisiones y aprobaciones, a costa de gestionar versiones y estados adicionales.
