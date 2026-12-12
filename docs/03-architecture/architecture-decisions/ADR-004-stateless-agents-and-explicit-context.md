# ADR-004: Agentes stateless y construcción explícita del contexto

- **Estado:** Accepted
- **Fecha:** 2026-12-06

## Contexto
Los agentes necesitan información del proyecto para realizar sus tareas. Mantener memoria persistente individual podría producir estados divergentes, dificultar la trazabilidad y complicar la aplicación de permisos y límites de contexto.

## Alternativas consideradas
1. Agentes con memoria persistente individual.
2. Agentes stateless que reciben el contexto necesario en cada invocación.
3. Modelo mixto con memoria individual sincronizada con el estado del proyecto.

## Decisión
Los agentes serán **stateless**: no conservarán estado persistente entre invocaciones.

- El estado y la memoria del proyecto pertenecen a la plataforma.
- **ContextBuilder** construye explícitamente el contexto de cada ejecución.
- El contexto respeta permisos, relevancia y límites del modelo.
- La información obligatoria no se descarta silenciosamente. Si no cabe en el contexto disponible, se informa para resolver la situación.
- Los agentes no acceden directamente a repositorios, bases de datos ni almacenes para recuperar contexto.
- Se registran referencias y metadatos suficientes para mantener la trazabilidad del contexto utilizado.
- El contexto completo se conserva solo cuando esté justificado y permitido.

## Justificación
La plataforma mantiene una fuente de verdad sobre el proyecto y controla qué información recibe cada agente. Esto mejora reproducibilidad, seguridad, trazabilidad y gestión de límites.

## Consecuencias
- Cada invocación debe recibir un contexto explícito y suficiente.
- ContextBuilder adquiere una responsabilidad importante y debe probarse.
- La plataforma sí conserva memoria e historial del proyecto; se elimina la memoria persistente autónoma de cada agente.
- Puede existir un coste adicional de construcción de contexto en cada ejecución.
