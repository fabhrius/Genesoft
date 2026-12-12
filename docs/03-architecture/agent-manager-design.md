# AgentManager — Diseño arquitectónico

**Versión:** 0.1  
**Fecha:** 2026-12-10  
**Estado:** Propuesta aprobada como base inicial de diseño

## 1. Propósito

Este documento define el diseño arquitectónico de `AgentManager` dentro de AI Software Development Team. Describe sus responsabilidades, colaboraciones, límites y ciclo de vida de las invocaciones de agentes.

`AgentManager` administra técnicamente las invocaciones de agentes. No planifica el trabajo global del proyecto, no decide las reglas de negocio y no sustituye la autoridad del `Orchestrator`.

## 2. Principios de diseño

- Los agentes son stateless y se concentran en su comportamiento especializado.
- `AgentManager` controla el ciclo de vida completo de cada invocación.
- Toda interacción con modelos LLM y herramientas pasa por capacidades controladas proporcionadas por la plataforma.
- Los agentes no acceden directamente a persistencia, archivos, Git, bases de datos, Docker ni servicios internos.
- Las decisiones y autorizaciones operativas corresponden al `Orchestrator` y a los servicios de aplicación.
- Las configuraciones y versiones efectivas quedan fijadas durante cada invocación.
- Las operaciones externas inciertas no se repiten automáticamente si pueden producir efectos duplicados.
- Los resultados técnicos de una invocación no equivalen a aprobación funcional del trabajo.

## 3. Responsabilidades

### 3.1 Responsabilidades de AgentManager

`AgentManager`:

1. Recibe solicitudes de invocación autorizadas por `Orchestrator`.
2. Obtiene las definiciones e implementaciones de agentes disponibles y compatibles.
3. Comprueba contratos, versiones y capacidades requeridas.
4. Fija la configuración efectiva de la invocación.
5. Solicita a `ContextBuilder` un contexto coherente, suficiente y autorizado.
6. Solicita a `ModelSelector` la selección de un modelo compatible.
7. Crea y administra una instancia exclusiva de `AgentRuntime`.
8. Invoca el agente de forma asíncrona.
9. Gestiona las llamadas al LLM y las solicitudes de herramientas.
10. Aplica límites específicos de invocación y agente.
11. Administra concurrencia, cancelación, timeouts y errores.
12. Valida técnicamente el `AgentResult`.
13. Gestiona operaciones pendientes antes de cerrar la invocación.
14. Registra el estado, las versiones, las referencias de contexto, las interacciones y el resultado.
15. Publica eventos significativos de progreso y finalización.
16. Devuelve el resultado al `Orchestrator`.

### 3.2 Responsabilidades excluidas

`AgentManager` no:

- Planifica tareas ni administra dependencias entre tareas.
- Decide prioridades globales o concurrencia global del proyecto.
- Autoriza operaciones de herramientas.
- Ejecuta directamente herramientas.
- Ejecuta código generado, instalaciones o pruebas en Docker.
- Aplica reglas de negocio propias del proyecto.
- Aprueba requisitos, arquitectura, artefactos o propuestas.
- Decide por sí solo la recuperación global después de un reinicio.
- Construye directamente el contexto ni accede a sus fuentes.

## 4. Agentes y definiciones

### 4.1 Contrato común

Los agentes implementan un contrato común asíncrono:

```python
class Agent(Protocol):
    def get_id(self) -> str: ...
    def get_capabilities(self) -> AgentCapabilities: ...

    async def execute(
        self,
        task: AgentTask,
        context: AgentContext,
        runtime: AgentRuntime,
    ) -> AgentResult: ...
```

El contrato exacto de tipos y métodos se especifica en `agent-manager-interface.md`.

### 4.2 Definición e implementación

Se mantienen separados:

- `AgentDefinition`: describe el rol, instrucciones, capacidades, herramientas permitidas y esquema de salida.
- Implementación de `Agent`: proporciona los mecanismos técnicos para ejecutar el comportamiento definido.

Una implementación genérica puede servir a varias definiciones. No se creará necesariamente una clase Python por cada rol. Las implementaciones especializadas solo se incorporarán cuando exista una necesidad técnica o funcional justificada.

La implementación no debe incorporar condiciones específicas por `agent_id` para distinguir roles cuando esas diferencias pertenecen a `AgentDefinition`.

### 4.3 Registros

`AgentRegistry` mantiene dos registros diferenciados:

- Registro de definiciones y sus versiones.
- Registro de implementaciones y sus versiones.

Cada definición declara explícitamente qué implementaciones y versiones son compatibles. `AgentManager` selecciona una versión permitida y la fija para la invocación. No se sustituye silenciosamente una implementación si la elegida falla.

Las nuevas implementaciones se validan mediante contrato, compatibilidad, capacidades, seguridad, pruebas y configuración compatible, y requieren aprobación humana antes de activarse.

## 5. Configuración efectiva de la invocación

Antes de iniciar el agente, `AgentManager` fija una configuración inmutable que incluye, como mínimo:

- Versión de `AgentDefinition`.
- Versión de implementación.
- Versiones de `AgentTask` y de los contratos de entrada y salida.
- Asignación y versión del modelo LLM.
- Configuración y herramientas permitidas.
- Límites específicos y configuración aplicable.

La asignación de modelo es independiente de `AgentDefinition`. `AgentModelAssignment` determina la asignación; `ModelRegistry` aporta la definición y capacidades del modelo; `ModelSelector` comprueba compatibilidad y selecciona el modelo.

Un cambio de configuración publicado durante una invocación no modifica esa invocación. Los modelos alternativos solo se utilizan si estaban previamente configurados y son compatibles; cualquier fallback queda registrado.

## 6. Construcción del contexto

`AgentManager` solicita el contexto a `ContextBuilder`; no lo construye directamente ni accede a las fuentes de información.

`ContextBuilder` devuelve un `AgentContext` validado e inmutable, coherente con la tarea, el proyecto, los permisos y los límites del modelo. El contexto se asocia a la invocación y se entrega al agente junto con `AgentTask` y `AgentRuntime`.

Si no puede construirse un contexto coherente y suficiente, la invocación se rechaza antes de ejecutar el agente. No se completan datos ausentes mediante suposiciones.

Se conservan referencias y metadatos suficientes para trazabilidad y eventual reconstrucción, conforme a las políticas de retención y protección de datos.

## 7. AgentRuntime

### 7.1 Propósito

`AgentRuntime` es una interfaz de plataforma que ofrece al agente capacidades limitadas para solicitar operaciones durante su ejecución. Es independiente y no obliga a heredar de una clase base.

`AgentManager` crea o proporciona una instancia temporal y exclusiva por invocación.

### 7.2 Operaciones iniciales

- `request_llm(request: LLMRequest) -> LLMResponse`
- `request_tool(request: ToolRequest) -> ToolResult`

No expone persistencia, archivos, bases de datos, estado interno de la invocación, contadores, límites restantes, servicios internos ni acceso directo a herramientas.

### 7.3 Llamadas LLM

El agente puede solicitar varias llamadas LLM según su comportamiento. `AgentManager` controla y contabiliza cada solicitud, aplica límites y valida la respuesta normalizada antes de devolverla.

`LLMService` y sus adaptadores aíslan los detalles de cada proveedor. El agente no conoce endpoints, credenciales ni formatos específicos de proveedores.

En el MVP, `request_llm` devuelve la respuesta completa; el streaming queda como posible evolución.

### 7.4 Solicitudes de herramientas

El flujo es:

1. El agente construye un `ToolRequest`.
2. `AgentManager` valida estructura, contrato, versión, argumentos y límites.
3. `Orchestrator` autoriza o rechaza la operación.
4. Si está autorizada, `ToolManager` la ejecuta.
5. `ToolResult` vuelve a `AgentManager` y se entrega al agente.

`ToolManager` no autoriza. `AgentManager` no puede omitir al `Orchestrator`. Una solicitud rechazada se devuelve mediante un resultado normalizado que el agente puede gestionar.

### 7.5 Identificadores y aislamiento

La plataforma genera `llm_request_id` para cada llamada LLM. `tool_call_id` forma parte de `ToolRequest`, pero `AgentManager` valida su unicidad y asociación. Ambos quedan vinculados a `agent_invocation_id`, `ExecutionContext` y `correlation_id`.

Las solicitudes LLM y de herramientas pueden ser concurrentes si se respetan límites y dependencias. Una operación que dependa del resultado de otra debe esperar a que ese resultado esté disponible.

La instancia de `AgentRuntime` no se comparte entre invocaciones y se invalida al finalizar, cancelar o expirar la invocación.

## 8. Ciclo de vida de una invocación

### 8.1 Preparación y validación

1. `Orchestrator` solicita una invocación autorizada.
2. `AgentManager` recibe `AgentTask` y `ExecutionContext`.
3. Consulta `AgentRegistry` para obtener definiciones e implementaciones compatibles.
4. Comprueba contratos, versiones y capacidades.
5. Fija las versiones y la configuración efectiva.
6. Solicita el contexto a `ContextBuilder`.
7. Selecciona el modelo mediante `ModelSelector`.
8. Prepara los recursos necesarios y `AgentRuntime`.

No se ejecuta el agente hasta que todas las dependencias estén validadas y fijadas. Si falla una comprobación, `AgentManager` rechaza la invocación y comunica el error al `Orchestrator`.

### 8.2 Inicio persistente

Antes de ejecutar el agente:

1. Registra persistentemente el inicio de la invocación y sus referencias/versiones.
2. Publica `AgentInvocationStarted` mediante `EventPublisher`.
3. Crea la instancia exclusiva de `AgentRuntime`.
4. Entrega `AgentTask`, `AgentContext` y `AgentRuntime` al agente.
5. Invoca `Agent.execute()` de forma asíncrona.
6. Activa el control de tiempo, límites, concurrencia y cancelación.

El registro persistente previo a la ejecución evita que una interrupción deje una invocación sin trazabilidad.

### 8.3 Ejecución e interacciones

Durante `Agent.execute`, el agente puede solicitar llamadas LLM y herramientas a través de `AgentRuntime`. `AgentManager` valida, contabiliza y controla cada operación.

Los eventos de progreso se publican para hitos significativos, por ejemplo:

- Invocación iniciada.
- Contexto preparado.
- Llamada LLM iniciada o finalizada.
- Solicitud de herramienta y resultado.
- Corrección de respuesta inválida.
- Finalización, fallo o cancelación.

No se publica cada token LLM. `AgentManager` no depende de la interfaz de usuario.

### 8.4 Finalización y validación

Cuando el agente devuelve `AgentResult`:

1. `AgentManager` impide nuevas solicitudes mediante `AgentRuntime`.
2. Valida estructura, estados, esquemas, versiones, referencias y trazabilidad.
3. Comprueba coherencia con la tarea y la invocación.
4. Si procede, solicita una corrección limitada ante una respuesta inválida.
5. Gestiona las operaciones pendientes.
6. Persiste resultado, errores y metadatos.
7. Publica el evento final.
8. Invalida `AgentRuntime`.
9. Devuelve el resultado validado al `Orchestrator`.

La validación de `AgentManager` es técnica. La evaluación semántica, la viabilidad, las reglas de negocio, los efectos y las aprobaciones corresponden al `Orchestrator` y a los servicios de aplicación.

### 8.5 Operaciones pendientes

La invocación no se considera cerrada mientras existan operaciones pendientes que puedan afectar al sistema.

`AgentManager`:

- Impide nuevas solicitudes del agente.
- Espera la terminación cuando sea seguro.
- Solicita cancelación cuando corresponda y sea posible.
- Comprueba el estado real de las operaciones externas.
- Registra resultados parciales y estados inciertos.
- Cierra la invocación cuando el estado de las operaciones está suficientemente determinado o documentado.

Una solicitud de cancelación no demuestra que la operación haya terminado. Tampoco se asume que un timeout haya detenido un proceso externo.

## 9. Estados, errores y límites

### 9.1 Estados del resultado

`AgentResult.status` utiliza:

- `SUCCESS`
- `FAILED`
- `CANCELLED`
- `TIMEOUT`

Los resultados parciales pueden conservarse en output, artefactos y errores. No se introduce `PARTIAL_SUCCESS`.

### 9.2 Tratamiento

- **Éxito:** devuelve el resultado validado.
- **Fallo:** registra el error, conserva resultados parciales y devuelve `FAILED`.
- **Cancelación:** impide nuevas solicitudes, gestiona operaciones pendientes y devuelve `CANCELLED`.
- **Timeout:** gestiona operaciones pendientes, registra incertidumbres y devuelve `TIMEOUT`.

En todos los casos, el `Orchestrator` recibe la información disponible y decide cómo continuar: reintentar, iniciar una nueva invocación, bloquear la tarea o solicitar intervención humana.

Los errores se normalizan mediante `PlatformError`. `LLMService` gestiona errores del proveedor; `AgentManager`, errores del ciclo de invocación, límites, contratos y resultados; `ContextBuilder`, errores de construcción del contexto; `ToolManager`, errores de ejecución de herramientas; y `Orchestrator`, coordinación y recuperación global.

No se repiten automáticamente operaciones externas potencialmente no idempotentes cuando su resultado sea incierto.

### 9.3 Límites

`AgentManager` aplica límites específicos por invocación/agente, incluyendo:

- Tiempo máximo de invocación.
- Número máximo de llamadas LLM.
- Número máximo de solicitudes de herramientas.
- Número máximo de correcciones ante respuestas inválidas.
- Tamaño máximo de salida.
- Cancelación.

Los límites específicos no pueden superar los límites globales definidos por la plataforma. `Orchestrator` y los componentes de ejecución mantienen los límites globales correspondientes.

## 10. Concurrencia y asincronía

La interfaz de agentes y `AgentManager` es asíncrona (`async`), usando `asyncio` para operaciones de I/O.

`AgentManager` puede administrar varias invocaciones simultáneas, pero:

- El `Orchestrator` y el planificador deciden qué tareas se ejecutan en paralelo.
- `AgentManager` no planifica ni administra dependencias entre tareas.
- Los límites globales y específicos se aplican conjuntamente.
- No se comparte estado mutable entre invocaciones.
- Operaciones concurrentes dentro de una invocación tienen identificadores y trazabilidad propios.
- Código CPU intensivo y ejecución de código generado se delegan a mecanismos especializados.

La cancelación es controlada: se impiden nuevas solicitudes, se intenta cancelar lo pendiente, se verifica el estado externo y se conservan los resultados parciales. No se presupone que la cancelación haya tenido éxito.

Los timeouts son jerárquicos: llamada de proveedor en `LLMService`, invocación en `AgentManager` y ejecución global en `Orchestrator`.

## 11. Persistencia, trazabilidad y recuperación

`AgentManager` no accede directamente a la base de datos. Utiliza interfaces y servicios/repositorios de la plataforma.

Se conserva como mínimo:

- Identificador y estado de la invocación.
- Tarea y agente asociados.
- Versiones de definición e implementación.
- Versiones de contratos y esquemas.
- Modelo y versión utilizados, incluyendo fallback.
- Referencias y metadatos del contexto.
- Llamadas LLM y solicitudes de herramientas.
- Resultado, errores y resultados parciales.
- Fechas e identificadores de trazabilidad.

No es obligatorio almacenar todo el contenido de las interacciones LLM. Su retención queda sujeta a políticas de privacidad, seguridad y diagnóstico.

Los agentes son stateless. `AgentManager` mantiene estado operativo de invocaciones activas y la persistencia conserva información para trazabilidad y recuperación.

### Recuperación tras reinicio

`AgentManager` no reanuda automáticamente invocaciones interrumpidas.

`PlatformLifecycleManager` detecta invocaciones incompletas y operaciones externas potencialmente activas o inciertas. Después, `Orchestrator` decide si corresponde recuperar, iniciar una nueva invocación o solicitar intervención humana. `AgentManager` ejecuta únicamente la acción autorizada.

Reanudar una invocación no equivale a ejecutar el agente desde cero: antes de decidirlo debe existir información suficiente para determinar si la recuperación es segura.

## 12. Relación con otros componentes

| Componente | Colaboración con AgentManager |
|---|---|
| Orchestrator | Autoriza y solicita invocaciones; recibe resultados; decide recuperación y continuación. |
| AgentRegistry | Proporciona definiciones e implementaciones versionadas. |
| ContextBuilder | Construye y valida `AgentContext`. |
| ModelSelector | Selecciona un modelo compatible según asignación y capacidades. |
| LLMService | Ejecuta solicitudes LLM mediante adaptadores de proveedor. |
| ToolManager | Ejecuta herramientas previamente autorizadas por Orchestrator. |
| EventPublisher | Publica eventos de progreso y finalización. |
| PlatformLifecycleManager | Detecta invocaciones incompletas durante el arranque y coordina recuperación. |
| ExecutionController | Ejecuta código, instalaciones y pruebas en entornos aislados; no administra invocaciones LLM del agente. |

## 13. Separación respecto a ExecutionController

`AgentManager` controla la ejecución del razonamiento del agente y sus interacciones con LLM y herramientas.

`ExecutionController` controla la ejecución de código generado, instalaciones, procesos y pruebas en Docker.

Cuando un agente necesita ejecutar código, lo solicita como herramienta. El `Orchestrator` coordina y autoriza; `ExecutionController` realiza la ejecución. No se mezclan el ciclo de razonamiento del agente y la ejecución de código.

## 14. Pruebas

La validación de `AgentManager` debe incluir, como mínimo:

- Cumplimiento del contrato común de `Agent`.
- Compatibilidad entre definiciones, implementaciones y versiones.
- Fijación inmutable de configuración.
- Construcción y rechazo de contextos inválidos.
- Límites de llamadas LLM, herramientas, tiempo y correcciones.
- Autorización obligatoria de herramientas por `Orchestrator`.
- Aislamiento de `AgentRuntime` entre invocaciones.
- Concurrencia y cancelación.
- Timeouts y operaciones externas inciertas.
- Validación de resultados y conservación de resultados parciales.
- Persistencia previa al inicio y trazabilidad.
- Recuperación después de reinicios sin reanudación automática.
- Pruebas con dobles para no depender de Ollama, proveedores reales o Docker en pruebas unitarias.

## 15. Decisiones pendientes de implementación

Se concretarán durante la implementación, sin alterar las responsabilidades acordadas:

- Valores iniciales de límites y timeouts.
- Catálogos y esquemas concretos de capacidades.
- Detalles de persistencia y repositorios.
- Política de retención de contenido de interacciones LLM.
- Estrategia concreta para comprobar operaciones externas inciertas.
- Catálogo de eventos y payloads.
- Mecanismo técnico de invalidación de `AgentRuntime`.

## 16. Resumen

`AgentManager` es el administrador técnico de las invocaciones de agentes. Mantiene separados el comportamiento especializado del agente y los mecanismos de plataforma, controla todas las interacciones LLM y de herramientas mediante `AgentRuntime`, fija versiones y configuración, aplica límites, valida resultados y conserva trazabilidad.

El `Orchestrator` conserva la autoridad operativa y funcional: autoriza invocaciones y herramientas, coordina el flujo global y decide cómo continuar ante resultados, fallos o recuperación.
