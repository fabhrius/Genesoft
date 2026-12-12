# Casos de uso

**Proyecto:** AI Software Development Team  
**Documento:** Casos de uso  
**Versión:** 0.1  
**Fecha:** 2 de diciembre de 2026  
**Estado:** Borrador para revisión

## 1. Propósito

Este documento describe los principales casos de uso del MVP de AI Software Development Team. Define cómo interactúa el usuario con la plataforma y cómo colaboran los componentes y agentes para desarrollar una aplicación.

Los casos de uso complementan los requisitos funcionales. No especifican todavía el diseño interno ni los contratos técnicos de los componentes.

## 2. Actores

- **Usuario:** proporciona el encargo, supervisa el proceso, toma decisiones en los hitos de aprobación y puede intervenir en las tareas.
- **Director:** coordina el trabajo de los agentes, evalúa resultados y decide cómo continuar.
- **Product Owner:** elabora los requisitos de la aplicación.
- **Arquitecto:** prepara la arquitectura y el diseño técnico.
- **Programador:** genera y modifica el código fuente.
- **Reviewer:** revisa el código.
- **Tester:** diseña y ejecuta pruebas automatizadas.
- **Documentador:** prepara la documentación de la aplicación.
- **Orquestador:** valida y ejecuta las operaciones propuestas, controla permisos y límites y mantiene el flujo operativo.

## 3. Resumen de casos de uso

| ID | Caso de uso | Actor principal |
|---|---|---|
| CU-001 | Crear proyecto | Usuario |
| CU-002 | Elaborar y aprobar requisitos | Product Owner / Usuario |
| CU-003 | Diseñar y aprobar arquitectura | Arquitecto / Usuario |
| CU-004 | Implementar aplicación | Programador / Usuario |
| CU-005 | Revisar y probar aplicación | Reviewer / Tester |
| CU-006 | Corregir defectos | Director |
| CU-007 | Aprobar y preparar entrega final | Usuario / Documentador |
| CU-008 | Intervenir manualmente en el proyecto | Usuario |
| CU-009 | Gestionar un error durante el proceso | Orquestador / Director |

## 4. Descripción de los casos de uso

### CU-001 — Crear proyecto

**Actor principal:** Usuario  
**Objetivo:** Registrar un nuevo proyecto a partir de un encargo de desarrollo.

**Precondiciones:**
- La plataforma está disponible.
- No existe otro proyecto activo.

**Flujo principal:**
1. El usuario solicita crear un proyecto.
2. La plataforma solicita o recibe la descripción del software que desea desarrollar.
3. La plataforma valida que se pueda iniciar un nuevo proyecto.
4. La plataforma crea el proyecto y registra el encargo.
5. El Director recibe el contexto inicial del proyecto.
6. El Director analiza el encargo y propone una planificación inicial.
7. La plataforma registra el plan y las tareas iniciales.
8. La plataforma informa al usuario de que el proyecto ha sido creado.

**Flujos alternativos y excepciones:**
- Si ya existe un proyecto activo, la plataforma rechaza la creación de otro proyecto.
- Si el encargo no contiene información suficiente para iniciar el análisis, el Director solicita aclaraciones al usuario.

**Postcondiciones:**
- El proyecto queda registrado.
- El encargo inicial y la planificación quedan asociados al proyecto.

### CU-002 — Elaborar y aprobar requisitos

**Actor principal:** Product Owner  
**Actores secundarios:** Director, Usuario, Orquestador  
**Objetivo:** Obtener una especificación de requisitos de la aplicación y conseguir su aprobación.

**Precondiciones:**
- Existe un proyecto activo.
- El encargo inicial está registrado.

**Flujo principal:**
1. El Director asigna al Product Owner la elaboración de requisitos.
2. El Product Owner analiza el encargo y prepara los requisitos funcionales y no funcionales.
3. El Product Owner entrega el resultado al Director.
4. El Director evalúa la calidad y suficiencia de los requisitos.
5. Si considera que el resultado es adecuado, lo presenta al usuario para aprobación.
6. El usuario revisa el documento y selecciona aprobar.
7. La plataforma registra la decisión y la versión aprobada.
8. El Orquestador habilita la siguiente fase.

**Flujos alternativos y excepciones:**
- Si el Director detecta deficiencias, solicita modificaciones al Product Owner.
- Si el usuario solicita cambios, el Director coordina su realización y presenta una nueva versión.
- Si el usuario rechaza los requisitos, la fase no se considera aprobada y el proceso no puede avanzar.

**Postcondiciones:**
- Existe una versión de requisitos aprobada, o el proyecto permanece pendiente de revisión.

### CU-003 — Diseñar y aprobar arquitectura

**Actor principal:** Arquitecto  
**Actores secundarios:** Director, Usuario, Orquestador  
**Objetivo:** Definir y aprobar el diseño técnico de la aplicación.

**Precondiciones:**
- Los requisitos de la aplicación están aprobados.

**Flujo principal:**
1. El Director asigna al Arquitecto la elaboración del diseño técnico.
2. El Arquitecto consulta los requisitos aprobados.
3. El Arquitecto prepara la propuesta de arquitectura y los artefactos técnicos correspondientes.
4. El Arquitecto entrega el resultado al Director.
5. El Director evalúa la propuesta.
6. El Director presenta la arquitectura al usuario para aprobación.
7. El usuario aprueba la propuesta.
8. La plataforma registra la decisión y la versión aprobada.
9. El Orquestador habilita la fase de implementación.

**Flujos alternativos y excepciones:**
- Si el Director detecta problemas, solicita modificaciones al Arquitecto.
- Si el usuario solicita cambios o rechaza la propuesta, el Director coordina una revisión.
- Si una modificación afecta a requisitos ya aprobados, deberá gestionarse mediante el proceso de cambio correspondiente.

**Postcondiciones:**
- Existe una arquitectura aprobada que servirá de referencia para la implementación.

### CU-004 — Implementar aplicación

**Actor principal:** Programador  
**Actores secundarios:** Director, Usuario, Orquestador  
**Objetivo:** Generar el código fuente de la aplicación de acuerdo con los requisitos y la arquitectura aprobados.

**Precondiciones:**
- Los requisitos están aprobados.
- La arquitectura está aprobada.

**Flujo principal:**
1. El Director divide el trabajo de implementación en tareas y las asigna al Programador.
2. El Programador consulta los artefactos aprobados.
3. El Programador genera el código fuente y los archivos necesarios.
4. La plataforma registra los cambios y sus versiones.
5. El Director evalúa el resultado de la implementación.
6. El resultado se presenta al usuario para aprobación.
7. El usuario aprueba la implementación.
8. La plataforma registra la versión aprobada.
9. El Orquestador habilita la fase de validación.

**Flujos alternativos y excepciones:**
- Si el Director detecta desviaciones, solicita correcciones.
- Si el usuario solicita cambios o rechaza la implementación, el Director coordina una nueva iteración.
- Si durante la implementación se identifica la necesidad de cambiar un artefacto aprobado, el cambio deberá ser autorizado y registrado antes de aplicarse.

**Postcondiciones:**
- Existe una versión de la implementación aprobada, pendiente de validación.

### CU-005 — Revisar y probar aplicación

**Actor principal:** Reviewer y Tester  
**Actores secundarios:** Director, Orquestador, Usuario  
**Objetivo:** Comprobar la calidad y el comportamiento de la aplicación implementada.

**Precondiciones:**
- Existe una implementación aprobada.
- El entorno aislado de ejecución está disponible.

**Flujo principal:**
1. El Director asigna al Reviewer la revisión del código.
2. El Reviewer analiza el código y registra los defectos o desviaciones detectados.
3. El Director asigna al Tester el diseño y ejecución de pruebas automatizadas.
4. El Tester prepara y ejecuta las pruebas en el entorno aislado.
5. La plataforma registra los resultados de revisión y pruebas.
6. El Director evalúa los resultados.
7. Si los resultados son satisfactorios, el Director presenta la validación al usuario.
8. El usuario aprueba la validación.
9. La plataforma registra la aprobación y habilita la preparación de la entrega.

**Flujos alternativos y excepciones:**
- Si se detectan defectos, se inicia CU-006.
- Si la ejecución falla por un error del entorno o de la plataforma, se inicia CU-009.
- Si el usuario solicita modificaciones durante la aprobación, el Director evalúa el impacto y coordina el trabajo necesario.

**Postcondiciones:**
- La validación queda aprobada, o se registran defectos y tareas pendientes de corrección.

### CU-006 — Corregir defectos

**Actor principal:** Director  
**Actores secundarios:** Programador, Reviewer, Tester, Orquestador  
**Objetivo:** Resolver los defectos detectados durante la revisión o las pruebas.

**Precondiciones:**
- Se ha identificado al menos un defecto o desviación que requiere corrección.

**Flujo principal:**
1. El Director analiza los resultados de revisión y pruebas.
2. El Director determina las correcciones necesarias.
3. El Director asigna las tareas correspondientes al agente autorizado.
4. El agente realiza la corrección y entrega el resultado.
5. La plataforma registra los cambios y genera una nueva versión de los artefactos afectados.
6. El Director solicita una nueva revisión o ejecución de pruebas, según corresponda.
7. Se repite el proceso hasta obtener resultados satisfactorios o alcanzar un límite operativo.

**Flujos alternativos y excepciones:**
- Si la corrección requiere modificar un artefacto aprobado, deberá aplicarse el mecanismo de autorización de cambios.
- Si se alcanza un límite de reintentos o el problema no puede resolverse de forma segura, el proceso se detiene y se informa al usuario.
- El Director puede proponer una estrategia alternativa o solicitar intervención humana.

**Postcondiciones:**
- Los defectos quedan corregidos y verificados, o permanecen registrados como bloqueos pendientes.

### CU-007 — Aprobar y preparar entrega final

**Actor principal:** Usuario  
**Actores secundarios:** Documentador, Director, Orquestador  
**Objetivo:** Preparar los entregables y obtener la aprobación final del usuario.

**Precondiciones:**
- La validación de la aplicación está aprobada.

**Flujo principal:**
1. El Director asigna al Documentador la preparación de la documentación.
2. El Documentador genera la documentación funcional y técnica.
3. La plataforma prepara el paquete de entrega con código fuente, dependencias, pruebas e instrucciones de instalación y ejecución.
4. El Director comprueba que los entregables requeridos están presentes.
5. El Director presenta la entrega al usuario.
6. El usuario revisa y aprueba la entrega.
7. La plataforma registra la aprobación final y marca el proyecto como finalizado.

**Flujos alternativos y excepciones:**
- Si faltan entregables o documentación, el Director solicita su completado.
- Si el usuario rechaza la entrega o solicita cambios, el Director coordina las tareas necesarias y se repiten las validaciones afectadas.

**Postcondiciones:**
- El proyecto queda finalizado y sus artefactos se conservan para consulta posterior.

### CU-008 — Intervenir manualmente en el proyecto

**Actor principal:** Usuario  
**Actores secundarios:** Orquestador, Director  
**Objetivo:** Permitir al usuario modificar de forma controlada la planificación o ejecución del proyecto.

**Precondiciones:**
- Existe un proyecto activo.
- La tarea sobre la que se desea intervenir está registrada.

**Flujo principal:**
1. El usuario consulta las tareas del proyecto.
2. El usuario selecciona una tarea y solicita reasignarla, cancelarla o modificar su prioridad.
3. El Orquestador valida que la operación esté permitida para el estado actual de la tarea.
4. La plataforma aplica la operación si es válida.
5. La plataforma registra la intervención.
6. El Director recibe la actualización y ajusta la coordinación del trabajo.

**Flujos alternativos y excepciones:**
- Si la operación no es válida para el estado de la tarea, la plataforma la rechaza e informa al usuario.
- Si la intervención afecta a otras tareas o a una fase en curso, el Director evalúa las consecuencias y propone los ajustes necesarios.

**Postcondiciones:**
- La intervención queda aplicada y registrada, o se informa al usuario de que no puede realizarse.

### CU-009 — Gestionar un error durante el proceso

**Actor principal:** Orquestador  
**Actores secundarios:** Director, agente responsable, Usuario  
**Objetivo:** Gestionar errores sin perder el control del proceso ni comprometer la seguridad o integridad del proyecto.

**Precondiciones:**
- Se ha producido un error en un agente, integración, operación o ejecución.

**Flujo principal:**
1. El componente que detecta el error comunica el fallo a la plataforma.
2. La plataforma registra el error y el contexto operativo disponible.
3. El Orquestador determina si la operación puede reintentarse y aplica los límites correspondientes.
4. Cuando se requiere una decisión de coordinación, el Director analiza el error y propone cómo continuar.
5. El Orquestador valida la propuesta y comprueba que respeta los permisos y límites.
6. La plataforma ejecuta la acción autorizada o detiene el proceso.
7. Si se requiere intervención humana, la plataforma informa al usuario.

**Flujos alternativos y excepciones:**
- Si el error es recuperable y quedan reintentos disponibles, la operación puede repetirse.
- Si se agotan los reintentos, el Director puede proponer una alternativa, reasignación o detención.
- Si continuar no es seguro, el Orquestador detiene la operación independientemente de la propuesta del Director.
- Si el error afecta al estado persistido, la plataforma deberá preservar la información confirmada y recuperar el estado consistente antes de continuar.

**Postcondiciones:**
- El error y las acciones tomadas quedan registrados.
- El proceso continúa de forma controlada o queda detenido a la espera de intervención.

## 5. Reglas comunes a los casos de uso

1. Ninguna fase podrá avanzar si falta una aprobación humana obligatoria.
2. El Director coordina y evalúa; el Orquestador valida y ejecuta las operaciones.
3. Los agentes solo podrán acceder a las herramientas y artefactos autorizados para su rol.
4. Los artefactos aprobados no podrán modificarse sin autorización y trazabilidad.
5. Las intervenciones del usuario y las decisiones relevantes deberán quedar registradas.
6. Los reintentos y las ejecuciones estarán sujetos a límites operativos.
7. Los agentes no se comunicarán directamente entre sí en el MVP; la coordinación se realizará a través del Director y la plataforma.

## 6. Trazabilidad con requisitos funcionales

| Caso de uso | Requisitos funcionales relacionados |
|---|---|
| CU-001 | RF-001, RF-004, RF-005, RF-008 |
| CU-002 | RF-005, RF-006, RF-007, RF-009, RF-012, RF-013, RF-014 |
| CU-003 | RF-006, RF-007, RF-010, RF-012, RF-013, RF-014 |
| CU-004 | RF-006, RF-007, RF-017, RF-028, RF-029, RF-030 |
| CU-005 | RF-018, RF-020, RF-021, RF-023, RF-012, RF-013 |
| CU-006 | RF-007, RF-017, RF-020, RF-021, RF-022, RF-023, RF-027 |
| CU-007 | RF-024, RF-025, RF-026, RF-012, RF-013, RF-014 |
| CU-008 | RF-002, RF-008, RF-015, RF-016 |
| CU-009 | RF-007, RF-008, RF-027 |

## 7. Aspectos pendientes de especificación

Los siguientes aspectos se detallarán en arquitectura y especificaciones:

- Modelo de estados y transiciones de proyectos, tareas y aprobaciones.
- Reglas exactas para reasignar y cancelar tareas según su estado.
- Criterios verificables para considerar satisfactorios los resultados de cada agente.
- Política concreta de reintentos, recuperación y escalado de errores.
- Protocolo de autorización y versionado de cambios sobre artefactos aprobados.
- Detalle del paquete de entrega y de los mecanismos de ejecución aislada.
- Comportamiento ante interrupciones o reinicios durante cada caso de uso.

## 8. Control del documento

| Versión | Fecha | Descripción |
|---|---|---|
| 0.1 | 2026-12-02 | Primera versión para revisión. |
