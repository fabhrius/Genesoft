# ADR-006: Persistencia, eventos y Transactional Outbox

- **Estado:** Accepted
- **Fecha:** 2026-12-06

## Contexto
La plataforma debe conservar el estado operativo de proyectos y tareas, registrar su historial y permitir recuperar procesos tras interrupciones. Los cambios de estado pueden generar eventos para notificaciones u otros consumidores. Deben evitarse inconsistencias entre persistir un cambio y publicar su evento.

## Alternativas consideradas
1. Mantener el estado únicamente en memoria.
2. Utilizar Event Sourcing como modelo principal.
3. Mantener entidades con estado actual y un registro persistente de eventos, coordinados mediante transacciones.

## Decisión
- **SQLite** será la persistencia inicial del MVP.
- Se utilizarán repositorios especializados y desacoplados de la tecnología concreta.
- El estado actual se conservará en las entidades persistidas.
- **Project Event Log** mantendrá un historial cronológico y persistente de eventos relevantes.
- No se adoptará Event Sourcing como modelo principal.
- Cuando un cambio de estado deba generar un evento, ambos se persistirán en la misma transacción.
- Se utilizará **Transactional Outbox** cuando corresponda para evitar perder el evento si falla su publicación posterior.
- **EventPublisher** proporcionará un mecanismo común de publicación.
- Los consumidores serán idempotentes y tolerarán entregas repetidas.
- Se asume entrega al menos una vez y procesamiento idempotente; no se promete exactly-once.
- Los fallos tendrán reintentos limitados y backoff. Los fallos persistentes requerirán intervención.
- No se incorporará un broker externo en el MVP.
- El Event Log no tendrá eliminación automática.

## Justificación
Este enfoque combina un modelo de estado sencillo con trazabilidad persistente y publicación fiable, sin introducir la complejidad de Event Sourcing o de mensajería distribuida en el MVP.

## Consecuencias
- Las transacciones deben incluir el registro Outbox cuando proceda.
- Los procesos de publicación y consumo deben contemplar duplicados y reinicios.
- La retención del Event Log y su crecimiento deberán supervisarse.
- La capa de persistencia podrá evolucionar sin modificar la lógica de aplicación.
