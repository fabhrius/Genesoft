# AgentManager — Contrato e interfaz

**Versión:** 0.1  
**Fecha:** 2026-12-10  
**Estado:** Propuesta aprobada como base inicial de especificación

## 1. Propósito

Este documento especifica los contratos e interfaces principales relacionados con `AgentManager`, los agentes y `AgentRuntime`.

Los tipos son conceptuales y se expresan en Python para hacer explícitos los contratos. Los detalles de implementación, persistencia y mecanismos internos podrán concretarse durante el desarrollo sin alterar las responsabilidades y garantías aquí definidas.

## 2. Contrato común de Agent

Los agentes implementan un contrato asíncrono común:

```python
from typing import Protocol

class Agent(Protocol):
    def get_id(self) -> str:
        ...

    def get_capabilities(self) -> AgentCapabilities:
        ...

    async def execute(
        self,
        task: AgentTask,
        context: AgentContext,
        runtime: AgentRuntime,
    ) -> AgentResult:
        ...
```

### Reglas

- `get_id()` identifica la implementación.
- `get_capabilities()` declara capacidades técnicas de la implementación.
- `execute()` realiza el trabajo especializado descrito por `AgentTask`, usando el contexto recibido y las capacidades de `AgentRuntime`.
- La ejecución es asíncrona.
- Los agentes son stateless: no conservan estado operativo compartido entre invocaciones.
- El agente no conoce proveedores LLM, persistencia, bases de datos, sistema de archivos ni servicios internos.
- El agente no ejecuta herramientas directamente.
- El agente devuelve `AgentResult`; no cambia estados globales ni aprueba artefactos.

## 3. AgentManager

La interfaz pública de aplicación de `AgentManager` debe ser explícita y tipada. No se propone un método genérico que permita ejecutar comandos arbitrarios.

Una forma conceptual del contrato es:

```python
class AgentManager(Protocol):
    async def invoke(
        self,
        task: AgentTask,
        execution_context: ExecutionContext,
    ) -> AgentResult:
        ...

    async def cancel_invocation(
        self,
        agent_invocation_id: str,
        reason: str | None = None,
    ) -> InvocationCancellationResult:
        ...

    async def get_invocation_status(
        self,
        agent_invocation_id: str,
    ) -> AgentInvocationStatus:
        ...
```

Los métodos de consulta y cancelación representan operaciones de aplicación. Su exposición concreta a otros componentes se ajustará a los casos de uso de la plataforma.

### Reglas de `invoke`

- Solo acepta solicitudes autorizadas por `Orchestrator`.
- Comprueba definiciones, implementaciones, capacidades y contratos.
- Fija la configuración efectiva antes de ejecutar.
- Solicita contexto validado a `ContextBuilder`.
- Selecciona modelo mediante `ModelSelector`.
- Registra persistentemente el inicio antes de ejecutar el agente.
- Controla toda interacción con `AgentRuntime`.
- Devuelve un resultado validado técnicamente.
- No interpreta la devolución como aprobación funcional.

### Reglas de cancelación

- Impide nuevas solicitudes del agente.
- Intenta cancelar operaciones pendientes cuando sea posible.
- Comprueba el estado real de las operaciones externas.
- Conserva resultados parciales y estados inciertos.
- No informa terminación efectiva hasta contar con evidencia suficiente.
- Devuelve al solicitante el estado de cancelación y cualquier incertidumbre relevante.

## 4. AgentRuntime

`AgentRuntime` es una interfaz de plataforma temporal y exclusiva de cada invocación. `AgentManager` proporciona su implementación.

```python
class AgentRuntime(Protocol):
    async def request_llm(
        self,
        request: LLMRequest,
    ) -> LLMResponse:
        ...

    async def request_tool(
        self,
        request: ToolRequest,
    ) -> ToolResult:
        ...
```

### Garantías

- Solo ofrece las dos capacidades iniciales descritas.
- No expone estado interno, contadores, límites restantes ni servicios internos.
- No permite acceso directo a herramientas: las solicitudes pasan por `AgentManager` y la autorización de `Orchestrator`.
- Usa la configuración efectiva fijada para la invocación.
- La instancia no se comparte entre invocaciones.
- Se invalida al finalizar, cancelar o expirar la invocación.
- Las llamadas se contabilizan y quedan asociadas a la invocación y su contexto de trazabilidad.

### Errores

Los errores esperados se comunican mediante contratos controlados y `PlatformError` cuando corresponda. Las excepciones inesperadas se capturan en `AgentManager` y se normalizan.

`request_tool` devuelve `ToolResult`, incluso cuando la solicitud es rechazada. `request_llm` devuelve una respuesta normalizada o comunica un error mediante el mecanismo controlado de la plataforma.

## 5. Contrato LLMRequest

`LLMRequest` representa una solicitud normalizada e independiente del proveedor.

Debe contener la información necesaria para realizar la petición, por ejemplo:

- Mensajes o contenido de entrada.
- Parámetros permitidos de generación.
- Formato o esquema de respuesta requerido.
- Metadatos de la solicitud que no permitan alterar la identidad ni la trazabilidad de plataforma.

El contrato concreto debe ser validable y versionado. No debe aceptar campos arbitrarios que permitan modificar permisos, identidad o contexto de ejecución.

El identificador `llm_request_id` lo genera la plataforma, no el agente.

## 6. Contrato LLMResponse

`LLMResponse` es la respuesta normalizada que recibe el agente, independiente del proveedor.

Debe incluir como mínimo:

- Contenido generado.
- Formato.
- Identificador de solicitud generado por la plataforma.
- Información de finalización.
- Metadatos técnicos relevantes y permitidos.

La respuesta completa se devuelve en el MVP; no se requiere streaming. `AgentManager` valida la respuesta antes de entregarla al agente.

Los detalles propios de un proveedor no forman parte del contrato público del agente.

## 7. Contratos de herramientas

Se reutilizan los contratos definidos en `agent-contracts.md`.

### 7.1 ToolRequest

Campos:

- `tool_call_id: str`
- `tool_name: str`
- `arguments: Mapping[str, object]`
- `contract_version: str`

Reglas:

- Todos los campos están presentes; identificadores, nombre y versión no pueden estar vacíos.
- `arguments` puede estar vacío, pero debe respetar el esquema exacto de la versión.
- No se admiten argumentos adicionales salvo extensibilidad declarada.
- Los argumentos son datos no confiables; no pueden alterar identidad, permisos ni `ExecutionContext`.
- `AgentManager` valida estructura, tipos, versión, restricciones y unicidad del identificador.
- La autorización corresponde a `Orchestrator`.
- La ejecución corresponde a `ToolManager`.

### 7.2 ToolResult

Campos:

- `tool_call_id`
- `status`
- `output`
- `error`
- `operation_id`

Estados:

- `PENDING`
- `RUNNING`
- `SUCCESS`
- `FAILED`
- `CANCELLED`
- `TIMEOUT`

Reglas:

- El resultado corresponde a la solicitud original.
- `FAILED` y `TIMEOUT` requieren error.
- `CANCELLED` puede conservar output parcial.
- Operaciones asíncronas usan `operation_id`.
- Un timeout no demuestra que la operación externa haya terminado.
- La evolución posterior de una operación se registra mediante su identificador, sin modificar retroactivamente un resultado histórico.

## 8. Contratos de entrada y contexto

### 8.1 AgentTask

Se reutiliza el contrato aprobado en `agent-contracts.md`:

- `task_id: str`
- `agent_id: str`
- `description: str`
- `expected_output: str`
- `artifact_refs: tuple[str, ...]`
- `constraints: tuple[str, ...]`
- `contract_version: str`

`AgentManager` comprueba que la definición y la implementación seleccionadas sean compatibles con el agente y los contratos requeridos por la tarea.

### 8.2 AgentContext

Estructura conceptual:

```python
@dataclass(frozen=True)
class AgentContext:
    instructions: AgentInstructions
    task_data: TaskContextData
    project_data: ProjectContextData
    references: tuple[ContextReference, ...]
```

El contexto lo construye `ContextBuilder`, no `AgentManager` ni el agente. Es inmutable, autorizado, coherente y suficiente para la tarea. No concede permisos.

`AgentManager` asocia el contexto a la invocación y lo entrega al agente sin modificarlo.

### 8.3 ExecutionContext

Se reutiliza el contrato aprobado en `agent-contracts.md`. Incluye `correlation_id` obligatorio y los identificadores causales/de proyecto/tarea/ejecución/invocación/herramienta aplicables.

`AgentManager` propaga la trazabilidad. No inventa ni reescribe identificadores de origen. La plataforma vincula cada `llm_request_id` y `tool_call_id` con la invocación y el `ExecutionContext`.

## 9. Contrato AgentResult

Se reutiliza la estructura aprobada:

```python
@dataclass(frozen=True)
class AgentResult:
    status: AgentExecutionStatus
    output: AgentOutput | None
    artifacts: tuple[ArtifactReference, ...]
    proposals: tuple[AgentProposal, ...]
    requests_for_user: tuple[UserRequest, ...]
    errors: tuple[PlatformError, ...]
```

Estados:

- `SUCCESS`
- `FAILED`
- `CANCELLED`
- `TIMEOUT`

### Validación por AgentManager

`AgentManager` valida técnicamente:

- Estructura del resultado y campos obligatorios.
- Estado y coherencia de output/errors.
- Formato, esquema y versión de `AgentOutput`.
- Estructura y versiones de propuestas.
- Referencias y versiones de artefactos.
- Identificadores y relaciones con tarea e invocación.
- Ausencia de contradicciones entre elementos del resultado.
- Que todos los elementos correspondan a la misma invocación.

Puede solicitar una corrección limitada si el resultado incumple el contrato. Los esquemas y límites aplicables quedan fijados al inicio de la invocación.

La validación técnica no aprueba propuestas ni artefactos, no integra cambios y no determina por sí sola la calidad funcional. Esas decisiones corresponden a los servicios responsables y al `Orchestrator`.

## 10. Contrato de estado de invocación

El estado operativo persistido debe permitir distinguir, como mínimo:

- Invocación aceptada/preparándose.
- Invocación en ejecución.
- Finalización satisfactoria.
- Fallo.
- Cancelación solicitada y cancelación confirmada, cuando se puedan distinguir.
- Timeout.
- Estado incierto cuando no pueda determinarse la terminación de una operación externa.

Los nombres definitivos de los estados internos se concretarán durante la implementación. No deben confundirse con `AgentResult.status`, que describe el resultado de la invocación.

`AgentInvocationStatus` debe exponer al menos el identificador, tarea/agente asociados, estado, fechas relevantes y referencias de errores o resultados disponibles, sin exponer secretos ni datos internos innecesarios.

## 11. Límites y concurrencia

`AgentManager` aplica límites configurables por invocación/agente:

- Tiempo máximo.
- Número máximo de llamadas LLM.
- Número máximo de solicitudes de herramientas.
- Número máximo de correcciones.
- Tamaño máximo de salida.

Los límites específicos no superan los límites globales de plataforma.

Las invocaciones son asíncronas. Varias invocaciones pueden coexistir, siempre bajo los límites globales y específicos. El planificador y `Orchestrator` deciden qué tareas se ejecutan en paralelo; `AgentManager` no administra dependencias entre tareas.

Las llamadas LLM y herramientas dentro de una invocación pueden ejecutarse concurrentemente cuando no dependan entre sí y los límites lo permitan.

## 12. Eventos

`AgentManager` publica mediante `EventPublisher` eventos significativos, por ejemplo:

- `AgentInvocationStarted`
- `AgentContextPrepared`
- `AgentLLMRequestStarted`
- `AgentLLMRequestCompleted`
- `AgentToolRequestSubmitted`
- `AgentToolRequestCompleted`
- `AgentOutputCorrectionRequested`
- `AgentInvocationCompleted`
- `AgentInvocationFailed`
- `AgentInvocationCancelled`
- `AgentInvocationTimedOut`

El catálogo y payloads definitivos se concretarán durante la implementación.

Los eventos no otorgan autoridad ni invocan directamente otros agentes. No se publica cada token generado.

## 13. Persistencia y recuperación

`AgentManager` no accede directamente a la base de datos. Usa interfaces/repositorios de la plataforma.

Se conserva información suficiente para trazabilidad y recuperación: identificadores, versiones efectivas, referencias de contexto, llamadas LLM, solicitudes de herramientas, resultados, errores y fechas.

El registro de inicio debe persistirse antes de ejecutar `Agent.execute()`.

Después de un reinicio, `AgentManager` no reanuda automáticamente invocaciones. `PlatformLifecycleManager` detecta invocaciones incompletas y operaciones externas; `Orchestrator` decide la acción segura. `AgentManager` ejecuta únicamente la decisión autorizada.

No se repiten automáticamente operaciones externas potencialmente no idempotentes cuyo resultado sea incierto.

## 14. Separación de responsabilidades

| Responsabilidad | Componente |
|---|---|
| Autorizar invocación y solicitudes de herramientas | Orchestrator / servicios de autorización |
| Administrar ciclo de invocación del agente | AgentManager |
| Construir y validar contexto | ContextBuilder |
| Resolver definición e implementación | AgentRegistry |
| Seleccionar modelo compatible | ModelSelector |
| Ejecutar llamadas LLM | LLMService y adaptadores |
| Ejecutar herramientas autorizadas | ToolManager |
| Publicar eventos | EventPublisher |
| Ejecutar código generado y pruebas Docker | ExecutionController |
| Detectar interrupciones y coordinar recuperación global | PlatformLifecycleManager / Orchestrator |

## 15. Pruebas de contrato e integración

Como mínimo, se deben verificar:

- Implementaciones conformes al protocolo `Agent`.
- Aislamiento de instancias y estado entre invocaciones.
- Uso de distintas `AgentDefinition` con una implementación genérica.
- Compatibilidad y fijación de versiones.
- Contexto inmutable y validado.
- `AgentRuntime` temporal, aislado e invalidado al cerrar.
- Límites de llamadas, tiempo, herramientas, correcciones y salida.
- Autorización obligatoria de cada herramienta.
- Validación de `AgentResult`.
- Operaciones concurrentes, cancelación y timeout.
- Persistencia del inicio antes de ejecutar el agente.
- Tratamiento de operaciones externas inciertas.
- Recuperación después de reinicio sin reanudación automática.
- Uso de dobles/fakes para aislar las pruebas unitarias de proveedores LLM, Ollama y Docker.

## 16. Relación con otras especificaciones

Este documento complementa, y no sustituye:

- `agent-contracts.md`
- `orchestrator-design.md`
- `orchestrator-interface.md`
- `components.md`
- ADR-001 a ADR-008

Si se detecta una contradicción, debe revisarse explícitamente la decisión o especificación correspondiente; no se debe introducir una sustitución silenciosa de contratos.
