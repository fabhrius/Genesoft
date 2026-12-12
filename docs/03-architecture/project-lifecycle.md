# Ciclo de vida del proyecto

**Proyecto:** AI Software Development Team  
**Documento:** Project Lifecycle  
**Versión:** 0.1  
**Fecha:** 2026-12-04  
**Estado:** Borrador para revisión

---

## 1. Propósito

Este documento define el ciclo de vida de los proyectos gestionados por AI Software Development Team. Describe las fases por las que pasa un proyecto, sus estados operativos, las transiciones permitidas, los puntos de aprobación humana y las reglas generales para gestionar errores, pausas, concurrencia y cambios.

El objetivo es establecer un proceso controlado, trazable y recuperable, sin imponer de antemano detalles de implementación que podrán concretarse durante el diseño técnico.

## 2. Principios generales

1. El ciclo de vida está controlado por el Orquestador.
2. El Director analiza la situación del proyecto y propone planes, tareas y acciones; no modifica directamente el estado ni ejecuta operaciones.
3. El Orquestador valida las propuestas y aplica únicamente las operaciones autorizadas.
4. Las fases representan el progreso del proyecto; los estados operativos representan su situación actual. Son dimensiones independientes.
5. Las aprobaciones humanas obligatorias deben quedar registradas y asociadas a la versión concreta del artefacto aprobado.
6. Los cambios sobre artefactos compartidos o aprobados se realizan mediante un proceso controlado de versionado e integración.
7. Las operaciones, decisiones, errores y resultados relevantes deben conservar trazabilidad.

## 3. Fases del ciclo de vida

El MVP contempla seis fases:

| Fase | Descripción |
|---|---|
| `INITIATION` | Registro del proyecto, comprensión inicial del encargo y planificación inicial. |
| `REQUIREMENTS` | Análisis, definición y aprobación de requisitos. |
| `ARCHITECTURE` | Diseño de la solución y aprobación de la arquitectura. |
| `IMPLEMENTATION` | Desarrollo del código y elaboración de los artefactos necesarios. |
| `VALIDATION` | Revisión, pruebas y corrección de defectos. |
| `DELIVERY` | Preparación, presentación y aprobación de la entrega final. |

Las fases expresan el avance global del proyecto. No determinan por sí solas si el proyecto está ejecutándose, esperando una aprobación o bloqueado.

## 4. Estados operativos

Cada proyecto tendrá un estado operativo independiente de su fase:

| Estado | Significado |
|---|---|
| `ACTIVE` | El proyecto puede avanzar y ejecutar tareas autorizadas. |
| `WAITING_APPROVAL` | El avance está pendiente de una aprobación humana obligatoria. |
| `BLOCKED` | No puede continuar una parte necesaria del trabajo por una condición que debe resolverse. |
| `PAUSED` | El usuario ha solicitado detener temporalmente el avance del proyecto. |
| `COMPLETED` | El proyecto ha finalizado correctamente. |
| `CANCELLED` | El proyecto ha sido cancelado. |

`COMPLETED` y `CANCELLED` son estados terminales en el MVP.

Ejemplo: un proyecto puede encontrarse en la fase `ARCHITECTURE` y tener el estado `WAITING_APPROVAL`.

## 5. Transiciones entre fases

Las transiciones se producen cuando se satisfacen las condiciones de salida de cada fase. El Orquestador comprueba esas condiciones y aplica la transición correspondiente.

| Fase de origen | Fase de destino | Condición principal |
|---|---|---|
| `INITIATION` | `REQUIREMENTS` | Proyecto registrado y planificación inicial validada. |
| `REQUIREMENTS` | `ARCHITECTURE` | Requisitos aprobados por el usuario. |
| `ARCHITECTURE` | `IMPLEMENTATION` | Arquitectura aprobada. |
| `IMPLEMENTATION` | `VALIDATION` | Implementación terminada y revisión satisfactoria. |
| `VALIDATION` | `DELIVERY` | Criterios de validación satisfechos. |
| `DELIVERY` | — | Aprobación final del usuario; el proyecto pasa a `COMPLETED`. |

Las transiciones técnicas podrán ejecutarse automáticamente cuando se cumplan sus condiciones. Las aprobaciones humanas obligatorias nunca se presumirán ni se inferirán.

## 6. Rechazos y retornos a fases anteriores

Un rechazo o un resultado de calidad insuficiente puede requerir que el proyecto vuelva a una fase anterior:

- Requisitos rechazados: el trabajo continúa en `REQUIREMENTS`.
- Arquitectura rechazada: el trabajo continúa en `ARCHITECTURE`.
- Defectos detectados por Reviewer: se vuelve a `IMPLEMENTATION`.
- Pruebas fallidas: se vuelve a `IMPLEMENTATION`; después deberán repetirse las validaciones afectadas.
- Cambios relevantes en requisitos o arquitectura ya aprobados: se crea una nueva versión, se evalúa su impacto y se reabren las fases que corresponda.

Los retornos no eliminan el historial. Las aprobaciones anteriores permanecen registradas y asociadas a las versiones concretas que fueron aprobadas.

## 7. Aprobaciones humanas

Se contemplan puntos de aprobación en los siguientes hitos:

- Requisitos.
- Arquitectura.
- Hitos de implementación definidos para el proyecto.
- Validación, cuando el proyecto requiera aceptación del usuario.
- Entrega final.

Cada aprobación o rechazo debe registrar, como mínimo:

- Identidad del usuario que decide.
- Fecha y hora.
- Artefacto y versión sometidos a aprobación.
- Decisión.
- Comentarios, observaciones o motivos, cuando existan.

El proyecto no podrá avanzar más allá de un hito cuando exista una aprobación obligatoria pendiente o rechazada.

El estado operativo podrá ser `WAITING_APPROVAL` mientras se espera una decisión.

## 8. Pausa y reanudación

La pausa es distinta de la cancelación.

Cuando un proyecto pasa a `PAUSED`:

1. No se inician nuevas tareas.
2. Las operaciones en curso terminan o se cancelan de forma controlada, según su naturaleza y el punto seguro al que puedan llegar.
3. Se registra el resultado y el estado de cada tarea afectada.
4. Se conservan los artefactos, las versiones y el historial.

Al reanudar:

1. El Orquestador comprueba el estado y las condiciones del proyecto.
2. El Director analiza el trabajo pendiente y propone un plan de continuación.
3. El Orquestador valida las propuestas y reactiva únicamente las tareas autorizadas.

La reanudación no implica repetir automáticamente todo el trabajo anterior.

## 9. Gestión de errores y recuperación

En el MVP se utilizará una clasificación inicial, que podrá ampliarse cuando la implementación revele nuevos casos:

| Tipo | Ejemplo | Tratamiento general |
|---|---|---|
| Transitorio | Un proveedor LLM no responde temporalmente. | Reintento limitado cuando sea seguro. |
| Ejecución | Un agente no puede completar una tarea. | Registrar el fallo y evaluar reintento o alternativa. |
| Calidad | Una revisión o prueba detecta defectos. | Corregir y repetir las validaciones afectadas. |
| Requiere intervención | No es posible continuar sin una decisión humana. | Bloquear el avance afectado y solicitar intervención. |

Flujo general de recuperación:

1. El componente afectado devuelve un resultado controlado.
2. El Orquestador registra el error y el contexto operativo relevante.
3. Se determina si la operación puede reintentarse de forma segura.
4. Los reintentos se limitan mediante parámetros configurables.
5. Cuando resulte útil, el Director analiza un informe filtrado y propone una recuperación.
6. El Orquestador valida y aplica la propuesta, o mantiene el bloqueo y solicita intervención humana.

No se expondrán indiscriminadamente al Director secretos, credenciales ni trazas técnicas completas. La información proporcionada debe limitarse a lo necesario para el análisis.

Los límites concretos de reintentos, tiempos y ejecuciones se definirán durante el diseño técnico.

## 10. Aislamiento y gestión de cambios

Las tareas que modifican artefactos no deben trabajar directamente sobre la versión compartida o aprobada.

El proceso general será:

1. Crear un espacio de trabajo o versión aislada para la tarea.
2. Realizar los cambios en ese espacio.
3. Revisar y validar los resultados.
4. Integrar de forma controlada los cambios aceptados.
5. Descartar los cambios fallidos o rechazados sin alterar la versión compartida.

Para el código fuente se utilizarán inicialmente ramas Git. Para otros artefactos se empleará el mecanismo de versionado adecuado.

La integración debe detectar conflictos y evitar sobrescrituras silenciosas. Se conservarán las versiones anteriores y las aprobaciones históricas.

Los cambios en artefactos aprobados requieren autorización y un proceso de versionado. Ningún agente puede modificar unilateralmente una versión aprobada.

## 11. Concurrencia y dependencias entre tareas

El sistema podrá ejecutar simultáneamente tareas independientes cuando sea seguro y existan recursos disponibles.

El Director puede proponer paralelismo. Antes de iniciar las tareas, el Orquestador comprueba:

- Dependencias y prerrequisitos.
- Permisos de los agentes.
- Disponibilidad de recursos.
- Posibles conflictos sobre artefactos compartidos.
- Límites de concurrencia configurados.

No se inicia una tarea mientras sus prerrequisitos estén pendientes. Las tareas que modifican los mismos artefactos deben coordinarse mediante aislamiento e integración controlada.

Los límites de concurrencia y recursos serán configurables. La disponibilidad de varios agentes o modelos no implica que todos deban ejecutarse simultáneamente.

## 12. Responsabilidades en el ciclo de vida

| Componente | Responsabilidad |
|---|---|
| Orquestador | Coordinar el proceso, validar propuestas y aplicar operaciones autorizadas. |
| Director | Analizar el estado, planificar, proponer tareas, transiciones y acciones de recuperación. |
| `WorkflowService` | Validar fases, estados y transiciones permitidas. |
| `ProjectService` | Gestionar los datos administrativos del proyecto. |
| `TaskService` | Gestionar tareas, dependencias, asignaciones y resultados. |
| `ApprovalService` | Gestionar aprobaciones, rechazos y su trazabilidad. |
| `ExecutionController` | Controlar ejecuciones, concurrencia, límites, reintentos y cancelaciones. |
| `AgentManager` | Invocar agentes autorizados y proporcionarles el contexto permitido. |
| Repositorio de artefactos | Gestionar versiones, aislamiento e integración de artefactos. |

El Director propone; los servicios y el Orquestador aplican las reglas deterministas correspondientes. Ningún agente puede modificar directamente fases, estados, permisos o aprobaciones.

## 13. Trazabilidad

El sistema conservará un historial suficiente para reconstruir la evolución del proyecto, incluyendo:

- Cambios de fase y estado.
- Tareas creadas, asignadas, iniciadas, finalizadas o canceladas.
- Invocaciones de agentes y sus resultados.
- Propuestas del Director y decisiones del Orquestador.
- Aprobaciones y rechazos.
- Errores, reintentos y acciones de recuperación.
- Versiones de artefactos e integraciones realizadas.

Los registros deberán permitir relacionar cada decisión y resultado con el proyecto, la tarea y las versiones de artefactos correspondientes.

## 14. Aspectos pendientes de concretar

Este documento establece el comportamiento conceptual del ciclo de vida. Los siguientes detalles se definirán durante el diseño y la implementación:

- Modelo de datos exacto para fases, estados y transiciones.
- Catálogo completo de eventos y motivos de bloqueo.
- Valores concretos de límites y políticas de reintento.
- Estrategia técnica de cancelación de operaciones en curso.
- Política detallada de concurrencia y asignación de recursos.
- Mecanismo técnico de versionado para artefactos distintos del código.
- Criterios específicos de salida de cada fase según el tipo de proyecto.

Estos puntos no impiden continuar con el diseño de componentes, siempre que se respeten los principios y comportamientos acordados en este documento.

---

**Fin del documento.**
