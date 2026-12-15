# LLM Provider Adapter --- Contrato e interfaz

**Versión:** 0.1\
**Fecha:** 2026-12-15\
**Estado:** Propuesta documentada --- pendiente de incorporación y
revisión en el repositorio

## 1. Propósito

Este documento define el contrato común que deben implementar los
adaptadores de proveedores LLM de AI Software Development Team.

El adaptador traduce entre los contratos normalizados de la plataforma y
el protocolo específico del proveedor. Su objetivo es aislar
`LLMService`, `AgentManager` y los agentes de las particularidades de
Ollama, OpenAI u otros proveedores.

## 2. Principios

-   El adaptador implementa comunicación técnica; no contiene lógica de
    negocio de los proyectos.
-   El adaptador no selecciona agentes ni modelos.
-   El adaptador no autoriza ni ejecuta herramientas de la plataforma.
-   El adaptador no gestiona la cola global ni decide reintentos
    funcionales o fallback.
-   El adaptador no administra directamente la persistencia operativa de
    la plataforma.
-   Los contratos comunes son independientes del proveedor.
-   Las capacidades no soportadas se declaran; nunca se simulan.
-   Las implementaciones deben ser seguras para concurrencia y no
    mantener estado mutable específico de una petición.
-   Las conexiones y clientes compartidos solo se permiten cuando la
    biblioteca garantiza seguridad para concurrencia.

## 3. Interfaz común

Interfaz conceptual:

``` python
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

class LLMProviderAdapter(ABC):

    @abstractmethod
    async def generate(self, request: LLMRequest) -> LLMResponse:
        ...

    @abstractmethod
    async def stream(
        self, request: LLMRequest
    ) -> AsyncIterator[LLMStreamEvent]:
        ...

    @abstractmethod
    async def cancel(self, request_id: str) -> CancellationResult:
        ...

    @abstractmethod
    async def check_availability(
        self, model_id: str | None = None
    ) -> ProviderAvailability:
        ...
```

La interfaz define el contrato común. Una operación no soportada por una
implementación debe declararse en `AdapterCapabilities`; el servicio no
debe asumir que está disponible por el mero hecho de existir en la
interfaz.

## 4. Contratos de entrada y salida

### 4.1 LLMRequest

Petición lógica e inmutable recibida desde `LLMService`.

Campos:

-   `request_id`
-   `model_selection`
-   `messages`
-   `parameters`
-   `tools`
-   `response_format`
-   `timeout`
-   `correlation_id`
-   `idempotency_key` opcional

La identidad de agente/proyecto y las reglas de idempotencia son
responsabilidad de la plataforma. El adaptador recibe solo los datos
necesarios para realizar la operación.

El adaptador no cambia la selección de modelo ni modifica el contenido
lógico de la petición, salvo traducciones de protocolo que preserven su
semántica.

### 4.2 LLMResponse

Respuesta normalizada:

-   `request_id`
-   `model_selection`
-   `content`
-   `tool_calls`
-   `finish_reason`
-   `usage` opcional
-   `provider_metadata` opcional
-   `correlation_id`

El adaptador normaliza la respuesta del proveedor. `tool_calls` son
propuestas no ejecutadas. El adaptador no invoca herramientas de la
plataforma.

### 4.3 LLMStreamEvent

Evento normalizado de streaming:

-   `request_id`
-   `event_type`
-   `sequence`
-   `timestamp`
-   `data`
-   `error`

La secuencia incremental es asignada por `LLMService`, no por el
proveedor. El adaptador puede traducir índices y fragmentos del
protocolo original, pero no debe crear una secuencia global
independiente.

Tipos iniciales:

-   `STREAM_STARTED`
-   `CONTENT_DELTA`
-   `TOOL_CALL_DELTA`
-   `STREAM_COMPLETED`
-   `STREAM_FAILED`
-   `STREAM_CANCELLED`

Estructuras específicas de `data`:

-   `CONTENT_DELTA`: fragmento de texto.
-   `TOOL_CALL_DELTA`: identificador, índice, fragmento de nombre,
    fragmento de argumentos e indicador de completitud.
-   `STREAM_COMPLETED`: motivo de finalización y uso, si está
    disponible.
-   `STREAM_FAILED`: código y mensaje de error normalizado.

Los fragmentos de llamadas a herramientas no se ejecutan hasta estar
completos y validados por las capas responsables.

### 4.4 CancellationResult

Resultado normalizado de cancelación:

-   `request_id`
-   `status`
-   `remote_cancellation_confirmed`
-   `result_uncertain`
-   `completed_at`
-   `error`

Estados:

-   `CANCELLED`
-   `CANCELLATION_REQUESTED`
-   `ALREADY_COMPLETED`
-   `NOT_FOUND`
-   `FAILED`

El adaptador informa lo que puede confirmar del proveedor. No debe
afirmar cancelación remota confirmada cuando solo se ha cerrado la
conexión local o se ha dejado de consumir la respuesta.

### 4.5 ProviderAvailability

Resultado de disponibilidad:

-   `provider_id`
-   `model_id` opcional
-   `status`
-   `checked_at`
-   `latency` opcional
-   `error`
-   `capabilities_verified`

Estados:

-   `AVAILABLE`
-   `UNAVAILABLE`
-   `DEGRADED`
-   `UNKNOWN`

Una comprobación es una observación puntual y no garantiza
disponibilidad posterior.

## 5. Capacidades del adaptador

`AdapterCapabilities` declara:

-   `supports_streaming`
-   `supports_cancellation`
-   `supports_availability_check`
-   `supports_tool_calling`
-   `supports_structured_output`

Estas capacidades describen lo que implementa técnicamente el adaptador.
No sustituyen las capacidades declaradas por modelo en
`ModelDefinition`.

`ModelSelector` comprueba compatibilidad antes de seleccionar un modelo.
`LLMService` verifica en ejecución que la operación requerida está
soportada.

Si una capacidad es falsa, el adaptador debe devolver una condición de
no soportado o el resultado normalizado correspondiente, sin simular la
operación.

## 6. Errores normalizados

Errores iniciales:

-   `CONNECTION_ERROR`
-   `TIMEOUT`
-   `AUTHENTICATION_ERROR`
-   `RATE_LIMIT`
-   `MODEL_ERROR`
-   `INVALID_REQUEST`
-   `PROVIDER_ERROR`
-   `RESPONSE_ERROR`
-   `CANCELLED`

El error normalizado debe permitir identificar:

-   código estable;
-   mensaje genérico;
-   detalle técnico interno;
-   `request_id`;
-   `correlation_id`;
-   clasificación de recuperabilidad.

La clasificación de recuperabilidad es información para `LLMService`; no
autoriza por sí misma un reintento.

No se deben exponer credenciales, secretos, cabeceras sensibles ni
contenido privado en mensajes dirigidos al agente o al usuario.

## 7. Streaming y backpressure

El adaptador transforma el protocolo de streaming del proveedor en
eventos comunes. No controla la cola global ni la política de
backpressure de la plataforma.

`LLMService` mantiene una cola limitada por invocación y aplica
backpressure. El productor espera cuando la cola está llena. Si la
espera supera el máximo configurado, se interrumpe de forma controlada.
No se descartan fragmentos silenciosamente.

Si el proveedor o la implementación no soportan streaming,
`supports_streaming` debe ser falso. No se simula streaming mediante
fragmentación artificial de una respuesta completa.

## 8. Cancelación

El adaptador implementa la particularidad del proveedor para solicitar
cancelación.

Casos:

-   petición aún no enviada: la gestión corresponde a `LLMService` y al
    scheduler;
-   petición en ejecución: el adaptador intenta detener la generación
    remota si el proveedor lo permite;
-   petición completada: informa `ALREADY_COMPLETED` cuando puede
    determinarlo;
-   proveedor sin cancelación remota: informa la limitación y no afirma
    que el procesamiento remoto haya cesado.

Cerrar una conexión local no equivale necesariamente a cancelar la
operación remota. Si no se puede confirmar, se conserva la
incertidumbre.

## 9. Disponibilidad

El adaptador implementa `check_availability` cuando
`supports_availability_check` es verdadero.

La comprobación puede ser de proveedor o de modelo. No debe presentar
una respuesta positiva como garantía futura. Las pruebas funcionales de
capacidades ---por ejemplo, tool calling o structured output--- se
coordinan mediante el servicio de validación, no se ejecutan
necesariamente en cada comprobación de salud.

Si no soporta comprobación, debe declararlo; no simula disponibilidad.

## 10. Inicialización, configuración y cierre

El ciclo de vida de las instancias es coordinado por
`ProviderInstanceManager`, con `LLMService` como fachada.

El adaptador debe permitir que la plataforma:

-   lo cree con configuración validada y secretos estrictamente
    necesarios;
-   inicialice los recursos técnicos requeridos;
-   compruebe disponibilidad según capacidades;
-   ejecute varias invocaciones concurrentes de forma segura;
-   cierre clientes, conexiones y recursos de forma ordenada.

La configuración asociada a una instancia es inmutable durante su vida.
Un cambio crea una instancia nueva; no modifica silenciosamente la
configuración de una instancia en uso.

El adaptador no obtiene ni administra secretos por su cuenta.
`SecretManager` y la plataforma entregan solo los valores necesarios,
mediante el mecanismo autorizado.

## 11. Concurrencia y estado

Las implementaciones deben ser reutilizables y seguras para
concurrencia.

-   No mantener estado mutable compartido por petición.
-   Mantener los datos de cada invocación en su propio ámbito.
-   Compartir clientes HTTP o conexiones solo si son seguros para
    concurrencia.
-   Aislar errores y cancelaciones por petición.
-   No permitir que la cancelación de una petición afecte
    accidentalmente a otras.
-   Liberar recursos al finalizar o cerrar la instancia.

El estado operativo de peticiones e intentos pertenece a `LLMService`;
el adaptador no es fuente de verdad de esos estados.

## 12. Identidad y versionado

Cada adaptador declara:

-   `adapter_id` estable;
-   `adapter_version` concreta;
-   `contract_version`;
-   compatibilidad con versión de plataforma;
-   `AdapterCapabilities`.

`ProviderAdapterRegistry` resuelve la versión concreta solicitada por
configuración aprobada y comprueba compatibilidad.

Versiones del adaptador:

-   `ACTIVE`: disponible para nuevas instancias si su validación es
    vigente.
-   `DEPRECATED`: no crea nuevas instancias; las existentes pueden
    continuar.
-   `RETIRED`: no puede utilizarse para nuevas instancias ni
    recuperación.

Las versiones incompatibles no se actualizan automáticamente. Los
cambios incompatibles del contrato requieren nueva versión mayor. La
retirada definitiva requiere comprobar que no hay instancias activas ni
recuperaciones pendientes que dependan de esa versión.

## 13. Validación y pruebas del adaptador

Todo adaptador debe superar una batería común
`ProviderAdapterContractTests`, con pruebas condicionales según
capacidades declaradas.

Tres niveles:

1.  Unitarias con mocks/fakes, sin dependencias externas.
2.  Pruebas de contrato comunes.
3.  Pruebas de integración con proveedor real, explícitas y
    configurables.

Pruebas obligatorias:

-   contrato común;
-   respuestas completas;
-   streaming si está declarado;
-   errores y timeouts;
-   cancelación si está declarada;
-   disponibilidad si está declarada;
-   concurrencia;
-   liberación de recursos;
-   compatibilidad con plataforma;
-   regresión propia del adaptador.

Las pruebas no aplicables por capacidad no soportada quedan `SKIPPED`,
no se simula su éxito. Las pruebas de rendimiento, carga, prolongadas o
extremas pueden ser opcionales hasta que se establezcan umbrales.

### 13.1 Incorporación de una nueva versión

1.  Implementar `LLMProviderAdapter`.
2.  Ejecutar pruebas de contrato.
3.  Ejecutar integración correspondiente.
4.  Validar compatibilidad con la plataforma.
5.  Registrar la versión y sus resultados.
6.  Obtener aprobación para habilitarla en configuraciones de
    proveedores.

Registrar una versión no la activa automáticamente.

### 13.2 Huella de validación

La validación utiliza un `fingerprint` que combina:

-   código y dependencias del adaptador;
-   versión del contrato;
-   versión de plataforma;
-   configuración relevante de pruebas.

Un cambio relevante invalida la validación anterior. La invalidación se
registra y notifica, pero no deshabilita automáticamente una versión
activa; el Orquestador evalúa impacto y medidas operativas.

Para recuperar una versión invalidada se repiten todas las pruebas
obligatorias con la huella actual. No se reutilizan resultados
anteriores.

### 13.3 Registros y evidencias

`AdapterValidationRecord` es una entidad inmutable por proceso de
validación:

-   `validation_id`
-   `adapter_id` y `adapter_version`
-   `contract_version`
-   `platform_version`
-   `fingerprint`
-   `status`
-   timestamps
-   resultados de pruebas
-   motivos de fallo
-   `correlation_id`

`AdapterTestResult` registra prueba, categoría, estado (`PASSED`,
`FAILED`, `SKIPPED`), duración, evidencias y fallo.

Las evidencias tienen id, ubicación, hash, tipo, fecha, `validation_id`
y `test_result_id`. Los metadatos se guardan en SQLite y los archivos en
sistema de archivos. No incluyen secretos ni datos sensibles
innecesarios.

Estructura inicial:

``` text
data/adapter-validations/{adapter_id}/{adapter_version}/{validation_id}/
    logs/
    reports/
    artifacts/
```

Los registros de validación se conservan permanentemente. Las evidencias
voluminosas tienen retención configurable. No se eliminan evidencias
referenciadas por incidencias abiertas.

La escritura se realiza primero en temporal, se calcula hash, se mueve
atómicamente a destino y se registra metadato. La reconciliación detecta
temporales abandonados, archivos huérfanos y referencias rotas; ante
duda preserva para inspección.

## 14. Seguridad de las pruebas

Las pruebas se ejecutan preferentemente en Docker con:

-   imagen controlada y versionada;
-   límites CPU/RAM;
-   filesystem aislado;
-   red restringida;
-   dependencias fijadas;
-   acceso solo a evidencias y archivos necesarios.

Pruebas que impliquen costes, credenciales externas, datos fuera del
equipo o cambios de recursos/configuración requieren autorización
explícita. Las pruebas locales con Ollama pueden ejecutarse sin
aprobación adicional si la configuración está autorizada. El Orquestador
verifica permisos.

Las pruebas se clasifican como repetibles o no repetibles. Las no
repetibles no se reintentan automáticamente si pueden producir costes
relevantes o efectos no reversibles.

## 15. Configuración y secretos

La configuración se organiza en niveles:

-   plataforma: máximos globales;
-   proveedor: límites y parámetros particulares;
-   invocación: parámetros específicos dentro de límites.

La configuración de proveedor no puede superar límites globales. Se
valida y versiona antes de activarse. Los cambios no afectan
invocaciones iniciadas.

Las credenciales se gestionan mediante `SecretManager`. El adaptador
recibe solo la configuración y secretos necesarios para su operación.
Nunca registra secretos.

## 16. Compatibilidad y evolución del contrato

Cada adaptador declara su `contract_version` y compatibilidad de
plataforma. `ProviderAdapterRegistry` valida estas declaraciones antes
de permitir registro y uso.

-   Cambios incompatibles incrementan versión mayor.
-   Adaptadores existentes no se actualizan automáticamente.
-   Versiones anteriores pueden coexistir temporalmente si la plataforma
    mantiene compatibilidad explícita.
-   Adaptadores incompatibles no crean nuevas instancias.
-   Migraciones se realizan de forma controlada y versionada.
-   La retirada definitiva requiere ausencia de instancias activas y de
    recuperaciones pendientes dependientes.

## 17. Responsabilidades externas al adaptador

  -----------------------------------------------------------------------
  Operación                           Responsable
  ----------------------------------- -----------------------------------
  Seleccionar modelo                  `ModelSelector`

  Construir contexto                  `ContextBuilder`

  Autorizar herramientas              Orchestrator

  Planificar peticiones               `LLMRequestScheduler`

  Coordinar ejecución técnica         `LLMService`

  Crear y cerrar instancias           `ProviderInstanceManager`

  Resolver implementación             `ProviderAdapterRegistry`

  Validar adaptadores                 `AdapterValidationService`

  Gestionar secretos                  `SecretManager`

  Controlar recursos locales          `ResourceManager`

  Autorizar recuperación/fallback     Orchestrator, con evaluación de
                                      `AgentManager`
  -----------------------------------------------------------------------

## 18. Criterios de aceptación

Un adaptador es apto para habilitación cuando:

-   implementa el contrato común y declara versiones;
-   declara capacidades reales;
-   supera todas las pruebas obligatorias aplicables;
-   es compatible con contrato y plataforma;
-   es seguro para concurrencia;
-   normaliza respuestas y errores;
-   no expone secretos;
-   gestiona cancelación y streaming según sus capacidades;
-   libera recursos correctamente;
-   tiene validación vigente y aprobación para habilitarse.

## 19. Historial de versiones

  -----------------------------------------------------------------------
  Versión                 Fecha                   Descripción
  ----------------------- ----------------------- -----------------------
  0.1                     2026-12-15              Primera versión del
                                                  contrato consolidado a
                                                  partir de las
                                                  decisiones aprobadas

  -----------------------------------------------------------------------
