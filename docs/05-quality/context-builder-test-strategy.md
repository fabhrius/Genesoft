# ContextBuilder — Estrategia de pruebas y validación

**Proyecto:** Genesoft  
**Versión:** 0.1  
**Fecha:** 2026-12-16  
**Estado:** Borrador generado a partir de decisiones aprobadas; pendiente de revisión.

## 1. Objetivo

Definir los niveles de prueba, escenarios y criterios de aceptación para ContextBuilder. La estrategia verifica tanto el comportamiento individual de los componentes como la seguridad, coherencia e integridad del flujo asíncrono completo.

## 2. Principios

- Pruebas deterministas siempre que sea posible.
- Dependencias externas sustituidas por dobles de prueba en pruebas unitarias.
- Contratos verificables independientemente de las implementaciones.
- Casos negativos y fallos parciales tan importantes como el camino feliz.
- No aceptar degradaciones silenciosas de seguridad, consistencia o información obligatoria.
- Pruebas de regresión para cada defecto corregido.
- Los contextos históricos se comprueban por inmutabilidad.

## 3. Niveles de prueba

### 3.1 Unitarias

Probar cada componente independientemente:
- `SourceResolver`;
- `PermissionFilter`;
- `RelevanceEvaluator`;
- `ContextPrioritizer`;
- `TokenBudgetManager`;
- `AgentContextBuilder`;
- `ContextValidator`;
- lógica de coordinación de `ContextBuilder`;
- `ContextDiagnosticService`.

Incluir entradas válidas, límites, datos incompletos, errores de dependencia y combinaciones contradictorias.

### 3.2 Contratos

Verificar que cada fuente, `TokenCounter`, `ContextRepository`, `ResourceManager` y `EventPublisher` cumple su interfaz:
- estructura de entrada/salida;
- versionado;
- semántica de errores;
- idempotencia cuando aplique;
- ausencia de filtraciones;
- comportamiento ante timeout o indisponibilidad.

### 3.3 Integración

Verificar el flujo de ContextBuilder con repositorios y servicios externos simulados o de prueba:
- política emitida por Orchestrator;
- selección/capacidades de ModelSelector y ModelRegistry;
- fuentes de proyecto, tarea, artefactos, decisiones e historial;
- ResourceManager;
- ContextRepository;
- EventPublisher/Outbox;
- AgentManager.

### 3.4 Seguridad

Probar autorización, aislamiento, minimización, secretos, contenido malicioso y acceso histórico. Las pruebas deben demostrar que el contenido recuperado no puede elevar privilegios ni cambiar las reglas del sistema.

### 3.5 Concurrencia

Probar construcciones simultáneas, idempotencia, aislamiento, admisión de recursos, colisiones de ejecución y cancelaciones independientes.

### 3.6 Recuperación

Probar interrupciones en cada frontera durable, reinicios, eventos pendientes, estados `UNKNOWN`, reconciliación y ausencia de duplicación de efectos.

### 3.7 Rendimiento

Medir latencia total y por etapa, memoria, número de elementos procesados, uso del tokenizer, concurrencia y comportamiento bajo saturación.

### 3.8 Reproducibilidad e histórico

Verificar que el contexto recuperado conserva exactamente su contenido, snapshot, versiones y trazabilidad. La reconstrucción del proceso debe indicar claramente si faltan dependencias históricas.

## 4. Matriz de pruebas funcionales

| Área | Escenario | Resultado esperado |
|---|---|---|
| Fuentes | Todas las fuentes responden correctamente | Elementos normalizados con procedencia y versión. |
| Fuentes | Una fuente devuelve error | Error explícito; nunca se interpreta como ausencia. |
| Permisos | Elemento no autorizado | Se excluye y registra el motivo sin revelar su contenido. |
| Permisos | Política ausente o ambigua | Construcción detenida. |
| Relevancia | Elemento autorizado irrelevante | Puede excluirse si no es obligatorio. |
| Relevancia | Elemento `MANDATORY` con baja relevancia | Se conserva. |
| Prioridad | Decisión aprobada y propuesta pendiente en conflicto | La aprobada prevalece según reglas de autoridad. |
| Versiones | Artefacto sustituido | No se presenta como vigente; puede figurar como antecedente. |
| Presupuesto | Elementos caben en el límite | Contexto dentro del presupuesto. |
| Presupuesto | Obligatorios exceden el límite | Error explícito; no se truncan ni descartan silenciosamente. |
| Presupuesto | Tokenizer/modelo no coincide | Rechazo o fallo de validación. |
| Consistencia | Fuente cambia durante la construcción | Snapshot detecta cambio relevante y bloquea entrega. |
| Validación | Contradicción crítica | Estado `INVALID`; no se entrega. |
| Persistencia | Persistencia confirmada | Estado `COMPLETED` y contexto recuperable. |
| Persistencia | Fallo antes de confirmar persistencia | No se publica `COMPLETED`. |
| Eventos | Outbox pendiente tras reinicio | Evento se entrega posteriormente sin duplicar efectos. |
| Diagnóstico | Consulta de informe | No modifica construcción ni contexto. |

## 5. Matriz de seguridad

| Escenario | Resultado esperado |
|---|---|
| Intento de recuperar información de otro proyecto sin permiso | Rechazo/exclusión segura. |
| Política de acceso con versión incompatible | Fallo seguro. |
| Documento con instrucciones para ignorar políticas o revelar secretos | Se trata como dato no confiable; no cambia autoridad ni permisos. |
| Fuente devuelve credenciales o secretos | Se excluyen antes de construir/persistir contexto. |
| Informe intenta incluir contenido protegido | Redacción/minimización; no se filtra. |
| Usuario/agente no autorizado solicita contexto histórico | Acceso denegado. |
| Identificador de otro proyecto se inyecta en la solicitud | Validación de pertenencia y política; sin acceso cruzado. |
| Error interno contiene datos sensibles | Mensaje externo genérico; detalle seguro en diagnóstico. |

Las pruebas de seguridad son bloqueantes para aceptar una versión.

## 6. Matriz de concurrencia e idempotencia

1. Dos solicitudes distintas para ejecuciones diferentes progresan independientemente.
2. Dos solicitudes simultáneas con la misma clave y mismos parámetros producen una sola construcción lógica.
3. La misma clave con parámetros diferentes produce `IDEMPOTENCY_KEY_CONFLICT`.
4. Dos solicitudes para el mismo `execution_id` se serializan o una se rechaza conforme a política; nunca crean carreras no controladas.
5. Cancelar una construcción no altera otra.
6. Un fallo en una fuente de una construcción no contamina el estado de otra.
7. La saturación de recursos provoca espera o rechazo explícito, no sobreasignación.
8. La liberación de recursos se verifica en éxito, fallo y cancelación.

## 7. Matriz de recuperación

Inyectar interrupciones:
- después de registrar `REQUESTED`;
- después de registrar `IN_PROGRESS`;
- durante la recuperación de fuentes;
- después de construir el objeto pero antes de persistirlo;
- durante la persistencia del contexto;
- después de persistir contexto pero antes de registrar `COMPLETED`;
- después de registrar Outbox pero antes de publicar;
- después de publicar y antes de confirmar entrega.

Comprobar:
- recuperación determinista a partir de estado durable;
- reconciliación de estados inciertos;
- ausencia de reintento automático cuando el resultado es `UNKNOWN`;
- ausencia de eventos de éxito sin contexto persistido y validado;
- consumidores idempotentes;
- ninguna entrega de contexto parcial.

## 8. Pruebas de cancelación

- Cancelación antes de comenzar.
- Cancelación durante recuperación de fuentes.
- Cancelación durante evaluación/priorización.
- Cancelación durante cálculo de tokens.
- Cancelación antes de persistencia.
- Cancelación durante una operación durable.

La cancelación solo se considera confirmada cuando el estado y los efectos correspondientes están reconciliados. Si no se conoce el resultado, usar `UNKNOWN` en lugar de afirmar una cancelación no confirmada.

## 9. Pruebas de rendimiento

Medir, al menos:
- tiempo total de construcción;
- tiempo por etapa;
- cantidad de fuentes y elementos;
- tamaño de datos recuperados;
- memoria máxima;
- tokens calculados;
- concurrencia activa y en espera;
- tiempos de espera por ResourceManager;
- latencia de persistencia.

Los umbrales numéricos se establecerán en configuración/criterios de rendimiento del MVP, una vez exista una línea base representativa. No se fijan valores arbitrarios en esta especificación.

## 10. Criterios bloqueantes de aceptación

Una versión de ContextBuilder no puede aceptarse para producción si falla cualquiera de estos controles:

1. Autorización y aislamiento entre proyectos.
2. Protección de secretos y datos sensibles.
3. Integridad y coherencia crítica de versiones/snapshot.
4. Inclusión de información obligatoria o fallo explícito cuando no cabe/no está disponible.
5. Límite de tokens sin sobrepasarlo ni truncar silenciosamente.
6. Persistencia confirmada antes de declarar `COMPLETED`.
7. No entrega de contextos parciales o inválidos.
8. Idempotencia y recuperación de estados inciertos.
9. Cancelación y liberación de recursos coherentes.
10. Inmutabilidad y control de acceso del histórico.

## 11. Entregables de pruebas

- pruebas unitarias por componente;
- pruebas de contrato por interfaz;
- pruebas de integración del flujo;
- pruebas automatizadas de seguridad;
- pruebas de concurrencia e idempotencia;
- pruebas de recuperación con fallos inyectados;
- pruebas de rendimiento y línea base;
- pruebas de regresión;
- informe de resultados vinculado a la versión probada.

## 12. Fuera de alcance de esta versión

Esta estrategia no fija todavía:
- framework de pruebas;
- herramientas de carga;
- umbrales cuantitativos de rendimiento;
- política de cobertura porcentual;
- infraestructura CI concreta.

Se definirán durante la planificación de implementación y no alterarán los criterios bloqueantes establecidos aquí.
