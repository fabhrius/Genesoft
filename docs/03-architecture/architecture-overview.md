# Visión general de la arquitectura

**Proyecto:** AI Software Development Team\
**Documento:** Visión general de la arquitectura\
**Versión:** 0.1\
**Fecha:** 3 de diciembre de 2026\
**Estado:** Borrador para revisión

------------------------------------------------------------------------

## 1. Propósito

Este documento describe la arquitectura lógica de alto nivel de AI
Software Development Team, una plataforma extensible que coordina
agentes de inteligencia artificial especializados para desarrollar
aplicaciones a partir de encargos del usuario.

Establece los principales componentes, sus responsabilidades y
relaciones, sin definir todavía clases, interfaces ni paquetes Python
concretos.

La primera versión será una aplicación local, de un único usuario y con
interfaz de consola.

## 2. Objetivos arquitectónicos

La arquitectura debe:

-   Centralizar el control del proceso en un Orquestador.
-   Utilizar agentes LLM especializados para analizar, planificar y
    realizar actividades de desarrollo.
-   Separar las propuestas de los LLM de las operaciones que ejecuta la
    plataforma.
-   Validar permisos, estados y operaciones mediante componentes
    deterministas.
-   Permitir distintos modelos y proveedores LLM sin acoplar los agentes
    a uno concreto.
-   Separar el estado operativo de los artefactos del proyecto.
-   Registrar tareas, decisiones, aprobaciones, ejecuciones y cambios.
-   Proteger los artefactos aprobados frente a modificaciones no
    autorizadas.
-   Ejecutar el código generado en un entorno aislado.
-   Facilitar la incorporación de agentes, herramientas, modelos y
    proveedores.

## 3. Principio central: Orquestador y Director

El **Orquestador** será el componente central de control. El
**Director** será un agente especializado basado en un LLM. Analizará la
situación del proyecto, elaborará planes, propondrá tareas, evaluará
resultados y recomendará acciones.

El Director no tendrá autoridad directa para modificar estados, crear o
asignar registros operativos, aprobar cambios que requieran aprobación
humana, conceder permisos ni ejecutar herramientas o código.

El Director devolverá propuestas estructuradas. El Orquestador las
validará y, cuando corresponda, delegará su aplicación en servicios
especializados.

Este diseño separa la capacidad de razonamiento del LLM de la autoridad
operativa del sistema.

### 3.1. Centralización y separación de responsabilidades

Centralizar el control no significa concentrar toda la lógica en una
única clase. El Orquestador coordinará el proceso y delegará
responsabilidades específicas en servicios especializados. Así se
facilita el mantenimiento, las pruebas y la evolución sin perder un
punto central de control.

## 4. Arquitectura lógica

### 4.1. Interfaz de usuario

La interfaz inicial será una aplicación de consola. Permitirá crear
proyectos, presentar encargos, consultar el progreso, revisar
resultados, aprobar o rechazar hitos y realizar intervenciones manuales
autorizadas, como reasignar, cancelar o priorizar tareas.

La interfaz no contendrá reglas de negocio ni ejecutará directamente
operaciones internas. Enviará solicitudes a la capa de aplicación.

### 4.2. Capa de aplicación y coordinación

El Orquestador:

-   Coordina el flujo general.
-   Recibe solicitudes del usuario.
-   Consulta al Director cuando necesita razonamiento o planificación.
-   Valida las propuestas recibidas.
-   Solicita a los servicios especializados que apliquen operaciones
    autorizadas.
-   Coordina la invocación de agentes.
-   Hace cumplir estados, permisos y límites.

Primera descomposición lógica de servicios:

  -----------------------------------------------------------------------
  Componente                          Responsabilidad
  ----------------------------------- -----------------------------------
  `ProjectService`                    Crear, consultar y gestionar
                                      proyectos.

  `TaskService`                       Crear tareas, gestionar
                                      asignaciones y registrar
                                      resultados.

  `ApprovalService`                   Gestionar aprobaciones, rechazos y
                                      solicitudes de modificación.

  `WorkflowService`                   Validar estados y transiciones del
                                      ciclo de vida.

  `ExecutionController`               Controlar ejecuciones, límites,
                                      reintentos y errores.
  -----------------------------------------------------------------------

Esta descomposición es conceptual y podrá ajustarse durante el diseño
detallado. No obliga a que cada responsabilidad sea desde el primer día
una clase independiente.

### 4.3. Equipo de agentes

  -----------------------------------------------------------------------
  Agente                              Responsabilidad principal
  ----------------------------------- -----------------------------------
  Director                            Analizar, planificar, coordinar y
                                      evaluar el trabajo.

  Product Owner                       Elaborar y mantener los requisitos.

  Arquitecto                          Diseñar la arquitectura y las
                                      decisiones técnicas.

  Programador                         Generar y modificar código fuente.

  Reviewer                            Revisar el código y detectar
                                      problemas de calidad o diseño.

  Tester                              Diseñar y ejecutar pruebas
                                      automatizadas.

  Documentador                        Elaborar documentación funcional y
                                      técnica.
  -----------------------------------------------------------------------

En el MVP los agentes no se comunicarán directamente entre sí. El
Orquestador coordinará sus intervenciones y les proporcionará el
contexto y las herramientas autorizadas. Los agentes podrán proponer
cambios, pero no sobrescribirán unilateralmente artefactos aprobados.

### 4.4. Servicios de IA y gestión de modelos

La plataforma tendrá una capa de abstracción para interactuar con
distintos modelos LLM y proveedores. Esta capa ofrecerá una interfaz
común, mantendrá un catálogo de modelos y sus capacidades conocidas,
permitirá asignar modelos a agentes o tareas y encapsulará las
particularidades de cada proveedor.

Ollama será el proveedor inicial, no una dependencia arquitectónica
permanente. Los agentes no conocerán directamente las API de los
proveedores.

En el MVP, la asignación de modelos será configurable por agente. La
selección dinámica avanzada según capacidades, coste o rendimiento podrá
incorporarse posteriormente.

### 4.5. Servicios de herramientas

Los agentes necesitarán operaciones auxiliares: consultar artefactos,
crear o modificar archivos, ejecutar pruebas e inspeccionar resultados.
Estas operaciones se expondrán mediante herramientas controladas por la
plataforma.

Cada operación estará sujeta a la identidad del agente, sus permisos, el
estado del proyecto y de la tarea, la validación de argumentos y los
límites de ejecución.

Las herramientas serán adaptadores hacia las capacidades de la
plataforma. No sustituirán a los servicios de aplicación ni contendrán
reglas de negocio que deban residir en ellos. Ningún agente tendrá
acceso directo e irrestricto al sistema de archivos, la base de datos o
el entorno de ejecución.

### 4.6. Persistencia e infraestructura

**Base de datos:** almacenará proyectos, estados, tareas, asignaciones,
aprobaciones, ejecuciones, resultados, historial de decisiones y datos
necesarios para recuperar el proceso tras un reinicio.

**Repositorio Git:** versionará requisitos, documentación, diseños,
decisiones arquitectónicas, código fuente, pruebas y demás artefactos.
La base de datos conservará el estado operativo; Git conservará el
historial de los artefactos.

**Entorno aislado:** ejecutará el código generado y las pruebas
automatizadas con límites y permisos definidos.

**Proveedores LLM:** Ollama será la integración inicial. Otros
proveedores podrán incorporarse mediante adaptadores compatibles con la
abstracción de la plataforma.

## 5. Diagrama lógico

``` mermaid
flowchart TD
    U[Usuario] --> UI[Interfaz de consola]
    UI --> O[Orquestador]

    O --> PS[ProjectService]
    O --> TS[TaskService]
    O --> AS[ApprovalService]
    O --> WS[WorkflowService]
    O --> EC[ExecutionController]

    O --> AM[AgentManager]
    AM --> D[Director]
    AM --> PO[Product Owner]
    AM --> ARQ[Arquitecto]
    AM --> DEV[Programador]
    AM --> REV[Reviewer]
    AM --> TEST[Tester]
    AM --> DOC[Documentador]

    D --> LLM[Servicio de IA]
    PO --> LLM
    ARQ --> LLM
    DEV --> LLM
    REV --> LLM
    TEST --> LLM
    DOC --> LLM

    LLM --> REG[Catálogo y asignación de modelos]
    REG --> PROVIDERS[Adaptadores de proveedores LLM]

    O --> TM[ToolManager]
    AM --> TM
    TM --> TOOLS[Herramientas autorizadas]

    PS --> DB[(Base de datos)]
    TS --> DB
    AS --> DB
    WS --> DB
    EC --> DB

    TOOLS --> GIT[Repositorio Git]
    TOOLS --> SANDBOX[Entorno aislado]
    TOOLS --> DB
```

El diagrama representa relaciones conceptuales; no fija todavía todos
los detalles de implementación.

## 6. Flujo general de trabajo

1.  El usuario presenta un encargo desde la interfaz.
2.  El Orquestador registra el proyecto mediante los servicios
    correspondientes.
3.  El Orquestador consulta al Director para analizar el encargo y
    proponer un plan.
4.  El Director devuelve una propuesta estructurada con fases, tareas y
    asignaciones.
5.  El Orquestador valida su coherencia, permisos y compatibilidad con
    el estado del proyecto.
6.  Los servicios especializados registran las tareas y asignaciones
    autorizadas.
7.  El Orquestador coordina la intervención de los agentes.
8.  Los agentes elaboran requisitos, diseño, código, pruebas y
    documentación.
9.  Los resultados se registran y los artefactos se versionan.
10. En los hitos establecidos se solicita la aprobación del usuario.
11. El Director evalúa los resultados y puede proponer correcciones o
    nuevas tareas.
12. El Orquestador valida y coordina las acciones posteriores.
13. Cuando se cumplen los criterios de finalización y las aprobaciones
    requeridas, se prepara la entrega.

El flujo será iterativo. Una revisión o una prueba puede detectar
defectos que requieran nuevas tareas de corrección.

## 7. Gestión de modelos LLM

La plataforma permitirá configurar un modelo para cada agente, utilizar
distintos proveedores en un mismo proyecto, cambiar asignaciones sin
modificar el código de los agentes e incorporar proveedores mediante
adaptadores.

El MVP utilizará asignaciones explícitas y configurables. No requiere
todavía un sistema autónomo que seleccione en tiempo real el modelo
óptimo para cada petición.

La selección del modelo nunca alterará los controles de seguridad: todas
las propuestas de los LLM seguirán sujetas a validación por la
plataforma.

## 8. Seguridad y control de ejecución

La seguridad no dependerá de que el modelo se comporte correctamente. La
plataforma aplicará controles externos al LLM:

-   Validación de propuestas antes de ejecutarlas.
-   Comprobación de permisos por agente y operación.
-   Validación de estados y transiciones.
-   Restricción del acceso a herramientas.
-   Límites de llamadas, reintentos y duración.
-   Aislamiento del código generado.
-   Protección de artefactos aprobados.
-   Registro de operaciones y resultados relevantes.

Ante errores, la plataforma registrará la incidencia y aplicará
políticas de recuperación con límites definidos. El Director podrá
proponer cómo continuar, pero el Orquestador y los servicios de control
determinarán qué acciones están permitidas.

## 9. Decisiones arquitectónicas establecidas

1.  El Orquestador será el punto central de control.
2.  El Director será un agente LLM que propone decisiones, pero no
    ejecuta operaciones directamente ni modifica el estado operativo.
3.  El Orquestador delegará responsabilidades en servicios
    especializados.
4.  Los agentes no se comunicarán directamente entre sí en el MVP.
5.  Los agentes accederán a los modelos mediante una capa de
    abstracción.
6.  La plataforma permitirá múltiples modelos y proveedores.
7.  Ollama será el proveedor inicial, no una dependencia permanente.
8.  La asignación de modelos será configurable por agente en el MVP.
9.  La base de datos almacenará el estado operativo y Git versionará los
    artefactos.
10. El código generado se ejecutará en un entorno aislado.
11. Las operaciones estarán sujetas a permisos y validaciones
    independientes del LLM.
12. Los cambios sobre artefactos aprobados requerirán autorización y
    aplicación controlada.

## 10. Aspectos pendientes de diseño detallado

Se abordarán en documentos posteriores:

-   Estados concretos del proyecto y transiciones permitidas.
-   Estados y ciclo de vida de las tareas.
-   Contratos e interfaces del Orquestador y sus servicios.
-   Formato estructurado de las propuestas del Director.
-   Modelo de permisos y autorización de herramientas.
-   Contratos de los agentes y gestión de contexto.
-   Interfaces de la abstracción LLM.
-   Modelo de datos y tecnología de persistencia.
-   Versionado y protección de artefactos.
-   Diseño del entorno aislado.
-   Gestión detallada de errores, reintentos y recuperación.

Estos aspectos se especificarán progresivamente para evitar decisiones
prematuras y validar el diseño a medida que se concrete la
implementación.

## 11. Control del documento

  Campo                Valor
  -------------------- -------------------------------------------------
  Documento            Visión general de la arquitectura
  Identificador        ARCH-001
  Versión              0.1
  Fecha                3 de diciembre de 2026
  Estado               Borrador para revisión
  Ubicación prevista   `docs/03-architecture/architecture-overview.md`

Los cambios relevantes en decisiones arquitectónicas deberán
documentarse y mantener su trazabilidad.
