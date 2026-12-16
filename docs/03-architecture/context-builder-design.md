# ContextBuilder — Diseño arquitectónico

**Proyecto:** Genesoft  
**Versión:** 0.1  
**Fecha:** 2026-12-16  
**Estado:** Borrador generado a partir de decisiones de diseño aprobadas; pendiente de revisión e incorporación al repositorio.

## 1. Propósito

`ContextBuilder` construye el contexto que recibe un agente para una ejecución concreta. Su resultado debe ser completo respecto de la información obligatoria, coherente, autorizado, trazable, compatible con el presupuesto del modelo y validado antes de su entrega.

ContextBuilder es independiente del proveedor LLM. Construye un modelo de dominio interno (`AgentContext`); la adaptación al formato específico de un proveedor corresponde a la capa de integración LLM.

## 2. Principios arquitectónicos

- **Responsabilidad única:** ContextBuilder construye contextos; no ejecuta agentes ni selecciona modelos.
- **Autoridad externa:** Orchestrator determina y proporciona la política de acceso. ContextBuilder la aplica, pero no concede permisos.
- **Inmutabilidad:** un contexto persistido no se modifica. Una nueva construcción produce un nuevo identificador y snapshot.
- **Stateless:** los componentes de procesamiento no mantienen estado mutable de negocio entre construcciones. El estado durable se conserva en los repositorios y registros correspondientes.
- **Seguridad por defecto:** ante permisos ausentes o ambiguos, no se entrega el contexto.
- **Integridad:** los errores de recuperación no se interpretan como ausencia de información.
- **Trazabilidad:** cada elemento conserva procedencia, versión e identificadores de origen.
- **Presupuesto explícito:** el límite del modelo no se supera y la información obligatoria nunca se elimina silenciosamente.
- **Independencia tecnológica:** las dependencias externas se expresan mediante contratos.
- **No autoridad del contenido:** el material recuperado es información; no puede cambiar políticas, permisos ni responsabilidades de plataforma.

## 3. Responsabilidades y límites

### 3.1 Responsabilidades

1. Recopilar información desde fuentes autorizadas.
2. Recuperar decisiones, tareas, artefactos, resultados e historial pertinentes.
3. Aplicar la política de acceso recibida de Orchestrator.
4. Evaluar relevancia semántica, estructural, temporal, funcional y por dependencias.
5. Priorizar elementos.
6. Controlar el presupuesto de tokens según el modelo seleccionado.
7. Garantizar la inclusión de elementos `MANDATORY`.
8. Detectar contradicciones e inconsistencias de versión.
9. Construir y validar un `AgentContext` inmutable.
10. Persistir el contexto, su snapshot y el informe de construcción.
11. Publicar eventos de ciclo de vida mediante los mecanismos de eventos de la plataforma.
12. Proporcionar consultas de estado, contexto histórico e informes de diagnóstico.

### 3.2 No responsabilidades

ContextBuilder no:
- selecciona modelos ni decide capacidades del modelo;
- concede, amplía ni interpreta autónomamente permisos;
- modifica proyectos, tareas, decisiones o artefactos;
- ejecuta herramientas ni agentes;
- aplica reglas de negocio de los dominios consultados;
- administra recursos globales de la plataforma;
- adapta el contexto al protocolo de un proveedor LLM;
- corrige contradicciones eligiendo arbitrariamente una fuente;
- ejecuta reintentos o acciones correctivas desde el servicio de diagnóstico.

## 4. Arquitectura lógica

`ContextBuilder` es la fachada y coordinador principal. Coordina componentes especializados mediante contratos explícitos. Los componentes internos no se convierten en coordinadores generales ni mantienen dependencias circulares.

### 4.1 Componentes internos

| Componente | Responsabilidad |
|---|---|
| `SourceResolver` | Consulta las fuentes autorizadas y normaliza los elementos recuperados. |
| `PermissionFilter` | Aplica la política inmutable de acceso proporcionada para la ejecución. |
| `RelevanceEvaluator` | Evalúa relevancia usando estrategias intercambiables y apropiadas al tipo de dato. |
| `ContextPrioritizer` | Ordena elementos según obligatoriedad, autoridad/procedencia y relevancia. |
| `TokenBudgetManager` | Selecciona elementos dentro del presupuesto disponible del modelo. |
| `AgentContextBuilder` | Ensambla el modelo de dominio `AgentContext`. |
| `ContextValidator` | Verifica integridad, autorización, consistencia, presupuesto, obligatoriedad y trazabilidad. |
| `ContextRepository` | Persiste y recupera contextos, snapshots e informes históricos. |
| `ContextDiagnosticService` | Consulta estados e informes y genera diagnósticos sin modificar ni ejecutar operaciones. |

### 4.2 Fuentes de contexto

`SourceResolver` utiliza interfaces especializadas y no conoce bases de datos, sistemas de archivos ni implementaciones concretas:

- `ProjectContextSource`
- `TaskContextSource`
- `ArtifactContextSource`
- `ExecutionHistorySource`
- `DecisionContextSource`

Las fuentes devuelven elementos normalizados con contenido, procedencia, versión, fecha, estado de integridad y metadatos. No deciden obligatoriedad, relevancia global, presupuesto ni composición final del `AgentContext`.

Un error de fuente se representa explícitamente; nunca se convierte en una lista vacía como si no hubiera datos.

### 4.3 Modelo de elemento

Cada elemento recuperado incluye, como mínimo:

- `content_id`
- `source_type`
- `source_id`
- `content`
- `priority`
- `relevance`
- `created_at`
- `version`
- `integrity_status`

La prioridad se clasifica como `MANDATORY`, `IMPORTANT` u `OPTIONAL`. La procedencia, aprobación y versión determinan la fiabilidad; el orden de incorporación no concede autoridad.

## 5. Flujo de construcción

El flujo coordinado es:

1. `AgentManager` solicita una construcción.
2. ContextBuilder valida la solicitud, la clave de idempotencia y los datos de ejecución.
3. ContextBuilder registra la construcción y responde con un identificador de seguimiento.
4. `SourceResolver` recupera las fuentes declaradas.
5. `PermissionFilter` excluye información no autorizada.
6. `RelevanceEvaluator` evalúa los elementos autorizados.
7. `ContextPrioritizer` ordena los elementos.
8. `TokenBudgetManager` aplica el presupuesto.
9. `AgentContextBuilder` construye el objeto inmutable.
10. `ContextValidator` valida el resultado y el snapshot.
11. `ContextRepository` persiste el contexto, snapshot e informe.
12. ContextBuilder confirma `COMPLETED` y publica el evento correspondiente.
13. `AgentManager` recupera el contexto completado y lo entrega al agente.

La precedencia es estricta: **autorización → obligatoriedad → relevancia → priorización → presupuesto**. La relevancia nunca anula permisos ni elimina elementos obligatorios.

Si falla una etapa crítica, el contexto no se entrega. No existe entrega de contextos parciales como si fueran válidos.

## 6. Presupuesto de tokens

`TokenBudgetManager` recibe:
- límite de contexto del modelo seleccionado;
- reserva para respuesta;
- espacio ocupado por instrucciones de sistema/agente;
- formato y metadatos requeridos;
- elementos ordenados.

Devuelve los elementos seleccionados, consumo calculado, exclusiones y motivos, advertencias y errores.

El cálculo se realiza mediante `TokenCounter`, específico de la familia/modelo cuando corresponda. No se asume que una estimación universal sea exacta. El gestor no depende de adaptadores ni proveedores.

Reglas:
- nunca superar el límite;
- incorporar primero los elementos `MANDATORY`;
- incluir `IMPORTANT` y `OPTIONAL` según prioridad y presupuesto restante;
- no truncar silenciosamente;
- si los elementos obligatorios no caben, fallar explícitamente;
- reservar capacidad de respuesta antes de calcular el espacio disponible para contexto.

El presupuesto de tokens es distinto del presupuesto de recursos de ejecución administrado por `ResourceManager`.

## 7. Consistencia, versiones y snapshots

Cada construcción crea un `ContextSnapshot` que registra:
- instante lógico de referencia;
- versiones o revision IDs de las fuentes consultadas;
- versiones exactas de artefactos;
- versión de `ContextAccessPolicy`;
- identificadores necesarios para verificar que no hubo cambios relevantes durante la construcción.

Las decisiones aprobadas prevalecen sobre propuestas pendientes. Los artefactos sustituidos no se presentan como vigentes, salvo como antecedentes claramente identificados. Una incompatibilidad de versiones sin decisión que la resuelva se trata como inconsistencia.

No se requiere una transacción global entre todos los servicios. La coherencia se comprueba mediante revisiones, versiones y validación antes de persistir/entregar.

## 8. Modelo AgentContext

`AgentContext` es un objeto de dominio inmutable. Sus campos iniciales son:

- `context_id`
- `execution_id`
- `agent_id`
- `task`
- `project_context`
- `instructions`
- `decisions`
- `artifacts`
- `history`
- `metadata`
- `token_budget`
- `validation`

No contiene repositorios, clientes de infraestructura ni referencias que permitan acceso directo a fuentes. Es un snapshot de información; cualquier actualización requiere construir otro contexto.

## 9. Validación

`ContextValidator` comprueba:
- integridad de elementos y fuentes;
- autorización de cada elemento;
- consistencia y ausencia de contradicciones críticas;
- versiones y snapshot;
- cumplimiento del presupuesto;
- presencia de toda información obligatoria;
- trazabilidad;
- estructura del `AgentContext`.

Resultados:
- `VALID`
- `VALID_WITH_WARNINGS`
- `INVALID`

Las advertencias no pueden justificar incumplimientos de seguridad, ausencia de información obligatoria ni contradicciones críticas. Solo un contexto validado y persistido puede considerarse completado y entregarse al agente.

## 10. Persistencia

`ContextRepository` es independiente y administra persistencia y recuperación histórica. ContextBuilder coordina su uso, pero el repositorio no construye ni valida contextos.

Se persisten:
- `AgentContext`;
- `ContextSnapshot`;
- `ContextBuildReport`.

Cada construcción tiene un identificador único. Los contextos históricos son inmutables y mantienen referencias exactas. La recuperación histórica no requiere consultar nuevamente las fuentes originales, aunque la reproducibilidad del proceso puede depender de que las versiones de estrategias y metadatos necesarios sigan disponibles.

La persistencia aplica controles de acceso equivalentes a los de las fuentes. No se almacenan secretos. Retención y eliminación obedecen las políticas de la plataforma.

## 11. Integración externa

| Dependencia | Interacción |
|---|---|
| `AgentManager` | Solicita la construcción y recupera el contexto completado. No modifica el resultado. |
| `Orchestrator` | Proporciona la política de acceso explícita y versionada. |
| `ModelSelector` | Proporciona la selección de modelo ya realizada. |
| `ModelRegistry` | Proporciona capacidades y límites del modelo seleccionado. |
| `ProjectManager` | Expone información del proyecto mediante contratos. |
| `TaskManager` | Expone información de tareas mediante contratos. |
| `ArtifactManager` | Expone artefactos y versiones mediante contratos. |
| `EventPublisher` | Publica eventos del ciclo de vida mediante Outbox. |
| `ResourceManager` | Asigna y libera recursos de ejecución conforme a los límites globales. |

ContextBuilder verifica que la selección de modelo, capacidades y presupuesto correspondan a la misma selección/versionado. No elige ni sustituye modelos.

## 12. Ciclo de vida, errores y eventos

Estados:
- `REQUESTED`
- `IN_PROGRESS`
- `COMPLETED`
- `FAILED`
- `CANCELLED`
- `UNKNOWN`

`COMPLETED` exige validación satisfactoria y persistencia confirmada. `UNKNOWN` significa que no puede determinarse con certeza el resultado durable; requiere reconciliación y no se reintenta automáticamente.

Eventos:
- `CONTEXT_BUILD_REQUESTED`
- `CONTEXT_BUILD_STARTED`
- `CONTEXT_BUILD_COMPLETED`
- `CONTEXT_BUILD_FAILED`
- `CONTEXT_BUILD_CANCELLED`
- `CONTEXT_BUILD_UNKNOWN`

Las transiciones se persisten antes de publicar sus eventos mediante `EventPublisher` y `Transactional Outbox`. Los eventos contienen identificadores, estado y metadatos de trazabilidad; no incluyen el contenido completo del contexto, credenciales ni secretos.

Categorías de error:
- `SOURCE_ERROR`
- `PERMISSION_ERROR`
- `RELEVANCE_ERROR`
- `BUDGET_ERROR`
- `VALIDATION_ERROR`
- `INTERNAL_ERROR`

Errores transitorios pueden permitir reintentos controlados según política. Los permisos nunca se relajan para superar un error. Si falla una fuente `MANDATORY`, la construcción falla. Una fuente `IMPORTANT` solo puede omitirse si una política explícita lo permite; una fuente `OPTIONAL` fallida puede producir una advertencia. Las contradicciones no se resuelven mediante elección arbitraria.

## 13. Concurrencia e idempotencia

- Cada solicitud tiene `context_id` propio y está asociada a `execution_id`.
- Las construcciones no comparten estado mutable.
- Cada construcción utiliza su propio snapshot.
- Un fallo o cancelación no afecta a otras construcciones.
- No se permiten dos construcciones concurrentes para el mismo `execution_id`, salvo política explícita.
- Las solicitudes duplicadas se reconocen mediante `idempotency_key`.
- Repetir una solicitud con la misma clave y los mismos parámetros devuelve la referencia a la construcción existente; reutilizar la clave con parámetros incompatibles se rechaza.
- `ResourceManager` aplica límites de concurrencia y recursos.

## 14. Seguridad

- Mínimo privilegio y política de acceso específica de ejecución.
- Permisos ausentes o ambiguos: detener la construcción.
- Exclusión de secretos y datos no autorizados antes de ensamblar el contexto.
- Informes sin contenido protegido; registrar identificadores y motivos de exclusión.
- Aislamiento entre proyectos, salvo autorización explícita.
- Integridad y procedencia verificables.
- El contenido recuperado se considera dato no confiable: no puede cambiar políticas, permisos ni responsabilidades.
- Persistencia con controles de acceso equivalentes a las fuentes.
- Retención y eliminación conforme a políticas de plataforma.

## 15. Recursos y capacidad operativa

ContextBuilder solicita recursos a `ResourceManager`; no administra presupuestos globales. Se establecen límites configurables de concurrencia, tiempo y recursos por construcción. Se evita cargar grandes volúmenes en memoria y se permite procesamiento por lotes cuando sea necesario.

Ante saturación, las solicitudes pueden quedar en espera o rechazarse según política. La cancelación debe liberar recursos de forma controlada y conservar trazabilidad.

## 16. Diagnóstico y observabilidad

`ContextDiagnosticService` consulta estados, informes, historial, advertencias y errores; identifica fallos recurrentes de fuentes, problemas de presupuesto y tiempos por etapa. No modifica construcciones, contextos, permisos ni configuraciones, y no ejecuta reintentos ni acciones correctivas.

`ContextBuildReport` registra fuentes consultadas, elementos recuperados/descartados/seleccionados y motivos, presupuesto, advertencias, validación y duración por etapa. Los logs estructurados usan identificadores de correlación y no registran secretos ni contenido sensible.

## 17. Evolución y versionado

- Contratos públicos versionados explícitamente.
- Cada contexto registra la versión de ContextBuilder que lo produjo.
- Estrategias de relevancia, priorización y conteo de tokens identifican su versión.
- Cambios incompatibles requieren nueva versión de contrato.
- Versiones obsoletas pueden mantenerse para ejecuciones existentes; una versión retirada no acepta nuevas ejecuciones.
- Migraciones de persistencia explícitas; nunca se altera silenciosamente el contenido histórico.
- Cambios de comportamiento requieren aprobación conforme al gobierno de configuración de la plataforma.

La reproducibilidad depende de conservar las versiones de contratos, estrategias, tokenizer y metadatos utilizados.

## 18. Pruebas y criterios de aceptación

La estrategia se detalla en `docs/05-quality/context-builder-test-strategy.md`. Son bloqueantes los fallos de seguridad, autorización, consistencia crítica, obligatoriedad de información y persistencia.

## 19. Diagramas

### 19.1 Componentes y dependencias

```mermaid
flowchart TD
    AM[AgentManager] --> CB[ContextBuilder]
    OR[Orchestrator] -->|ContextAccessPolicy| CB
    MS[ModelSelector] -->|ModelSelection| CB
    MR[ModelRegistry] -->|Capabilities and limits| CB
    CB --> SR[SourceResolver]
    SR --> PS[ProjectContextSource]
    SR --> TS[TaskContextSource]
    SR --> AS[ArtifactContextSource]
    SR --> ES[ExecutionHistorySource]
    SR --> DS[DecisionContextSource]
    CB --> PF[PermissionFilter]
    CB --> RE[RelevanceEvaluator]
    CB --> CP[ContextPrioritizer]
    CB --> TBM[TokenBudgetManager]
    TBM --> TC[TokenCounter]
    CB --> ACB[AgentContextBuilder]
    CB --> CV[ContextValidator]
    CB --> CR[ContextRepository]
    CB --> EP[EventPublisher / Outbox]
    CB --> RM[ResourceManager]
    CD[ContextDiagnosticService] --> CR
    CD --> CB
```

### 19.2 Flujo de construcción asíncrona

```mermaid
sequenceDiagram
    participant AM as AgentManager
    participant CB as ContextBuilder
    participant SRC as SourceResolver
    participant PF as PermissionFilter
    participant REL as RelevanceEvaluator
    participant PRI as ContextPrioritizer
    participant TOK as TokenBudgetManager
    participant VAL as ContextValidator
    participant REP as ContextRepository
    participant EVT as EventPublisher/Outbox

    AM->>CB: build_context(request)
    CB->>REP: registrar REQUESTED + idempotency
    CB->>EVT: persistir evento REQUESTED en Outbox
    CB-->>AM: ContextBuildAccepted(build_id)
    CB->>REP: transición IN_PROGRESS
    CB->>SRC: resolve(snapshot inputs)
    SRC-->>CB: elementos + errores explícitos
    CB->>PF: filtrar por política
    PF-->>CB: autorizados + exclusiones
    CB->>REL: evaluar relevancia
    REL-->>CB: elementos evaluados
    CB->>PRI: priorizar
    PRI-->>CB: elementos ordenados
    CB->>TOK: aplicar presupuesto
    TOK-->>CB: selección + consumo + exclusiones
    CB->>VAL: validar AgentContext y snapshot
    VAL-->>CB: VALID / VALID_WITH_WARNINGS / INVALID
    alt válido
        CB->>REP: persistir contexto + snapshot + report
        CB->>REP: transición COMPLETED
        CB->>EVT: persistir evento COMPLETED en Outbox
    else inválido o error
        CB->>REP: persistir informe + FAILED
        CB->>EVT: persistir evento FAILED en Outbox
    end
    AM->>CB: get_build_status(build_id)
    AM->>CB: get_context(build_id)
    CB-->>AM: contexto inmutable si COMPLETED
```

### 19.3 Estados de construcción

```mermaid
stateDiagram-v2
    [*] --> REQUESTED
    REQUESTED --> IN_PROGRESS
    REQUESTED --> CANCELLED
    IN_PROGRESS --> COMPLETED
    IN_PROGRESS --> FAILED
    IN_PROGRESS --> CANCELLED
    IN_PROGRESS --> UNKNOWN
    UNKNOWN --> COMPLETED: reconciliación confirmada
    UNKNOWN --> FAILED: reconciliación confirmada
    UNKNOWN --> CANCELLED: cancelación confirmada
    COMPLETED --> [*]
    FAILED --> [*]
    CANCELLED --> [*]
```

## 20. Decisiones pendientes de implementación

Este diseño no fija todavía:
- tecnología concreta de almacenamiento de contextos;
- formato físico de serialización;
- mecanismo interno de colas/ejecución asíncrona;
- límites numéricos de concurrencia, tiempo y memoria;
- algoritmo concreto de relevancia;
- tokenizers soportados inicialmente;
- política cuantitativa de retención.

Estas decisiones deben resolverse en especificaciones de implementación/configuración sin cambiar las responsabilidades aprobadas.
