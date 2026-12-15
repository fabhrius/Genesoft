# LLMService --- Diseño de arquitectura

**Versión:** 0.1\
**Fecha:** 2026-12-15\
**Estado:** Propuesta documentada --- pendiente de incorporación y
revisión en el repositorio

## 1. Propósito

Este documento define el diseño de `LLMService`, el servicio técnico de
la plataforma responsable de comunicar los agentes con proveedores de
modelos de lenguaje (LLM), independientemente del proveedor concreto.

El diseño cubre la coordinación de peticiones, adaptadores, instancias
de proveedor, planificación, recuperación, streaming, cancelación,
persistencia, diagnóstico, validación y ciclo de vida.

`LLMService` forma parte de la plataforma AI Software Development Team.
No contiene lógica de negocio de los proyectos generados ni concede
autoridad operativa a los agentes o al propio modelo.

## 2. Objetivos y principios

-   Desacoplar agentes y lógica de coordinación de los proveedores LLM.
-   Normalizar peticiones, respuestas, errores y eventos de streaming.
-   Permitir varios proveedores y adaptadores, con versiones explícitas.
-   Mantener trazabilidad completa de peticiones e intentos.
-   Evitar duplicaciones accidentales ante reintentos, reinicios o
    resultados inciertos.
-   Aplicar límites de concurrencia y consumo de forma determinista.
-   Mantener separadas planificación, ejecución, diagnóstico y
    recuperación.
-   Permitir streaming y cancelación desde el contrato inicial, aunque
    el MVP utilice principalmente respuestas completas.
-   Mantener la autoridad operativa en el Orquestador y los componentes
    deterministas de la plataforma.

## 3. Fuera de alcance

`LLMService` no:

-   selecciona agentes ni decide qué agente debe trabajar;
-   construye el contexto del agente;
-   selecciona autónomamente el modelo o proveedor;
-   autoriza llamadas a herramientas;
-   ejecuta las herramientas propuestas por el modelo;
-   decide autónomamente un fallback funcional;
-   modifica las reglas de negocio de los proyectos;
-   gestiona los recursos computacionales locales CPU/RAM,
    responsabilidad de `ResourceManager`.

La selección de modelo corresponde a `ModelSelector`; la autorización de
operaciones al Orquestador; la construcción de contexto a
`ContextBuilder`; los recursos locales a `ResourceManager`.

## 4. Posición arquitectónica y responsabilidades

### 4.1 Fachada y coordinación

`LLMService` es la fachada pública y coordinador principal de sus
componentes internos. Recibe peticiones, coordina planificación y
ejecución, obtiene instancias de proveedor, normaliza resultados y
gestiona errores técnicos.

No debe convertirse en una clase monolítica: delega las
responsabilidades especializadas en componentes internos con contratos
explícitos.

### 4.2 Componentes

  -----------------------------------------------------------------------
  Componente                          Responsabilidad principal
  ----------------------------------- -----------------------------------
  `LLMService`                        Fachada, coordinación de peticiones
                                      y comunicación técnica

  `LLMRequestScheduler`               Cola, prioridades, equidad, límites
                                      y despacho

  `ProviderInstanceManager`           Creación, inicialización,
                                      activación, sustitución y cierre de
                                      instancias

  `ProviderAdapterRegistry`           Registro y resolución de
                                      implementaciones de adaptadores

  `LLMProviderAdapter`                Traducción entre contrato común y
                                      protocolo del proveedor

  `AdapterValidationService`          Validación de adaptadores, pruebas
                                      y evidencias

  `SchedulerStateReconciler`          Diagnóstico y
                                      detección/reconciliación de
                                      inconsistencias del scheduler

  `LLMRequestDiagnosticService`       Consultas e informes de diagnóstico
                                      de peticiones

  `PlatformLifecycleManager`          Coordinación del ciclo de vida
                                      global de la plataforma

  `EventPublisher` / Outbox           Publicación fiable de eventos

  Repositorios                        Persistencia y consultas mediante
                                      interfaces
  -----------------------------------------------------------------------

### 4.3 Reglas de dependencia

-   `LLMService` coordina la ejecución.
-   `LLMRequestScheduler` no depende de adaptadores ni proveedores.
-   `ProviderAdapterRegistry` no depende de `ProviderInstanceManager`.
-   `ProviderInstanceManager` utiliza `ProviderAdapterRegistry`.
-   `AdapterValidationService` valida adaptadores sin participar en
    peticiones normales.
-   `LLMRequestDiagnosticService` es de solo lectura.
-   `SchedulerStateReconciler` diagnostica y propone correcciones, pero
    no modifica directamente estados operativos.
-   `PlatformLifecycleManager` coordina ciclos de vida mediante
    contratos explícitos.
-   Las dependencias apuntan a abstracciones y no deben formar ciclos.

### 4.4 Comunicación

Se utilizan dos mecanismos complementarios:

-   **Llamadas directas mediante interfaces:** operaciones que requieren
    respuesta inmediata.
-   **Eventos de dominio:** notificación de cambios y coordinación
    desacoplada.

Los eventos no sustituyen llamadas que requieren una respuesta
inmediata. Las llamadas directas no deben utilizarse para acoplar
componentes que solo necesitan conocer un acontecimiento. Los contratos
se versionan.

### 4.5 Propiedad de datos

Cada componente administra sus datos mediante repositorios y contratos
propios:

-   `LLMService`: peticiones, intentos y resultados.
-   `LLMRequestScheduler`: estado del scheduler, cola y reservas.
-   `ProviderInstanceManager`: instancias y transiciones.
-   `ProviderAdapterRegistry`: metadatos de adaptadores registrados.
-   `AdapterValidationService`: validaciones y referencias a evidencias.
-   `SchedulerStateReconciler`: incidencias de reconciliación.
-   `LLMRequestDiagnosticService`: no posee datos; consulta información
    autorizada.

Los demás componentes no modifican directamente las tablas de otro
componente.

### 4.6 Transacciones

Cada componente administra sus transacciones y garantiza la consistencia
de sus datos. Las operaciones que afectan a varios componentes se
coordinan mediante `LLMService` o `PlatformLifecycleManager`, según
corresponda.

No se utilizan transacciones SQLite distribuidas entre componentes como
mecanismo habitual. Cuando una operación atraviesa límites
transaccionales se emplean estados intermedios, operaciones idempotentes
y recuperación explícita. El estado persistido y su evento
correspondiente se escriben mediante Transactional Outbox cuando
proceda.

## 5. Contratos principales de petición y respuesta

### 5.1 `LLMRequest`

Es una petición lógica e inmutable. Incluye:

-   `request_id`
-   `model_selection`
-   `messages`
-   `parameters`
-   `tools`
-   `response_format`
-   `timeout`
-   `correlation_id`
-   `idempotency_key` (opcional)
-   identidad de agente y proyecto, necesaria para el ámbito de
    idempotencia
-   prioridad autorizada

La selección de modelo debe estar resuelta antes de la ejecución. La
prioridad debe haber sido autorizada por el Orquestador.

### 5.2 `LLMResponse`

Respuesta normalizada con:

-   `request_id`
-   `model_selection`
-   `content`
-   `tool_calls`
-   `finish_reason`
-   `usage` (opcional)
-   `provider_metadata` (opcional)
-   `correlation_id`

Las entradas de `tool_calls` son propuestas del modelo, no instrucciones
autorizadas ni ejecuciones realizadas. Su validación y autorización
siguen correspondiendo al flujo de herramientas y al Orquestador.

### 5.3 Inmutabilidad y versionado

Las estructuras de contrato son inmutables durante una ejecución. Los
esquemas de entrada y salida se versionan. Los adaptadores traducen los
formatos específicos del proveedor al contrato común.

## 6. Adaptadores y proveedores

### 6.1 `LLMProviderAdapter`

Cada adaptador implementa el contrato común para uno o varios
proveedores que compartan protocolo. Ollama y proveedores compatibles
con la API de OpenAI pueden compartir implementación si se verifican las
diferencias relevantes.

Operaciones del contrato:

-   `generate(request)`: respuesta completa.
-   `stream(request)`: eventos normalizados de streaming.
-   `cancel(request_id)`: solicitud de cancelación.
-   `check_availability(model_id=None)`: comprobación de disponibilidad.

Una capacidad no soportada debe declararse explícitamente; el adaptador
no debe simularla.

### 6.2 `AdapterCapabilities`

Capacidades técnicas declaradas por el adaptador:

-   `supports_streaming`
-   `supports_cancellation`
-   `supports_availability_check`
-   `supports_tool_calling`
-   `supports_structured_output`

Se distinguen de las capacidades declaradas por cada modelo en
`ModelDefinition`. `ModelSelector` comprueba compatibilidad antes de
seleccionar; `LLMService` verifica que la operación solicitada está
soportada en ejecución.

### 6.3 `ProviderAdapterRegistry`

Registro explícito para el MVP. Sus responsabilidades son:

-   registrar implementaciones validadas;
-   resolver por `adapter_id` y `adapter_version`;
-   comprobar versión de contrato y compatibilidad de plataforma;
-   rechazar duplicados e incompatibilidades;
-   consultar versiones y estados disponibles.

No crea instancias, no gestiona conexiones y no ejecuta peticiones. No
se introduce carga dinámica de plugins en el MVP.

### 6.4 Versionado de adaptadores

Cada adaptador declara:

-   `adapter_id` estable;
-   `adapter_version` concreta;
-   `contract_version`;
-   versión o intervalo de plataforma compatible;
-   `AdapterCapabilities`.

Estados de ciclo de vida: `ACTIVE`, `DEPRECATED`, `RETIRED`.

`DEPRECATED` impide crear nuevas instancias, pero permite continuar a
las existentes. `RETIRED` impide nuevas instancias y recuperación con
esa versión. No se retira definitivamente una versión mientras existan
instancias activas o dependencias de recuperación que la requieran.

## 7. ProviderDefinition y ProviderInstance

`ProviderDefinition` representa la definición lógica de un proveedor y
referencia `adapter_id`, versión y configuración aprobada.

`ProviderInstance` representa una instancia técnica concreta. Varias
instancias históricas pueden corresponder a una misma definición;
durante una sustitución gradual pueden coexistir una instancia nueva y
otra en retirada.

Campos de `ProviderInstance`:

-   `instance_id` único e inmutable;
-   `provider_id`;
-   `adapter_id`;
-   `adapter_version`;
-   `contract_version`;
-   `configuration_version`;
-   `status`;
-   `created_at`;
-   `initialized_at`;
-   `activated_at`;
-   `closed_at`;
-   `failure_reason`.

Estados:

`CREATED`, `INITIALIZING`, `READY`, `ACTIVE`, `DRAINING`, `CLOSING`,
`CLOSED`, `FAILED`.

No se persisten objetos Python, clientes HTTP ni conexiones. SQLite
conserva identidad, referencias, configuración, estado, fechas, fallos,
historial y eventos.

## 8. ProviderInstanceManager

Componente interno de `LLMService` que administra el ciclo de vida de
las instancias:

-   crear e inicializar;
-   activar una configuración aprobada;
-   sustituir instancias de forma gradual;
-   mantener instancias activas y en retirada;
-   cerrar instancias y liberar recursos;
-   recuperar el estado después de un reinicio.

Una instancia se asocia a una versión inmutable de configuración. Una
actualización crea e inicializa una instancia nueva, la valida y cambia
atómicamente el destino de nuevas invocaciones. Las invocaciones
existentes pueden terminar con la instancia anterior; esta se cierra al
quedar sin operaciones activas.

Solo se permite una actualización simultánea por proveedor. Las
adicionales esperan o se rechazan explícitamente. Si la nueva instancia
falla, no se activa; el proveedor queda `UNAVAILABLE`, sin restaurar
silenciosamente una configuración anterior.

El fallo de inicialización de un proveedor no impide necesariamente el
arranque de toda la plataforma: ese proveedor queda no disponible y
puede someterse a reintento controlado.

### 8.1 Sustitución y circuit breaker

El circuit breaker se mantiene por proveedor, no por instancia o modelo.
La sustitución de instancia no reinicia automáticamente su estado. Si
está `OPEN`, la nueva instancia permanece protegida y solo admite
pruebas controladas según la política del circuito.

Estados del circuit breaker: `CLOSED`, `OPEN`, `HALF_OPEN`. Los umbrales
y tiempos son configurables. Errores de autenticación y solicitudes
inválidas no cuentan como fallos de disponibilidad. En `HALF_OPEN` solo
se permiten pruebas controladas; las peticiones normales esperan.

### 8.2 Reinicio

Las instancias persistidas como activas, listas o drenando antes de una
interrupción se consideran interrumpidas. Se registra el cierre técnico
por interrupción y se crean instancias nuevas con identificadores
nuevos, usando configuración aprobada. No se reutilizan conexiones
anteriores.

## 9. Ciclo de vida de LLMRequest y LLMAttempt

### 9.1 Estados de petición

-   `PENDING`
-   `VALIDATING`
-   `RUNNING`
-   `RETRY_WAIT`
-   `COMPLETED`
-   `FAILED`
-   `CANCELLATION_REQUESTED`
-   `CANCELLED`
-   `UNKNOWN`

`UNKNOWN` representa incertidumbre real sobre si el proveedor procesó la
petición. No equivale a `FAILED` y no debe expirar hasta resolverse.

`RETRY_WAIT` conserva `next_attempt_at`, libera capacidad durante la
espera y vuelve al planificador cuando corresponde.

### 9.2 Separación entre petición e intento

`LLMRequest` representa la operación lógica. `LLMAttempt` representa
cada intento técnico.

Campos de `LLMAttempt`:

-   `attempt_id`
-   `request_id`
-   `provider_instance_id`
-   `model_selection_id`
-   `started_at`
-   `completed_at`
-   `status`
-   `error_code`
-   `retry_number`

Estados del intento: `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`,
`CANCELLED`, `UNKNOWN`.

Los intentos son secuenciales dentro de una petición. Cada nuevo intento
requiere una decisión de reintento válida. El historial no se
sobrescribe. Un fallback es una nueva invocación y no una modificación
del intento anterior.

## 10. Recepción, admisión y ejecución de peticiones

### 10.1 Recepción y admisión

1.  `AgentManager` envía un `LLMRequest` a `LLMService`.
2.  `LLMService` valida estructura y validez básica.
3.  Comprueba idempotencia.
4.  Comprueba que el servicio y el scheduler admiten peticiones.
5.  Registra la petición `PENDING` en SQLite.
6.  La incorpora a `LLMRequestScheduler`.

Si no puede admitirse, devuelve un error normalizado. No se contacta con
el proveedor.

### 10.2 Planificación y despacho

`LLMRequestScheduler`:

1.  selecciona por prioridad efectiva, antigüedad y equidad;
2.  comprueba disponibilidad del proveedor y circuito;
3.  verifica límites globales, por proveedor y por agente;
4.  reserva capacidad atómicamente;
5.  reclama la petición y la pasa a `VALIDATING`;
6.  entrega la petición a `LLMService`.

Si no hay capacidad, permanece pendiente. No se pierde ni duplica.

### 10.3 Validación previa

Antes de contactar al proveedor, `LLMService` comprueba:

-   selección de modelo válida;
-   instancia `ACTIVE` y configuración aprobada;
-   adaptador registrado y compatible;
-   capacidades necesarias;
-   presupuesto temporal vigente;
-   reserva de capacidad válida.

Si falla alguna comprobación, no se contacta al proveedor y se liberan
recursos de forma segura.

### 10.4 Ejecución del intento

1.  Crear `LLMAttempt`.
2.  Registrar proveedor, instancia, modelo y versiones.
3.  Cambiar petición e intento a `RUNNING`.
4.  Entregar `LLMRequest` al adaptador.
5.  El adaptador realiza la comunicación técnica.
6.  `LLMService` recibe respuesta o error y lo normaliza.
7.  Registrar resultado del intento sin sobrescribir intentos
    anteriores.

Se admite respuesta completa o streaming.

### 10.5 Procesamiento de respuesta

`LLMService` valida la estructura, normaliza contenido, `tool_calls`,
`finish_reason` y `usage`, comprueba la correspondencia con petición e
intento, persiste resultado y estados, libera reservas cuando la
finalización está confirmada y entrega `LLMResponse` a `AgentManager`.

Una respuesta incompleta o inválida no se entrega como satisfactoria.
Las propuestas de herramientas no se ejecutan aquí.

## 11. Idempotencia

Ámbito de clave:

`agent_id + project_id + idempotency_key`.

`LLMService` calcula un `request_fingerprint` que incluye selección de
modelo, mensajes, parámetros, herramientas y formato de respuesta.

Reglas:

-   misma clave y misma huella: misma petición lógica;
-   misma clave y huella distinta: `IDEMPOTENCY_CONFLICT`;
-   `COMPLETED`: devolver el resultado persistido sin nueva llamada;
-   `RUNNING`: no duplicar; permitir consultar o esperar;
-   `UNKNOWN`: aplicar las reglas de incertidumbre;
-   reserva de clave atómica en SQLite para evitar duplicación
    concurrente.

Los duplicados reciben referencia a la petición original. Si la original
falla, el duplicado recibe ese resultado; no inicia una segunda
ejecución automáticamente.

Las claves se conservan mientras la petición esté activa y durante un
periodo configurable después de estados terminales. Las peticiones
`UNKNOWN` no expiran hasta resolverse.

## 12. Reintentos y recuperación

Se distinguen tres mecanismos:

1.  **Reintento técnico:** mismo modelo/proveedor ante error
    transitorio; lo gestiona `LLMService` según política.
2.  **Recuperación:** tras interrupción o incertidumbre; `AgentManager`
    evalúa y el Orquestador autoriza.
3.  **Fallback:** nuevo modelo/proveedor preconfigurado y compatible;
    `AgentManager` evalúa, el Orquestador autoriza y `ModelSelector`
    resuelve.

Estrategia de reintento: Exponential Backoff + Jitter, respetando
`Retry-After`, máximo de intentos, máximo de espera y presupuesto
temporal global. Los límites por proveedor no pueden superar los
globales de plataforma.

Clases de recuperación:

-   `RETRYABLE`
-   `NON_RETRYABLE`
-   `CONDITIONAL`
-   `UNKNOWN`

La clasificación no equivale a autorización.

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

Un timeout puede dejar resultado incierto. No se asume que el proveedor
no procesó la petición.

### 12.1 Recuperación tras reinicio

-   `PENDING`: recuperar si sigue autorizada y vigente.
-   `VALIDATING`: repetir validaciones.
-   `RUNNING`: convertir a `UNKNOWN`.
-   `CANCELLATION_REQUESTED`: comprobar cancelación confirmada; si no,
    conservar incertidumbre.
-   Estados terminales: no repetir.
-   `UNKNOWN`: resolver mediante consulta del proveedor si existe;
    reintentar solo con idempotencia remota garantizada. Si no hay
    comprobación ni idempotencia, mantener `UNKNOWN` y solicitar
    decisión del mecanismo de control.

## 13. Límites, concurrencia y circuit breaker

`LLMService` controla límites técnicos externos:

-   concurrencia por proveedor;
-   peticiones por intervalo;
-   tokens cuando el proveedor lo permite;
-   cuotas externas;
-   timeouts;
-   reintentos y esperas;
-   circuit breaker.

Los límites por proveedor están subordinados a máximos globales de
plataforma. `ResourceManager` controla recursos locales CPU/RAM;
`Orchestrator` mantiene límites globales de ejecución.

## 14. LLMRequestScheduler

### 14.1 Responsabilidades

-   mantener cola de pendientes;
-   ordenar por prioridad efectiva y antigüedad;
-   aplicar Aging;
-   proporcionar equidad entre agentes;
-   aplicar límites globales, por proveedor y por agente;
-   reservar y liberar capacidad;
-   gestionar pausa, reanudación, parada y caducidad;
-   reconstruir cola tras reinicio.

No conoce adaptadores ni ejecuta peticiones.

### 14.2 Prioridad y equidad

Prioridades: `LOW`, `NORMAL`, `HIGH`, `CRITICAL`. La prioridad original
no cambia; Aging eleva la prioridad efectiva con el tiempo. `CRITICAL`
tiene preferencia, sin bloquear indefinidamente el resto.

Dentro de una prioridad efectiva se favorece al agente que lleva más
tiempo sin recibir ejecución; dentro del agente, a la petición más
antigua.

### 14.3 Límites de cola

Configurables:

-   máximo global de pendientes;
-   máximo por proveedor;
-   máximo por agente;
-   tiempo máximo en cola.

Si la cola está llena, se rechaza la nueva petición con `QUEUE_FULL`; no
se descartan peticiones existentes. Si una petición caduca en cola, pasa
a `FAILED` con `QUEUE_TIMEOUT` sin contactar al proveedor.

### 14.4 Disponibilidad y circuito

-   `AVAILABLE`: despacho normal.
-   `DEGRADED`: según límites y política configurados.
-   `UNAVAILABLE` o circuito `OPEN`: no se despachan nuevas peticiones.
-   `HALF_OPEN`: solo pruebas controladas; peticiones normales esperan.

Las peticiones pendientes esperan recuperación o caducidad; al agotarse
su tiempo pueden fallar con `PROVIDER_UNAVAILABLE`.

### 14.5 Reservas

La reclamación de petición, reserva de capacidad y transición a
`VALIDATING` se coordinan atómicamente. Las reservas se vinculan a
`request_id` y `attempt_id`, se liberan idempotentemente con motivo
registrado y se reconcilian tras reinicio.

En `RETRY_WAIT` no se conserva capacidad reservada. Una reserva de
ejecución `RUNNING` no se libera solo porque venza un tiempo esperado:
primero se inspecciona el estado real. Si existe incertidumbre, se
conserva y se registra.

Límites globales, de proveedor y de agente se aplican simultáneamente.

### 14.6 Cambios de configuración

Las peticiones `RUNNING` conservan la configuración con la que
comenzaron. `PENDING` y `RETRY_WAIT` utilizan la configuración nueva al
ser evaluadas. Reducir límites no cancela ejecuciones existentes; reduce
progresivamente el despacho. La versión de configuración se registra por
ejecución.

Durante `PAUSED` se pueden admitir nuevas peticiones en cola si respetan
límites. En `STOPPING` y `STOPPED` se rechazan. La admisión y la
comprobación del estado se coordinan atómicamente.

## 15. Ciclo de vida del scheduler

Estados:

-   `RUNNING`
-   `PAUSED`
-   `STOPPING`
-   `STOPPED`

### 15.1 PAUSED

-   Las `PENDING` permanecen en cola sin iniciar nuevas ejecuciones.
-   `RETRY_WAIT` conserva programación y presupuesto.
-   `VALIDATING` puede terminar validación, pero no despacha al
    proveedor mientras siga pausado.
-   `RUNNING` continúa salvo cancelación independiente.
-   Reservas activas se mantienen.
-   Se admiten nuevas peticiones pendientes dentro de los límites.

Al reanudar se comprueban dependencias, peticiones vigentes,
presupuestos, disponibilidad, circuit breaker y límites. Se reconstruyen
reservas necesarias para nuevas ejecuciones. `UNKNOWN` permanece fuera
de la cola normal.

### 15.2 STOPPING y STOPPED

Rechazan nuevas peticiones. Se drenan o cancelan operaciones activas de
forma controlada. Las pendientes se conservan para recuperación. Las
reservas solo se liberan cuando la interrupción está confirmada.

### 15.3 Arranque

El scheduler inicia en `STOPPED`. Verifica dependencias, configuración,
cola y reservas; recupera estados interrumpidos y solo pasa a `RUNNING`
tras activación explícita. `PlatformLifecycleManager` es el único
autorizado para activarlo durante el arranque.

### 15.4 Transiciones

Pausa y reanudación son idempotentes. Una transición se completa solo
cuando se han completado sus pasos obligatorios. Los fallos conservan
progreso y pasos pendientes; no se declara éxito parcial. Máximo una
transición activa, con reclamación atómica en SQLite.

`SchedulerTransition` registra identificador, estados anterior y
objetivo, estado de transición, solicitante, fechas, motivo, pasos
completados/pendientes y error. Estados incluyen `PENDING`,
`IN_PROGRESS`, `COMPLETED`, `FAILED`, `REQUIRES_INTERVENTION`,
`INTERRUPTED`, `PENDING_RESUMPTION` y `CANCELLED`.

Emergency Stop tiene máxima prioridad; `STOPPING` prevalece sobre
pausa/reanudación. Una transición desplazada no se reanuda
automáticamente: se evalúa y puede cancelarse. El estado operativo
persistido es la fuente de verdad; las transiciones explican su
evolución.

### 15.5 Emergency Stop

-   deja de admitir y despachar;
-   solicita cancelación de ejecuciones activas;
-   conserva pendientes;
-   mantiene reservas hasta confirmar interrupción;
-   pasa operaciones inciertas a `UNKNOWN`;
-   bloquea reanudaciones normales;
-   persiste su estado a través de reinicios.

La recuperación exige confirmación explícita del usuario y comprobación
de causa, proveedores, adaptadores, reservas, ejecuciones e
incertidumbres. La confirmación no fuerza reanudación si las condiciones
no son seguras.

## 16. SchedulerStateReconciler y gestión de incidencias

### 16.1 Responsabilidad y autoridad

`SchedulerStateReconciler` detecta, clasifica y documenta
inconsistencias. No tiene autoridad para modificar directamente el
estado operativo.

Separación de responsabilidades:

-   `SchedulerStateReconciler`: identifica y clasifica problemas.
-   `PlatformLifecycleManager`: coordina recuperación durante el
    arranque.
-   `Orchestrator`: autoriza operaciones que requieren decisiones
    operativas.
-   `LLMRequestScheduler`: aplica cambios de estado autorizados.
-   Los procedimientos deterministas y seguros pueden corregir
    automáticamente solo cuando estén previamente definidos. Las
    situaciones inciertas requieren intervención humana.

### 16.2 Clasificación

-   `DETERMINISTIC`: estado correcto deducible inequívocamente mediante
    regla definida.
-   `RECOVERABLE`: existe procedimiento conocido, pero requiere
    autorización.
-   `UNCERTAIN`: no puede determinarse con certeza qué ocurrió; requiere
    intervención.
-   `CRITICAL`: afecta integridad o seguridad; bloquea el scheduler
    hasta resolución.

Cada incidencia registra identificador, componente, descripción,
evidencias y clasificación.

### 16.3 Ciclo de vida

Estados:

`OPEN`, `UNDER_ANALYSIS`, `AWAITING_APPROVAL`, `IN_RESOLUTION`,
`RESOLVED`, `REQUIRES_INTERVENTION`, `CLOSED`.

Una corrección ejecutada no basta para cerrar: se verifica que la
inconsistencia desapareció.

### 16.4 Duplicados y recurrencia

Se utiliza un `fingerprint` basado en tipo, componente y recurso
afectado. Si existe incidencia equivalente abierta, se actualizan
evidencias y fecha de detección. Si una incidencia cerrada reaparece, se
crea una nueva vinculada a la anterior. Se conserva historial de
recurrencias.

Relaciones:

-   `CAUSED_BY`
-   `BLOCKS`
-   `RELATED_TO`
-   `DUPLICATE_OF`

La correlación no se interpreta automáticamente como causalidad.

### 16.5 Severidad y prioridad

Son conceptos separados:

-   **Severidad:** impacto técnico y operativo.
-   **Prioridad:** orden de atención.

Se calculan mediante reglas deterministas configuradas, no mediante
decisiones autónomas del LLM.

### 16.6 Resoluciones

Cada resolución tiene registro independiente:

-   incidencia;
-   procedimiento aplicado;
-   autorización, si procede;
-   componentes y recursos afectados;
-   resultado;
-   verificación posterior;
-   fecha, duración y `correlation_id`.

Si falla, la incidencia permanece abierta y se añaden resultado y
evidencias. No se repiten automáticamente operaciones de resultado
incierto.

### 16.7 Historial y persistencia

El historial es inmutable y cronológico. Cada cambio de estado,
clasificación, severidad, prioridad, relación o resolución crea una
entrada con responsable, fecha, motivo, valores anteriores/nuevos y
`correlation_id`.

Entidades lógicas:

-   `Incident`
-   `IncidentHistory`
-   `IncidentRelation`
-   `IncidentResolution`
-   `IncidentEvidence`

Las actualizaciones del estado y su historial se realizan en la misma
transacción cuando corresponda.

### 16.8 Eventos, notificaciones y métricas

Los cambios relevantes publican eventos mediante `EventPublisher` y
Transactional Outbox. Eventos iniciales:

-   `INCIDENT_DETECTED`
-   `INCIDENT_CLASSIFIED`
-   `INCIDENT_STATUS_CHANGED`
-   `INCIDENT_RELATION_CREATED`
-   `INCIDENT_RESOLUTION_STARTED`
-   `INCIDENT_RESOLUTION_COMPLETED`
-   `INCIDENT_RESOLUTION_FAILED`
-   `INCIDENT_CLOSED`

Las notificaciones consumen eventos y no modifican incidencias.
`CRITICAL` genera notificación inmediata; `UNCERTAIN` que requiere
intervención genera notificación prioritaria; incidencias deterministas
pueden agruparse.

Métricas agregadas: detecciones por categoría/severidad,
abiertas/cerradas, tiempo de resolución, recurrencia, éxito/fallo de
resolución, intervención humana y componentes más afectados. El
consumidor es independiente, idempotente y de consistencia eventual,
como el de métricas del scheduler.

### 16.9 Retención

En el MVP se conservan permanentemente los registros e historial. Las
incidencias cerradas no se eliminan automáticamente. Las evidencias
tienen retención configurable, pero no se eliminan mientras estén
vinculadas a incidencias abiertas, resoluciones pendientes o
investigaciones activas. Las eliminaciones son auditables; las
referencias históricas permanecen.

### 16.10 Diagnóstico e interfaz

La consola incorpora una sección de incidencias con filtros por estado,
severidad, prioridad y componente; detalle y evidencias; historial;
relaciones; resoluciones; intervención requerida y recurrencias.

La interfaz no modifica directamente estados. Autorizaciones y
resoluciones pasan por el Orquestador.

## 17. LLMRequestDiagnosticService

Servicio exclusivamente de consulta:

-   estado de petición e intentos;
-   historial de transiciones;
-   reservas;
-   reintentos;
-   proveedor, instancia y modelo;
-   bloqueos, errores e incertidumbres;
-   informes exportables.

No modifica estados, no ejecuta recuperaciones y no accede directamente
a proveedores. Consulta mediante repositorios y servicios de lectura,
con filtrado de secretos. Las lecturas usan snapshots consistentes e
incluyen `generated_at`. Exportaciones JSON son versionadas y auditadas.

## 18. Streaming

El contrato contempla streaming aunque el MVP pueda usar respuestas
completas.

Eventos normalizados:

-   `STREAM_STARTED`
-   `CONTENT_DELTA`
-   `TOOL_CALL_DELTA`
-   `STREAM_COMPLETED`
-   `STREAM_FAILED`
-   `STREAM_CANCELLED`

`LLMStreamEvent` contiene `request_id`, `event_type`, `sequence`,
`timestamp`, `data` y `error`.

`sequence` lo asigna `LLMService`, incremental por flujo. `data` depende
del evento:

-   `CONTENT_DELTA`: fragmento de texto.
-   `TOOL_CALL_DELTA`: id, índice, `name_delta`, `arguments_delta`,
    `is_complete`.
-   `STREAM_FAILED`: código y mensaje normalizado.
-   `STREAM_COMPLETED`: `finish_reason` y `usage`, si están disponibles.

Los fragmentos de tool call no se ejecutan hasta estar completos y
validados.

### 18.1 Backpressure

Cada invocación dispone de cola limitada, estado y contadores propios.
El productor espera cuando la cola está llena; el consumidor procesa a
su ritmo. Si la espera supera el máximo configurado, se interrumpe de
forma controlada. No se descartan fragmentos silenciosamente.

Si el adaptador no soporta streaming, declara la limitación; no lo
simula.

## 19. Cancelación

Se distinguen tres casos:

1.  Antes de empezar: retirar de cola o marcar cancelada.
2.  Durante generación: solicitar cancelación remota al adaptador.
3.  Después de completar: no puede cancelarse retroactivamente.

Estados de resultado:

-   `CANCELLED`
-   `CANCELLATION_REQUESTED`
-   `ALREADY_COMPLETED`
-   `NOT_FOUND`
-   `FAILED`

`CancellationResult` incluye `request_id`, `status`,
`remote_cancellation_confirmed`, `result_uncertain`, `completed_at` y
`error`.

Para una petición pendiente se retira de la cola y se marca `CANCELLED`.
En ejecución se intenta cancelación remota. Si no puede confirmarse, se
deja constancia de incertidumbre; puede dejarse de consumir o cerrarse
la conexión, pero no se afirma que el proveedor detuvo el procesamiento.

Autoridad: Orquestador autoriza la cancelación de la operación;
`AgentManager` transmite la solicitud; `LLMService` gestiona el ciclo
técnico; el adaptador implementa la particularidad del proveedor.

## 20. Disponibilidad

`ProviderAvailability` contiene:

-   `provider_id`
-   `model_id` opcional
-   `status`
-   `checked_at`
-   `latency` opcional
-   `error`
-   `capabilities_verified`

Estados: `AVAILABLE`, `UNAVAILABLE`, `DEGRADED`, `UNKNOWN`.

Una comprobación positiva es una observación puntual, no una garantía
futura. Se distingue disponibilidad del proveedor, del modelo y
disponibilidad funcional de capacidades como tool calling o structured
output. Las comprobaciones pueden ser periódicas o bajo demanda; las
pruebas funcionales costosas se reservan para validaciones específicas.

## 21. Errores y reintentos técnicos

Cada error normalizado incluye código estable, mensaje genérico,
información técnica interna, `request_id`, `correlation_id` e indicación
de recuperabilidad.

Política inicial:

-   `CONNECTION_ERROR`: reintento si transitorio.
-   `TIMEOUT`: condicionado a certeza sobre procesamiento.
-   `RATE_LIMIT`: reintento respetando `Retry-After`.
-   `AUTHENTICATION_ERROR`: no reintentar automáticamente.
-   `INVALID_REQUEST`: no reintentar automáticamente.
-   `CANCELLED`: no reintentar automáticamente.
-   `MODEL_ERROR` y `PROVIDER_ERROR`: según naturaleza.
-   `RESPONSE_ERROR`: no reintentar automáticamente.

Los límites de intentos y esperas son configurables. `LLMService`
clasifica; `AgentManager` gestiona recuperación funcional; el
Orquestador controla límites y autoriza operaciones.

## 22. Tiempo y presupuestos

Cada petición dispone de presupuesto temporal global independiente del
timeout de cada intento. Incluye validación, espera en cola,
comunicaciones y recepción de respuesta.

Se utiliza reloj monotónico para duraciones y UTC para
persistencia/eventos. Se registran `created_at_utc`, `deadline_at_utc`,
`timeout_budget` y `timeout_remaining_at_shutdown`. Al reiniciar se
recalcula el presupuesto usando UTC y se crea una nueva referencia
monotónica. Inconsistencias requieren reconciliación; no se reanuda
automáticamente una operación incierta.

## 23. Persistencia

SQLite es la fuente de verdad del estado operativo en el MVP.

Registro de petición incluye:

-   `request_id`
-   `agent_id`
-   `project_id`
-   `model_selection_id`
-   `provider_instance_id`
-   `status`
-   `created_at`
-   `started_at`
-   `completed_at`
-   `correlation_id`
-   `idempotency_key`
-   `request_fingerprint`
-   `error_code`, si procede.

Se conserva historial de transiciones. No se guardan automáticamente
mensajes y respuestas completos en el registro operativo. El contenido
íntegro, cuando las políticas de datos lo permitan y sea necesario para
recuperación exacta, se almacena en repositorio protegido separado;
SQLite conserva referencias y huellas. Acceso y retención son
restringidos.

La cola en memoria se reconstruye desde SQLite. La base de datos es la
fuente de verdad; las estructuras en memoria son proyecciones
operativas.

## 24. Métricas

Métricas locales:

-   pendientes y tiempos de espera;
-   atendidas por prioridad y agente;
-   reservas activas/fallidas;
-   rechazos y caducidades;
-   recuperaciones;
-   distribución por proveedor.

Se distinguen métricas agregadas de eventos individuales. El Event Log
permite reconstrucción. El consumidor de métricas es independiente,
idempotente y reanudable; procesa evento, actualización agregada y marca
de procesado en una misma transacción SQLite. Las métricas tienen
retención configurable; su limpieza no afecta al Event Log y queda
registrada.

## 25. Ciclo de vida global y PlatformLifecycleManager

`PlatformLifecycleManager` coordina, no sustituye, los ciclos de vida
internos:

-   inicialización y comprobación de dependencias;
-   recuperación de peticiones e intentos interrumpidos;
-   reconciliación de estados y reservas;
-   inicialización de instancias de proveedor;
-   activación del scheduler cuando sea seguro;
-   apagado ordenado.

Cada componente ejecuta sus propias operaciones mediante contratos
explícitos.

En el arranque, el scheduler inicia `STOPPED`. Las instancias antiguas
no reutilizan conexiones. Las peticiones `RUNNING` se consideran
`UNKNOWN` hasta resolver incertidumbre. No se repiten automáticamente
operaciones externas de resultado incierto.

## 26. Seguridad y observabilidad

-   Los agentes no acceden directamente a proveedores, adaptadores, DB,
    filesystem ni secretos.
-   Las credenciales se obtienen mediante `SecretManager`; nunca se
    incluyen en eventos o logs.
-   Adaptadores reciben solo la configuración y secretos estrictamente
    necesarios.
-   Logs estructurados y eventos incluyen identificadores de
    trazabilidad, no contenido sensible.
-   Se propaga `correlation_id`.
-   Los mensajes expuestos a agentes/usuarios son genéricos; detalles
    técnicos internos permanecen restringidos.
-   Las solicitudes y respuestas completas se almacenan solo conforme a
    políticas explícitas de datos y retención.

## 27. Diagramas

### 27.1 Componentes

``` mermaid
flowchart TB
    AM["AgentManager"]
    PM["PlatformLifecycleManager"]

    subgraph LLM["LLMService"]
        LS["LLMService<br/>Fachada y coordinador"]

        subgraph CORE["Planificación y ejecución"]
            SCH["LLMRequestScheduler"]
            PIM["ProviderInstanceManager"]
        end

        subgraph PROVIDERS["Adaptadores y proveedores"]
            REG["ProviderAdapterRegistry"]
            ADP["LLMProviderAdapter"]
            PROVIDER["Proveedor LLM<br/>Ollama / OpenAI"]
        end

        subgraph SUPPORT["Diagnóstico y reconciliación"]
            REC["SchedulerStateReconciler"]
            DIAG["LLMRequestDiagnosticService"]
        end
    end

    AVS["AdapterValidationService"]
    EVENT["EventPublisher / Outbox"]
    DB[("SQLite")]
    FS[("Evidence Storage")]

    AM -->|"LLMRequest / LLMResponse"| LS
    LS --> SCH
    SCH -->|"Petición admitida"| LS
    LS --> PIM
    PIM --> REG
    REG --> ADP
    ADP --> PROVIDER
    AVS -.->|"Resultados de validación"| REG
    REC -->|"Consulta"| DB
    DIAG -->|"Consulta"| DB
    REC --> FS
    LS --> EVENT
    SCH --> EVENT
    PIM --> EVENT
    EVENT --> DB
    PM -.->|"Ciclo de vida"| LS
    PM -.-> SCH
    PM -.-> PIM
```

### 27.2 Secuencia de ejecución normal

``` mermaid
sequenceDiagram
    autonumber
    participant AM as AgentManager
    participant LS as LLMService
    participant SCH as LLMRequestScheduler
    participant PIM as ProviderInstanceManager
    participant REG as ProviderAdapterRegistry
    participant ADP as Provider Adapter
    participant LLM as LLM Provider
    participant DB as SQLite
    participant EV as EventPublisher

    AM->>LS: submit(LLMRequest)
    LS->>LS: Validar estructura e idempotencia
    LS->>DB: Registrar petición PENDING
    LS->>EV: LLM_REQUEST_ACCEPTED
    LS->>SCH: Admitir petición
    SCH->>SCH: Prioridad, equidad y capacidad
    SCH->>DB: Reservar capacidad y reclamar petición
    SCH-->>LS: Petición admitida
    LS->>LS: Validar selección y presupuesto
    LS->>PIM: Obtener instancia activa
    PIM->>REG: Resolver adapter_id y versión
    REG-->>PIM: Implementación compatible
    PIM-->>LS: Instancia de proveedor
    LS->>DB: Registrar LLMAttempt RUNNING
    LS->>EV: LLM_ATTEMPT_STARTED
    LS->>ADP: generate(LLMRequest)
    ADP->>LLM: Solicitud normalizada
    LLM-->>ADP: Respuesta del proveedor
    ADP-->>LS: LLMResponse normalizada
    LS->>LS: Validar respuesta
    LS->>DB: Persistir resultado y estados
    LS->>DB: Liberar reserva
    LS->>EV: LLM_ATTEMPT_COMPLETED
    LS->>EV: LLM_REQUEST_COMPLETED
    LS-->>AM: LLMResponse
```

### 27.3 Errores y recuperación

``` mermaid
sequenceDiagram
    autonumber
    participant AM as AgentManager
    participant LS as LLMService
    participant SCH as LLMRequestScheduler
    participant ADP as Provider Adapter
    participant LLM as LLM Provider
    participant DB as SQLite
    participant ORC as Orchestrator

    AM->>LS: submit(LLMRequest)
    LS->>SCH: Admitir y planificar
    SCH-->>LS: Petición despachada
    LS->>DB: Crear LLMAttempt RUNNING
    LS->>ADP: generate(request)
    ADP->>LLM: Solicitud

    alt Error técnico recuperable
        LLM-->>ADP: Error transitorio
        ADP-->>LS: Error normalizado
        LS->>DB: Registrar intento FAILED
        LS->>DB: Petición RETRY_WAIT
        LS->>SCH: Programar nuevo intento
        SCH-->>LS: Nuevo despacho
        LS->>ADP: generate(request)
        ADP->>LLM: Nueva solicitud
        LLM-->>ADP: Respuesta
        ADP-->>LS: Respuesta normalizada
        LS->>DB: Registrar resultado COMPLETED
        LS-->>AM: LLMResponse
    else Resultado incierto
        LLM-->>ADP: Conexión interrumpida
        ADP-->>LS: Resultado incierto
        LS->>DB: Registrar petición UNKNOWN
        LS->>DB: Conservar trazabilidad y reservas necesarias
        LS-->>AM: Resultado incierto
    else Error no recuperable
        LLM-->>ADP: Error definitivo
        ADP-->>LS: Error normalizado
        LS->>DB: Registrar petición FAILED
        LS-->>AM: Error normalizado
    end

    opt Se requiere fallback
        AM->>ORC: Proponer cambio de modelo
        ORC-->>AM: Autorizar o rechazar
        AM->>LS: Nueva petición autorizada
    end
```

### 27.4 Streaming

``` mermaid
sequenceDiagram
    autonumber
    participant AM as AgentManager
    participant LS as LLMService
    participant ADP as Provider Adapter
    participant LLM as LLM Provider
    participant Q as Stream Queue

    AM->>LS: stream(LLMRequest)
    LS->>ADP: stream(request)
    ADP->>LLM: Solicitud streaming
    LLM-->>ADP: Inicio del flujo
    ADP-->>LS: STREAM_STARTED
    LS->>Q: Publicar evento

    loop Mientras haya fragmentos
        LLM-->>ADP: Fragmento recibido
        ADP-->>LS: Evento parcial
        LS->>LS: Normalizar y asignar sequence
        LS->>Q: Publicar evento
        Q-->>AM: Entregar evento
    end

    alt Finalización correcta
        LLM-->>ADP: Fin de generación
        ADP-->>LS: STREAM_COMPLETED
        LS->>Q: Publicar evento final
        Q-->>AM: STREAM_COMPLETED
    else Error durante streaming
        ADP-->>LS: STREAM_FAILED
        LS->>Q: Publicar error normalizado
        Q-->>AM: STREAM_FAILED
    else Cancelación
        AM->>LS: cancel(request_id)
        LS->>ADP: cancel(request_id)
        ADP-->>LS: CancellationResult
        LS->>Q: STREAM_CANCELLED
        Q-->>AM: STREAM_CANCELLED
    end
```

### 27.5 Cancelación

``` mermaid
sequenceDiagram
    autonumber
    participant ORC as Orchestrator
    participant AM as AgentManager
    participant LS as LLMService
    participant SCH as LLMRequestScheduler
    participant ADP as Provider Adapter
    participant DB as SQLite

    ORC->>AM: Autorizar cancelación
    AM->>LS: cancel(request_id)
    LS->>DB: Consultar estado

    alt Petición PENDING
        LS->>SCH: Retirar de cola
        SCH-->>LS: Retirada confirmada
        LS->>DB: Estado CANCELLED
        LS-->>AM: CancellationResult
    else Petición RUNNING
        LS->>DB: Estado CANCELLATION_REQUESTED
        LS->>ADP: cancel(request_id)
        alt Cancelación remota confirmada
            ADP-->>LS: CANCELLED
            LS->>DB: Estado CANCELLED
        else Resultado incierto
            ADP-->>LS: Resultado no confirmado
            LS->>DB: Estado UNKNOWN
        end
        LS-->>AM: CancellationResult
    else Petición COMPLETED
        LS-->>AM: ALREADY_COMPLETED
    end
```

## 28. Decisiones pendientes de implementación

Este documento define el diseño y no fija prematuramente todos los
detalles de implementación. Quedan para especificaciones técnicas y
construcción:

-   valores concretos de límites, cuotas, timeouts y reintentos;
-   esquema físico definitivo de tablas e índices;
-   biblioteca y mecanismo concreto de transporte asíncrono;
-   formatos exactos de configuración por proveedor;
-   política detallada de retención de contenido de peticiones y
    respuestas;
-   requisitos cuantitativos de rendimiento y carga;
-   detalles de integración real con cada proveedor;
-   comandos y pantallas concretas de consola.

Estas decisiones deberán respetar los principios y contratos aprobados
aquí y en los ADR relacionados.

## 29. Criterios de aceptación del diseño

-   Los agentes no conocen ni acceden directamente a proveedores.
-   `LLMService` coordina y delega en componentes especializados.
-   Scheduler y adaptadores permanecen desacoplados.
-   Cada petición y cada intento tienen trazabilidad propia.
-   La idempotencia evita duplicaciones concurrentes.
-   `UNKNOWN` no se convierte en fallo ni se reintenta automáticamente.
-   Streaming y cancelación están contemplados en los contratos.
-   Las propuestas de herramientas no se ejecutan desde `LLMService`.
-   Los diagnósticos no modifican estados.
-   La recuperación requiere procedimientos y autorizaciones apropiados.
-   Los cambios persistidos y eventos relacionados mantienen
    consistencia.
-   Las dependencias entre componentes son explícitas y no circulares.

## 30. Historial de versiones

  -----------------------------------------------------------------------
  Versión                 Fecha                   Descripción
  ----------------------- ----------------------- -----------------------
  0.1                     2026-12-15              Primera versión del
                                                  diseño consolidado a
                                                  partir de las
                                                  decisiones aprobadas

  -----------------------------------------------------------------------
