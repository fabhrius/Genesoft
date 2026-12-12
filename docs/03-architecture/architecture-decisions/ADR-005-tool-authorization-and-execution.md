# ADR-005: Autorización y ejecución de herramientas

- **Estado:** Accepted
- **Fecha:** 2026-12-06

## Contexto
Los agentes necesitan solicitar operaciones sobre proyectos y recursos: consultar información, modificar artefactos, ejecutar pruebas o interactuar con servicios. Una solicitud generada por un LLM no debe considerarse autorización suficiente.

## Alternativas consideradas
1. Permitir que cada agente ejecute directamente las herramientas disponibles.
2. Centralizar autorización y ejecución en el Orquestador.
3. Permitir ejecución directa con controles posteriores de auditoría.

## Decisión
Todas las solicitudes de herramientas pasan por el control central:

- **AgentManager** valida la estructura de la solicitud y el cumplimiento del contrato de la herramienta.
- El **Orquestador** realiza la autorización efectiva antes de permitir la operación.
- **ToolManager** centraliza la localización y ejecución de herramientas.
- La autorización considera, según corresponda, agente, operación, proyecto, tarea, fase y recurso afectado.
- Las operaciones de escritura (**WRITE**) no requieren siempre aprobación humana: la política depende de la operación, su riesgo y contexto.
- Cuando una aprobación humana sea obligatoria, ningún agente podrá sustituirla.
- Los contratos de herramientas estarán versionados.
- Se admitirán herramientas síncronas y asíncronas.
- Las herramientas aplicarán además sus propios controles de seguridad y validación.

## Justificación
La separación entre solicitud, autorización y ejecución impide que el modelo amplíe por sí mismo sus permisos. También permite aplicar políticas uniformes y mantener un registro de operaciones.

## Consecuencias
- Se necesita un catálogo de herramientas y políticas de autorización.
- La ejecución debe asociarse a la solicitud, agente, tarea y contexto que la originaron.
- Los controles internos de cada herramienta complementan, pero no sustituyen, la autorización central.

**Principio:** solicitar una operación no equivale a estar autorizado para ejecutarla.
