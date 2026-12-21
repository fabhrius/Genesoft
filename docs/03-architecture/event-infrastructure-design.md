# Event Infrastructure — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/event-infrastructure-design.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the architecture of the event infrastructure used by AI-Software-Development-Team.

The infrastructure provides a common mechanism for:

- Persisting relevant events produced by application services.
- Recording event publication intent atomically with the associated state changes.
- Publishing persisted events reliably.
- Delivering events to registered consumers.
- Tracking processing independently for each consumer.
- Supporting idempotent processing, retries and recovery.
- Preserving event ordering within defined aggregate boundaries.
- Maintaining correlation and causation information across operations.

The architecture builds on the decisions established in:

- `docs/03-architecture/architecture-decisions/ADR-006-persistence-events-and-outbox.md`
- `docs/03-architecture/components.md`

It also provides the infrastructure required by components that already depend on event publication and consumption, including ApprovalService, ArtifactRepository, GitService and WorkflowCoordinator.

The objective is to establish one reusable event infrastructure rather than allowing individual services to implement their own event persistence, publication or consumer-tracking mechanisms.

## 2. Architectural Principles

### 2.1 State remains authoritative

Application services remain responsible for their own domain state and business rules.

The Event Log records relevant facts about operations and state changes. It does not replace the authoritative state stored by the corresponding service.

Consumers must consult the responsible service when they need the current authoritative state.

An event indicating that an approval was requested, for example, does not replace ApprovalService as the authority for the approval's current status.

### 2.2 Transactional consistency

When an application operation changes persisted state and produces an event, the state change and the event publication intent must be persisted consistently.

The platform uses the Transactional Outbox pattern to prevent a successful state change from being committed without its corresponding publication intent.

### 2.3 At-least-once delivery

The infrastructure guarantees at-least-once delivery attempts for events accepted for publication.

An event may be delivered more than once.

Exactly-once processing is not guaranteed. Consumers must implement idempotent processing using the event identity and their own persisted processing records.

### 2.4 Explicit ownership

The infrastructure owns event persistence, publication, delivery tracking and recovery.

Producing components own their event definitions and the business meaning of their events.

Consuming components own their processing logic and the effects produced by processing an event.

The infrastructure must not absorb domain responsibilities from either side.

### 2.5 Recoverability

Persisted events and publication or processing records must survive application restarts.

An interrupted operation must be recoverable without silently losing an event, inventing a successful delivery or duplicating a logical consumer effect.

### 2.6 No implicit authority

An event is information about a recorded occurrence. It is not authorization to perform an operation.

Event delivery must never bypass Orchestrator authorization, human approval requirements, component contracts or domain validation.

### 2.7 Pragmatic implementation

The MVP uses SQLite and local processing.

It does not require a distributed message broker, a separate event-streaming platform or a general-purpose distributed messaging system.

The design must nevertheless preserve abstractions that permit future infrastructure evolution without changing domain event ownership.

---

## 3. Scope and Responsibilities

The event infrastructure consists of four principal logical capabilities:

1. Event Log.
2. Transactional Outbox.
3. EventPublisher.
4. Event Processor.

These capabilities form one infrastructure subsystem.

They may be implemented through several classes and repositories, but they must share consistent event identities, persistence semantics and recovery rules.

### 3.1 Event Log

The Event Log is the persistent record of events produced by the platform.

Its responsibilities include:

- Storing immutable event records.
- Preserving event identity and origin.
- Recording aggregate identity and sequence information where applicable.
- Preserving timestamps and correlation information.
- Supporting event queries needed by consumers and recovery.
- Providing a stable historical reference for processing and diagnostics.

The Event Log is not the primary source of current domain state.

It is also not a replacement for the repositories owned by application services.

### 3.2 Transactional Outbox

The Transactional Outbox records the intent to publish an event.

Its responsibilities include:

- Associating publication intent with an existing event.
- Persisting publication intent in the same transaction as the corresponding domain state change.
- Tracking publication attempts and their outcomes.
- Making pending publication work recoverable.
- Preventing successful domain operations from losing their associated events.

The Outbox does not implement event-consumer business logic.

It also does not independently create domain events.

### 3.3 EventPublisher

`EventPublisher` provides the common producer-facing contract for recording events through the established infrastructure.

Its responsibilities include:

- Accepting valid event records from authorized application components.
- Coordinating event persistence with the applicable transaction.
- Creating the corresponding Outbox publication intent.
- Preserving event identity and metadata.
- Returning a controlled result when event persistence cannot be confirmed.

EventPublisher does not execute consumer logic or determine what a consumer should do.

It does not authorize the business operation that produced the event.

### 3.4 Event Processor

The Event Processor coordinates publication and delivery of persisted events to registered consumers.

Its responsibilities include:

- Finding eligible Outbox records.
- Dispatching events to their registered consumers.
- Recording publication and delivery progress.
- Tracking processing independently for each consumer.
- Applying retry and backoff policies.
- Preventing duplicate logical processing through consumer tracking.
- Supporting recovery after interruption.
- Making persistent failures visible for diagnosis and intervention.

The Event Processor does not own the domain state affected by consumers.

---

## 4. Logical Architecture

The infrastructure separates event production, persistence, publication and consumption.

### 4.1 Main components

| Component | Responsibility |
|---|---|
| EventPublisher | Records event publication intent through the applicable transaction |
| EventLogRepository | Persists and queries immutable event records |
| OutboxRepository | Persists and tracks publication intent |
| EventProcessor | Coordinates publication and delivery |
| EventConsumerRegistry | Maintains the explicitly registered consumers |
| EventDeliveryRepository | Tracks delivery and processing per consumer |
| EventRecoveryService | Reconciles incomplete publication and delivery operations |
| EventRetryPolicy | Determines retry eligibility and delay |
| EventDiagnosticService | Provides operational information about event processing |

These are logical responsibilities. The implementation may combine some repositories or services where doing so does not weaken their boundaries.

### 4.2 Component relationships

```mermaid
flowchart TD
    S[Application Services] --> EP[EventPublisher]

    S --> TX[Application Transaction]
    EP --> TX

    TX --> EL[Event Log]
    TX --> OB[Transactional Outbox]
    TX --> DB[(SQLite)]

    OB --> PROC[Event Processor]
    PROC --> REG[Event Consumer Registry]

    REG --> C1[WorkflowCoordinator]
    REG --> C2[Other Consumers]

    PROC --> DR[Event Delivery Repository]
    DR --> DB

    PROC --> RETRY[Retry Policy]
    PROC --> REC[Event Recovery Service]

    REC --> EL
    REC --> OB
    REC --> DR
```

The diagram represents logical responsibilities. It does not require a separate database connection or physical database for each component.

### 4.3 Transaction boundary

The producing application service owns the business operation and its transaction boundary.

The EventPublisher participates in that transaction when recording the event and Outbox intent.

The infrastructure must not commit the event independently before the domain state change has been committed.

The exact transaction integration mechanism will be specified in the interface document.

---

## 5. Event Model

### 5.1 Event identity

Every persisted event has a unique and immutable `event_id`.

The identity is independent of:

- Delivery attempts.
- Consumer processing attempts.
- Outbox publication attempts.
- Operation identifiers.
- Correlation identifiers.

The same event retains the same identity through publication, delivery, retry and recovery.

A retry must not create a new logical event merely because an earlier publication attempt failed or its outcome became uncertain.

### 5.2 Event origin

Every event identifies the component that produced it.

The producer is responsible for defining the event name, payload and semantic meaning.

The infrastructure validates the common event envelope but does not redefine domain-specific event semantics.

### 5.3 Event categories

The platform may produce events concerning:

- Projects and workflow.
- Tasks and assignments.
- Approvals.
- Artifacts.
- Git operations.
- Agent invocations.
- Technical executions.
- Resource reservations.
- Workspace operations.
- Platform lifecycle and diagnostics.

The event catalogue remains owned by the corresponding components.

The infrastructure must not maintain a second authoritative catalogue of domain state transitions.

### 5.4 Event envelope

The common event envelope must support the following information:

| Field | Purpose |
|---|---|
| `event_id` | Unique event identity |
| `event_type` | Identifies the event kind |
| `event_version` | Identifies the event payload contract version |
| `producer` | Identifies the originating component |
| `aggregate_type` | Identifies the aggregate category when applicable |
| `aggregate_id` | Identifies the affected aggregate when applicable |
| `aggregate_sequence` | Identifies event order within the aggregate when applicable |
| `occurred_at` | Time at which the event occurred |
| `recorded_at` | Time at which the event was persisted |
| `correlation_id` | Groups related operations |
| `causation_id` | Identifies the preceding operation or event when applicable |
| `operation_id` | Identifies the associated operation when applicable |
| `payload` | Contains the event-specific information |

The exact immutable data structures and validation rules will be defined in the interface specification.

Not every event requires an aggregate sequence or operation reference. Their absence must be represented explicitly rather than inferred.

### 5.5 Event payload

Event payloads must contain enough information for the intended consumers to identify and process the event.

They should generally contain references to authoritative domain records rather than unnecessary copies of complete domain objects.

For example, an approval event may contain:

- Approval identity.
- Project identity.
- Artifact identity.
- Exact artifact version.
- Decision information, where applicable.
- Operation and correlation references.

It should not include the complete artifact content unless a specific contract requires it.

Sensitive information, credentials, secrets and unnecessary personal data must not be included.

### 5.6 Immutability

Once persisted, an event's identity, type, origin, occurrence time and payload must not be modified.

Publication and delivery information belongs to separate operational records.

An event must not be rewritten to represent a later domain state or a subsequent consumer outcome.

Corrections to domain information must be represented through new events where the producing component's event contract requires them.

---

## 6. Event Log

### 6.1 Persistence

The Event Log stores the persistent event records.

For the MVP, it uses SQLite and follows ADR-006.

The logical persistence model must support:

- Unique event identity.
- Event type and contract version.
- Producer identity.
- Aggregate references.
- Event occurrence and recording timestamps.
- Correlation and causation references.
- Payload persistence.
- Stable historical retrieval.

The Event Log is append-oriented.

The infrastructure must not update historical event payloads to reflect later states.

### 6.2 Ordering

The infrastructure guarantees ordering only within the applicable aggregate boundaries.

There is no global ordering guarantee across unrelated aggregates.

An event sequence may be used to establish the order of events belonging to the same aggregate.

The sequence must be assigned and persisted consistently with the corresponding domain transaction.

Consumers must not assume that events from different aggregates arrive in chronological order.

### 6.3 Queries

The Event Log must support the queries required by the platform, including lookup by:

- Event identity.
- Event type.
- Producer.
- Aggregate identity.
- Correlation identifier.
- Relevant operation identity.
- Time range.

Queries must support bounded results and pagination where appropriate.

The Event Log must not expose unrestricted database access to application components.

### 6.4 Retention

The MVP does not automatically delete Event Log records.

Retention, archiving and partitioning policies may be introduced later after considering storage growth, diagnostic requirements and historical traceability.

A consumer's successful processing must not delete the original event.

---

## 7. Transactional Outbox

### 7.1 Purpose

The Outbox prevents a failure between domain persistence and event publication from causing an inconsistent result.

Without an Outbox, an application service could successfully commit a domain change and then fail before publishing the corresponding event.

The Outbox ensures that the publication intent is persisted atomically with the domain change.

### 7.2 Atomic persistence

For an operation that produces an event, the logical transaction includes:

1. The domain state change.
2. The event record.
3. The corresponding Outbox record.

All three must commit successfully or none of them must become visible as a successful transaction.

The Outbox must not be populated through an independent post-commit operation that could lose the event.

### 7.3 Publication status

The Outbox tracks the publication lifecycle independently from consumer processing.

The implementation must distinguish at least:

- Pending publication.
- Publication currently being attempted.
- Confirmed publication.
- Publication requiring retry.
- Unresolved publication outcome.
- Persistent failure requiring intervention.

The exact status enumeration will be defined in the interface specification.

Publication status must not be interpreted as proof that every consumer has processed the event.

### 7.4 Publication attempts

Each publication attempt must be traceable.

The infrastructure records sufficient information to determine:

- Which event was being published.
- When the attempt occurred.
- The attempt number.
- The outcome.
- The next eligible retry time, when applicable.
- Relevant error information.

A failed attempt must not change the event payload or event identity.

### 7.5 Uncertain publication outcomes

A publication operation may be interrupted after the event has been delivered but before the infrastructure has persisted confirmation.

In this situation, the infrastructure cannot safely assume that delivery did not occur.

It must preserve the uncertainty and apply the established at-least-once semantics.

A subsequent delivery may be repeated. Consumers must therefore remain idempotent.

The infrastructure must not report confirmed publication merely because an attempt was started.

### 7.6 Separation from consumer tracking

Outbox publication and consumer processing are different concerns.

An event can have a confirmed publication outcome while one consumer has not yet processed it.

Likewise, a consumer may have processed an event even if the infrastructure has not yet confirmed the corresponding delivery attempt.

The infrastructure must preserve these distinctions during normal operation and recovery.

---

## 8. EventPublisher

### 8.1 Producer-facing responsibility

Application services use EventPublisher rather than implementing their own event persistence and publication mechanisms.

EventPublisher provides a consistent way to record an event within the producing operation's transaction.

### 8.2 Transaction participation

EventPublisher must support the transaction boundary established by the producing application service.

It must not introduce a separate transaction that could commit an event without the associated domain state change.

The application service remains responsible for deciding whether an operation should produce an event.

EventPublisher does not decide which business events are appropriate.

### 8.3 Validation

EventPublisher validates the common event envelope and required metadata.

Validation includes:

- Event identity.
- Event type and version.
- Producer identity.
- Required timestamps.
- Correlation metadata.
- Aggregate information when required.
- Payload structure according to the registered event contract.

The producing component remains responsible for semantic validation of its domain event.

### 8.4 Idempotency

The infrastructure must prevent duplicate persistence of the same logical event identity.

A repeated request with the same event identity and equivalent content must resolve consistently.

Reuse of an event identity with incompatible content must be rejected.

EventPublisher must not silently generate a new identity when a caller retries an operation whose event persistence outcome is uncertain.

### 8.5 Failure handling

If the event record or Outbox intent cannot be persisted, the producing transaction must not be reported as successfully completed when the event is mandatory for that operation.

The infrastructure must preserve enough information for the caller to distinguish:

- Confirmed persistence.
- Confirmed rejection or failure.
- An unresolved persistence outcome.

An unresolved outcome must not be treated as proof that the event was not recorded.

---

## 9. Event Processor

### 9.1 Responsibilities

Event Processor coordinates the movement of persisted events from the Outbox to registered consumers.

It is responsible for:

- Selecting eligible publication work.
- Managing publication attempts.
- Resolving applicable consumers.
- Delivering events.
- Recording consumer processing outcomes.
- Scheduling retries.
- Supporting recovery.

It does not decide what a consumer should do with an event.

### 9.2 Consumer registration

Consumers are registered explicitly through an EventConsumerRegistry.

The registry associates supported event types and versions with their consumer implementations.

The MVP does not require a dynamic distributed subscription platform.

A consumer must declare the event contracts it supports.

An event must not be delivered to an incompatible consumer implementation.

### 9.3 Consumer identity

Each consumer has a stable identity.

Processing records are maintained independently for each consumer and event.

The infrastructure must distinguish:

- The same event delivered to the same consumer more than once.
- The same event delivered to different consumers.
- A consumer that has completed processing.
- A consumer with an unresolved processing outcome.
- A consumer that has failed and may be retried.

A consumer identity must remain stable across application restarts and implementation deployments when the logical consumer remains the same.

### 9.4 Delivery and processing

The infrastructure must distinguish delivery from successful processing.

A delivery attempt means the event was presented to a consumer.

Successful processing means the consumer has completed the required logical work and its outcome has been confirmed through the agreed processing protocol.

The consumer's processing record must be persisted so that repeated delivery does not repeat the logical effect.

The exact acknowledgement protocol will be defined in the interface specification.

### 9.5 Idempotent consumers

Consumers must use the event identity to prevent duplicate logical effects.

A consumer must not assume that an event is delivered only once.

The infrastructure may provide shared delivery tracking, but it cannot guarantee idempotency of arbitrary external side effects performed by a consumer.

When processing requires a state change, the consumer must coordinate its effect and processing record according to an appropriate transactional boundary.

If the consumer calls another service, that service's own idempotency and recovery contracts remain applicable.

### 9.6 Event as trigger, not authority

An event may trigger reevaluation or a subsequent operation.

For example, WorkflowCoordinator may receive an approval event and reevaluate the affected workflow.

It must then consult ApprovalService for the authoritative approval state.

The event does not itself authorize workflow advancement.

Similarly, event delivery must not automatically invoke an agent, approve an artifact or execute a tool without the required platform control.

---

## 10. Ordering and Concurrency

### 10.1 Aggregate ordering

Ordering is guaranteed only within the applicable aggregate boundaries.

The infrastructure must preserve the defined order when dispatching events for the same aggregate where the consumer contract requires ordered processing.

It must not impose a global serialization requirement on unrelated aggregates.

### 10.2 Consumer concurrency

The infrastructure may process events from different aggregates concurrently, subject to configured resource limits.

Concurrent processing of events belonging to the same aggregate must respect the ordering guarantees required by the applicable consumer.

The implementation must prevent two workers from independently claiming the same processing unit in a way that produces inconsistent delivery state.

### 10.3 Multiple consumers

Different consumers may process the same event independently.

A failure in one consumer must not automatically invalidate the successful processing record of another consumer.

Consumer processing status is maintained separately.

### 10.4 Concurrency control

The implementation must use persisted concurrency controls appropriate to SQLite.

An in-memory lock alone is insufficient to guarantee consistency across interrupted processes or multiple workers.

The exact locking, claiming and lease mechanisms will be specified in the technical interface and implementation documents.

---

## 11. Retry and Failure Handling

### 11.1 Retry policy

Transient publication and processing failures may be retried according to the configured retry policy.

The policy must define:

- Maximum attempts.
- Backoff strategy.
- Retry eligibility.
- Delay between attempts.
- Treatment of persistent failures.

The MVP uses bounded retries and backoff.

### 11.2 Failure classification

The infrastructure must distinguish between:

- Transient failures.
- Confirmed permanent failures.
- Invalid event or consumer contracts.
- Concurrency conflicts.
- Uncertain outcomes.
- Infrastructure failures.

Not every failure is retryable.

A retry must not bypass event validation, consumer idempotency or authorization requirements.

### 11.3 Persistent failures

When the retry limit is reached, the infrastructure records a persistent failure and makes it visible for diagnosis.

A persistent failure must not cause the event to be silently deleted.

The event and its processing history remain available for inspection.

Any manual recovery or retry must be an explicit, traceable operation.

### 11.4 Uncertain consumer outcomes

If a consumer operation is interrupted after it may have produced its effect but before completion is confirmed, the infrastructure must preserve the uncertainty.

It must not blindly repeat an operation that may have produced a non-idempotent external effect.

The consumer's own recovery contract must be used to establish whether the logical effect was completed.

When the outcome cannot be established, the processing record remains unresolved and may require intervention.

---

## 12. Recovery

### 12.1 Recovery objectives

Event recovery must restore the ability to publish and process persisted events after application interruption.

It must not:

- Lose a persisted event.
- Invent successful publication or processing.
- Change historical event content.
- Create duplicate logical events.
- Remove unresolved processing records.
- Bypass consumer idempotency.

### 12.2 Outbox recovery

On startup or recovery, the infrastructure identifies Outbox records that are:

- Pending.
- Interrupted during publication.
- Eligible for retry.
- Unresolved.
- In persistent failure.

It reconciles their status using the available persisted evidence.

An unresolved publication outcome must not be converted into confirmed failure without sufficient evidence.

### 12.3 Consumer recovery

The infrastructure inspects consumer processing records and identifies incomplete or unresolved work.

Recovery must preserve:

- Event identity.
- Consumer identity.
- Processing attempt history.
- Correlation and causation information.
- Previously confirmed successful processing.

A consumer that has already completed processing must not be logically executed again merely because another delivery attempt occurs.

### 12.4 Restart scenarios

The architecture must support recovery from interruption:

1. Before the producer transaction begins.
2. During the producer transaction.
3. After the domain and event transaction commits.
4. Before publication starts.
5. During publication.
6. After delivery but before publication confirmation.
7. During consumer processing.
8. After consumer effects but before processing confirmation.
9. During retry scheduling.
10. During recovery itself.

The detailed expected outcomes and recovery procedures will be defined in the interface specification and test strategy.

---

## 13. Security and Authorization

### 13.1 Event production

Only authorized platform components may record events through the infrastructure.

The producer identity must be validated against the established component execution context.

An event envelope must not be accepted as proof that its producer was authorized to perform the underlying operation.

Authorization remains the responsibility of Orchestrator and the applicable application services.

### 13.2 Event consumption

Consumers receive only events compatible with their registered contracts and responsibilities.

The Event Processor must not grant additional permissions through event delivery.

A consumer must still use the appropriate service contracts and authorization paths when requesting operations.

### 13.3 Payload protection

Events must not contain:

- Secrets or credentials.
- Unnecessary private information.
- Unrestricted filesystem paths.
- Unnecessary complete copies of artifacts.
- Internal infrastructure details that consumers do not require.

Sensitive event data must be protected according to the platform's security and persistence requirements.

### 13.4 Diagnostics

Logs and diagnostics must preserve event, operation and correlation references without exposing sensitive payload information.

---

## 14. Observability and Diagnostics

The infrastructure must provide enough operational information to diagnose publication and processing problems.

Relevant information includes:

- Event identity.
- Event type and producer.
- Aggregate identity.
- Correlation and causation identifiers.
- Outbox publication status.
- Publication attempt count.
- Consumer identity.
- Consumer processing status.
- Processing attempt count.
- Last error category.
- Next retry time.
- Creation and update timestamps.

Structured logs must be used.

The MVP uses local diagnostics and metrics. It does not require Prometheus, Grafana or OpenTelemetry.

The diagnostic mechanisms must distinguish an event that has not yet been published from one that has been published but not processed by a particular consumer.

---

## 15. Integration with Platform Components

### 15.1 Application services

Application services produce domain events through EventPublisher.

They remain responsible for:

- Deciding which events represent meaningful domain occurrences.
- Defining event names and payloads.
- Performing their domain state changes.
- Establishing the applicable transaction boundary.

They must not implement independent Outbox or Event Log mechanisms.

### 15.2 WorkflowCoordinator

WorkflowCoordinator consumes relevant persisted events to reevaluate workflow conditions.

It must:

- Preserve event identity and causal context.
- Track processing idempotently.
- Consult authoritative application services.
- Avoid assuming global event ordering.
- Avoid interpreting events as authorization.

Its own coordination records remain separate from infrastructure delivery records.

### 15.3 Orchestrator

Orchestrator remains the central authority for platform operations.

Event delivery does not bypass Orchestrator or allow a consumer to execute privileged operations without the required authorization.

Orchestrator may coordinate operations triggered by events through the existing application contracts.

### 15.4 Event-producing components

The following components may produce events:

- ProjectService.
- TaskService.
- WorkflowService.
- ApprovalService.
- ArtifactRepository.
- GitService.
- AgentManager.
- ExecutionController.
- ResourceManager.
- WorkspaceManager.
- PlatformLifecycleManager.

Each component owns its own event catalogue and event semantics.

### 15.5 Future consumers

The infrastructure must permit new consumers to be registered without changing existing event producers, provided that the new consumer supports the event contract.

Adding a consumer must not change the logical meaning or identity of existing events.

---

## 16. Persistence Architecture

### 16.1 Technology

The MVP uses SQLite.

Event Log, Outbox and consumer delivery records use the platform's established persistence architecture.

They must not introduce an independent database or persistence subsystem for each component.

### 16.2 Logical persistence responsibilities

The persistence model must support at least:

| Logical record | Purpose |
|---|---|
| Event record | Immutable event content and identity |
| Outbox record | Publication intent and publication status |
| Publication attempt | History of publication attempts |
| Consumer processing record | Processing state for an event and consumer |
| Consumer processing attempt | History of processing attempts |

These are logical records. The exact physical schema, indexes, constraints and table organization will be defined in the interface and implementation specifications.

### 16.3 Transaction management

The infrastructure must integrate with the existing persistence and transaction conventions.

The producer transaction must atomically persist domain state, event record and Outbox intent when they share the applicable transactional boundary.

Consumer processing records must be persisted consistently with the consumer's logical effect whenever both can participate in the same transaction.

Where a consumer effect crosses service or infrastructure boundaries, the corresponding service contracts must provide their own idempotency and recovery guarantees.

### 16.4 No global transaction

The platform does not assume one global transaction spanning:

- Producer domain changes.
- Event publication.
- Multiple consumers.
- Consumer side effects.

Each component remains responsible for its own transaction and recovery boundary.

The event infrastructure provides reliable coordination through persisted identities, delivery tracking and idempotent processing.

---

## 17. MVP Scope and Exclusions

### 17.1 Included in the MVP

The MVP includes:

- SQLite persistence.
- Immutable event records.
- Transactional Outbox.
- Common EventPublisher contract.
- Explicit consumer registration.
- Per-consumer processing tracking.
- At-least-once delivery.
- Idempotent consumer requirements.
- Aggregate-level ordering.
- Bounded retries and backoff.
- Recovery after restart.
- Persistent failure visibility.
- Structured logs and local diagnostics.
- Correlation and causation propagation.

### 17.2 Excluded from the MVP

The following capabilities are not required initially:

- External message brokers.
- Distributed event streaming.
- Kafka or equivalent infrastructure.
- Exactly-once delivery guarantees.
- Global event ordering.
- Distributed multi-node processing.
- Dynamic remote consumer subscriptions.
- Event Sourcing as the primary persistence model.
- Automatic Event Log deletion.
- Automatic replay of arbitrary historical events.
- Complex event transformation pipelines.
- Cross-service global transactions.
- Distributed saga orchestration implemented by the event infrastructure.

These capabilities may be considered in future versions if the platform's requirements justify them.

---

## 18. Architectural Invariants

The implementation must preserve the following invariants:

1. Event identity is unique and immutable.
2. Event payloads are not modified after persistence.
3. The Event Log records historical events but does not replace authoritative domain state.
4. Domain state and required Outbox intent are persisted atomically.
5. EventPublisher participates in the producer's transaction.
6. Outbox publication status is separate from consumer processing status.
7. Delivery is at least once; exactly-once processing is not promised.
8. Consumers must be idempotent.
9. Consumer processing is tracked independently per consumer.
10. Event ordering is guaranteed only within applicable aggregate boundaries.
11. Events from unrelated aggregates have no global ordering guarantee.
12. Uncertain publication or processing outcomes must not be treated as confirmed failure or success.
13. Persistent failures must remain visible and traceable.
14. Recovery must preserve event, operation and consumer identities.
15. Event delivery does not grant authorization.
16. Event producers retain ownership of their domain event contracts.
17. Consumers retain ownership of their processing logic and domain effects.
18. No component may introduce an independent Event Log or Outbox mechanism.
19. The MVP does not require an external message broker.
20. No global transaction or automatic global rollback is assumed.

---

## 19. Open Design Points for the Interface Specification

The architecture establishes responsibilities and invariants. The following details must be resolved in the interface specification:

1. Exact immutable event envelope and payload contracts.
2. Event type and event version representation.
3. Aggregate identity and sequence assignment.
4. EventPublisher public and internal method signatures.
5. Transaction participation and unit-of-work integration.
6. Event Log repository contracts and query semantics.
7. Outbox record and publication status enumerations.
8. Publication attempt and error contracts.
9. Event consumer interface and acknowledgement protocol.
10. Consumer registration and event-version compatibility rules.
11. Consumer processing status and attempt contracts.
12. Idempotency identity and duplicate handling.
13. Concurrency control and event claiming.
14. Aggregate ordering enforcement.
15. Retry and backoff configuration.
16. Recovery and reconciliation operations.
17. Persistent failure and manual intervention contracts.
18. Event retention and diagnostic query boundaries.

These details must be resolved without changing the responsibilities and invariants established by this document.

---

## 20. Related Documents

This architecture must remain consistent with:

- `docs/03-architecture/components.md`
- `docs/03-architecture/architecture-decisions/ADR-006-persistence-events-and-outbox.md`
- `docs/03-architecture/approval-service-design.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/approval-service-interface.md`
- `docs/04-specifications/workflow-coordinator-interface.md`

The interface specification and test strategy will be prepared after this architecture document has been reviewed and approved.

---

## 21. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial architecture design for the platform event infrastructure |

---

**End of document**