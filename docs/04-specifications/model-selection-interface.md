# ModelSelector — Diseño e interfaz

**Versión:** 0.1  
**Fecha:** 2026-12-12  
**Estado:** Diseño aprobado  
**Ubicación prevista:** `docs/04-specifications/model-selection-interface.md`

## 1. Propósito

`ModelSelector` resuelve qué modelo LLM debe utilizarse para una invocación concreta de un agente.

Utiliza las asignaciones configuradas, los requisitos del agente y de la tarea, las restricciones de plataforma y la información de `ModelRegistry`. Devuelve una selección explícita, compatible y versionada.

`ModelSelector` no ejecuta peticiones LLM ni autoriza por sí mismo la ejecución de una invocación.

## 2. Responsabilidades

1. Consultar las asignaciones aplicables.
2. Aplicar la precedencia entre ámbitos.
3. Consultar `ModelRegistry` para obtener las definiciones correspondientes.
4. Comprobar las capacidades requeridas.
5. Comprobar límites de contexto, salida, parámetros y modalidades.
6. Comprobar las restricciones de política y recursos conocidas.
7. Resolver los parámetros efectivos de inferencia.
8. Devolver un objeto `ModelSelection` inmutable y versionado.
9. Resolver una alternativa preconfigurada cuando otro componente solicite evaluar un fallback.

No corresponde a `ModelSelector`:

- Ejecutar peticiones al proveedor.
- Comprobar directamente la disponibilidad en tiempo real de un servidor.
- Reservar CPU, memoria u otros recursos.
- Modificar asignaciones.
- Aprobar o activar modelos.
- Elegir qué agente debe ejecutarse.
- Autorizar una nueva invocación.
- Sustituir silenciosamente un modelo no disponible.

## 3. Fuentes de requisitos

Los requisitos de capacidades proceden de dos fuentes:

1. `AgentDefinition`: capacidades mínimas necesarias para el rol.
2. `AgentTask`: requisitos adicionales específicos de la tarea.

`ModelSelector` combina ambos conjuntos y distingue entre:

- **Obligatorios:** su ausencia impide seleccionar el modelo.
- **Opcionales:** su ausencia no impide la selección, pero debe quedar reflejada en el resultado cuando sea relevante.

Ejemplo conceptual:

- Un Arquitecto puede requerir `chat` y `structured_output`.
- Una tarea de análisis de diagramas puede añadir `vision`.
- Una tarea que requiera proponer llamadas a herramientas puede exigir `tool_calling`.

La definición del agente expresa los requisitos generales del rol. La tarea puede añadir requisitos, pero no eliminar requisitos obligatorios establecidos por el agente o por la plataforma.

## 4. Precedencia de asignaciones

La precedencia entre ámbitos es:

1. Tarea.
2. Agente.
3. Plataforma.

Se evalúan primero las asignaciones del ámbito de mayor precedencia que resulten aplicables, respetando siempre las políticas y restricciones de plataforma.

Dentro de un mismo ámbito, las asignaciones se ordenan por `priority`.

### 4.1 Empates

Si dos asignaciones aplicables del mismo ámbito tienen la misma prioridad y no existe una regla de desempate explícita, se considera una ambigüedad de configuración. `ModelSelector` devuelve `AMBIGUOUS_ASSIGNMENT`; no elige arbitrariamente.

### 4.2 Alternativas configuradas

Si el modelo de mayor prioridad no satisface los requisitos técnicos, se evalúa la siguiente asignación configurada, siempre dentro de las reglas de precedencia y prioridad.

Esta evaluación es una resolución determinista de configuración. No es un fallback reactivo ante un fallo de ejecución.

Si ninguna asignación aplicable resulta compatible, la selección falla explícitamente.

## 5. Compatibilidad del modelo

Antes de devolver una selección, `ModelSelector` comprueba las restricciones conocidas.

### 5.1 Capacidades

Todas las capacidades obligatorias deben estar disponibles y contar con el nivel de evidencia requerido por la política. No se presume que una capacidad desconocida esté soportada.

### 5.2 Contexto y salida

- La ventana de contexto debe admitir el contexto previsto por `ContextBuilder`.
- El límite de salida debe permitir la respuesta requerida.
- Deben considerarse las reservas de tokens para instrucciones, mensajes y salida.

`ModelSelector` valida los límites conocidos. `ContextBuilder` es responsable de construir y ajustar el contexto concreto.

### 5.3 Parámetros

Los parámetros configurados deben estar admitidos por el modelo y el proveedor, y respetar sus límites conocidos.

### 5.4 Modalidades y formato

Se comprueba que el modelo admita las modalidades de entrada y salida necesarias, así como el formato de respuesta requerido.

### 5.5 Recursos

Para modelos locales se comprueba la compatibilidad con las restricciones de recursos declaradas por la plataforma. Esta comprobación no reserva recursos ni garantiza disponibilidad física en el instante de ejecución.

La reserva y liberación efectiva corresponden a `ResourceManager`.

### 5.6 Políticas

La selección debe respetar las restricciones de seguridad, uso y configuración de la plataforma.

Si una característica obligatoria es desconocida o no verificable conforme a la política, la selección falla explícitamente en lugar de asumir soporte.

## 6. ModelSelection

`ModelSelector` devuelve un objeto `ModelSelection` inmutable que representa la decisión tomada para una invocación concreta.

Debe incluir, como mínimo:

| Campo | Descripción |
|---|---|
| `selection_id` | Identificador único de la selección. |
| `model_id` | Identificador lógico del modelo. |
| `model_version` | Versión seleccionada. |
| `provider_id` | Proveedor seleccionado. |
| `provider_version` | Versión de la definición del proveedor. |
| `adapter_id` | Adaptador técnico que debe utilizarse. |
| `model_identifier` | Identificador concreto requerido por el proveedor. |
| `assignment_id` | Asignación que originó la selección. |
| `assignment_version` | Versión de la asignación. |
| `assignment_scope` | Ámbito de asignación aplicado. |
| `resolved_parameters` | Parámetros efectivos de inferencia. |
| `required_capabilities` | Capacidades obligatorias y opcionales requeridas. |
| `available_capabilities` | Capacidades registradas y su evidencia. |
| `compatibility_result` | Restricciones comprobadas y resultado. |
| `configuration_version` | Versión de configuración relevante. |
| `selected_at` | Fecha y hora de selección. |
| `correlation_id` | Identificador de trazabilidad. |

La selección debe ser autocontenida en cuanto a las referencias y versiones necesarias para identificar qué se decidió. No debe contener credenciales ni secretos.

## 7. Fijación durante la ejecución

Cada invocación obtiene su propio `ModelSelection`.

Una vez iniciada la invocación:

- El modelo y la versión quedan fijados.
- La configuración efectiva queda fijada.
- Los cambios posteriores de catálogo o asignaciones no alteran la invocación iniciada.
- La selección original se conserva para auditoría y recuperación.

Si una ejecución se reanuda, se intentará conservar la selección original cuando sea técnicamente posible. Si el modelo original ya no está disponible, no se sustituye silenciosamente: se aplica una política explícita de recuperación, con las autorizaciones correspondientes.

## 8. Interfaz pública

Interfaz conceptual:

```python
class ModelSelector:

    def select_model(
        self,
        agent_id,
        task,
        execution_context
    ) -> ModelSelection:
        ...

    def resolve_fallback(
        self,
        previous_selection,
        error,
        execution_context
    ) -> ModelSelection:
        ...
```

`select_model` resuelve la asignación y compatibilidad para una invocación nueva.

`resolve_fallback` evalúa una alternativa previamente configurada para una selección anterior. No ejecuta la petición, no autoriza una nueva invocación y no modifica la selección original.

La autorización y los límites operativos de una nueva invocación siguen bajo control del Orquestador.

## 9. Fallback

El fallback es una recuperación explícita ante determinados errores de ejecución. No debe confundirse con la evaluación de alternativas durante la selección inicial.

### 9.1 Responsabilidades

- `LLMService`: detecta y clasifica el error técnico.
- `AgentManager`: evalúa si corresponde solicitar una alternativa conforme a la política de recuperación.
- `Orchestrator`: autoriza la nueva invocación y comprueba límites operativos.
- `ModelSelector`: resuelve una alternativa preconfigurada y compatible.

`ModelSelector` devuelve una nueva selección. No ejecuta la petición.

### 9.2 Condiciones

- **Errores transitorios:** desconexión, timeout o indisponibilidad temporal pueden permitir fallback según la política.
- **Errores de configuración:** credenciales inválidas, parámetros incompatibles o modelo mal identificado no provocan fallback automático.
- **Errores de capacidad:** solo se admite una alternativa preconfigurada que satisfaga todos los requisitos obligatorios.
- **Errores de seguridad o autorización:** no permiten fallback para eludir restricciones.

La selección original se conserva. Se registra el error original, la decisión de recuperación, la alternativa seleccionada y la autorización correspondiente.

## 10. Disponibilidad operativa

Se mantienen separadas tres responsabilidades:

- `ModelRegistry`: catálogo y estados administrativos.
- `ModelSelector`: asignación y compatibilidad.
- `LLMService`: disponibilidad operativa en tiempo real.

Un modelo puede estar `ACTIVE` en el catálogo mientras el proveedor está temporalmente desconectado.

`ModelSelector` no consulta directamente el estado interno de `LLMService`. La ejecución comprueba la disponibilidad operativa y devuelve un error normalizado cuando no puede atender la petición.

La recuperación se gestiona mediante `AgentManager`, `ModelSelector` y el Orquestador, conforme a la política de fallback.

## 11. Errores normalizados

Códigos iniciales:

| Código | Significado |
|---|---|
| `MODEL_NOT_FOUND` | No existe el modelo solicitado o referenciado. |
| `PROVIDER_NOT_FOUND` | No existe el proveedor requerido. |
| `MODEL_NOT_ACTIVE` | El modelo no está habilitado para nuevas selecciones. |
| `NO_ASSIGNMENT_FOUND` | No existe asignación aplicable. |
| `AMBIGUOUS_ASSIGNMENT` | Hay asignaciones ambiguas con la misma prioridad. |
| `CAPABILITY_NOT_SUPPORTED` | Falta una capacidad obligatoria. |
| `MODEL_INCOMPATIBLE` | El modelo incumple alguna restricción técnica. |
| `INVALID_ASSIGNMENT` | La asignación o sus referencias no son válidas. |
| `MODEL_CONFIGURATION_ERROR` | La configuración del modelo no es válida. |

Cada error incluye un código estable, mensaje genérico, información técnica interna y contexto de trazabilidad. Los detalles sensibles no se exponen al agente ni al usuario.

## 12. Persistencia y auditoría

La información se obtiene mediante los repositorios del catálogo:

- `ProviderRepository`
- `ModelRepository`
- `CapabilityRepository`
- `AgentModelAssignmentRepository`

La persistencia inicial es SQLite a través de la capa desacoplada de persistencia.

Los cambios de asignaciones y definiciones quedan auditados. Las definiciones activas se versionan en lugar de modificarse directamente. Las selecciones históricas conservan referencias a las versiones utilizadas.

No se almacenan credenciales en los repositorios del catálogo.

## 13. Organización interna

| Componente | Responsabilidad |
|---|---|
| `ModelRegistry` | Fachada para consultar y gestionar el catálogo. |
| `ModelSelector` | Resolver el modelo para una invocación. |
| `CompatibilityValidator` | Comprobar capacidades y restricciones. |
| `AssignmentValidator` | Validar asignaciones y referencias. |
| Repositorios | Consultar definiciones y asignaciones versionadas. |

Las responsabilidades se separan sin introducir capas innecesarias. Los validadores pueden comenzar como colaboradores internos y evolucionar a componentes independientes cuando la implementación lo justifique.

## 14. Estrategia de pruebas

### 14.1 Pruebas unitarias

- Precedencia tarea/agente/plataforma.
- Orden de prioridades.
- Empates y ambigüedad.
- Ausencia de asignaciones.
- Referencias y versiones inexistentes.
- Capacidades obligatorias y opcionales.
- Restricciones de contexto, salida, parámetros y modalidades.
- Características desconocidas.
- Políticas y restricciones de recursos declaradas.

### 14.2 Pruebas de fallback

- Errores transitorios que permiten alternativa.
- Errores de configuración que no permiten fallback automático.
- Alternativas inexistentes o incompatibles.
- Errores de seguridad y autorización.
- Conservación de selección original y trazabilidad.
- Ausencia de ejecución o autorización dentro de `ModelSelector`.

### 14.3 Pruebas de integración

- Consultas a repositorios SQLite.
- Versionado de asignaciones y modelos.
- Integración con `ModelRegistry`.
- Resolución de selecciones a partir de configuraciones reales.

Las pruebas unitarias utilizarán dobles y no dependerán de Ollama ni de conexiones externas. Las pruebas reales con proveedores se mantendrán en una suite de integración separada.

## 15. Límites del MVP

- Asignaciones declarativas y versionadas.
- Precedencia determinista por ámbito y prioridad.
- Compatibilidad basada en información registrada y verificable.
- Selección fijada por invocación.
- Fallback únicamente mediante alternativas preconfiguradas y autorizadas.
- Sin selección dinámica basada en métricas de rendimiento o coste en tiempo real.
- Sin modificación autónoma de asignaciones.
- Sin sustitución silenciosa de modelos.
