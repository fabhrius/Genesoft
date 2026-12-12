# AgentRegistry — Especificación de interfaz

**Versión:** 0.1  
**Fecha:** 2026-12-12  
**Estado:** Borrador para revisión  
**Ubicación prevista:** `docs/04-specifications/agent-registry-interface.md`

## 1. Propósito

Este documento define la interfaz pública inicial de `AgentRegistry`, sus operaciones de consulta y mantenimiento, los resultados de resolución y el tratamiento de errores.

La interfaz es una fachada de aplicación. No expone repositorios ni detalles de SQLite, Git o del sistema de archivos.

## 2. Convenciones

- Los identificadores son estables y no dependen de nombres visibles.
- Toda versión se identifica explícitamente.
- La compatibilidad entre definición e implementación se declara por versiones exactas.
- Las consultas no modifican el estado.
- Las operaciones de mantenimiento requieren autorización previa del flujo de control de la plataforma.
- Los objetos y referencias utilizados por una invocación deben ser inmutables una vez fijados.
- Los tipos siguientes son contratos conceptuales; su representación Python concreta se definirá durante la implementación.

## 3. Tipos principales

### 3.1 AgentDefinitionRef

Referencia a una versión concreta de una definición:

| Campo | Tipo conceptual | Descripción |
|---|---|---|
| `agent_id` | string | Identificador estable del rol. |
| `version` | string | Versión exacta. |

### 3.2 AgentImplementationRef

| Campo | Tipo conceptual | Descripción |
|---|---|---|
| `implementation_id` | string | Identificador estable de la implementación. |
| `version` | string | Versión exacta. |

### 3.3 CapabilityRef

| Campo | Tipo conceptual | Descripción |
|---|---|---|
| `capability_id` | string | Identificador estable de la capacidad. |
| `version` | string | Versión exacta del contrato de capacidad. |
| `kind` | enum | `FUNCTIONAL` o `TECHNICAL`. |

### 3.4 ComponentStatus

Estados para definiciones e implementaciones:

- `DRAFT`
- `VALIDATED`
- `APPROVED`
- `ACTIVE`
- `DEPRECATED`

Las capacidades funcionales utilizan `ACTIVE` y `DEPRECATED`. Las capacidades técnicas se versionan y se validan contra el catálogo y los contratos correspondientes.

### 3.5 RegistryFilter

Objeto de filtros opcionales. Puede incluir identificador, versión, estado y tipo de componente. Los filtros combinados se aplican conjuntamente. La omisión de un filtro no implica que el resultado esté activo; los consumidores deben especificar el estado requerido o aplicar las reglas de la operación.

## 4. Resultado de resolución

### 4.1 ResolvedAgent

Representa una combinación concreta y compatible:

| Campo | Tipo conceptual | Descripción |
|---|---|---|
| `definition_ref` | `AgentDefinitionRef` | Definición exacta. |
| `implementation_ref` | `AgentImplementationRef` | Implementación exacta. |
| `contract_versions` | colección | Contratos requeridos y versiones. |
| `capability_refs` | colección de `CapabilityRef` | Capacidades relevantes y versiones. |

El resultado no incluye la selección del modelo LLM. Esta se resuelve mediante `ModelSelector` según `AgentModelAssignment`.

### 4.2 Resolución ambigua

Si hay más de una combinación válida y no se ha indicado una preferencia que permita seleccionar una, la operación devuelve `AMBIGUOUS_RESOLUTION`. `AgentRegistry` no elige arbitrariamente.

## 5. Interfaz pública

La interfaz se divide en consultas y operaciones de mantenimiento.

### 5.1 Consultas

#### `get_definition(agent_id, version)`

Obtiene una definición por identificador y versión exactos.

- Entrada: `agent_id`, `version`.
- Salida: definición encontrada.
- Errores posibles: `COMPONENT_NOT_FOUND`, `VERSION_NOT_FOUND`.

#### `get_implementation(implementation_id, version)`

Obtiene metadatos/referencia de una implementación por identificador y versión exactos.

- Entrada: `implementation_id`, `version`.
- Salida: referencia y metadatos.
- Errores posibles: `COMPONENT_NOT_FOUND`, `VERSION_NOT_FOUND`.

#### `list_definitions(filters)`

Lista definiciones que cumplen los filtros.

- Entrada: `RegistryFilter`.
- Salida: colección paginable de definiciones/referencias.
- No modifica estados.

#### `list_implementations(filters)`

Lista implementaciones que cumplen los filtros.

- Entrada: `RegistryFilter`.
- Salida: colección paginable de referencias y metadatos.
- No ejecuta ni importa dinámicamente el código.

#### `list_capabilities(filters)`

Lista capacidades funcionales o técnicas.

- Entrada: filtros por identificador, versión y tipo.
- Salida: colección de capacidades.
- Permite identificar capacidades `DEPRECATED` cuando se solicitan explícitamente.

#### `resolve_compatible_implementations(agent_id, version, preferred_implementation_id=None)`

Resuelve las combinaciones válidas para una definición.

- Entrada:
  - `agent_id`: identificador estable.
  - `version`: versión exacta opcional de definición.
  - `preferred_implementation_id`: preferencia opcional.
- Salida: una combinación `ResolvedAgent` cuando la resolución es única, o una colección de candidatos si el contrato de aplicación decide exponer candidatos antes de la selección final.
- Si hay varias combinaciones y no existe preferencia resolutiva, devuelve `AMBIGUOUS_RESOLUTION`.
- Solo considera componentes `ACTIVE` para nuevas invocaciones.
- Comprueba compatibilidad explícita, capacidades y contratos.
- No selecciona el modelo LLM ni inicia una invocación.

**Nota de contrato:** la implementación debe adoptar una única forma estable de representar candidatos y ambigüedad. No debe devolver una combinación arbitraria para ocultar la ambigüedad.

### 5.2 Operaciones de mantenimiento

Estas operaciones son invocadas por flujos autorizados de la plataforma. La interfaz de `AgentRegistry` no sustituye la autorización de `Orchestrator`, la aprobación de `ApprovalService` ni la validación general de `ConfigurationValidator`.

#### `register_definition(definition)`

Registra una nueva versión declarativa de definición.

- Entrada: definición completa con identificador y versión.
- Salida: referencia registrada y estado inicial.
- Debe comprobar duplicados, estructura y referencias.
- El registro inicial no implica aprobación ni activación.

#### `register_implementation(implementation)`

Registra metadatos y referencia a una versión de implementación disponible en el código de la plataforma.

- Entrada: identificador, versión, metadatos, capacidades técnicas y referencia de código.
- Salida: referencia registrada y estado inicial.
- No carga ni ejecuta código externo.

#### `update_component_status(component_id, version, status)`

Solicita un cambio de estado de una versión concreta.

- Entrada: identificador, versión y estado destino.
- Salida: estado actualizado.
- Debe validar la transición permitida y las precondiciones.
- La operación no crea por sí misma una aprobación humana.
- La activación solo puede producirse después de validación y aprobación requeridas, y con autorización del flujo de control.
- La deprecación impide nuevas resoluciones, sin borrar referencias históricas.

#### `register_compatibility(definition_id, implementation_id, versions)`

Registra o actualiza una declaración explícita de compatibilidad.

- Entrada: referencia/versiones exactas de definición e implementación.
- Salida: compatibilidad registrada.
- Debe verificar que ambos componentes y versiones existen y que la declaración satisface los contratos y capacidades requeridos.
- Los cambios se auditan y no alteran invocaciones que ya fijaron referencias.

## 6. Reglas de resolución

Una combinación solo es elegible para nuevas invocaciones cuando:

1. La definición solicitada existe y está `ACTIVE`.
2. La implementación existe y está `ACTIVE`.
3. La definición declara expresamente esa implementación y versión.
4. Las capacidades funcionales requeridas existen y están disponibles en las versiones declaradas.
5. Las capacidades técnicas declaradas por la implementación satisfacen los contratos exigidos.
6. Los contratos y las políticas de seguridad aplicables son válidos.

Si el llamador proporciona una versión de definición, no se sustituye por otra. Si proporciona una implementación preferida, solo se consideran las versiones de esa implementación expresamente compatibles. No se realiza fallback automático.

## 7. Referencia fijada por invocación

Antes de ejecutar, `AgentManager` conserva una referencia inmutable que incluye:

- `AgentDefinitionRef`.
- `AgentImplementationRef`.
- Versiones de contratos.
- `CapabilityRef` relevantes.
- Referencia/versión de `AgentModelAssignment` aplicada.

Esta referencia se asocia al identificador de ejecución y se conserva para auditoría y reproducibilidad. Cambios posteriores del registro no modifican la referencia fijada.

La política de seguridad puede bloquear una ejecución en curso si una versión deja de estar autorizada; esa decisión corresponde al mecanismo de control de la plataforma y debe quedar auditada.

## 8. Errores normalizados

| Código | Descripción | Uso |
|---|---|---|
| `COMPONENT_NOT_FOUND` | Componente inexistente. | No existe definición o implementación. |
| `VERSION_NOT_FOUND` | Versión inexistente. | El componente existe, pero no esa versión. |
| `COMPONENT_NOT_ACTIVE` | Componente no disponible para nuevas invocaciones. | Estado distinto de `ACTIVE`. |
| `INCOMPATIBLE_COMPONENTS` | Combinación no compatible. | No hay declaración válida o falla una condición de compatibilidad. |
| `CAPABILITY_NOT_FOUND` | Capacidad inexistente. | Referencia no registrada. |
| `CAPABILITY_VERSION_MISMATCH` | Versión de capacidad incompatible. | No satisface el contrato requerido. |
| `AMBIGUOUS_RESOLUTION` | Resolución no unívoca. | Hay varios candidatos sin preferencia resolutiva. |
| `REGISTRY_INCONSISTENCY` | Datos contradictorios. | Inconsistencia interna o entre registros. |

La representación técnica del error debe incluir `code`, mensaje seguro y detalles estructurados opcionales. No debe exponer secretos, rutas sensibles ni trazas internas al consumidor general.

`AgentRegistry` no reintenta invocaciones ni selecciona alternativas automáticamente.

## 9. Eventos de auditoría

Las operaciones que cambian el registro publican eventos a través del mecanismo común de eventos de la plataforma. Como mínimo, deben permitir identificar:

- Componente y versión afectados.
- Operación.
- Estado anterior y nuevo, si aplica.
- Actor responsable.
- Fecha/hora.
- Motivo o comentarios.
- `correlation_id`.

Los eventos se integran con el Event Log persistente. Las consultas de solo lectura no generan eventos de modificación.

## 10. Consideraciones de implementación

- La fachada depende de abstracciones de repositorio y publicación de eventos.
- Los repositorios no contienen reglas de autorización ni selección de agentes.
- Los validadores son componentes internos testeables.
- La persistencia operativa utiliza SQLite en el MVP.
- Los documentos declarativos y el código fuente se versionan en Git.
- No se requiere Ollama, otro proveedor LLM ni Docker para las pruebas unitarias de esta interfaz.
- Los métodos podrán implementarse de forma síncrona inicialmente; la interfaz no debe introducir ejecución de agentes ni tareas de larga duración.

## 11. Ejemplo conceptual de uso

```python
resolved = agent_registry.resolve_compatible_implementations(
    agent_id="architect",
    version="1.0.0",
    preferred_implementation_id="generic_agent",
)

# AgentManager verifica la resolución, selecciona y fija las referencias.
# Después gestiona la invocación mediante los componentes correspondientes.
```

El ejemplo es ilustrativo: no define todavía las clases Python ni la firma final de excepciones o tipos de retorno.

## 12. Relación con especificaciones existentes

Esta interfaz complementa, y no sustituye:

- `agent-contracts.md`
- `agent-manager-interface.md`
- `orchestrator-interface.md`
- `components.md`

Las responsabilidades de autorización, aprobación, asignación de modelos y ejecución permanecen en los componentes definidos en esas especificaciones.
