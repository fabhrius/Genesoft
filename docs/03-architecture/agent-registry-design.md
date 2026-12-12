# AgentRegistry — Diseño arquitectónico

**Versión:** 0.1  
**Fecha:** 2026-12-12  
**Estado:** Borrador para revisión  
**Ubicación prevista:** `docs/03-architecture/agent-registry-design.md`

## 1. Propósito

`AgentRegistry` mantiene el catálogo de definiciones de agentes, implementaciones disponibles y capacidades que la plataforma puede utilizar. También comprueba las compatibilidades declaradas y proporciona a `AgentManager` las referencias concretas necesarias para preparar una invocación.

Es un registro de componentes disponibles y aprobados. No es un planificador, un ejecutor de agentes ni un selector de modelos.

## 2. Principios de diseño

- Separación entre definición declarativa e implementación ejecutable.
- Separación entre capacidades funcionales y capacidades técnicas.
- Compatibilidad explícita, versionada y verificable.
- Versiones fijadas durante cada invocación.
- Cambios controlados y aprobados por los componentes responsables.
- Trazabilidad de las operaciones mediante el Event Log.
- Consultas de solo lectura separadas de las operaciones de mantenimiento.
- Dependencias invertidas: acceso a datos y almacenamiento detrás de repositorios/puertos.
- Sin carga dinámica externa de plugins en el MVP.

## 3. Responsabilidades

### 3.1 Responsabilidades de AgentRegistry

1. Registrar definiciones e implementaciones previamente validadas.
2. Mantener referencias, versiones y estados de los componentes.
3. Mantener los catálogos de capacidades funcionales y técnicas.
4. Consultar versiones disponibles.
5. Comprobar compatibilidades explícitas.
6. Resolver las combinaciones compatibles que puede utilizar `AgentManager`.
7. Proporcionar referencias concretas y versionadas para una invocación.
8. Registrar los cambios relevantes mediante eventos de auditoría.

### 3.2 Responsabilidades excluidas

`AgentRegistry` no:

- Ejecuta agentes ni gestiona su ciclo de invocación.
- Selecciona qué agente debe realizar una tarea.
- Selecciona modelos LLM ni realiza llamadas a proveedores.
- Construye contextos.
- Autoriza solicitudes de herramientas.
- Aprueba nuevas versiones ni activa componentes por iniciativa propia.
- Decide reintentos o sustituciones automáticas ante fallos.
- Ejecuta código de implementaciones durante una resolución.

## 4. Modelo conceptual

### 4.1 AgentDefinition

Configuración declarativa e independiente de la implementación Python. Incluye:

- `agent_id`: identificador estable del rol, por ejemplo `architect`.
- `version`: versión de esta definición.
- `name` y `description`.
- `role_instructions`.
- `capabilities`: capacidades funcionales requeridas, referenciadas desde el catálogo.
- `allowed_tools`: herramientas que la definición permite solicitar, sujetas siempre a autorización externa.
- `output_schema`: contrato de salida esperado.
- `compatible_implementations`: identificadores y versiones exactas de implementaciones admitidas.
- `status`: estado del ciclo de vida.

El `agent_id` permanece estable entre versiones. La asignación de modelo se mantiene separada mediante `AgentModelAssignment`. Las instrucciones específicas de una tarea pertenecen a `AgentTask`/`AgentContext`, no a la definición.

### 4.2 Implementación Agent

Una implementación es código Python que satisface el contrato común de agente. El registro conserva su identificador, versión, metadatos, capacidades técnicas declaradas, referencias al código y estado.

El código ejecutable permanece en el repositorio de la plataforma, versionado con Git. El registro mantiene referencias y metadatos, no copias del código.

### 4.3 Capacidades funcionales

Describen qué trabajo necesita realizar un rol. Se mantienen en un catálogo declarativo independiente de las definiciones.

Cada capacidad contiene:

- `capability_id` estable.
- `name`.
- `description`.
- `version`, que representa el contrato semántico.
- `status`: `ACTIVE` o `DEPRECATED`.

Ejemplos: `requirements_analysis`, `architecture_design`, `architecture_evaluation`.

Las definiciones referencian capacidades y versiones concretas. Un cambio semántico incompatible requiere una nueva versión y no modifica automáticamente las referencias existentes.

### 4.4 Capacidades técnicas

Describen mecanismos que una implementación soporta, no funciones de negocio. Se declaran mediante identificadores y versiones, por ejemplo:

```yaml
capabilities:
  - id: llm.request
    version: "1.0"
  - id: tools.request
    version: "1.0"
  - id: structured_output
    version: "1.0"
  - id: context.references
    version: "1.0"
```

El catálogo técnico es independiente del funcional. Los contratos técnicos se versionan; un cambio incompatible crea una nueva versión. Una capacidad técnica no implica una capacidad funcional.

## 5. Compatibilidad entre definiciones e implementaciones

La compatibilidad se declara explícitamente en `AgentDefinition`, con identificador de implementación y versiones exactas admitidas. No se utilizan rangos ambiguos como `1.x` para esta relación.

Reglas:

- Una definición puede admitir varias implementaciones.
- Una implementación puede ser compatible con varias definiciones.
- `AgentRegistry` solo acepta combinaciones expresamente declaradas y verificadas.
- No se deduce compatibilidad por coincidencia de nombres de capacidades.
- `AgentManager` selecciona y fija la combinación concreta para cada invocación.
- No se sustituye automáticamente una implementación cuando falla.

Ejemplo:

```yaml
compatible_implementations:
  - implementation_id: generic_agent
    versions:
      - "1.0.0"
      - "1.1.0"
  - implementation_id: specialized_architect
    versions:
      - "1.0.0"
```

## 6. Ciclo de vida

Definiciones e implementaciones tienen ciclos de vida independientes:

- `DRAFT`: registrada, todavía no validada.
- `VALIDATED`: ha superado las validaciones requeridas.
- `APPROVED`: cuenta con aprobación humana.
- `ACTIVE`: disponible para nuevas invocaciones.
- `DEPRECATED`: no disponible para nuevas invocaciones, pero conservada.

Una versión no puede llegar a `VALIDATED` sin superar:

1. Validación estructural de campos, formatos y esquemas.
2. Validación de contratos e interfaces requeridos.
3. Validación de capacidades y versiones referenciadas.
4. Validación de compatibilidades declaradas.
5. Validación de seguridad, herramientas permitidas y políticas de plataforma.
6. Pruebas de contrato e integración correspondientes al componente.

La aprobación humana es necesaria antes de la activación. `AgentRegistry` no aprueba ni activa por iniciativa propia: procesa cambios autorizados por los componentes responsables, como `ApprovalService` y `Orchestrator`.

Las transiciones permitidas y las condiciones para corregir, volver a validar o reactivar versiones deben estar centralizadas en las reglas de ciclo de vida. No se permiten cambios arbitrarios de estado.

Las capacidades funcionales mantienen `ACTIVE`/`DEPRECATED`. Las capacidades técnicas son versionadas y su disponibilidad se verifica contra el catálogo y los contratos correspondientes.

## 7. Resolución de componentes

El registro ofrece una operación de resolución a partir de `agent_id`, una versión opcional de definición y, opcionalmente, una implementación preferida.

La resolución comprueba que:

- La definición existe y está `ACTIVE`.
- La versión solicitada existe, si se especificó.
- La implementación está `ACTIVE`.
- La combinación está declarada explícitamente como compatible.
- Las capacidades funcionales y técnicas requeridas existen y sus versiones son compatibles.
- Los contratos y políticas aplicables siguen siendo válidos.

El resultado contiene referencias concretas a la definición y su versión, implementación y su versión, contratos y capacidades pertinentes.

Si existe una única combinación válida, puede devolverse. Si hay varias y no se ha indicado una preferencia que permita resolverlas, se devuelve `AMBIGUOUS_RESOLUTION`; el registro no elige arbitrariamente. La selección final corresponde a `AgentManager` y a la configuración de asignaciones aplicable.

## 8. Fijación inmutable de versiones

Antes de ejecutar una invocación, `AgentManager` fija una referencia inmutable que identifica, como mínimo:

- `agent_id` y versión de `AgentDefinition`.
- Identificador y versión de la implementación.
- Versiones de contratos utilizados.
- Versiones de capacidades relevantes.
- Identificador/versión de la asignación de modelo LLM aplicada.

La referencia acompaña a la ejecución hasta su finalización y se conserva en su historial. La publicación, activación o modificación de otras versiones no cambia una ejecución ya iniciada.

## 9. Política DEPRECATED y seguridad

- Una versión `DEPRECATED` no se ofrece para nuevas invocaciones.
- Las ejecuciones en curso pueden continuar con las referencias que fijaron, salvo que una política de seguridad obligue a bloquearlas.
- Las ejecuciones históricas conservan sus referencias.
- No hay eliminación automática de componentes ni capacidades obsoletos.
- La conservación histórica no equivale a autorización permanente de ejecución.

Si una versión fijada deja de cumplir una política de seguridad vigente, la plataforma puede impedir su continuación. La decisión y sus efectos deben quedar registrados y ser gestionados por los componentes de control correspondientes.

## 10. Persistencia y distribución

Se separan configuración declarativa, código y estado operativo:

- **Git:** definiciones, catálogos, compatibilidades declarativas, metadatos versionados y código fuente de implementaciones.
- **SQLite:** estado operativo de registro, resultados de validación, aprobaciones, activaciones y referencias necesarias para consultas.
- **Sistema de archivos/repositorio:** ubicación del código y artefactos asociados.

Los archivos declarativos utilizarán YAML o JSON. Las implementaciones Python se organizan y versionan en el repositorio de la plataforma. `AgentRegistry` no incorpora un mecanismo de carga dinámica de código externo en el MVP.

La capa de persistencia se desacopla mediante repositorios para facilitar pruebas y una posible evolución tecnológica.

## 11. Componentes internos

`AgentRegistry` es la fachada pública. Coordina componentes internos especializados:

| Componente | Responsabilidad |
|---|---|
| `AgentRegistry` | Fachada y coordinación de operaciones y consultas. |
| `DefinitionRepository` | Consultar y persistir definiciones. |
| `ImplementationRepository` | Consultar y persistir referencias a implementaciones. |
| `CapabilityRepository` | Consultar catálogos de capacidades. |
| `CompatibilityValidator` | Comprobar compatibilidades explícitas y versiones. |
| `RegistryValidator` | Validar estructura, contratos, capacidades y reglas de estado. |
| `RegistryEventPublisher` | Publicar eventos de cambios para el Event Log. |

Los repositorios gestionan acceso a datos, no decisiones de negocio. Los validadores no activan componentes. La fachada coordina el caso de uso sin convertirse en una clase monolítica.

## 12. Relación con otros componentes

| Componente | Responsabilidad en la colaboración |
|---|---|
| `AgentManager` | Selecciona y fija una combinación concreta; gestiona la invocación. |
| `ModelSelector` | Resuelve el modelo LLM según la asignación configurada. |
| `ConfigurationValidator` | Valida configuración declarativa y coherencia general. |
| `ApprovalService` | Gestiona aprobaciones humanas. |
| `Orchestrator` | Coordina operaciones y aplica autorizaciones. |
| Event Log / `EventPublisher` | Conserva el historial de cambios y permite correlacionarlos. |

`AgentRegistry` no concede autoridad a los agentes ni ejecuta las operaciones que estos solicitan.

## 13. Auditoría y trazabilidad

Los cambios relevantes se registran mediante el mecanismo de eventos de la plataforma. Incluyen, cuando corresponda:

- Registro de definiciones e implementaciones.
- Validaciones superadas o fallidas.
- Aprobaciones y rechazos.
- Activaciones, desactivaciones y deprecaciones.
- Cambios de compatibilidad o capacidades.
- Resoluciones fallidas o ambiguas.

Los eventos incluyen identificador y versión del componente, operación, estado anterior/nuevo, fecha y hora, actor responsable, motivo/comentarios y `correlation_id`, cuando aplique.

El Event Log es persistente y append-only lógico. No se modifican retrospectivamente los eventos históricos.

## 14. Consultas

El catálogo permite consultar:

- Definiciones por identificador, versión y estado.
- Implementaciones por identificador, versión y estado.
- Capacidades funcionales y técnicas.
- Compatibilidades declaradas.
- Historial de versiones y cambios.
- Combinaciones compatibles para nuevas invocaciones.

Las consultas son de solo lectura y admiten filtros. No cambian estados ni activan componentes.

## 15. Errores

Los errores se devuelven de forma estructurada. Categorías iniciales:

| Código | Significado |
|---|---|
| `COMPONENT_NOT_FOUND` | No existe la definición o implementación solicitada. |
| `VERSION_NOT_FOUND` | No existe la versión indicada. |
| `COMPONENT_NOT_ACTIVE` | El componente no está disponible para nuevas invocaciones. |
| `INCOMPATIBLE_COMPONENTS` | Definición e implementación no son compatibles. |
| `CAPABILITY_NOT_FOUND` | Se referencia una capacidad inexistente. |
| `CAPABILITY_VERSION_MISMATCH` | La versión de capacidad no es compatible. |
| `AMBIGUOUS_RESOLUTION` | Hay varias combinaciones válidas sin preferencia resolutiva. |
| `REGISTRY_INCONSISTENCY` | Los registros contienen información contradictoria o inconsistente. |

Los errores incluyen contexto seguro suficiente para que `AgentManager` u `Orchestrator` decidan cómo continuar. `AgentRegistry` no reintenta invocaciones ni busca alternativas automáticamente.

## 16. Pruebas

### Unitarias
- Registro y consulta de definiciones e implementaciones.
- Estados y reglas de ciclo de vida.
- Validación de capacidades y compatibilidades.
- Resolución única, preferida, inexistente y ambigua.

### Integración
- Persistencia SQLite.
- Lectura de definiciones desde Git.
- Integración con `AgentManager`, `ApprovalService` y `ConfigurationValidator`.
- Publicación de eventos.

### Contratos
- Interfaces comunes de agente.
- Compatibilidad de versiones de contratos y capacidades.
- Rechazo de implementaciones incompatibles.

### Seguridad y consistencia
- Impedir uso de componentes no activos.
- Impedir cambios no autorizados.
- Preservar referencias históricas.
- Asegurar que cambios posteriores no alteren invocaciones fijadas.
- Verificar bloqueo excepcional por políticas de seguridad.

Las pruebas unitarias y de contrato no dependerán de Ollama ni de llamadas reales a proveedores LLM. Se utilizarán dobles de prueba donde corresponda.

## 17. Decisiones fuera del alcance del MVP

- Carga dinámica de plugins o código externo.
- Descubrimiento automático de implementaciones.
- Selección autónoma de agentes por el registro.
- Sustitución automática de implementaciones ante fallos.
- Gestión distribuida o multiusuario del catálogo.
- Eliminación automática de versiones obsoletas.

## 18. Resumen

`AgentRegistry` ofrece un catálogo versionado, verificable y auditable de definiciones, implementaciones y capacidades. Resuelve compatibilidades explícitas y entrega referencias concretas, mientras `AgentManager` conserva la responsabilidad de selección y ejecución. La aprobación, autorización, selección de modelos y control operativo permanecen en los componentes ya definidos de la plataforma.
