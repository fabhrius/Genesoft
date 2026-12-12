# Requisitos no funcionales

**Proyecto:** AI Software Development Team  
**Documento:** Requisitos no funcionales  
**Versión:** 0.1  
**Fecha:** 2 de diciembre de 2026  
**Estado:** Borrador para revisión

## 1. Propósito

Este documento define los requisitos no funcionales del MVP de AI Software Development Team. Estos requisitos establecen las condiciones de seguridad, fiabilidad, mantenibilidad, trazabilidad y operación que deberá cumplir la plataforma.

## 2. Contexto del MVP

La plataforma funcionará localmente, para un único usuario y mediante una interfaz de consola. Gestionará un solo proyecto activo a la vez. Utilizará inicialmente Ollama mediante una API compatible con OpenAI y el mismo modelo LLM para todos los agentes, diferenciados mediante sus instrucciones, contexto, herramientas y permisos.

El código generado por la plataforma se ejecutará en un entorno aislado. Git se utilizará para versionar el código y los documentos de los proyectos; una base de datos conservará la información operativa.

## 3. Requisitos no funcionales

### 3.1 Seguridad y control

**RNF-001 — Permisos por rol**  
Cada agente deberá disponer únicamente de los permisos necesarios para realizar las operaciones correspondientes a su rol.

**RNF-002 — Aislamiento de la ejecución**  
El código generado y las pruebas deberán ejecutarse en un entorno aislado del sistema anfitrión, con acceso restringido a recursos y operaciones.

**RNF-003 — Validación de operaciones**  
El Orquestador deberá validar las propuestas de ejecución y las operaciones solicitadas por los agentes antes de permitir su realización.

**RNF-004 — Seguridad independiente del LLM**  
Los controles de seguridad no deberán depender exclusivamente de las instrucciones proporcionadas al modelo LLM. Las restricciones críticas deberán implementarse mediante mecanismos deterministas de la plataforma.

**RNF-017 — Protección de artefactos aprobados**  
La modificación de artefactos aprobados deberá estar protegida mediante controles de autorización y mecanismos que permitan identificar quién o qué componente autorizó y ejecutó el cambio.

### 3.2 Fiabilidad y recuperación

**RNF-005 — Conservación del estado ante errores**  
Un error durante la ejecución no deberá provocar la pérdida de la información operativa que ya haya sido confirmada y persistida.

**RNF-006 — Límites operativos**  
La plataforma deberá establecer límites para ejecuciones, llamadas a modelos, operaciones y reintentos, con el fin de evitar bucles indefinidos o consumo descontrolado de recursos.

**RNF-007 — Tratamiento de errores**  
La plataforma deberá distinguir entre errores que admiten recuperación y errores que requieren detener el proceso o solicitar intervención.

**RNF-008 — Recuperación tras reinicio**  
Después de cerrar o reiniciar la plataforma, deberá ser posible recuperar el estado operativo persistido de los proyectos y continuar el trabajo cuando sea seguro hacerlo.

### 3.3 Trazabilidad y versionado

**RNF-009 — Registro de actividad**  
La plataforma deberá mantener un historial consultable de tareas, asignaciones, decisiones, aprobaciones, errores, intervenciones del usuario y cambios relevantes.

**RNF-010 — Trazabilidad de versiones**  
Deberá ser posible identificar qué versión de cada artefacto fue aprobada y qué versión se utilizó en cada fase del proceso.

**RNF-016 — Persistencia de información operativa**  
La información necesaria para gestionar y auditar la ejecución de los proyectos deberá conservarse entre sesiones de la plataforma.

### 3.4 Arquitectura y mantenibilidad

**RNF-011 — Separación de responsabilidades**  
Los componentes de la plataforma deberán tener responsabilidades delimitadas, evitando concentrar en un único componente la coordinación, las reglas operativas, la integración con modelos y la ejecución de herramientas.

**RNF-012 — Bajo acoplamiento**  
La coordinación, los controles del Orquestador, los agentes y las integraciones externas deberán mantenerse desacoplados mediante interfaces definidas.

**RNF-013 — Extensibilidad de agentes**  
La incorporación de nuevos roles o agentes deberá poder realizarse sin necesidad de rediseñar por completo la plataforma.

**RNF-014 — Desacoplamiento de la integración LLM**  
La lógica de los agentes deberá ser independiente de los detalles específicos del proveedor o cliente utilizado para comunicarse con el modelo LLM.

**RNF-015 — Sustitución de modelos y proveedores**  
La arquitectura deberá permitir incorporar otros modelos o proveedores LLM en el futuro sin modificar sustancialmente la lógica de coordinación y negocio de la plataforma.

### 3.5 Usabilidad y operación

**RNF-018 — Consulta del estado desde consola**  
La interfaz de consola deberá permitir consultar de forma comprensible el estado del proyecto, las tareas pendientes y los hitos que requieren aprobación.

**RNF-019 — Claridad de mensajes**  
Los mensajes presentados al usuario deberán identificar claramente los errores, las aprobaciones pendientes y las situaciones que requieren intervención.

**RNF-020 — Operación local**  
El funcionamiento del MVP no deberá depender de servicios cloud. La plataforma deberá poder operar localmente, aunque los encargos y las aplicaciones generadas podrán requerir conectividad externa si así lo establecen sus propios requisitos.

### 3.6 Compatibilidad tecnológica inicial

**RNF-021 — Integración inicial con Ollama**  
El MVP deberá poder utilizar modelos servidos por Ollama mediante una interfaz compatible con la API de OpenAI.

## 4. Criterios y aclaraciones generales

1. La seguridad deberá aplicarse en la plataforma y en el entorno de ejecución, no confiarse únicamente al comportamiento esperado de los agentes.
2. El Director podrá proponer decisiones de recuperación, pero el Orquestador deberá imponer los límites y controles definidos.
3. Git será el mecanismo de versionado de código y documentación. La base de datos conservará el estado operativo y la información necesaria para coordinar la ejecución.
4. Los requisitos de aislamiento deberán concretarse en el diseño técnico, incluyendo los recursos accesibles desde el entorno de ejecución.
5. La integración con Ollama es una decisión inicial del MVP, no una limitación permanente de la arquitectura.

## 5. Aspectos pendientes de especificación

Los siguientes valores y mecanismos se definirán durante el diseño técnico, evitando fijar cifras arbitrarias antes de conocer las necesidades reales:

- Límites de tiempo y recursos para la ejecución de código y pruebas.
- Tecnología y configuración concreta del aislamiento.
- Límites de llamadas al LLM, tamaño de contexto y tiempos de espera.
- Número máximo de reintentos por tipo de operación.
- Política de copias de seguridad y recuperación de la base de datos.
- Política de retención de registros y artefactos.
- Sistemas operativos y versiones de Python soportados.
- Gestión de credenciales y secretos que puedan necesitar las aplicaciones generadas.

## 6. Control del documento

| Versión | Fecha | Descripción |
|---|---|---|
| 0.1 | 2026-12-02 | Primera versión para revisión. |
