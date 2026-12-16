# ContextBuilder — Interfaces y contratos públicos

**Proyecto:** Genesoft  
**Versión:** 0.1  
**Fecha:** 2026-12-16  
**Estado:** Borrador generado a partir de decisiones aprobadas; pendiente de revisión.

## 1. Objetivo

Definir la frontera contractual de ContextBuilder y los contratos de colaboración necesarios para implementar el diseño sin acoplarlo a bases de datos, sistemas de archivos, proveedores LLM ni frameworks concretos.

Los nombres y estructuras son una especificación conceptual inicial. Los tipos concretos de Python, convenciones de serialización y mecanismos de transporte se definirán durante la implementación.

## 2. API pública

El modelo de ejecución es asíncrono. `build_context()` acepta y registra una solicitud; no espera a que se complete el procesamiento.

Operaciones públicas:

- `build_context(request) -> ContextBuildAccepted`
- `get_build_status(build_id) -> ContextBuildStatus`
- `get_build_report(build_id) -> ContextBuildReport`
- `get_context(build_id) -> AgentContext`

`get_context()` se incluye como operación de lectura necesaria para completar el flujo asíncrono aprobado: permite a `AgentManager` recuperar el contexto persistido después de recibir la notificación de finalización o comprobar el estado. No habilita modificación del contexto.

### 2.1 build_context

Entrada: `ContextBuildRequest`.

Salida inmediata: `ContextBuildAccepted`, con:
- `build_id`
- `execution_id`
- `status` (inicialmente `REQUESTED`, o referencia a solicitud idempotente existente)
- `accepted_at`
- `correlation_id`

La aceptación confirma que la solicitud quedó registrada, no que el contexto esté construido ni validado.

### 2.2 get_build_status

Devuelve:
- `build_id`
- `execution_id`
- `status`
- `created_at`
- `started_at` (opcional)
- `completed_at` (opcional)
- `failure_category` (opcional)
- `correlation_id`

No devuelve contenido sensible ni modifica el proceso.

### 2.3 get_build_report

Devuelve el informe asociado a la construcción. El acceso se somete a autorización y minimización de datos. El informe no debe contener secretos ni reproducir contenido protegido.

### 2.4 get_context

Solo devuelve un `AgentContext` si:
- la construcción está en `COMPLETED`;
- la validación es `VALID` o `VALID_WITH_WARNINGS`;
- la persistencia del contexto está confirmada;
- el solicitante está autorizado para recuperar ese contexto.

Para otros estados devuelve un resultado de dominio explícito, por ejemplo `CONTEXT_NOT_AVAILABLE`, sin exponer un contexto parcial.

## 3. ContextBuildRequest

Solicitud inmutable con los campos mínimos:

| Campo | Descripción |
|---|---|
| `execution_id` | Identificador de la ejecución a la que pertenece el contexto. |
| `agent_id` | Agente destinatario. |
| `project_id` | Proyecto dentro del cual se ejecuta la tarea. |
| `task_id` | Tarea para la que se construye el contexto. |
| `context_access_policy` | Política de acceso explícita, inmutable y versionada, emitida/autorizada por Orchestrator. |
| `model_selection` | Selección ya realizada, con identificador y versión suficientes para consultar capacidades exactas. |
| `idempotency_key` | Clave estable para reconocer reintentos de la misma solicitud. |
| `correlation_id` | Identificador de correlación distribuida. |

La solicitud debe incluir o referenciar snapshots/versiones exactos de la política y selección de modelo. No debe aceptar un nombre de modelo libre como sustituto de una selección autorizada.

La clave de idempotencia se vincula a una huella de los parámetros relevantes. Reutilizarla con parámetros incompatibles produce `IDEMPOTENCY_KEY_CONFLICT`.

## 4. ContextBuildAccepted y ContextBuildResult

`ContextBuildAccepted` representa la aceptación asíncrona y contiene el identificador de seguimiento.

`ContextBuildResult` es el resultado terminal interno o consultable:
- `build_id`
- `status`
- `context_id` (solo si completado)
- `build_report_id`
- `error` (si aplica)

No debe confundirse la aceptación inmediata con el resultado terminal. No se entrega `agent_context` directamente en la respuesta inicial de `build_context()`.

## 5. AgentContext

Objeto de dominio inmutable:

| Campo | Descripción |
|---|---|
| `context_id` | Identificador único del contexto persistido. |
| `execution_id` | Ejecución a la que pertenece. |
| `agent_id` | Agente destinatario. |
| `task` | Datos de tarea autorizados y versionados. |
| `project_context` | Información de proyecto autorizada. |
| `instructions` | Instrucciones aplicables, con procedencia y autoridad identificables. |
| `decisions` | Decisiones relevantes, diferenciando aprobadas de propuestas. |
| `artifacts` | Artefactos y versiones exactas. |
| `history` | Historial seleccionado y autorizado. |
| `metadata` | Snapshot, procedencia, versiones y metadatos de trazabilidad. |
| `token_budget` | Presupuesto aplicado y consumo calculado. |
| `validation` | Resultado de validación. |

No contiene repositorios, clientes, credenciales ni referencias de acceso directo a infraestructura. Su contenido no puede modificarse después de persistido.

## 6. ContextAccessPolicy

Contrato inmutable de autorización para una ejecución concreta. Incluye:
- identificador y versión de política;
- `execution_id`;
- agente y proyecto a los que aplica;
- tipos de información permitidos;
- alcance de tarea;
- restricciones adicionales y procedencia de autorización.

ContextBuilder aplica la política recibida. No la crea, amplía ni interpreta para conceder permisos. Política ausente, expirada, ambigua o incompatible con la ejecución provoca rechazo/fallo seguro.

## 7. ModelSelection y ModelCapabilities

`ModelSelection` identifica la selección ya efectuada por `ModelSelector`, incluyendo versión/referencia estable.

`ModelCapabilities` procede de `ModelRegistry` y describe los límites pertinentes, incluido el contexto máximo y la familia/modelo/tokenizer aplicable.

ContextBuilder verifica la correspondencia entre selección y capacidades. No selecciona un modelo alternativo ni modifica la selección.

## 8. Contratos internos

### 8.1 SourceResolver y fuentes

Cada fuente implementa un contrato específico:
- `ProjectContextSource`
- `TaskContextSource`
- `ArtifactContextSource`
- `ExecutionHistorySource`
- `DecisionContextSource`

Cada consulta devuelve elementos normalizados, versiones y procedencia. Los fallos se representan explícitamente con categoría, fuente y posibilidad de reintento cuando se conozca. No se confunde fallo con ausencia de resultados.

### 8.2 ContextElement

Campos mínimos:
- `content_id`
- `source_type`
- `source_id`
- `content`
- `priority` (`MANDATORY`, `IMPORTANT`, `OPTIONAL`)
- `relevance`
- `created_at`
- `version`
- `integrity_status`

La prioridad obligatoria debe proceder de reglas/políticas de dominio identificables, no de una inferencia libre del LLM.

### 8.3 TokenCounter

Contrato de conteo de tokens asociado a familia/versión de modelo. Debe identificar la versión del contador/tokenizer utilizada. No depende de `ProviderAdapter`.

### 8.4 ContextRepository

Responsabilidades:
- persistir `AgentContext`, `ContextSnapshot` y `ContextBuildReport`;
- recuperar contexto e informes por identificadores;
- mantener inmutabilidad e integridad;
- aplicar control de acceso;
- ofrecer operaciones idempotentes adecuadas al ciclo de vida.

No construye, prioriza ni valida el contenido del contexto.

### 8.5 ResourceManager

ContextBuilder solicita y libera recursos a través de su contrato. ResourceManager mantiene la autoridad sobre presupuesto global, límites y admisión. ContextBuilder no mantiene contabilidad paralela de recursos globales.

### 8.6 EventPublisher

Publica eventos mediante el patrón Transactional Outbox. ContextBuilder persiste la transición de estado y el registro Outbox en la misma frontera transaccional local que corresponda. La entrega del evento puede ser posterior; los consumidores deben ser idempotentes.

## 9. ContextSnapshot

Incluye:
- `snapshot_id`;
- instante lógico;
- revisiones de fuentes consultadas;
- versiones exactas de artefactos;
- versión de `ContextAccessPolicy`;
- versión de selección/capacidades del modelo;
- referencias a estrategias y tokenizer usados.

Permite verificar consistencia y explicar cómo se construyó el contexto. No promete reproducibilidad absoluta si una dependencia externa o versión necesaria deja de estar disponible.

## 10. ContextBuildReport

Incluye:
- `build_id` y `context_id` cuando corresponda;
- fuentes consultadas y resultado de cada consulta;
- cantidad/identificadores de elementos recuperados;
- elementos descartados y motivos, sin revelar datos protegidos;
- elementos seleccionados;
- presupuesto disponible y consumido;
- tokenizer/estrategia de conteo;
- resultado de validación;
- advertencias y errores estructurados;
- duración por etapa;
- snapshot y versiones relevantes;
- `correlation_id`.

El informe no almacena mensajes completos, secretos ni copias innecesarias de contenido protegido.

## 11. Estados, errores y transiciones

Estados:
`REQUESTED`, `IN_PROGRESS`, `COMPLETED`, `FAILED`, `CANCELLED`, `UNKNOWN`.

Categorías de error:
`SOURCE_ERROR`, `PERMISSION_ERROR`, `RELEVANCE_ERROR`, `BUDGET_ERROR`, `VALIDATION_ERROR`, `INTERNAL_ERROR`.

Códigos de dominio adicionales recomendados:
- `INVALID_BUILD_REQUEST`
- `IDEMPOTENCY_KEY_CONFLICT`
- `EXECUTION_ALREADY_BUILDING`
- `ACCESS_POLICY_MISSING`
- `ACCESS_POLICY_INVALID`
- `MODEL_SELECTION_INVALID`
- `MANDATORY_SOURCE_UNAVAILABLE`
- `MANDATORY_CONTENT_EXCEEDS_BUDGET`
- `CONTEXT_INCONSISTENT`
- `CONTEXT_NOT_AVAILABLE`
- `BUILD_NOT_FOUND`
- `RESOURCE_LIMIT_EXCEEDED`

Los códigos son identificadores estables; los mensajes externos serán genéricos y no expondrán información protegida.

## 12. Eventos

Todos los eventos incluyen como mínimo:
- `event_id`
- `event_type`
- `occurred_at`
- `build_id`
- `execution_id`
- `correlation_id`
- `schema_version`

Eventos:
- `CONTEXT_BUILD_REQUESTED`
- `CONTEXT_BUILD_STARTED`
- `CONTEXT_BUILD_COMPLETED`
- `CONTEXT_BUILD_FAILED`
- `CONTEXT_BUILD_CANCELLED`
- `CONTEXT_BUILD_UNKNOWN`

Los eventos de éxito pueden incluir `context_id` y `build_report_id`; los eventos de fallo, categoría/código seguro. Ningún evento incluye el contenido completo del contexto, secretos ni credenciales.

## 13. Reglas de idempotencia y concurrencia

- Una misma `idempotency_key` y misma huella devuelve la construcción existente.
- Una misma clave con una huella distinta se rechaza.
- No hay dos construcciones simultáneas para el mismo `execution_id`, salvo política explícita.
- Cada construcción mantiene snapshot y recursos propios.
- Cancelar una construcción no cancela otras.
- Los consumidores de eventos registran `event_id` y procesan idempotentemente.

## 14. Reglas de compatibilidad y versionado

Los contratos se versionan independientemente de las implementaciones. Cambios aditivos compatibles pueden conservar versión mayor; cambios semánticos o incompatibles requieren versión nueva conforme a la política de versionado de plataforma. Cada contexto conserva las versiones efectivas de ContextBuilder, contratos, estrategias y token counter.

La retirada de una versión impide nuevas construcciones con ella, pero no elimina automáticamente contextos históricos ni impide su consulta autorizada.

## 15. Ejemplo conceptual de flujo

```python
accepted = context_builder.build_context(request)

# La respuesta inicial solo confirma la aceptación.
status = context_builder.get_build_status(accepted.build_id)

# Tras recibir CONTEXT_BUILD_COMPLETED o comprobar COMPLETED:
report = context_builder.get_build_report(accepted.build_id)
agent_context = context_builder.get_context(accepted.build_id)

# AgentManager entrega el objeto inmutable al agente.
```

Este ejemplo ilustra el contrato, no prescribe sintaxis ni tipos finales de implementación.
