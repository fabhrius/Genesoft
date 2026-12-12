# Requisitos funcionales

**Proyecto:** AI Software Development Team  
**Documento:** Requisitos funcionales  
**Versión:** 0.1  
**Fecha:** 2 de diciembre de 2026  
**Estado:** Borrador para revisión

## 1. Propósito

Este documento define los requisitos funcionales del MVP de AI Software Development Team, una plataforma local que coordina agentes de inteligencia artificial para analizar, diseñar, implementar, probar y documentar aplicaciones software a partir de encargos del usuario.

Los requisitos describen el comportamiento esperado de la plataforma. Las decisiones técnicas detalladas se desarrollarán en los documentos de arquitectura y especificaciones.

## 2. Alcance del MVP

El MVP funcionará localmente, para un único usuario y mediante una interfaz de consola. Gestionará un solo proyecto activo a la vez y conservará los proyectos anteriores para su consulta.

La plataforma utilizará inicialmente Ollama mediante una API compatible con OpenAI. Los agentes generarán aplicaciones Python. El código generado y sus pruebas se ejecutarán en un entorno aislado del sistema anfitrión.

El flujo de trabajo estará sujeto a supervisión humana en cinco hitos: requisitos, arquitectura, implementación, validación y entrega.

## 3. Actores y componentes

- **Usuario:** proporciona encargos, consulta el progreso e interviene en el proceso. Aprueba, rechaza o solicita modificaciones en los hitos definidos.
- **Director:** agente basado en un LLM que analiza el encargo, organiza el trabajo, asigna tareas, evalúa resultados y propone cómo resolver incidencias.
- **Product Owner:** elabora los requisitos de la aplicación solicitada.
- **Arquitecto:** prepara el diseño técnico de la aplicación.
- **Programador:** genera y modifica el código.
- **Reviewer:** revisa el código e identifica defectos y desviaciones.
- **Tester:** diseña y ejecuta pruebas automatizadas.
- **Documentador:** prepara la documentación funcional y técnica.
- **Orquestador:** componente tradicional de software que valida y ejecuta las acciones propuestas por los agentes, aplica permisos y límites operativos y controla los estados del proceso.

Los agentes no se comunicarán directamente entre sí en el MVP. La coordinación se realizará a través del Director y de la plataforma.

## 4. Requisitos funcionales

### 4.1 Gestión de proyectos

**RF-001 — Crear un proyecto**  
La plataforma deberá permitir al usuario crear un proyecto proporcionando una descripción del software que desea desarrollar.

**RF-002 — Consultar el estado del proyecto**  
La plataforma deberá permitir consultar el estado general, la fase actual, el progreso y las tareas pendientes o en curso del proyecto activo.

**RF-003 — Consultar proyectos anteriores**  
La plataforma deberá conservar los proyectos finalizados o cancelados y permitir al usuario consultar su información y artefactos.

**RF-004 — Limitar proyectos activos**  
La plataforma deberá impedir que exista más de un proyecto activo simultáneamente en el MVP.

### 4.2 Dirección y coordinación

**RF-005 — Analizar y planificar el encargo**  
El Director deberá analizar el encargo recibido y proponer las fases y tareas necesarias para desarrollar la aplicación.

**RF-006 — Asignar tareas a agentes**  
El Director deberá poder asignar tareas a los agentes según sus responsabilidades y permisos.

**RF-007 — Evaluar resultados y coordinar correcciones**  
El Director deberá evaluar los resultados entregados por los agentes y decidir los siguientes pasos, incluyendo solicitar correcciones, reasignar trabajo o detener el proceso.

**RF-008 — Registrar la actividad del proyecto**  
La plataforma deberá registrar las tareas, asignaciones, decisiones, resultados y eventos relevantes del proyecto.

### 4.3 Análisis de requisitos y arquitectura

**RF-009 — Elaborar requisitos de la aplicación**  
El Product Owner deberá elaborar los requisitos funcionales y no funcionales de la aplicación solicitada, a partir del encargo del usuario.

**RF-010 — Elaborar la arquitectura de la aplicación**  
El Arquitecto deberá elaborar una propuesta de diseño técnico basada en los requisitos aprobados.

### 4.4 Gestión de artefactos y aprobaciones

**RF-011 — Consultar artefactos compartidos**  
Los agentes autorizados deberán poder consultar los artefactos compartidos del proyecto que necesiten para realizar sus tareas.

**RF-012 — Solicitar aprobación humana en hitos**  
La plataforma deberá requerir aprobación del usuario al finalizar cada uno de estos hitos: requisitos, arquitectura, implementación, validación y entrega.

**RF-013 — Registrar decisiones de aprobación**  
En cada hito sujeto a aprobación, la plataforma deberá permitir al usuario aprobar el resultado, rechazarlo o solicitar modificaciones. La decisión y sus observaciones deberán quedar registradas.

**RF-014 — Bloquear el avance sin aprobación**  
La plataforma deberá impedir el avance a la siguiente fase cuando exista una aprobación humana obligatoria pendiente o cuando el resultado haya sido rechazado.

**RF-028 — Proponer cambios sin sobrescribir artefactos aprobados**  
Los agentes podrán proponer modificaciones a los artefactos del proyecto, pero no podrán sobrescribir directamente una versión aprobada.

**RF-029 — Autorizar cambios en artefactos aprobados**  
Toda modificación de un artefacto aprobado deberá contar con autorización del Director y ejecutarse mediante los mecanismos controlados de la plataforma.

**RF-030 — Mantener historial de versiones**  
La plataforma deberá conservar el historial de versiones y modificaciones de los artefactos, permitiendo identificar las versiones aprobadas y las utilizadas en cada fase.

### 4.5 Interacción y control por el usuario

**RF-015 — Consultar información desde la consola**  
La plataforma deberá permitir al usuario consultar desde la consola el estado del proyecto, las tareas, los hitos pendientes de aprobación y el historial relevante.

**RF-016 — Intervenir en la planificación y ejecución**  
La plataforma deberá permitir al usuario reasignar tareas, cancelar tareas y modificar prioridades, siempre que la operación sea válida para el estado de la tarea. Cada intervención deberá registrarse.

### 4.6 Implementación y ejecución

**RF-017 — Generar y modificar código**  
El Programador deberá generar y modificar el código fuente de la aplicación de acuerdo con los requisitos y el diseño técnico aprobados.

**RF-018 — Ejecutar código en un entorno aislado**  
La plataforma deberá ejecutar el código generado en un entorno aislado del sistema anfitrión.

**RF-019 — Gestionar dependencias**  
La plataforma deberá identificar y gestionar las dependencias necesarias para instalar y ejecutar la aplicación generada.

### 4.7 Revisión y pruebas

**RF-020 — Diseñar y ejecutar pruebas automatizadas**  
El Tester deberá diseñar y ejecutar pruebas automatizadas para verificar el comportamiento de la aplicación.

**RF-021 — Revisar el código**  
El Reviewer deberá analizar el código generado e identificar defectos, problemas de diseño y desviaciones respecto de los requisitos o la arquitectura aprobados.

**RF-022 — Coordinar la corrección de defectos**  
El Director deberá coordinar la resolución de los defectos detectados, asignando las tareas correspondientes y solicitando nuevas revisiones o ejecuciones de pruebas cuando proceda.

**RF-023 — Registrar resultados de revisión y pruebas**  
La plataforma deberá conservar los resultados de las revisiones de código y de las ejecuciones de pruebas.

### 4.8 Documentación y entrega

**RF-024 — Generar documentación**  
El Documentador deberá generar la documentación funcional y técnica de la aplicación.

**RF-025 — Preparar los entregables**  
La plataforma deberá preparar una entrega que incluya, como mínimo, el código fuente, las dependencias, las pruebas automatizadas y las instrucciones de instalación y ejecución.

**RF-026 — Documentar instalación, ejecución y uso**  
La documentación entregada deberá proporcionar información suficiente para comprender, instalar y utilizar la aplicación desarrollada.

### 4.9 Gestión de errores

**RF-027 — Detectar y gestionar errores**  
La plataforma deberá detectar y registrar los errores producidos durante el proceso y aplicar las políticas de recuperación y los límites de reintentos definidos. El Director podrá proponer cómo continuar; el Orquestador deberá hacer cumplir los límites y detener el proceso cuando continuar no sea seguro.

## 5. Reglas generales

1. El Director coordina el trabajo y evalúa los resultados; el Orquestador aplica los controles operativos y ejecuta únicamente acciones válidas y autorizadas.
2. Cada agente deberá actuar dentro de las responsabilidades y permisos asignados a su rol.
3. Ningún agente podrá omitir una aprobación humana obligatoria.
4. Las decisiones, asignaciones, aprobaciones, intervenciones, errores y modificaciones relevantes deberán quedar registradas.
5. Los reintentos estarán sujetos a límites configurados por la plataforma.
6. Los agentes no podrán modificar directamente versiones aprobadas de los artefactos.
7. La persistencia, la interfaz y otras características de la aplicación generada dependerán de los requisitos de cada encargo; no se impondrán si no son necesarias.

## 6. Fuera del alcance del MVP

Quedan fuera del alcance inicial:

- Interfaz gráfica o web para administrar la plataforma.
- Ejecución simultánea de varios proyectos.
- Soporte multiusuario.
- Generación de aplicaciones en lenguajes distintos de Python.
- Despliegue automático de aplicaciones a producción.
- Perfiles obligatorios de DevOps o diseñador UX/UI.
- Coordinación directa entre agentes sin pasar por el Director y la plataforma.

## 7. Aspectos pendientes de especificación

Los siguientes aspectos se concretarán en los documentos de casos de uso, arquitectura y especificaciones:

- Estados y transiciones permitidas para proyectos, tareas y aprobaciones.
- Permisos concretos de cada rol y operaciones disponibles.
- Condiciones para reasignar o cancelar tareas.
- Políticas y límites de reintentos y recuperación.
- Flujo detallado para proponer, autorizar y aplicar cambios sobre artefactos aprobados.
- Criterios de aceptación verificables para cada requisito.

## 8. Control del documento

| Versión | Fecha | Descripción |
|---|---|---|
| 0.1 | 2026-12-02 | Primera versión para revisión. |
