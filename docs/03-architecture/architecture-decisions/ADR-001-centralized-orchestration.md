# ADR-001: Orquestación centralizada y separación Director/Orquestador

- **Estado:** Accepted
- **Fecha:** 2026-12-05

## Contexto
La plataforma coordina agentes especializados. Es necesario distinguir quién razona y planifica de quién conserva la autoridad para ejecutar operaciones, modificar estados y aplicar controles.

## Alternativas consideradas
1. Orquestación distribuida, con comunicación y coordinación directa entre agentes.
2. Orquestación centralizada, con un componente central que coordina invocaciones y controla operaciones.
3. Modelo híbrido, con coordinación distribuida y controles centrales.

## Decisión
Se adopta una arquitectura de **orquestación centralizada**.

- El **Director** es un agente basado en LLM que analiza, razona, planifica y propone decisiones.
- El **Orquestador** es el componente determinista que conserva la autoridad operativa.
- El Director no modifica directamente estados, permisos o aprobaciones, ni ejecuta herramientas por su cuenta.
- El Orquestador valida las propuestas y delega operaciones en servicios especializados.
- Los agentes no se comunican directamente entre sí. Sus invocaciones pasan por el Orquestador y los componentes de gestión de agentes.

## Justificación
Se aprovecha la flexibilidad del LLM sin delegarle controles críticos de seguridad, consistencia y ejecución. La separación facilita la auditoría y la trazabilidad.

## Consecuencias
**Positivas:** autoridad operativa clara, validación uniforme, seguridad y trazabilidad.

**Compromisos:** el Orquestador concentra coordinación y puede convertirse en cuello de botella. Por ello, debe descomponerse internamente en servicios con responsabilidades delimitadas.

La coordinación distribuida o híbrida podrá reconsiderarse si aparecen necesidades reales, manteniendo los controles de autorización y ejecución.
