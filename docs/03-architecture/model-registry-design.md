# ModelRegistry — Diseño

**Versión:** 0.1  
**Fecha:** 2026-12-12  
**Estado:** Diseño aprobado  
**Ubicación prevista:** `docs/03-architecture/model-registry-design.md`

## 1. Propósito

`ModelRegistry` mantiene el catálogo versionado de proveedores, modelos LLM y capacidades técnicas que la plataforma puede utilizar. Proporciona información declarativa y consultable a `ModelSelector`, sin ejecutar peticiones de inferencia ni decidir qué modelo debe utilizar un agente.

El catálogo describe las capacidades y características conocidas de los modelos. No constituye una garantía de disponibilidad operativa en tiempo real.

## 2. Principios de diseño

- Independencia respecto de proveedores concretos.
- Identificadores lógicos estables para los modelos.
- Versionado explícito de definiciones y configuraciones.
- Separación entre proveedor, modelo, capacidad y asignación.
- Diferenciación entre capacidades declaradas, verificadas y estimadas.
- Ausencia de secretos y credenciales en las definiciones del catálogo.
- Persistencia desacoplada mediante repositorios.
- Trazabilidad y auditoría de los cambios administrativos.
- No modificar una definición activa: los cambios relevantes generan una nueva versión.

## 3. Responsabilidades

`ModelRegistry` es la fachada del catálogo y sus responsabilidades son:

1. Registrar definiciones de proveedores y modelos.
2. Mantener sus versiones e información descriptiva.
3. Registrar capacidades técnicas y características conocidas.
4. Mantener el estado administrativo y el ciclo de vida de las definiciones.
5. Consultar proveedores, modelos y capacidades.
6. Proporcionar información fiable a `ModelSelector`.
7. Facilitar la validación de referencias y compatibilidades declarativas.
8. Mantener trazabilidad de altas y cambios.

No es responsabilidad de `ModelRegistry`:

- Seleccionar el modelo para una invocación.
- Ejecutar peticiones a proveedores.
- Construir prompts o contextos.
- Gestionar disponibilidad operativa en tiempo real.
- Resolver fallback.
- Gestionar límites de consumo durante una llamada.
- Almacenar credenciales, claves API o secretos.

La disponibilidad operativa se comprueba en `LLMService`. La selección corresponde a `ModelSelector`.

## 4. Modelo conceptual

El catálogo contiene cuatro conceptos principales:

- `ProviderDefinition`: describe un proveedor y su integración.
- `ModelDefinition`: describe un modelo concreto ofrecido por un proveedor.
- `CapabilityDefinition`: define una capacidad técnica reconocida por la plataforma.
- `AgentModelAssignment`: relaciona un agente, tarea o ámbito de plataforma con un modelo y una configuración.

Las asignaciones se mantienen separadas de las definiciones de agentes y de modelos. Esto permite cambiar la asignación sin alterar la identidad ni la definición del agente.

## 5. ProviderDefinition

Representa una integración con un proveedor LLM.

Atributos principales:

| Atributo | Descripción |
|---|---|
| `provider_id` | Identificador estable del proveedor dentro de la plataforma. |
| `version` | Versión de la definición de integración. |
| `name` | Nombre descriptivo. |
| `provider_type` | Tipo de integración: API compatible con OpenAI, API nativa, servidor local, etc. |
| `adapter_id` | Identificador del adaptador técnico que implementa la integración. |
| `configuration_schema` | Esquema de la configuración necesaria para conectarse. |
| `supported_features` | Funciones generales que ofrece la integración. |
| `status` | Estado del ciclo de vida de la definición. |

Ejemplo ilustrativo:

```yaml
provider_id: ollama
version: "1.0"
name: Ollama
provider_type: openai_compatible
adapter_id: openai_compatible_adapter

supported_features:
  - chat_completions
  - tool_calling
  - structured_output

status: ACTIVE
```

El ejemplo no implica que todas las versiones de Ollama o todos los modelos soporten necesariamente cada función declarada.

Las direcciones de conexión, credenciales y claves no se almacenan en `ProviderDefinition`. Se gestionan mediante configuración protegida y `SecretManager`.

## 6. ModelDefinition

Representa un modelo concreto disponible a través de un proveedor.

Atributos principales:

| Atributo | Descripción |
|---|---|
| `model_id` | Identificador lógico estable de la plataforma. |
| `version` | Versión o revisión identificable de la definición/modelo. |
| `name` | Nombre descriptivo. |
| `provider_id` | Proveedor que ofrece el modelo. |
| `provider_version` | Versión de la definición del proveedor requerida. |
| `model_identifier` | Identificador concreto que necesita el proveedor. |
| `capabilities` | Capacidades declaradas del modelo. |
| `context_window` | Ventana máxima de contexto conocida. |
| `output_limit` | Límite máximo de salida conocido. |
| `supported_parameters` | Parámetros de inferencia admitidos y sus restricciones. |
| `technical_characteristics` | Otras características técnicas conocidas. |
| `status` | Estado del ciclo de vida de la definición. |

La distinción entre `model_id` y `model_identifier` es fundamental:

- `model_id` es la identidad lógica estable que utiliza la plataforma.
- `model_identifier` es el nombre concreto que utiliza el proveedor.

Esto permite cambiar la implementación física, el proveedor o la revisión sin propagar necesariamente cambios por todas las referencias internas.

Ejemplo ilustrativo:

```yaml
model_id: qwen_local
version: "3.5-4b"
name: Qwen 3.5 4B
provider_id: ollama
provider_version: "1.0"
model_identifier: qwen3.5:4b

capabilities:
  - chat
  - structured_output
  - tool_calling

context_window: 32768
output_limit: 8192

status: ACTIVE
```

Los valores técnicos del ejemplo son ilustrativos y deberán verificarse frente a la versión y configuración concretas instaladas.

## 7. Catálogo de capacidades

Las capacidades se definen en un catálogo centralizado. No se utilizan cadenas libres sin validar ni un enum rígido que impida incorporar capacidades futuras.

Atributos de `CapabilityDefinition`:

- `capability_id`
- `name`
- `description`
- `version`
- `status`

Ejemplos iniciales:

- `chat`
- `tool_calling`
- `structured_output`
- `vision`
- `reasoning`
- `streaming`

El estado de una capacidad puede ser `ACTIVE` o `DEPRECATED`.

### 7.1 Capacidad declarada y verificada

La plataforma distingue entre:

- **Declarada:** el proveedor, la documentación o la configuración indican que la capacidad está soportada.
- **Verificada:** la plataforma ha ejecutado una prueba que confirma su funcionamiento en la combinación concreta de proveedor, adaptador y modelo.

Una capacidad declarada no garantiza por sí sola que funcione correctamente. Cuando sea relevante, se conservará el estado de verificación, su fecha, versión probada y resultado.

## 8. Características técnicas

Además de la ventana de contexto y el límite de salida, pueden registrarse:

- `supports_streaming`
- `supports_parallel_tool_calls`
- `supported_modalities`
- `parameter_schema`
- `quantization`
- `hardware_requirements`

No todos los proveedores proporcionan todos estos datos. Los campos deben ser opcionales y admitir información sobre su procedencia y nivel de confianza.

La plataforma distinguirá entre:

1. **Declaradas:** proceden de documentación o información del proveedor.
2. **Verificadas:** confirmadas mediante pruebas.
3. **Estimadas:** calculadas o aproximadas, por ejemplo, requisitos de memoria.

Esta distinción es especialmente importante para modelos locales, donde la memoria disponible, la cuantización y la configuración pueden cambiar el comportamiento real.

## 9. Ciclo de vida

`ProviderDefinition` y `ModelDefinition` mantienen ciclos de vida independientes:

- `DRAFT`
- `VALIDATED`
- `APPROVED`
- `ACTIVE`
- `DEPRECATED`

La independencia permite retirar un modelo sin retirar el proveedor que lo ofrece, o retirar una integración sin borrar el historial de los modelos asociados.

El estado administrativo no representa disponibilidad en tiempo real. Un modelo puede estar `ACTIVE` en el catálogo mientras su servidor local está apagado o el proveedor remoto no responde. Esta disponibilidad se gestiona dinámicamente en `LLMService`.

Una definición `DEPRECATED` no se utiliza en nuevas selecciones, pero se conserva para consultar ejecuciones históricas y reproducir su trazabilidad cuando sea posible.

## 10. Validación de proveedores y modelos

Una definición no pasa a `VALIDATED` hasta superar las comprobaciones aplicables.

### 10.1 Validación estructural

- Identificadores y versiones presentes y coherentes.
- Campos obligatorios válidos.
- Tipos y formatos correctos.
- Valores y límites técnicamente coherentes.

### 10.2 Validación del proveedor

- Existe el adaptador indicado.
- El tipo de integración es compatible con el adaptador.
- La configuración requerida tiene un esquema válido.
- Las características declaradas son coherentes con la integración.

### 10.3 Validación del modelo

- El proveedor está registrado.
- La versión de proveedor requerida existe y es compatible.
- El identificador concreto del modelo está definido.
- Las capacidades referenciadas existen.
- Los límites y parámetros son coherentes.

### 10.4 Pruebas de integración y capacidades

Cuando el entorno lo permita, se comprobará la comunicación con el proveedor y el funcionamiento de las capacidades declaradas. Se distinguirán las validaciones que pueden ejecutarse localmente de aquellas que requieren conexión, credenciales, disponibilidad o recursos específicos.

La validación técnica no activa automáticamente una definición. La activación requiere la aprobación humana prevista por la plataforma.

## 11. AgentModelAssignment

`AgentModelAssignment` establece qué modelo puede utilizarse en un ámbito determinado.

Atributos principales:

| Atributo | Descripción |
|---|---|
| `assignment_id` | Identificador único de la asignación. |
| `version` | Versión de la asignación. |
| `agent_id` | Agente al que se aplica, cuando corresponda. |
| `model_id` | Identificador lógico del modelo. |
| `model_version` | Versión concreta del modelo. |
| `scope` | Ámbito: plataforma, agente o tarea. |
| `priority` | Prioridad relativa dentro del mismo ámbito. |
| `configuration` | Parámetros de inferencia asociados. |
| `status` | Estado de la asignación. |

Ámbitos admitidos:

- **Plataforma:** modelo predeterminado general.
- **Agente:** modelo asignado a un rol concreto.
- **Tarea:** modelo específico para una tarea, cuando la política lo permita.

La precedencia es:

`Tarea → Agente → Plataforma`

Esta precedencia siempre está subordinada a las restricciones y políticas de la plataforma.

Las asignaciones se versionan y validan. No se modifican silenciosamente durante una ejecución.

## 12. Repositorios

La persistencia se desacopla mediante repositorios especializados:

- `ProviderRepository`
- `ModelRepository`
- `CapabilityRepository`
- `AgentModelAssignmentRepository`

Los repositorios encapsulan las operaciones de persistencia y no contienen decisiones de selección ni comunicación con proveedores.

La implementación inicial utilizará SQLite, a través de la capa de persistencia de la plataforma. La arquitectura no debe acoplar el dominio del catálogo a SQLite.

## 13. Organización interna

| Componente | Responsabilidad |
|---|---|
| `ModelRegistry` | Fachada de consulta y gestión del catálogo. |
| `ProviderRepository` | Persistencia de proveedores. |
| `ModelRepository` | Persistencia de modelos. |
| `CapabilityRepository` | Persistencia del catálogo de capacidades. |
| `AgentModelAssignmentRepository` | Persistencia de asignaciones. |
| `AssignmentValidator` | Validación de asignaciones y referencias. |
| `CompatibilityValidator` | Comprobación declarativa de capacidades y restricciones. |

Las fachadas no deben convertirse en clases monolíticas. Se incorporarán servicios auxiliares cuando la complejidad real lo justifique, evitando abstracciones innecesarias en el MVP.

## 14. Interfaces públicas

Interfaz conceptual inicial de `ModelRegistry`:

```python
class ModelRegistry:

    def register_provider(self, provider_definition):
        ...

    def register_model(self, model_definition):
        ...

    def get_provider(self, provider_id, version=None):
        ...

    def get_model(self, model_id, version=None):
        ...

    def find_models(self, criteria):
        ...

    def get_capabilities(self):
        ...
```

Las operaciones administrativas de registro, validación, aprobación y activación estarán protegidas por los controles de la plataforma. Los agentes no dispondrán de acceso administrativo libre al catálogo.

## 15. Auditoría y versionado

Los cambios relevantes en proveedores, modelos, capacidades y asignaciones deben quedar auditados.

Las definiciones activas no se modifican directamente. Un cambio que altere su significado genera una nueva versión, que deberá validarse y aprobarse antes de activarse.

Se conservarán las versiones históricas y las referencias utilizadas por ejecuciones anteriores. Las credenciales y secretos quedan fuera de este mecanismo y son responsabilidad de `SecretManager`.

## 16. Relación con otros componentes

- `ModelSelector` consulta el catálogo y las asignaciones para resolver una selección.
- `AgentManager` solicita la selección antes de una invocación y conserva su referencia.
- `LLMService` utiliza la información de proveedor y adaptador para ejecutar peticiones y comprobar disponibilidad operativa.
- `SecretManager` proporciona los secretos necesarios sin incorporarlos a las definiciones.
- `ConfigurationValidator` valida la configuración declarativa y sus referencias.
- El Orquestador controla las operaciones administrativas y las autorizaciones correspondientes.

## 17. Estrategia de pruebas

### Pruebas unitarias

- Validación estructural de proveedores y modelos.
- Validación de referencias y versiones.
- Registro y consulta de capacidades.
- Validación de asignaciones.
- Estados y transiciones del ciclo de vida.

### Pruebas de selección y compatibilidad

- Consultas de catálogo utilizadas por `ModelSelector`.
- Modelos inexistentes o no activos.
- Capacidades desconocidas o incompatibles.
- Restricciones técnicas incompletas.
- Referencias a versiones históricas.

### Pruebas de integración

- Persistencia SQLite.
- Repositorios y transacciones.
- Versionado y auditoría.
- Integración con los componentes que consultan el catálogo.

Las pruebas unitarias utilizarán dobles de prueba y no dependerán de Ollama ni de servicios externos. Las pruebas de integración específicas de proveedores se realizarán en una suite separada.

## 18. Decisiones y límites del MVP

- SQLite como persistencia inicial.
- Registro explícito y controlado de proveedores y modelos.
- Ollama como primer proveedor.
- Definiciones versionadas y aprobadas.
- Sin descubrimiento automático general de modelos.
- Sin selección dinámica basada en métricas avanzadas.
- Sin modificación automática de asignaciones por parte de agentes.
- Sin almacenamiento de secretos en el catálogo.

Estas limitaciones mantienen el MVP sencillo sin cerrar la posibilidad de ampliar el catálogo y los mecanismos de selección en el futuro.
