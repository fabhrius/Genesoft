# ADR-003: Abstracción de proveedores LLM

- **Estado:** Accepted
- **Fecha:** 2026-12-05

## Contexto
La plataforma utilizará modelos de lenguaje para ejecutar distintos agentes. Los proveedores, modelos y capacidades pueden cambiar; además, distintos agentes pueden necesitar modelos diferentes. La lógica de los agentes no debe quedar acoplada a una API concreta.

## Alternativas consideradas
1. Integrar cada agente directamente con un proveedor.
2. Utilizar un único proveedor y modelo fijo.
3. Introducir una abstracción propia para integrar varios proveedores y asignar modelos.

## Decisión
Se adopta una capa de abstracción LLM:

- **LLMService** ofrece un contrato normalizado para invocar modelos.
- Adaptadores independientes implementan la integración con cada proveedor.
- **ModelRegistry** mantiene el catálogo de modelos y sus capacidades verificadas.
- **ModelSelector** selecciona modelos compatibles con los requisitos de una ejecución.
- **AgentModelAssignment** permite configurar el modelo asignado a cada agente.
- Los agentes no conocen los proveedores concretos ni sus formatos de API.
- Se podrán configurar modelos alternativos, pero solo se utilizarán si sus capacidades son compatibles.
- Se registrará qué modelo se utilizó en cada ejecución y si se recurrió a una alternativa.

La selección dinámica avanzada queda fuera del MVP. Inicialmente, las asignaciones serán configurables por agente. Ollama será el proveedor inicial, no una dependencia arquitectónica.

## Justificación
La abstracción reduce el acoplamiento, permite incorporar proveedores y modelos sin reescribir agentes y deja abierta la asignación diferenciada por agente.

La compatibilidad técnica de un modelo no garantiza por sí sola calidad suficiente; la evaluación comparativa de calidad y rendimiento podrá desarrollarse posteriormente.

## Consecuencias
- Se requieren contratos normalizados y adaptadores por proveedor.
- El catálogo de capacidades debe basarse en información verificada.
- La configuración de modelos y alternativas añade complejidad operativa.
- La plataforma podrá evolucionar hacia políticas de selección más avanzadas sin cambiar los agentes.
