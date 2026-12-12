# Diseño de componentes

**Proyecto:** AI Software Development Team\
**Documento:** `components.md`\
**Versión:** 0.1\
**Fecha:** 2026-12-05\
**Estado:** Aprobado para incorporar al repositorio

------------------------------------------------------------------------

## 1. Propósito

Este documento describe los componentes principales de AI Software
Development Team, sus responsabilidades, límites, relaciones y contratos
de colaboración.

La plataforma coordina agentes basados en modelos de lenguaje para
analizar requisitos, diseñar, implementar, revisar, probar y documentar
aplicaciones software. El objetivo del diseño es mantener una separación
clara entre:

-   El razonamiento y las propuestas realizadas por agentes LLM.
-   El control determinista de la plataforma.
-   Las reglas y servicios de aplicación.
-   Las implementaciones técnicas de infraestructura.
-   Los artefactos y el estado persistente de cada proyecto.

El documento consolida las decisiones adoptadas durante el análisis
arquitectónico. No pretende definir todavía todas las clases, métodos,
esquemas físicos o detalles de implementación.

## 2. Principios de diseño

### 2.1. Control centralizado

Todas las ejecuciones y operaciones relevantes se coordinan mediante el
Orquestador. Los agentes no se invocan directamente entre sí ni disponen
de autoridad para modificar por sí mismos el estado del proyecto.

El Director realiza razonamiento y propone decisiones. El Orquestador
valida las propuestas y utiliza los servicios correspondientes para
aplicarlas.

### 2.2. Separación entre razonamiento y control

Los LLM pueden producir análisis, planes y solicitudes de operaciones.
No constituyen una frontera de seguridad ni una fuente de autoridad
operativa.

Las decisiones relativas a permisos, estados, aprobaciones, límites,
recursos y ejecución efectiva se verifican mediante componentes
deterministas.

### 2.3. Responsabilidades delimitadas

Los componentes deben tener responsabilidades concretas y contratos
explícitos. El Orquestador es el punto central de coordinación, pero no
debe convertirse en una clase monolítica que implemente todas las reglas
y operaciones.

### 2.4. Inversión de dependencias

La lógica de dominio y aplicación no debe depender de tecnologías
concretas. Las implementaciones de SQLite, Git, Docker, proveedores LLM
y mecanismos del sistema operativo se mantienen en infraestructura y se
acceden mediante contratos.

### 2.5. Agentes sin estado privado persistente

Los agentes son stateless. No mantienen memoria privada persistente
entre ejecuciones. El contexto necesario se proporciona explícitamente
en cada invocación a partir de información persistida y autorizada del
proyecto.

### 2.6. Trazabilidad y versionado

Las decisiones, aprobaciones, ejecuciones, configuraciones y
modificaciones relevantes deben quedar registradas. Los artefactos
aprobados no se sobrescriben directamente: cualquier modificación genera
una nueva versión que debe seguir el proceso de revisión
correspondiente.

### 2.7. Extensibilidad pragmática

El MVP utiliza interfaces, contratos y registros explícitos para
permitir incorporar agentes, proveedores, herramientas y mecanismos de
infraestructura adicionales. No se implementará inicialmente un sistema
complejo de plugins dinámicos.

## 3. Arquitectura lógica y capas

La plataforma se organiza en cuatro capas:

  -----------------------------------------------------------------------
  Capa                                Responsabilidad
  ----------------------------------- -----------------------------------
  Dominio                             Entidades, reglas de negocio,
                                      invariantes y estados del dominio.

  Aplicación                          Casos de uso, coordinación,
                                      políticas operativas y contratos de
                                      servicios.

  Infraestructura                     Implementaciones técnicas: SQLite,
                                      Git, Docker, proveedores LLM,
                                      sistema de archivos y protección de
                                      secretos.

  Presentación                        Interacción con el usuario mediante
                                      consola en el MVP.
  -----------------------------------------------------------------------

Las dependencias apuntan hacia el interior. Dominio y aplicación no
conocen implementaciones concretas de infraestructura.

La consola no contiene reglas de negocio: invoca servicios de aplicación
y presenta resultados, estados y notificaciones.

## 4. Vista general de componentes

### 4.1. Aplicación y coordinación

-   `Orchestrator`
-   `ProjectService`
-   `TaskService`
-   `ApprovalService`
-   `WorkflowService`
-   `ExecutionController`
-   `AgentManager`
-   `ContextBuilder`

### 4.2. Agentes

-   `Director`
-   `ProductOwner`
-   `Architect`
-   `Programmer`
-   `Reviewer`
-   `Tester`
-   `Documenter`

### 4.3. Modelos de lenguaje

-   `LLMService`
-   `ModelRegistry`
-   `ModelSelector`
-   Adaptadores de proveedor, inicialmente `OllamaAdapter` y, cuando se
    incorpore, `OpenAIAdapter` u otros.

### 4.4. Herramientas y artefactos

-   `ToolManager`
-   Herramientas autorizadas
-   `ArtifactRepository`
-   `GitService`
-   `WorkspaceManager`

### 4.5. Persistencia, eventos y configuración

-   Repositorios de persistencia
-   `EventPublisher`
-   `Project Event Log`
-   Procesador de eventos
-   `ConfigurationValidator`
-   `SecretManager`

### 4.6. Infraestructura y operación

-   `ResourceManager`
-   `PlatformLifecycleManager`
-   Ejecutor aislado basado en Docker
-   Servicios de observabilidad
-   Servicios de backup y recuperación

## 5. Orchestrator

### 5.1. Responsabilidad

`Orchestrator` es el núcleo de control de la plataforma. Coordina los
casos de uso y conserva la autoridad sobre las operaciones que pueden
afectar al proyecto.

Responsabilidades principales:

1.  Recibir solicitudes del usuario y determinar el caso de uso
    correspondiente.
2.  Identificar el proyecto y el contexto operativo.
3.  Invocar al Director y a los demás agentes a través de
    `AgentManager`.
4.  Validar propuestas de agentes antes de convertirlas en operaciones.
5.  Comprobar permisos, estado del proyecto, aprobaciones, dependencias
    y límites globales.
6.  Delegar operaciones en los servicios especializados.
7.  Coordinar el tratamiento de resultados, errores y eventos.
8.  Solicitar intervención humana cuando sea necesario.
9.  Aplicar las políticas de pausa y Emergency Stop.

El Orquestador no debe implementar directamente persistencia SQL,
ejecución Docker, comunicación con proveedores LLM ni operaciones Git.
Utiliza servicios y contratos especializados.

### 5.2. Autoridad y límites

El Director puede proponer tareas, asignaciones, prioridades,
transiciones y acciones de recuperación. El Orquestador valida cada
propuesta y decide si puede ejecutarse conforme a las reglas y políticas
vigentes.

Los agentes no pueden:

-   Modificar directamente estados del proyecto o de las tareas.
-   Aprobar artefactos o configuraciones.
-   Concederse permisos.
-   Ejecutar herramientas sin autorización.
-   Acceder directamente a bases de datos, repositorios Git, secretos o
    sistema de archivos.

### 5.3. Relación con otros componentes

El Orquestador coordina `ProjectService`, `TaskService`,
`ApprovalService`, `WorkflowService`, `ExecutionController`,
`AgentManager` y los servicios necesarios para cada operación.

La autoridad está centralizada, pero la implementación se distribuye
entre servicios especializados.

## 6. Servicios de aplicación

### 6.1. ProjectService

Gestiona los proyectos:

-   Crear y consultar proyectos.
-   Mantener sus datos administrativos.
-   Consultar su estado y fase.
-   Gestionar las restricciones y preferencias del proyecto.
-   Aplicar operaciones administrativas autorizadas.
-   Mantener la relación con sus artefactos y repositorio.

El MVP permite un único proyecto activo a la vez, conservando proyectos
anteriores para consulta.

### 6.2. TaskService

Gestiona las tareas:

-   Registrar tareas y sus descripciones.
-   Mantener asignaciones y dependencias.
-   Consultar tareas y sus resultados.
-   Aplicar cambios de prioridad autorizados.
-   Registrar cancelaciones y reasignaciones.
-   Verificar condiciones de las tareas antes de su ejecución.

Las dependencias son obligatorias: una tarea no puede comenzar mientras
sus prerrequisitos no estén satisfechos.

### 6.3. ApprovalService

Gestiona aprobaciones humanas y su trazabilidad.

Una solicitud de aprobación identifica como mínimo:

-   Artefacto y versión exacta.
-   Motivo y resumen de los cambios.
-   Agente o componente responsable.
-   Fecha de solicitud.
-   Acciones disponibles: `APPROVE`, `REJECT` y `REQUEST_CHANGES`.
-   Comentarios del usuario.

La aprobación queda vinculada a la versión concreta del artefacto. Si el
artefacto cambia, la aprobación anterior no se extiende automáticamente.

El Director puede analizar una configuración o artefacto y recomendar su
aprobación, pero no puede aprobarlo ni activarlo.

### 6.4. WorkflowService

Gestiona las fases, estados y transiciones del ciclo de vida del
proyecto.

Las fases del MVP son:

1.  `INITIATION`
2.  `REQUIREMENTS`
3.  `ARCHITECTURE`
4.  `IMPLEMENTATION`
5.  `VALIDATION`
6.  `DELIVERY`

Los estados operativos son independientes de la fase:

-   `ACTIVE`
-   `WAITING_APPROVAL`
-   `BLOCKED`
-   `PAUSED`
-   `COMPLETED`
-   `CANCELLED`

`COMPLETED` y `CANCELLED` son terminales en el MVP.

Las transiciones se aplican cuando se cumplen sus condiciones. Las
aprobaciones humanas obligatorias no pueden omitirse. Los retornos a
fases anteriores, por rechazo o defectos, se registran y conservan el
historial de aprobaciones asociado a cada versión.

### 6.5. ExecutionController

Controla la planificación y ejecución efectiva de tareas y operaciones.

Responsabilidades:

-   Determinar qué tareas pueden iniciarse.
-   Respetar dependencias y prerrequisitos.
-   Comprobar el estado del proyecto y las restricciones de ejecución.
-   Coordinar concurrencia y límites globales.
-   Solicitar reservas a `ResourceManager`.
-   Gestionar el ciclo de vida de ejecuciones y contenedores.
-   Aplicar límites de tiempo, cancelación y reintentos.
-   Coordinar la recuperación de ejecuciones interrumpidas.
-   Informar al Orquestador de resultados y situaciones que requieren
    intervención.

La planificación considera prioridades `LOW`, `NORMAL`, `HIGH` y
`CRITICAL`. El Director puede proponer prioridades; el Orquestador y
`ExecutionController` controlan la planificación efectiva. Los cambios
de prioridad se registran. La política debe evitar que las tareas de
baja prioridad queden permanentemente relegadas.

Una prioridad elevada no permite ignorar dependencias, permisos,
aprobaciones ni límites de recursos.

## 7. Gestión de agentes

### 7.1. Catálogo inicial

El equipo inicial está compuesto por:

-   `Director`
-   `ProductOwner`
-   `Architect`
-   `Programmer`
-   `Reviewer`
-   `Tester`
-   `Documenter`

Los perfiles adicionales podrán incorporarse en el futuro sin modificar
el núcleo de coordinación.

### 7.2. Contrato común

Todos los agentes cumplen un contrato común. Conceptualmente incluye:

-   `get_id()`
-   `get_capabilities()`
-   `execute(task, context)`

La interfaz exacta y los tipos se concretarán durante la especificación
técnica.

Cada agente declara capacidades y requisitos. Los permisos efectivos no
se derivan únicamente de esa declaración: el Orquestador aplica las
políticas de autorización.

### 7.3. AgentDefinition

`AgentDefinition` es la definición declarativa y versionada de un
agente. Incluye:

-   Identidad y rol.
-   Instrucciones.
-   Capacidades requeridas y deseables.
-   Herramientas permitidas.
-   Contrato de salida esperado.
-   Configuración aplicable al agente.

La definición no es la implementación Python y no concede por sí misma
permisos operativos.

### 7.4. Implementación y AgentRegistry

Cada agente dispone de una implementación Python que cumple el contrato
común.

`AgentRegistry` mantiene un registro explícito de las implementaciones
disponibles y su correspondencia con las definiciones de agente. La
carga dinámica externa no es necesaria para el MVP.

Antes de activar una versión, el registro y los mecanismos de validación
comprueban la compatibilidad entre:

-   Definición del agente.
-   Implementación Python.
-   Contrato de salida.
-   Capacidades requeridas.
-   Herramientas declaradas y políticas aplicables.

Una incompatibilidad impide activar la versión.

### 7.5. AgentManager

`AgentManager` gestiona el ciclo técnico completo de ejecución de un
agente:

1.  Identificar el agente solicitado.
2.  Localizar su implementación mediante `AgentRegistry`.
3.  Cargar la definición activa correspondiente.
4.  Comprobar compatibilidad.
5.  Seleccionar el modelo.
6.  Solicitar la construcción del contexto.
7.  Ejecutar el ciclo de interacciones con el LLM.
8.  Gestionar solicitudes de herramientas.
9.  Validar la estructura de la respuesta.
10. Producir el resultado final del agente.

El Orquestador autoriza la invocación y controla el estado de la tarea y
los límites globales. `AgentManager` aplica límites propios de la
ejecución del agente, como interacciones LLM, llamadas a herramientas,
duración y reintentos.

### 7.6. Stateless y contexto explícito

Los agentes no conservan memoria privada persistente. Cada invocación
recibe la tarea y el contexto necesario.

La continuidad entre ejecuciones procede de los datos persistidos del
proyecto, los artefactos versionados, las decisiones y el historial
seleccionado por el sistema.

### 7.7. AgentResult

Todos los agentes devuelven un resultado estructurado común,
conceptualmente denominado `AgentResult`, con:

-   `status`
-   `output`
-   `artifacts`
-   `proposals`
-   `requests_for_user`
-   `errors`

Los campos informativos, artefactos, propuestas y solicitudes al usuario
pueden coexistir.

`status` describe el resultado de la ejecución del agente, no
necesariamente el éxito funcional de la tarea. Por ejemplo, un Tester
puede ejecutar correctamente su trabajo y devolver un resultado válido
indicando que las pruebas de la aplicación han fallado.

`AgentManager` valida estructura, tipos y esquema. El Orquestador y los
servicios especializados realizan las validaciones semánticas y
operativas.

### 7.8. Ciclo de interacción LLM y herramientas

El LLM puede devolver una de estas intenciones de interacción:

-   `COMPLETED`
-   `TOOL_REQUEST`
-   `USER_INPUT_REQUIRED`

`AgentManager` controla el ciclo y verifica límites y contratos.

Cuando el LLM solicita una herramienta:

1.  `AgentManager` valida la estructura de la solicitud.
2.  Entrega la solicitud al Orquestador.
3.  El Orquestador verifica permisos, estado, límites y contexto.
4.  Si autoriza la operación, delega su ejecución en `ToolManager`.
5.  El resultado se devuelve a `AgentManager`.
6.  `AgentManager` incorpora el resultado al contexto de interacción y
    continúa o finaliza el ciclo.

El resultado de una herramienta es información para el agente; no
constituye autorización para operaciones posteriores.

### 7.9. Versionado de agentes

Las definiciones tienen estados de ciclo de vida:

-   `DRAFT`
-   `VALIDATED`
-   `APPROVED`
-   `ACTIVE`
-   `DEPRECATED`

Las versiones son inmutables durante una ejecución. Los cambios crean
nuevas versiones y su activación se realiza de forma controlada.

La validación incluye compatibilidad de implementación y contratos,
pruebas automatizadas, respuestas estructuralmente válidas y
comprobación de que el agente no utiliza herramientas fuera de su
catálogo autorizado. La aprobación final corresponde al usuario.

La versión de implementación Python se registra separadamente de la
versión de definición.

Cada ejecución registra su configuración efectiva, incluyendo versión de
definición, instrucciones, implementación, contrato de salida,
modelo/proveedor, parámetros de generación y versiones de herramientas.

Las versiones anteriores aprobadas se conservan. Un rollback solicitado
por el usuario se registra y se aplica únicamente a nuevas ejecuciones
después de comprobar compatibilidad. Las ejecuciones iniciadas no
cambian de versión. Las versiones `DEPRECATED` no se usan en nuevas
ejecuciones, pero se conservan mientras existan referencias históricas.

## 8. Modelos de lenguaje

### 8.1. Separación de responsabilidades

Los agentes no conocen directamente proveedores ni clientes específicos.
La comunicación con modelos se realiza a través de `LLMService`.

Los componentes internos utilizan contratos normalizados, independientes
de los formatos particulares de Ollama, OpenAI u otros proveedores.

### 8.2. ModelDefinition y ModelRegistry

`ModelDefinition` describe un modelo, su proveedor y sus características
verificadas, entre ellas:

-   Uso de herramientas.
-   Capacidad de razonamiento.
-   Generación de código.
-   Tamaño de contexto.
-   Límite de generación.
-   Otras capacidades relevantes para seleccionar el modelo.

`ModelRegistry` mantiene el catálogo de modelos y sus características.

Las capacidades deben basarse en información verificada y pruebas
disponibles, no únicamente en afirmaciones declarativas del proveedor.

### 8.3. AgentModelAssignment y ModelSelector

`AgentModelAssignment` define el modelo asignado a un agente.

`ModelSelector` determina qué modelo debe utilizarse y comprueba que
cumple los requisitos obligatorios declarados por el agente. Se
distinguen capacidades obligatorias y deseables.

En el MVP, la selección se basa principalmente en asignaciones
configuradas por agente. La selección dinámica avanzada según coste,
disponibilidad, complejidad o rendimiento queda para una evolución
posterior.

Se pueden configurar modelos alternativos previamente. Solo se utilizará
un alternativo si satisface los requisitos de capacidad. Si no existe
una alternativa compatible, la ejecución falla de forma controlada y se
informa al Orquestador.

Se registra el modelo realmente utilizado y si se aplicó un fallback.

### 8.4. LLMService y adaptadores

`LLMService` gestiona las solicitudes a los modelos y encapsula la
comunicación con proveedores.

Los adaptadores implementan la integración concreta, por ejemplo:

-   `OllamaAdapter`
-   `OpenAIAdapter`

Ollama será el proveedor inicial. La arquitectura no queda limitada a un
único proveedor ni a un único modelo.

`LLMService` gestiona también las restricciones de los proveedores:

-   Concurrencia de solicitudes.
-   Límites de solicitudes y tokens.
-   Cuotas de uso.
-   Disponibilidad.
-   Esperas y reintentos controlados.

Estos límites son distintos de los recursos locales administrados por
`ResourceManager`.

Un fallo de comunicación, timeout o desconexión puede dejar incierto si
el proveedor llegó a procesar una solicitud. El sistema no debe tratar
automáticamente toda pérdida de respuesta como prueba de que la
operación no ocurrió.

### 8.5. Parámetros y trazabilidad

La ejecución registra proveedor, modelo, parámetros de generación y
configuración efectiva.

La trazabilidad de configuración no garantiza reproducibilidad bit a bit
de las respuestas de un LLM.

## 9. Construcción del contexto

### 9.1. ContextBuilder

`ContextBuilder` es un componente independiente encargado de construir
el contexto de cada ejecución de agente.

Recopila información autorizada y relevante, prioriza su inclusión y
controla el tamaño total conforme al límite del modelo seleccionado.

Debe:

-   Reservar espacio para instrucciones y respuesta.
-   Respetar límites de contexto.
-   Priorizar información según relevancia.
-   No descartar silenciosamente información obligatoria.
-   Informar si el contexto necesario no cabe.
-   Registrar referencias y metadatos de los elementos utilizados.

`ContextBuilder` no decide permisos. El Orquestador controla qué
información puede consultarse y entregarse.

### 9.2. Flujo de construcción

`AgentManager` selecciona el modelo y conoce sus límites. Solicita a
`ContextBuilder` la preparación del contexto y comprueba que el
resultado es válido antes de enviarlo al proveedor LLM.

Los agentes no consultan directamente SQLite, Git ni el sistema de
archivos para obtener contexto.

### 9.3. Registro del contexto

Por defecto se registran metadatos y referencias: documentos, artefactos
y versiones, criterios de selección, tamaños y límites aplicados.

No se conserva automáticamente el contexto completo. La captura completa
podrá habilitarse para auditoría o depuración bajo políticas de
seguridad y conservación.

El historial conversacional del usuario con el Director se asocia al
proyecto, pero no se incorpora íntegramente a cada ejecución.
`ContextBuilder` selecciona los mensajes relevantes.

## 10. Herramientas

### 10.1. ToolManager

`ToolManager` localiza y ejecuta las herramientas disponibles. No
sustituye la autorización del Orquestador.

El catálogo permitido para cada agente se declara en `AgentDefinition`,
pero el Orquestador verifica cada solicitud considerando el proyecto, la
tarea, el estado, los permisos y las políticas vigentes.

### 10.2. Contratos de herramientas

Cada herramienta declara:

-   Identificador y descripción.
-   Contrato de entrada y salida.
-   Esquema de parámetros.
-   Tipos y restricciones.
-   Resultado esperado.
-   Errores controlados.
-   Versión del contrato.

Los contratos están versionados.

Se priorizan herramientas genéricas cuando el comportamiento, permisos y
validaciones son comunes. Se utilizan herramientas especializadas cuando
las reglas o riesgos son distintos. Se evitará crear una herramienta
diferente para cada operación sin justificación.

### 10.3. Clasificación y efectos

Las herramientas se clasifican inicialmente en:

-   `READ`: consultas que no modifican el estado compartido.
-   `WRITE`: operaciones que producen modificaciones o efectos.

Algunas operaciones, como ejecutar pruebas, pueden producir archivos
temporales aunque no modifiquen artefactos compartidos. Sus efectos
deben declararse y controlarse.

No toda operación `WRITE` requiere aprobación humana. Las políticas
determinan los requisitos según operación, artefacto, fase y permisos.

Los artefactos aprobados nunca se sobrescriben directamente. Toda
modificación produce una nueva versión que debe validarse e integrarse
de forma controlada.

### 10.4. Ejecución síncrona y asíncrona

Las herramientas pueden ejecutarse de forma síncrona o asíncrona.

Una ejecución asíncrona dispone de identificador único y estados como
`PENDING`, `RUNNING`, `COMPLETED`, `FAILED` y `CANCELLED`. Debe permitir
consultar estado y resultado, solicitar cancelación cuando sea posible y
aplicar límites.

Las ejecuciones asíncronas se persisten. Tras un reinicio, el
Orquestador inspecciona operaciones interrumpidas y decide si pueden
reanudarse, repetirse o requieren intervención.

Las operaciones con efectos relevantes utilizan identificadores de
operación e idempotencia cuando corresponda. Si el resultado es
incierto, se conserva esa incertidumbre y no se repite automáticamente
una operación potencialmente duplicable.

## 11. Planificación, recursos y espacios de trabajo

### 11.1. Planificación de tareas

El Director propone tareas, asignaciones y prioridades. El Orquestador
valida las propuestas. `ExecutionController` controla la planificación
efectiva.

Prioridades disponibles:

-   `LOW`
-   `NORMAL`
-   `HIGH`
-   `CRITICAL`

La planificación respeta obligatoriamente:

-   Dependencias y prerrequisitos.
-   Recursos disponibles.
-   Permisos y aprobaciones.
-   Estado del proyecto.
-   Límites de concurrencia.
-   Prevención de inanición de tareas de baja prioridad.

Los cambios de prioridad se registran. Una prioridad nunca permite
saltarse condiciones de seguridad o dependencias.

### 11.2. ResourceManager

`ResourceManager` administra los recursos locales de la plataforma.

Responsabilidades:

1.  Mantener información sobre recursos disponibles y utilizados.
2.  Comprobar disponibilidad antes de iniciar ejecuciones.
3.  Reservar recursos para operaciones autorizadas.
4.  Liberar reservas al finalizar o cancelar.
5.  Impedir que una ejecución supere los límites configurados.
6.  Informar al Orquestador cuando no existan recursos suficientes.

El MVP utiliza un presupuesto global configurable para evitar que
ejecuciones concurrentes consuman toda la capacidad del equipo.

Los recursos considerados incluyen CPU, memoria RAM, disco, contenedores
y capacidad de concurrencia local. Los límites efectivos de CPU y
memoria se aplican mediante Docker, no únicamente mediante
comprobaciones en Python.

`ExecutionController` solicita las reservas necesarias antes de iniciar
ejecuciones relevantes. La indisponibilidad de recursos puede dejar
tareas pendientes de ejecución.

Los límites de proveedores LLM son responsabilidad de `LLMService`, no
de `ResourceManager`.

### 11.3. WorkspaceManager

`WorkspaceManager` administra los espacios de trabajo temporales
asociados a tareas.

Responsabilidades:

-   Crear espacios aislados por tarea.
-   Mantenerlos durante el tiempo necesario.
-   Conservar resultados que deban integrarse o entregarse.
-   Limpiar temporales y recursos obsoletos de forma controlada.
-   Recuperar espacios abandonados tras cierres inesperados.

La limpieza no puede eliminar artefactos versionados ni resultados que
deban conservarse.

### 11.4. Docker y ejecución aislada

Docker es el mecanismo de aislamiento del MVP. `ExecutionController`
gestiona el ciclo de ejecución y aplica las políticas de recursos y
cancelación.

Docker no garantiza aislamiento absoluto. Se aplicarán configuraciones
restrictivas, privilegios mínimos, acceso controlado a archivos y red
limitada.

Las imágenes base serán controladas y versionadas; no se dependerá de
etiquetas flotantes como `latest`. Se registrarán las versiones de
imagen utilizadas.

Las dependencias de los proyectos se declararán en `requirements.txt`,
`pyproject.toml` u otro mecanismo adecuado, con versiones fijadas o
acotadas. La instalación se realizará dentro del entorno aislado,
utilizando fuentes autorizadas y límites de tiempo y recursos.

Por defecto, los contenedores no tendrán acceso libre a Internet.
Cualquier acceso externo deberá autorizarse explícitamente para la tarea
y limitarse a destinos permitidos.

Las dependencias de cada proyecto son independientes de las dependencias
de la plataforma.

## 12. Artefactos, Git y repositorios

### 12.1. ArtifactRepository

El repositorio de artefactos gestiona los documentos y archivos
producidos por el proyecto, sus versiones y referencias.

Los agentes no acceden directamente al repositorio ni al sistema de
archivos compartido. Solicitan operaciones mediante herramientas
autorizadas.

### 12.2. GitService

Cada proyecto generado dispone de un repositorio Git independiente del
repositorio de la plataforma.

`GitService` encapsula las operaciones Git locales. Los agentes no
ejecutan comandos Git directamente.

Estrategia inicial:

-   `main` representa la versión estable compartida.
-   Cada tarea modificadora trabaja en una rama o espacio aislado.
-   Los cambios se revisan y validan antes de integrarse.
-   Los cambios rechazados no afectan a `main`.
-   La integración detecta conflictos y evita sobrescrituras
    silenciosas.

Las dependencias entre tareas se tienen en cuenta para evitar integrar
cambios sobre una base desactualizada.

Los documentos, configuraciones y código se versionan en Git cuando
corresponda. La base de datos conserva estado operativo, aprobaciones,
referencias e historial de ejecución.

## 13. Persistencia y eventos

### 13.1. Persistencia

El MVP utiliza SQLite, apropiado para una aplicación local de un solo
usuario.

La capa de persistencia permanece desacoplada para facilitar una futura
migración a PostgreSQL.

La base de datos almacena, entre otros:

-   Proyectos y estado operativo.
-   Tareas, dependencias y asignaciones.
-   Aprobaciones.
-   Configuración operativa y versiones activas.
-   Ejecuciones y operaciones asíncronas.
-   Eventos y estado de procesamiento.
-   Referencias a artefactos y repositorios.

Se utilizan repositorios especializados, por ejemplo
`ProjectRepository`, `TaskRepository`, `ApprovalRepository`,
`ExecutionRepository` y `EventRepository`.

Los servicios de aplicación utilizan estos repositorios. El Orquestador
no conoce SQL y los agentes no acceden directamente a la base de datos.

### 13.2. Project Event Log

`Project Event Log` conserva un historial persistente y cronológico de
acontecimientos relevantes.

El registro es append-only desde el punto de vista lógico: los eventos
históricos no se modifican ni eliminan silenciosamente. Las correcciones
se registran como nuevos eventos.

Cada evento contiene, según corresponda:

-   Identificador único.
-   Proyecto y tarea relacionados.
-   Tipo.
-   Fecha y hora.
-   Origen.
-   Datos relevantes.
-   Referencias a artefactos.

Categorías iniciales:

-   `PROJECT`
-   `TASK`
-   `AGENT`
-   `TOOL`
-   `APPROVAL`
-   `ARTIFACT`
-   `EXECUTION`
-   `ERROR`

No es necesario registrar cada mensaje o interacción LLM como evento de
proyecto. Se registran los acontecimientos operativamente relevantes.

### 13.3. Estado actual e historial

El estado operativo actual se mantiene en las entidades de la base de
datos. El Event Log conserva el historial de acontecimientos.

Cuando una operación cambia el estado y genera un evento
correspondiente, ambos cambios deben mantenerse coherentes en una misma
transacción cuando aplique.

Se utilizará control de concurrencia optimista mediante versiones de las
entidades modificables. Una actualización solo se aplica si la versión
leída sigue vigente. Los conflictos se rechazan y se coordinan mediante
el Orquestador.

### 13.4. Publicación y procesamiento de eventos

Los componentes publican eventos mediante una interfaz común
`EventPublisher`.

Los servicios de aplicación publican eventos derivados de sus
operaciones. La infraestructura informa de resultados técnicos
relevantes. Los agentes no publican eventos directamente: sus resultados
pasan por `AgentManager` y el Orquestador.

Se distinguen eventos de dominio, por ejemplo `PROJECT_CREATED` y
`TASK_COMPLETED`, y eventos técnicos, por ejemplo
`LLM_PROVIDER_UNAVAILABLE` y `EXECUTION_TIMEOUT`. Ambos utilizan el
mismo mecanismo de publicación y persistencia.

La comunicación entre componentes combina:

-   Llamadas directas para operaciones que necesitan respuesta
    inmediata.
-   Eventos internos para notificar acontecimientos y desacoplar
    consumidores.

El MVP no necesita un broker externo como RabbitMQ o Kafka.

### 13.5. Recuperación y entrega de eventos

Se utilizará el patrón Transactional Outbox: el cambio de estado y el
evento correspondiente se registran en la misma transacción SQLite
cuando corresponda. Un procesador independiente gestiona los eventos
pendientes.

Cada evento tiene identificador único. Cada consumidor registra los
eventos procesados y debe ser idempotente.

Los fallos de procesamiento se registran y reintentan con backoff y
máximo configurable. Al agotar los reintentos, el procesamiento queda
marcado como `FAILED` y disponible para intervención o recuperación
manual. El evento original se conserva.

Se garantiza el orden dentro de una entidad o agregado cuando sea
necesario, por ejemplo dentro de un proyecto o tarea, pero no se exige
un orden global entre todos los eventos.

Las prioridades de atención de eventos son `LOW`, `NORMAL`, `HIGH` y
`CRITICAL`. La prioridad puede influir en el orden de atención o
provocar la detención de operaciones afectadas, pero nunca concede
autoridad.

Los eventos no invocan directamente al Director. El Orquestador recibe
la notificación, decide si necesita análisis, prepara contexto
autorizado, solicita una propuesta y valida su aplicación.

### 13.6. Consultas y retención

El Event Log permite consultas por proyecto, tarea, tipo, prioridad y
fecha. Se incorporan índices adecuados.

Los datos de procesamiento de cada consumidor se mantienen separados del
evento original.

No se prevén archivado ni particionamiento para el MVP. El Event Log no
tiene eliminación automática.

## 14. Configuración

### 14.1. Categorías

La configuración se separa en tres categorías:

1.  **Plataforma:** rutas, base de datos, Docker, límites globales y
    concurrencia.
2.  **Agentes y modelos:** instrucciones, capacidades, herramientas,
    proveedores, asignaciones y parámetros.
3.  **Proyectos:** preferencias y restricciones propias de cada
    proyecto.

Los secretos y credenciales no se almacenan en la configuración
ordinaria; se gestionan mediante `SecretManager`.

### 14.2. Formato y precedencia

La configuración declarativa se mantiene en YAML o JSON y se versiona en
Git cuando corresponda. El estado operativo, aprobaciones, activaciones
y referencias a ejecuciones se conservan en SQLite.

La precedencia es:

-   La plataforma establece límites y políticas superiores.
-   La configuración del agente define características y valores
    predeterminados.
-   El proyecto puede personalizar dentro de los límites superiores.

Una configuración de nivel inferior no puede ampliar permisos ni superar
restricciones de seguridad de niveles superiores.

### 14.3. ConfigurationValidator

`ConfigurationValidator` es independiente y comprueba:

-   Validación estructural: formato, tipos, campos obligatorios y
    restricciones.
-   Validación semántica: compatibilidad, dependencias, permisos y
    disponibilidad.

El Orquestador utiliza el validador y controla la activación.

Los campos obligatorios se declaran explícitamente. Los opcionales
disponen de valores predeterminados documentados y versionados.

La configuración efectiva completa utilizada por una ejecución queda
registrada.

### 14.4. Versionado y activación

Los cambios de configuración no afectan a ejecuciones ya iniciadas. Las
nuevas configuraciones se validan antes de activarse.

Los cambios que afectan al comportamiento de agentes requieren
aprobación humana. El Director puede analizarlos y recomendarlos, pero
no aprobarlos ni activarlos.

Se conservan las versiones anteriores y se registran las modificaciones.

Los esquemas de configuración también se versionan. Se identifican
incompatibilidades. Las migraciones automáticas se limitan a cambios
sencillos y seguros; si una migración no puede realizarse con seguridad,
la activación se impide.

### 14.5. Entornos

Se contemplan entornos `DEVELOPMENT`, `TEST` y `PRODUCTION`, con
configuraciones diferenciadas para proveedores, límites, rutas, logs y
contenedores.

Los entornos de desarrollo y prueba no deben acceder a recursos o datos
de producción. El MVP no requiere instalaciones separadas.

## 15. Secretos y seguridad

### 15.1. SecretManager

`SecretManager` gestiona los secretos y credenciales de forma
independiente de la configuración ordinaria.

En el MVP, únicamente el usuario puede introducir, modificar o eliminar
secretos. Los agentes pueden solicitar el uso de un secreto, pero no
gestionarlo.

Los secretos se cifran en reposo mediante una clave protegida por el
sistema operativo. En Windows se utilizará inicialmente DPAPI,
manteniendo el mecanismo intercambiable.

### 15.2. Metadatos y ciclo de vida

Se conservan metadatos como:

-   Identificador.
-   Nombre y finalidad.
-   Fecha de creación y modificación.
-   Estado `ACTIVE` o `REVOKED`.
-   Referencias a proyectos y ejecuciones autorizados.

El valor del secreto nunca se incluye en eventos ni logs.

Revocar un secreto impide nuevos usos. Las ejecuciones en curso siguen
una política explícita y podrán detenerse si la seguridad lo requiere.

### 15.3. Autorización y entrega

El Orquestador comprueba que el secreto está activo, que pertenece al
ámbito adecuado y que la ejecución está autorizada para utilizarlo.

Los agentes no consultan directamente el almacén de secretos.

La entrega a contenedores se realizará mediante archivos temporales
protegidos, de solo lectura y accesibles únicamente a la ejecución
autorizada. Se eliminarán al finalizar y se contemplará la limpieza tras
cierres inesperados.

Las variables de entorno no serán el mecanismo general de entrega de
secretos debido al riesgo de exposición.

### 15.4. Mínimo privilegio

Los permisos se limitan por proyecto y, cuando corresponda, por tarea o
ejecución.

Los agentes y procesos reciben únicamente las capacidades necesarias.
Las operaciones se validan en el Orquestador, independientemente de las
instrucciones del LLM.

Docker se configura con privilegios mínimos, acceso controlado a
archivos y red restringida.

## 16. Observabilidad

### 16.1. Logs técnicos

Los logs técnicos se mantienen separados del Project Event Log.

Son estructurados e incluyen, cuando corresponda:

-   Timestamp.
-   Nivel `DEBUG`, `INFO`, `WARNING`, `ERROR` o `CRITICAL`.
-   Componente.
-   Identificadores de proyecto, tarea y ejecución.
-   Mensaje y detalles controlados.

No se registran contraseñas, claves API, secretos ni contexto sensible
de agentes.

### 16.2. Correlación

Un `correlation_id` acompaña operaciones relacionadas a través de
agentes, LLM, herramientas, tareas y eventos.

Se conservan también los identificadores específicos, como `project_id`,
`task_id`, `execution_id`, `agent_id` y `event_id`.

### 16.3. Métricas

El MVP incorpora métricas básicas locales, consultables desde la
consola. No requiere Prometheus ni Grafana.

Métricas iniciales:

-   Ejecuciones por agente.
-   Duración.
-   Éxitos y fallos.
-   Llamadas LLM.
-   Tokens, cuando estén disponibles.
-   Reintentos.
-   Tiempos de espera en colas.
-   CPU y memoria de contenedores.

### 16.4. Trazas

Cada ejecución dispone de una traza básica con spans para operaciones
internas relevantes.

Se registran duración, resultado, errores e identificadores
relacionados. Las trazas se vinculan mediante `correlation_id`.

No se requiere OpenTelemetry en el MVP, aunque el diseño debe permitir
incorporarlo posteriormente.

### 16.5. Retención

La retención de logs técnicos y trazas es configurable. El Event Log no
se elimina automáticamente. Las métricas se conservan mientras su
volumen sea razonable; las agregaciones pueden incorporarse más
adelante.

## 17. Interfaz de usuario y conversación

### 17.1. Consola

La consola es la interfaz inicial y pertenece a la capa de presentación.
No contiene reglas de negocio.

Incluye áreas para:

-   Proyectos.
-   Ejecución y progreso.
-   Aprobaciones.
-   Intervención manual.
-   Configuración.
-   Diagnóstico.

Las operaciones largas son asíncronas y devuelven un identificador de
ejecución. El usuario puede consultar estado y progreso, continuar
utilizando otros comandos y solicitar cancelación cuando la operación lo
permita.

### 17.2. Interacción con el Director

El usuario puede conversar directamente con el Director, pero siempre a
través del Orquestador.

El Orquestador identifica el proyecto y contexto, decide si consulta al
Director o ejecuta un servicio, prepara contexto autorizado y valida
cualquier propuesta recibida.

El Director no adquiere autoridad operativa por mantener una
conversación directa con el usuario.

El historial conversacional se asocia al proyecto. `ContextBuilder`
selecciona qué mensajes son relevantes para cada ejecución; no se
incorpora automáticamente todo el historial.

### 17.3. Notificaciones

Las notificaciones internas se generan a partir de eventos y se
conservan de forma persistente.

Estados:

-   `UNREAD`
-   `READ`
-   `DISMISSED`

Las notificaciones críticas se presentan inmediatamente. Descartar una
notificación no elimina el evento original.

El MVP no requiere correo electrónico ni notificaciones externas.

### 17.4. Emergency Stop

Existe un mecanismo global `Emergency Stop`, distinto de pausar un
proyecto.

Al activarse:

-   Se impide iniciar nuevas tareas y ejecuciones.
-   Se solicitan cancelaciones controladas de operaciones en curso.
-   Se bloquean nuevas invocaciones de agentes y herramientas.
-   Se conservan resultados e historial.
-   Se inspeccionan las operaciones interrumpidas.

La reanudación requiere intervención explícita del usuario.

Tras un Emergency Stop o reinicio, la recuperación parte de un estado
seguro. Las operaciones se clasifican como completadas, canceladas o
inciertas. El Orquestador evalúa la situación, puede consultar al
Director para obtener una propuesta y requiere confirmación del usuario
antes de reactivar el trabajo autorizado.

Las operaciones externas o de resultado incierto no se repiten
automáticamente sin comprobar idempotencia y seguridad.

## 18. Ciclo de vida de la plataforma

`PlatformLifecycleManager` gestiona el ciclo de vida de la plataforma,
independiente del ciclo de vida de los proyectos.

### 18.1. Inicio

Durante el inicio:

-   Carga y valida configuración.
-   Comprueba dependencias y servicios necesarios.
-   Verifica persistencia y disponibilidad de componentes.
-   Detecta operaciones y ejecuciones interrumpidas.
-   Recupera eventos pendientes de procesamiento.
-   Comprueba condiciones de seguridad antes de aceptar nuevos trabajos.

### 18.2. Recuperación

Las ejecuciones interrumpidas y operaciones de resultado incierto se
inspeccionan. No se repiten automáticamente operaciones que puedan
producir efectos duplicados.

La recuperación se coordina con el Orquestador y los servicios
responsables.

### 18.3. Apagado ordenado

Durante el apagado:

-   Se dejan de aceptar nuevos trabajos.
-   Se permite terminar operaciones en curso cuando sea seguro.
-   Se cancelan controladamente las restantes cuando corresponda.
-   Se persiste el estado.
-   Se liberan recursos y se cierran servicios.

Una interrupción inesperada debe poder detectarse en el siguiente
inicio.

## 19. Backup y recuperación

El MVP incorpora copias de seguridad locales configurables y un
procedimiento de restauración probado.

Se contemplan:

-   Base de datos SQLite.
-   Repositorios Git y sus historiales.
-   Configuraciones versionadas y aprobadas.
-   Secretos cifrados y protegidos.

Las copias deben representar un estado coherente del proyecto. El
proceso coordina los elementos relacionados y registra qué versiones se
respaldaron, evitando que una copia de SQLite haga referencia a
artefactos que no están incluidos en el backup.

La restauración comprueba integridad y compatibilidad antes de
aplicarse.

No se requiere alta disponibilidad ni infraestructura compleja de backup
para el MVP.

## 20. Dependencias y actualizaciones

Se distinguen dos ámbitos:

### 20.1. Dependencias de la plataforma

Las dependencias Python y herramientas de la plataforma tienen versiones
controladas. Las actualizaciones son explícitas y no se realizan
automáticamente mientras la plataforma está trabajando.

Antes de actualizar se comprueba compatibilidad y disponibilidad de una
copia de seguridad.

### 20.2. Dependencias de proyectos generados

Cada proyecto declara sus dependencias de forma independiente. Se
instalan y ejecutan dentro de su entorno aislado, con versiones fijadas
o acotadas y fuentes autorizadas.

La actualización de dependencias de un proyecto no debe modificar las
dependencias de la plataforma ni las de otros proyectos.

## 21. Estrategia de pruebas de la plataforma

La plataforma se prueba de forma independiente de las aplicaciones que
genera.

Niveles de prueba:

1.  **Unitarias:** entidades, servicios, validaciones y reglas.
2.  **Integración:** interacción entre Orquestador, AgentManager,
    LLMService, persistencia, Git y Docker.
3.  **Contratos:** cumplimiento de interfaces por agentes, herramientas,
    proveedores y componentes.
4.  **Sistema:** flujos completos desde la creación del proyecto hasta
    la entrega.
5.  **Seguridad:** permisos, aislamiento, secretos y restricciones de
    ejecución.
6.  **Recuperación:** reinicios, interrupciones, operaciones inciertas y
    restauración de backups.

Se priorizan pruebas automatizadas y reproducibles. Las pruebas
unitarias utilizarán dobles de prueba cuando corresponda para no
depender innecesariamente de Ollama, Docker u otros servicios externos.

Las pruebas de integración y sistema podrán utilizar los servicios
reales en entornos controlados.

## 22. Extensibilidad

El MVP define puntos de extensión explícitos mediante interfaces,
contratos y registros.

Se debe poder incorporar progresivamente:

-   Nuevos agentes mediante `AgentDefinition`, implementación y
    `AgentRegistry`.
-   Nuevos proveedores LLM mediante adaptadores y definiciones de
    modelo.
-   Nuevas herramientas mediante contratos y registro.
-   Nuevos mecanismos de persistencia.
-   Nuevos mecanismos de ejecución aislada.
-   Nuevos lenguajes de programación para aplicaciones generadas.
-   Nuevas interfaces de presentación.

No se implementará inicialmente un sistema complejo de plugins
dinámicos. La extensibilidad se resolverá mediante contratos y registros
controlados, evitando introducir complejidad innecesaria en el MVP.

## 23. Relaciones principales entre componentes

La siguiente vista resume las relaciones de coordinación. No representa
todos los detalles de infraestructura ni todas las dependencias de
repositorios.

``` mermaid
flowchart TD
    User[Usuario] --> UI[Consola]
    UI --> OR[Orchestrator]

    OR --> PS[ProjectService]
    OR --> TS[TaskService]
    OR --> AS[ApprovalService]
    OR --> WS[WorkflowService]
    OR --> EC[ExecutionController]
    OR --> AM[AgentManager]

    AM --> AR[AgentRegistry]
    AM --> MS[ModelSelector]
    AM --> CB[ContextBuilder]
    AM --> TM[ToolManager]

    MS --> MR[ModelRegistry]
    MS --> LS[LLMService]
    LS --> AD[Adaptadores de proveedor]

    TM --> Tools[Herramientas autorizadas]
    EC --> RM[ResourceManager]
    EC --> WM[WorkspaceManager]
    EC --> Docker[Docker]

    Tools --> Git[GitService]
    Tools --> Art[ArtifactRepository]
    Tools --> SM[SecretManager]

    PS --> Repos[Repositorios de persistencia]
    TS --> Repos
    AS --> Repos
    WS --> Repos
    EC --> Repos

    OR --> Events[EventPublisher]
    PS --> Events
    TS --> Events
    AS --> Events
    EC --> Events
    Events --> Log[Project Event Log]
    Log --> Processor[Procesador de eventos]

    PLM[PlatformLifecycleManager] --> OR
    PLM --> Repos
    PLM --> EC
```

## 24. Decisiones de implementación pendientes

El análisis establece responsabilidades y principios, pero algunos
valores y detalles se concretarán durante la especificación y la
implementación.

Entre ellos:

-   Interfaces y esquemas exactos de cada contrato.
-   Esquemas físicos de SQLite y estrategia concreta de migraciones.
-   Valores numéricos de límites de CPU, RAM, disco, concurrencia y
    tiempo.
-   Política exacta de reintentos y backoff por tipo de operación.
-   Criterios detallados de selección y fallback de modelos.
-   Herramientas concretas que tendrá cada agente en la primera versión.
-   Política detallada de retención de logs y trazas.
-   Formato y frecuencia de backups y procedimiento operativo de
    restauración.
-   Configuración exacta de Docker y las imágenes base.
-   Comandos y estructura definitiva de la consola.
-   Métricas y umbrales de diagnóstico.
-   Detalles de migración futura a PostgreSQL y de integración de nuevos
    proveedores.

Estos puntos no invalidan las decisiones arquitectónicas adoptadas. Se
concretarán cuando exista información suficiente y se mantendrán
alineados con los principios de este documento.

## 25. Resumen de responsabilidades

  -----------------------------------------------------------------------
  Componente                          Responsabilidad principal
  ----------------------------------- -----------------------------------
  `Orchestrator`                      Coordinación central, autorización
                                      y validación de propuestas.

  `ProjectService`                    Gestión administrativa de
                                      proyectos.

  `TaskService`                       Tareas, asignaciones, dependencias
                                      y prioridades.

  `ApprovalService`                   Aprobaciones humanas y
                                      trazabilidad.

  `WorkflowService`                   Fases, estados y transiciones.

  `ExecutionController`               Planificación y control de
                                      ejecuciones, concurrencia y límites
                                      globales.

  `AgentManager`                      Ciclo técnico completo de ejecución
                                      de agentes.

  `AgentRegistry`                     Registro de implementaciones de
                                      agentes.

  `ContextBuilder`                    Construcción del contexto
                                      autorizado.

  `ModelRegistry`                     Catálogo de modelos y capacidades
                                      verificadas.

  `ModelSelector`                     Selección y comprobación de
                                      compatibilidad del modelo.

  `LLMService`                        Comunicación con modelos y límites
                                      de proveedores.

  Adaptadores LLM                     Integración técnica específica de
                                      cada proveedor.

  `ToolManager`                       Localización y ejecución de
                                      herramientas autorizadas.

  `ResourceManager`                   Presupuesto, reserva y liberación
                                      de recursos locales.

  `WorkspaceManager`                  Espacios de trabajo temporales por
                                      tarea.

  `ArtifactRepository`                Gestión y referencias de
                                      artefactos.

  `GitService`                        Operaciones Git y control de
                                      versiones.

  Repositorios de persistencia        Acceso desacoplado a datos
                                      operativos.

  `EventPublisher`                    Publicación de eventos internos.

  `Project Event Log`                 Historial persistente de
                                      acontecimientos.

  Procesador de eventos               Entrega, orden y reintentos de
                                      consumidores.

  `ConfigurationValidator`            Validación estructural y semántica
                                      de configuración.

  `SecretManager`                     Protección, autorización y entrega
                                      de secretos.

  `PlatformLifecycleManager`          Inicio, recuperación y apagado de
                                      la plataforma.

  Consola                             Presentación e interacción con el
                                      usuario.

  Docker                              Ejecución aislada y aplicación
                                      efectiva de límites.
  -----------------------------------------------------------------------

------------------------------------------------------------------------

**Fin del documento.**
