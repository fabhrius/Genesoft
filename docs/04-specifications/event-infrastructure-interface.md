# Event Infrastructure — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/event-infrastructure-interface.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the public interfaces, internal contracts and principal data structures of the platform Event Infrastructure.

It translates the responsibilities and architectural invariants established in:

- `docs/03-architecture/event-infrastructure-design.md`
- `docs/03-architecture/components.md`
- `docs/03-architecture/architecture-decisions/ADR-006-persistence-events-and-outbox.md`

The specification establishes:

- The common event envelope.
- Event publication contracts.
- Transaction participation requirements.
- Event Log query contracts.
- Transactional Outbox contracts.
- Consumer registration and compatibility.
- Event delivery and processing contracts.
- Consumer idempotency and acknowledgement semantics.
- Retry, concurrency and recovery interfaces.
- Diagnostic and operational query contracts.
- Integration boundaries with existing platform components.

The initial implementation targets Python and SQLite.

The interfaces must preserve the possibility of evolving the underlying infrastructure without introducing dependencies on SQLite, filesystem paths or a particular messaging technology into application services.

## 2. Scope and Design Principles

### 2.1 Scope

Event Infrastructure owns:

- Common event-envelope validation.
- Immutable event persistence.
- Publication-intent persistence.
- Outbox publication lifecycle.
- Consumer registration and resolution.
- Per-consumer delivery and processing tracking.
- Retry scheduling.
- Recovery of incomplete event operations.
- Event-processing diagnostics.

It does not own:

- Domain event definitions.
- Domain state transitions.
- Business validation.
- Authorization decisions.
- Consumer business logic.
- Consumer-owned external side effects.
- Project or task lifecycle.
- Workflow progression.

### 2.2 Design principles

1. **Explicit contracts:** Every operation uses a defined request, result or event contract.
2. **Immutable events:** Persisted event identity and content cannot be modified.
3. **Transaction consistency:** Required event and Outbox records participate in the producer's transaction.
4. **At-least-once delivery:** Consumers must tolerate repeated delivery.
5. **Independent consumer tracking:** Each logical consumer has its own processing lifecycle.
6. **No implicit success:** Uncertain outcomes remain explicit.
7. **Idempotency:** Repeated publication or delivery must not create duplicate logical effects.
8. **Dependency inversion:** Public contracts do not expose SQLite or broker-specific types.
9. **Explicit registration:** Consumers and supported event contracts are registered explicitly.
10. **No duplicated authority:** Events do not replace authoritative domain services or grant authorization.
11. **Traceability:** Event, operation, correlation and causation identities are preserved.
12. **Recoverability:** Persisted state is sufficient to resume or reconcile interrupted processing.

### 2.3 Contract conventions

Unless explicitly stated otherwise:

- Contract data structures are immutable.
- Timestamps are timezone-aware `datetime` values.
- Identifiers are opaque, non-empty strings.
- Collections exposed by contracts are immutable tuples or read-only mappings.
- Payloads must be serializable using the platform's supported event serialization format.
- Physical database identifiers and storage paths are not exposed.
- Public methods return structured results rather than leaking infrastructure exceptions.

The implementation must validate the actual immutability of nested mappings and payload structures. A frozen dataclass alone does not make nested mutable objects immutable.

## 3. Core Enumerations

### 3.1 EventProducerType

Identifies the category of the event producer.

```python
from enum import Enum, auto


class EventProducerType(Enum):
    APPLICATION_SERVICE = auto()
    PLATFORM_COMPONENT = auto()
    INFRASTRUCTURE_COMPONENT = auto()
```

The value identifies the producer category. It does not grant publication permissions.

The producer identity itself is represented separately by `producer_id`.

### 3.2 EventTypeVersionStatus

Represents the compatibility status of an event contract version.

```python
class EventTypeVersionStatus(Enum):
    ACTIVE = auto()
    DEPRECATED = auto()
    UNSUPPORTED = auto()
```

Semantics:

- `ACTIVE`: New events may be produced and registered consumers may process the version.
- `DEPRECATED`: Existing events remain processable, but new production may be restricted according to the event catalogue policy.
- `UNSUPPORTED`: The infrastructure must not dispatch the event to consumers that cannot safely process it.

A deprecated version must not be interpreted as invalid historical data.

### 3.3 EventPersistenceStatus

Represents the result of an event persistence operation.

```python
class EventPersistenceStatus(Enum):
    RECORDED = auto()
    ALREADY_RECORDED = auto()
    REJECTED = auto()
    FAILED = auto()
    UNKNOWN = auto()
```

Semantics:

- `RECORDED`: The event and required Outbox intent have been persisted within the supplied transaction.
- `ALREADY_RECORDED`: An equivalent event identity already exists and the repeated request is resolved consistently.
- `REJECTED`: The request violates a contract or invariant.
- `FAILED`: Persistence failure is confirmed.
- `UNKNOWN`: The persistence outcome cannot be established.

`RECORDED` does not mean that the transaction has committed. The transaction owner remains responsible for committing it.

### 3.4 OutboxStatus

Represents the publication lifecycle of an Outbox record.

```python
class OutboxStatus(Enum):
    PENDING = auto()
    CLAIMED = auto()
    PUBLISHED = auto()
    RETRY_WAIT = auto()
    UNKNOWN = auto()
    FAILED = auto()
```

Semantics:

- `PENDING`: Publication work is available.
- `CLAIMED`: A processor has acquired the publication work.
- `PUBLISHED`: Publication was confirmed and consumer delivery work was durably established.
- `RETRY_WAIT`: A retry is scheduled.
- `UNKNOWN`: Publication may have occurred, but confirmation is unresolved.
- `FAILED`: A confirmed persistent failure requires intervention.

`PUBLISHED` does not mean every consumer has processed the event successfully.

### 3.5 EventDeliveryStatus

Represents the processing lifecycle for one event and one consumer.

```python
class EventDeliveryStatus(Enum):
    PENDING = auto()
    CLAIMED = auto()
    PROCESSING = auto()
    PROCESSED = auto()
    RETRY_WAIT = auto()
    UNKNOWN = auto()
    FAILED = auto()
    SKIPPED = auto()
```

Semantics:

- `PENDING`: Delivery is eligible for processing.
- `CLAIMED`: A processor has acquired the delivery record.
- `PROCESSING`: The consumer handler is executing.
- `PROCESSED`: Successful processing has been confirmed.
- `RETRY_WAIT`: A retry is scheduled.
- `UNKNOWN`: The processing outcome cannot be established.
- `FAILED`: A confirmed persistent processing failure requires intervention.
- `SKIPPED`: The delivery was intentionally not performed under an explicit and recorded policy decision.

`UNKNOWN` must not be converted automatically to `FAILED` or `PROCESSED`.

`SKIPPED` must not be used to hide a processing failure.

### 3.6 EventAttemptStatus

Represents an individual publication or processing attempt.

```python
class EventAttemptStatus(Enum):
    STARTED = auto()
    SUCCEEDED = auto()
    FAILED = auto()
    UNKNOWN = auto()
    CANCELLED = auto()
```

An attempt record is historical. Its outcome must not be overwritten by a later attempt.

### 3.7 EventFailureCategory

Classifies a confirmed or suspected failure.

```python
class EventFailureCategory(Enum):
    VALIDATION = auto()
    CONTRACT_INCOMPATIBLE = auto()
    CONCURRENCY_CONFLICT = auto()
    TRANSIENT_INFRASTRUCTURE = auto()
    PERMANENT_INFRASTRUCTURE = auto()
    CONSUMER_FAILURE = auto()
    TIMEOUT = auto()
    OUTCOME_UNCERTAIN = auto()
    CONFIGURATION = auto()
    UNKNOWN = auto()
```

Classification is diagnostic information. It does not by itself determine retry eligibility.

### 3.8 EventRetryDisposition

Represents the retry decision.

```python
class EventRetryDisposition(Enum):
    RETRY = auto()
    DO_NOT_RETRY = auto()
    RECONCILIATION_REQUIRED = auto()
```

An uncertain outcome normally requires reconciliation rather than a blind retry.

## 4. Event Contracts

### 4.1 EventAggregateReference

Identifies an aggregate associated with an event.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class EventAggregateReference:
    aggregate_type: str
    aggregate_id: str
    aggregate_sequence: int | None
```

Invariants:

1. `aggregate_type` and `aggregate_id` must be non-empty.
2. `aggregate_sequence`, when supplied, must be positive.
3. Sequence values are meaningful only within the identified aggregate.
4. An event without an aggregate must represent that absence explicitly.
5. The infrastructure must not infer an aggregate from payload contents.

### 4.2 EventRecord

Represents the common immutable event envelope persisted in the Event Log.

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Mapping


@dataclass(frozen=True)
class EventRecord:
    event_id: str
    event_type: str
    event_version: str
    producer_id: str
    producer_type: EventProducerType
    aggregate: EventAggregateReference | None
    occurred_at: datetime
    recorded_at: datetime
    correlation_id: str
    causation_id: str | None
    operation_id: str | None
    payload: Mapping[str, object]
```

Invariants:

1. `event_id` uniquely identifies the event.
2. `event_type` identifies an event registered in the platform event catalogue.
3. `event_version` identifies the exact event contract version.
4. `producer_id` identifies the component responsible for producing the event.
5. `producer_type` identifies the producer category.
6. `aggregate` may be absent when the event is not associated with an aggregate.
7. `occurred_at` and `recorded_at` must be timezone-aware.
8. `recorded_at` is assigned by the infrastructure and cannot be supplied as authoritative producer data.
9. `correlation_id` is required.
10. `causation_id` identifies the immediate causal event or operation when applicable.
11. `operation_id` identifies the operation associated with the event when applicable.
12. `payload` must conform to the registered event contract.
13. Payload data must not contain secrets or unnecessary sensitive information.
14. The event record must be immutable after persistence.
15. The event record must not contain publication or consumer-processing status.

The infrastructure must preserve the distinction between `occurred_at` and `recorded_at`.

### 4.3 EventDraft

Represents an event submitted for persistence by a producer.

```python
@dataclass(frozen=True)
class EventDraft:
    event_id: str
    event_type: str
    event_version: str
    producer_id: str
    producer_type: EventProducerType
    aggregate: EventAggregateReference | None
    occurred_at: datetime
    correlation_id: str
    causation_id: str | None
    operation_id: str | None
    payload: Mapping[str, object]
```

Invariants:

1. The producer supplies the event identity.
2. The producer supplies the actual occurrence time.
3. The infrastructure supplies `recorded_at`.
4. All event metadata must satisfy the corresponding `EventRecord` invariants.
5. The event draft must not contain an Outbox status or consumer status.
6. The draft must not be modified after submission.

The producer must preserve the same `event_id` when retrying a persistence request whose outcome is uncertain.

It must not generate a new event identity merely because a previous persistence response was lost.

### 4.4 EventReference

Identifies an exact persisted event.

```python
@dataclass(frozen=True)
class EventReference:
    event_id: str
```

The reference does not grant access or authorization.

### 4.5 EventContractDescriptor

Describes an event type and supported version.

```python
@dataclass(frozen=True)
class EventContractDescriptor:
    event_type: str
    event_version: str
    producer_id: str
    status: EventTypeVersionStatus
    payload_schema_reference: str
```

Invariants:

1. The descriptor identifies one exact event contract version.
2. The schema reference identifies a registered validation contract.
3. The descriptor does not contain executable payload instructions.
4. Event contract ownership remains with the producing component.
5. The infrastructure maintains only the metadata needed for validation and compatibility.

### 4.6 EventPayloadValidationResult

Represents the result of validating an event payload.

```python
@dataclass(frozen=True)
class EventPayloadValidationResult:
    valid: bool
    error_code: str | None
    message: str | None
```

A valid result must not contain a validation error.

An invalid result must contain a controlled error description.

The result must not expose secrets or raw infrastructure exceptions.

## 5. Transaction Contracts

### 5.1 TransactionContext

Represents an active transaction owned by the producing application component.

The event infrastructure must not create or commit an independent transaction for producer event persistence.

The common transaction contract is:

```python
from typing import Protocol


class TransactionContext(Protocol):
    @property
    def transaction_id(self) -> str:
        ...

    @property
    def is_active(self) -> bool:
        ...
```

The contract is an opaque transaction identity and lifecycle reference.

It must not expose:

- SQLite connections.
- Database cursors.
- SQL statements.
- Physical database paths.
- Infrastructure-specific transaction objects.

The actual transaction implementation belongs to the platform persistence infrastructure.

### 5.2 Transaction participation rules

The producing application service owns the transaction boundary.

For an operation that changes domain state and produces an event, the transaction must include:

1. The domain state change.
2. The Event Log record.
3. The Outbox publication-intent record.

All three must commit successfully or none may become visible as a successful operation.

The EventPublisher must not commit the transaction.

The EventPublisher must not open an independent transaction.

The repositories participating in the operation must use the same underlying transaction context.

### 5.3 Transaction ownership

The application service remains responsible for:

- Beginning the transaction.
- Applying domain changes.
- Requesting event persistence.
- Committing or rolling back.
- Resolving the final operation outcome.

EventPublisher is responsible for recording the event and publication intent within the supplied transaction.

If event persistence fails, the producing operation must not be reported as successfully completed when the event is mandatory.

If commit outcome becomes uncertain, the application service must preserve the operation identity and reconcile the transaction outcome before repeating the logical operation.

### 5.4 Cross-boundary operations

Some operations, such as Git mutations, cannot participate in the SQLite transaction that records their metadata and event.

In these cases:

1. The responsible service executes the external operation.
2. It reconciles the external operation outcome.
3. It persists the confirmed domain metadata, event and Outbox intent consistently in its local transaction.
4. If the external operation outcome is uncertain, it must not publish an event claiming confirmed success.
5. Recovery must preserve the external operation identity and reconcile before deciding whether a success or failure event is appropriate.

The Transactional Outbox does not make external operations atomic with SQLite.

## 6. EventPublisher Interface

### 6.1 Responsibility

`EventPublisher` is the common producer-facing interface used by application services to persist events and their publication intent.

It does not execute consumer handlers.

It does not commit the producer transaction.

It does not authorize the business operation.

### 6.2 EventPublicationResult

Represents the result of recording an event within the supplied transaction.

```python
@dataclass(frozen=True)
class EventPublicationResult:
    status: EventPersistenceStatus
    event_reference: EventReference | None
    error: "PlatformError | None"
```

Invariants:

1. `RECORDED` requires an event reference.
2. `ALREADY_RECORDED` requires an event reference.
3. `REJECTED` and `FAILED` must not claim a newly persisted event.
4. `UNKNOWN` must preserve the submitted event identity.
5. A successful persistence result does not imply transaction commit.
6. The result must not claim that consumers have processed the event.

### 6.3 Public EventPublisher protocol

```python
class EventPublisher(Protocol):

    def record(
        self,
        event: EventDraft,
        transaction: TransactionContext,
    ) -> EventPublicationResult:
        ...
```

The method records the event and corresponding Outbox intent within the supplied transaction.

It must not commit or roll back the transaction.

### 6.4 Publication validation

Before recording an event, the implementation must validate:

- Event identity.
- Event type and version.
- Producer registration.
- Producer permission to publish the event type.
- Aggregate reference consistency.
- Timestamp validity.
- Correlation metadata.
- Payload schema compatibility.
- Event identity uniqueness.

Authorization to perform the originating business operation remains outside EventPublisher.

Producer registration and event-type publication permissions are infrastructure-level contract checks, not substitutes for Orchestrator authorization.

### 6.5 Duplicate event handling

If the same `event_id` is submitted again:

- Equivalent event content must resolve as `ALREADY_RECORDED`.
- Incompatible content must be rejected.
- An unresolved prior persistence outcome must not cause a new event identity to be generated.
- The infrastructure must not create a second Outbox record for the same event identity.

Equivalence must be evaluated using a deterministic canonical representation of the event's immutable content.

The comparison must not rely on Python object identity or mapping insertion order.

### 6.6 EventPublisher failure semantics

The implementation must distinguish:

- Validation rejection.
- Confirmed persistence failure.
- Confirmed existing equivalent event.
- Uncertain persistence outcome.

An uncertain result must preserve the event identity so that the producer can reconcile the operation.

## 7. Event Log Contracts

### 7.1 EventLogQuery

Represents a bounded query against persisted events.

```python
@dataclass(frozen=True)
class EventLogQuery:
    event_type: str | None = None
    producer_id: str | None = None
    aggregate_type: str | None = None
    aggregate_id: str | None = None
    correlation_id: str | None = None
    operation_id: str | None = None
    occurred_after: datetime | None = None
    occurred_before: datetime | None = None
    page_size: int = 100
    cursor: str | None = None
```

Invariants:

1. Optional filters are combined using AND semantics.
2. Time filters must be timezone-aware.
3. `occurred_after` must not be later than `occurred_before`.
4. `page_size` must be positive and bounded by configured infrastructure limits.
5. `cursor` is opaque.
6. Pagination must use a stable ordering.
7. Queries must not expose unrestricted database access.

### 7.2 EventLogQueryResult

```python
@dataclass(frozen=True)
class EventLogQueryResult:
    events: tuple[EventRecord, ...]
    next_cursor: str | None
    has_more: bool
```

The returned events are immutable snapshots.

`has_more` must be consistent with `next_cursor`.

### 7.3 Public EventLog protocol

```python
class EventLog(Protocol):

    def get_event(
        self,
        event_id: str,
    ) -> EventRecord | None:
        ...

    def query_events(
        self,
        query: EventLogQuery,
    ) -> EventLogQueryResult:
        ...
```

The EventLog public query interface is read-only.

Event creation is performed through EventPublisher.

The EventLog must not expose update or delete operations for persisted event payloads.

### 7.4 Event ordering

When events belong to the same aggregate, the infrastructure must preserve the aggregate sequence assigned by the producing component within the applicable transaction.

The EventLog must reject or report an invalid sequence according to the aggregate's event contract.

No global ordering is guaranteed across unrelated aggregates.

The infrastructure must not use `occurred_at` alone as proof of aggregate ordering.

## 8. Transactional Outbox Contracts

### 8.1 OutboxRecord

Represents the publication lifecycle of one persisted event.

```python
@dataclass(frozen=True)
class OutboxRecord:
    event_id: str
    status: OutboxStatus
    attempt_count: int
    next_attempt_at: datetime | None
    claimed_by: str | None
    claim_expires_at: datetime | None
    last_error_code: str | None
    created_at: datetime
    updated_at: datetime
```

Invariants:

1. `event_id` identifies an existing immutable EventRecord.
2. There is at most one Outbox record per event identity.
3. `attempt_count` is zero or greater.
4. `next_attempt_at`, when present, is timezone-aware.
5. Claim information is present only when a claim is active or requires reconciliation.
6. Publication status does not represent consumer processing status.
7. Historical attempts are stored separately.
8. `PUBLISHED` means delivery work was durably established, not that all consumers completed processing.

### 8.2 OutboxAttempt

Represents one publication attempt.

```python
@dataclass(frozen=True)
class OutboxAttempt:
    attempt_id: str
    event_id: str
    attempt_number: int
    status: EventAttemptStatus
    started_at: datetime
    completed_at: datetime | None
    error_category: EventFailureCategory | None
    error_code: str | None
```

Attempt records are immutable after their outcome has been confirmed.

An unresolved attempt may retain an `UNKNOWN` status until reconciliation.

### 8.3 OutboxClaimRequest

```python
@dataclass(frozen=True)
class OutboxClaimRequest:
    processor_id: str
    batch_size: int
    lease_duration_seconds: int
    current_time: datetime
```

Invariants:

- `processor_id` is required.
- `batch_size` must be positive and bounded.
- Lease duration must be positive.
- `current_time` must be timezone-aware.
- Claims must be acquired through persisted concurrency controls.

### 8.4 OutboxClaimResult

```python
@dataclass(frozen=True)
class OutboxClaimResult:
    records: tuple[OutboxRecord, ...]
```

Only records successfully claimed by the requesting processor may be returned.

### 8.5 OutboxPublicationResult

```python
@dataclass(frozen=True)
class OutboxPublicationResult:
    event_id: str
    status: OutboxStatus
    error: "PlatformError | None"
```

The result must preserve the event identity.

It must not claim `PUBLISHED` before the delivery work has been durably established.

### 8.6 Internal OutboxRepository protocol

```python
class OutboxRepository(Protocol):

    def claim_pending(
        self,
        request: OutboxClaimRequest,
    ) -> OutboxClaimResult:
        ...

    def mark_published(
        self,
        event_id: str,
        processor_id: str,
        transaction: TransactionContext,
    ) -> None:
        ...

    def schedule_retry(
        self,
        event_id: str,
        next_attempt_at: datetime,
        error_code: str,
        transaction: TransactionContext,
    ) -> None:
        ...

    def mark_unknown(
        self,
        event_id: str,
        error_code: str | None,
        transaction: TransactionContext,
    ) -> None:
        ...

    def mark_failed(
        self,
        event_id: str,
        error_code: str,
        transaction: TransactionContext,
    ) -> None:
        ...

    def get_outbox_record(
        self,
        event_id: str,
    ) -> OutboxRecord | None:
        ...
```

The repository is internal to Event Infrastructure.

Application services must not depend on it directly.

### 8.7 Outbox state transitions

Allowed transitions are:

| Current status | Allowed next status |
|---|---|
| PENDING | CLAIMED |
| CLAIMED | PUBLISHED |
| CLAIMED | RETRY_WAIT |
| CLAIMED | UNKNOWN |
| CLAIMED | FAILED |
| RETRY_WAIT | CLAIMED |
| UNKNOWN | CLAIMED, PUBLISHED, RETRY_WAIT, FAILED |
| FAILED | CLAIMED only through explicit authorized recovery |

A transition must be conditional on the current persisted state.

An expired claim does not automatically prove that publication did not occur.

Recovery must consider whether delivery work may already have been established.

## 9. Consumer Contracts

### 9.1 EventConsumerDescriptor

Identifies a logical consumer and the event versions it supports.

```python
@dataclass(frozen=True)
class EventConsumerDescriptor:
    consumer_id: str
    consumer_version: str
    supported_event_types: tuple[EventContractDescriptor, ...]
    enabled: bool
```

Invariants:

1. `consumer_id` is stable across restarts and deployments of the same logical consumer.
2. `consumer_version` identifies the implementation contract version.
3. Supported event types and versions must be explicit.
4. Duplicate event-type/version declarations are invalid.
5. A disabled consumer must not receive new processing claims.
6. Disabling a consumer must not erase existing delivery history.

Changing the logical purpose of a consumer requires a new consumer identity.

A deployment that preserves the same logical processing responsibility may retain its consumer identity while updating its implementation version.

### 9.2 EventConsumerRegistry

The registry maintains explicit consumer registrations.

```python
class EventConsumerRegistry(Protocol):

    def register(
        self,
        descriptor: EventConsumerDescriptor,
        consumer: "EventConsumer",
    ) -> None:
        ...

    def unregister(
        self,
        consumer_id: str,
    ) -> None:
        ...

    def get_consumer(
        self,
        consumer_id: str,
    ) -> "EventConsumer | None":
        ...

    def find_compatible_consumers(
        self,
        event_type: str,
        event_version: str,
    ) -> tuple[EventConsumerDescriptor, ...]:
        ...
```

Registration must reject:

- Duplicate consumer identities with incompatible definitions.
- Invalid event contract references.
- Unsupported event versions.
- Missing handler implementations.

Registration is explicit. The MVP does not require remote or dynamic distributed subscriptions.

### 9.3 ConsumerProcessingContext

Provides processing metadata to a consumer.

```python
@dataclass(frozen=True)
class ConsumerProcessingContext:
    event_id: str
    consumer_id: str
    delivery_id: str
    attempt_number: int
    correlation_id: str
    causation_id: str | None
    operation_id: str | None
```

The context does not grant authorization.

The consumer must use the established platform service contracts and authorization mechanisms when performing operations.

### 9.4 ConsumerProcessingOutcome

Represents the consumer handler's reported outcome.

```python
@dataclass(frozen=True)
class ConsumerProcessingOutcome:
    status: EventDeliveryStatus
    error_code: str | None
    retry_after_seconds: int | None
```

The handler may report:

- `PROCESSED` when its logical processing is confirmed.
- `RETRY_WAIT` when a confirmed transient failure permits retry.
- `FAILED` when a confirmed permanent failure occurred.
- `UNKNOWN` when the effect may have occurred but cannot be confirmed.

The handler must not return infrastructure-owned claim states such as `CLAIMED` or `PROCESSING`.

`retry_after_seconds`, when supplied, must be positive and bounded.

### 9.5 EventConsumer protocol

```python
class EventConsumer(Protocol):

    def process(
        self,
        event: EventRecord,
        context: ConsumerProcessingContext,
    ) -> ConsumerProcessingOutcome:
        ...
```

The consumer owns its business processing logic.

It must:

1. Validate the event contract it declared support for.
2. Use `event_id` as the idempotency identity for logical processing.
3. Consult authoritative services when current domain state is required.
4. Preserve operation and correlation references.
5. Avoid treating event payloads as executable instructions.
6. Avoid bypassing Orchestrator authorization.
7. Return an outcome consistent with the actual processing result.
8. Preserve uncertainty when the effect may have occurred but cannot be established.

The infrastructure must not assume that a handler returning an exception proves that no side effect occurred.

### 9.6 Consumer idempotency

The logical processing identity is:

```python
@dataclass(frozen=True)
class ConsumerProcessingIdentity:
    event_id: str
    consumer_id: str
```

The pair must be unique.

A consumer must not use delivery attempt number as its logical idempotency identity.

Repeated delivery of the same event to the same logical consumer must resolve against the same processing identity.

A different consumer processing the same event has an independent identity.

### 9.7 Consumer effect consistency

The infrastructure can coordinate delivery tracking, but it cannot guarantee atomicity with arbitrary external side effects.

Where the consumer's effect and processing completion record can participate in the same transaction, the implementation should persist them consistently.

Where the effect is performed through another service or external system, the consumer must use that service's idempotency and recovery contracts.

A consumer must not report `PROCESSED` merely because it started an operation.

If an operation returns an uncertain outcome, the consumer must preserve `UNKNOWN` and reconcile before reporting completion.

## 10. Delivery and Processing Records

### 10.1 EventDeliveryRecord

Represents the processing state for one event and one consumer.

```python
@dataclass(frozen=True)
class EventDeliveryRecord:
    delivery_id: str
    event_id: str
    consumer_id: str
    consumer_version: str
    status: EventDeliveryStatus
    attempt_count: int
    next_attempt_at: datetime | None
    claimed_by: str | None
    claim_expires_at: datetime | None
    last_error_code: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
```

Invariants:

1. The pair `(event_id, consumer_id)` is unique.
2. `delivery_id` uniquely identifies the delivery record.
3. `consumer_version` identifies the implementation version used for the relevant processing attempt.
4. `attempt_count` is zero or greater.
5. Claim information must be consistent with the delivery status.
6. `completed_at` is present only when processing is confirmed complete.
7. `UNKNOWN` must not have a successful completion timestamp.
8. A new attempt must not overwrite the history of previous attempts.

### 10.2 EventDeliveryAttempt

```python
@dataclass(frozen=True)
class EventDeliveryAttempt:
    attempt_id: str
    delivery_id: str
    attempt_number: int
    consumer_version: str
    status: EventAttemptStatus
    started_at: datetime
    completed_at: datetime | None
    error_category: EventFailureCategory | None
    error_code: str | None
```

Each processing attempt is separately traceable.

The historical record must remain available after retries.

### 10.3 Delivery claim request

```python
@dataclass(frozen=True)
class EventDeliveryClaimRequest:
    processor_id: str
    batch_size: int
    lease_duration_seconds: int
    current_time: datetime
    consumer_ids: tuple[str, ...] | None = None
```

The processor may restrict claims to a set of registered consumers.

An empty consumer filter must not be interpreted as permission to deliver to unregistered consumers.

### 10.4 Delivery claim result

```python
@dataclass(frozen=True)
class EventDeliveryClaimResult:
    records: tuple[EventDeliveryRecord, ...]
```

The result contains only records successfully claimed by the requesting processor.

### 10.5 Internal EventDeliveryRepository protocol

```python
class EventDeliveryRepository(Protocol):

    def create_pending_deliveries(
        self,
        event: EventRecord,
        consumers: tuple[EventConsumerDescriptor, ...],
        transaction: TransactionContext,
    ) -> tuple[EventDeliveryRecord, ...]:
        ...

    def claim_pending(
        self,
        request: EventDeliveryClaimRequest,
    ) -> EventDeliveryClaimResult:
        ...

    def get_delivery(
        self,
        event_id: str,
        consumer_id: str,
    ) -> EventDeliveryRecord | None:
        ...

    def mark_processing(
        self,
        delivery_id: str,
        processor_id: str,
        transaction: TransactionContext,
    ) -> None:
        ...

    def mark_processed(
        self,
        delivery_id: str,
        transaction: TransactionContext,
    ) -> None:
        ...

    def schedule_retry(
        self,
        delivery_id: str,
        next_attempt_at: datetime,
        error_code: str,
        transaction: TransactionContext,
    ) -> None:
        ...

    def mark_unknown(
        self,
        delivery_id: str,
        error_code: str | None,
        transaction: TransactionContext,
    ) -> None:
        ...

    def mark_failed(
        self,
        delivery_id: str,
        error_code: str,
        transaction: TransactionContext,
    ) -> None:
        ...
```

This repository is internal to Event Infrastructure.

Consumers must not modify delivery records directly.

### 10.6 Delivery creation and consumer registration snapshot

When an event becomes eligible for dispatch, the infrastructure resolves the compatible registered consumers.

The set of consumers selected for that event must be persisted as delivery records.

The consumer set must not be silently recalculated on every retry.

This ensures that:

- A consumer is not accidentally added to an old event because of a later registration.
- A consumer is not silently removed from an event because its registration changes.
- Recovery uses the same logical delivery obligations.

Any explicit administrative change to a persisted delivery obligation must be recorded as a traceable intervention.

## 11. EventProcessor Interface

### 11.1 Responsibility

`EventProcessor` coordinates Outbox publication and consumer delivery.

It owns:

- Claiming eligible Outbox work.
- Resolving registered consumers.
- Establishing delivery records.
- Claiming consumer delivery work.
- Invoking compatible consumers.
- Recording processing outcomes.
- Scheduling retries.
- Preserving uncertain outcomes.

It does not own consumer business logic or domain state.

### 11.2 EventProcessorRunRequest

```python
@dataclass(frozen=True)
class EventProcessorRunRequest:
    processor_id: str
    publication_batch_size: int
    delivery_batch_size: int
    current_time: datetime
```

Invariants:

- `processor_id` is required.
- Both batch sizes must be positive and bounded.
- `current_time` must be timezone-aware.
- The request does not grant authorization to execute consumer business operations.

### 11.3 EventProcessorRunResult

```python
@dataclass(frozen=True)
class EventProcessorRunResult:
    processor_id: str
    claimed_publications: int
    published_events: int
    claimed_deliveries: int
    processed_deliveries: int
    retry_scheduled: int
    unknown_outcomes: int
    failed_deliveries: int
```

All counters must be non-negative.

The result is an operational summary, not a replacement for persisted event and delivery records.

### 11.4 EventProcessor public protocol

```python
class EventProcessor(Protocol):

    def process_pending(
        self,
        request: EventProcessorRunRequest,
    ) -> EventProcessorRunResult:
        ...

    def get_delivery_status(
        self,
        event_id: str,
        consumer_id: str,
    ) -> EventDeliveryRecord | None:
        ...

    def get_event_processing_status(
        self,
        event_id: str,
    ) -> "EventProcessingSummary | None":
        ...
```

`process_pending` performs a bounded processing cycle.

It must not run indefinitely or ignore configured resource limits.

### 11.5 EventProcessingSummary

```python
@dataclass(frozen=True)
class EventProcessingSummary:
    event_id: str
    outbox_status: OutboxStatus
    deliveries: tuple[EventDeliveryRecord, ...]
    pending_count: int
    processing_count: int
    processed_count: int
    unknown_count: int
    failed_count: int
```

The summary represents the persisted state at query time.

It must not infer that an event is globally complete solely from its Outbox status.

### 11.6 Publication and delivery sequencing

For an event with registered consumers, the infrastructure must:

1. Claim the Outbox record.
2. Load the immutable event.
3. Resolve compatible consumers.
4. Persist delivery records for the resolved consumer set.
5. Confirm publication only when the delivery work is durably established.
6. Process each delivery independently.

The creation of delivery records and transition to `PUBLISHED` must be coordinated transactionally.

If there are no compatible consumers, the infrastructure must apply an explicit configured policy. It must not silently discard the event.

The MVP default is to preserve the event and record a visible no-compatible-consumer condition requiring registration or intervention.

### 11.7 Consumer invocation

Before invoking a consumer, EventProcessor must verify:

- The consumer remains registered and enabled.
- The consumer supports the exact event type and version.
- The delivery record belongs to that consumer.
- The delivery has been successfully claimed.
- No confirmed processing record already exists.

A duplicate event delivery to a consumer already marked `PROCESSED` must not invoke the handler again.

A delivery with an unresolved outcome must follow the reconciliation policy rather than being treated as a fresh operation.

## 12. Retry and Backoff Contracts

### 12.1 EventRetryPolicy

Determines whether an event operation may be retried.

```python
@dataclass(frozen=True)
class EventRetryContext:
    event_id: str
    consumer_id: str | None
    attempt_number: int
    failure_category: EventFailureCategory
    error_code: str | None
    current_time: datetime
```

```python
@dataclass(frozen=True)
class EventRetryDecision:
    disposition: EventRetryDisposition
    next_attempt_at: datetime | None
    reason_code: str
```

Internal policy protocol:

```python
class EventRetryPolicy(Protocol):

    def evaluate(
        self,
        context: EventRetryContext,
    ) -> EventRetryDecision:
        ...
```

### 12.2 Retry rules

The retry policy must:

- Apply bounded retry attempts.
- Use configured backoff.
- Distinguish transient and permanent failures.
- Preserve the event and delivery identities.
- Avoid retrying confirmed permanent failures.
- Avoid blind retries of uncertain non-idempotent effects.
- Preserve a diagnostic reason for every retry decision.

`RECONCILIATION_REQUIRED` means the infrastructure or responsible consumer must establish the previous outcome before another logical attempt is made.

### 12.3 Retry ownership

The EventProcessor coordinates retry scheduling.

The EventRetryPolicy determines retry eligibility and delay.

The consumer remains responsible for reconciling its own business effects when they cross service or infrastructure boundaries.

Event Infrastructure must not attempt to repair a consumer's domain state.

## 13. Concurrency and Ordering Contracts

### 13.1 EventProcessorIdentity

Each processor instance must have a stable identity during its operational lifetime.

```python
@dataclass(frozen=True)
class EventProcessorIdentity:
    processor_id: str
```

Multiple processor instances may run concurrently.

### 13.2 Claim semantics

Claims must use persisted concurrency controls.

An in-memory lock alone is insufficient.

A claim must include:

- Processor identity.
- Claim time.
- Lease expiration.
- Conditional state transition.

A processor must not claim a record already owned by another processor with a valid lease.

### 13.3 Lease expiration

Lease expiration means that the previous processor no longer has an active claim according to the persisted lease policy.

It does not prove that the previous processor did not execute the publication or consumer effect.

Recovery must preserve this distinction.

An expired `PROCESSING` delivery with a possible external effect must become `UNKNOWN` or enter a consumer-specific reconciliation path.

It must not be reset blindly to `PENDING`.

### 13.4 Aggregate ordering

For consumers requiring ordered processing, events from the same aggregate must be processed in aggregate sequence order.

A later event from an aggregate must not be processed ahead of an earlier unresolved event when doing so would violate the consumer's declared ordering requirement.

Different aggregates may be processed concurrently.

The infrastructure must not impose global ordering.

### 13.5 Consumer ordering declaration

The consumer descriptor must be extended in implementation with an explicit ordering policy before ordered parallel processing is enabled.

The MVP default is conservative:

- Preserve order within an aggregate.
- Do not process a later event for the same aggregate and consumer while an earlier delivery remains unresolved.
- Permit concurrency across unrelated aggregates.

The exact policy must be validated against the event catalogue and test strategy.

## 14. Recovery Contracts

### 14.1 EventRecoveryQuery

```python
@dataclass(frozen=True)
class EventRecoveryQuery:
    processor_id: str | None = None
    event_id: str | None = None
    consumer_id: str | None = None
    include_expired_claims: bool = True
    include_unknown: bool = True
    page_size: int = 100
    cursor: str | None = None
```

### 14.2 EventRecoveryItem

```python
@dataclass(frozen=True)
class EventRecoveryItem:
    event_id: str
    consumer_id: str | None
    outbox_status: OutboxStatus | None
    delivery_status: EventDeliveryStatus | None
    last_attempt_id: str | None
    recovery_reason: str
    requires_reconciliation: bool
```

`consumer_id` is absent for publication-level recovery items.

### 14.3 EventRecoveryResult

```python
@dataclass(frozen=True)
class EventRecoveryResult:
    items: tuple[EventRecoveryItem, ...]
    next_cursor: str | None
    has_more: bool
```

### 14.4 EventRecoveryService protocol

```python
class EventRecoveryService(Protocol):

    def find_recovery_candidates(
        self,
        query: EventRecoveryQuery,
    ) -> EventRecoveryResult:
        ...

    def reconcile_publication(
        self,
        event_id: str,
    ) -> OutboxPublicationResult:
        ...

    def reconcile_delivery(
        self,
        event_id: str,
        consumer_id: str,
    ) -> EventDeliveryRecord | None:
        ...
```

### 14.5 Recovery rules

Recovery must:

1. Preserve original event identity.
2. Preserve publication and delivery attempt history.
3. Inspect persisted Outbox and delivery states.
4. Reconcile expired claims.
5. Distinguish confirmed completion from uncertain outcomes.
6. Avoid blind retries of potentially non-idempotent effects.
7. Preserve unresolved records for diagnosis.
8. Use the responsible consumer's recovery contract when consumer effects require reconciliation.

The infrastructure must not fabricate successful consumer processing.

### 14.6 Manual intervention

Manual recovery actions must be explicit and traceable.

They must include:

- Target event identity.
- Target consumer identity when applicable.
- Requested recovery action.
- Authorized actor or platform component.
- Reason.
- Correlation identity.
- Result.

A manual retry must not erase historical attempts.

The Event Infrastructure does not independently grant permission for manual intervention. Authorization remains under the established platform control mechanisms.

## 15. Diagnostic Contracts

### 15.1 EventDiagnosticQuery

```python
@dataclass(frozen=True)
class EventDiagnosticQuery:
    event_id: str | None = None
    consumer_id: str | None = None
    status: OutboxStatus | EventDeliveryStatus | None = None
    error_code: str | None = None
    page_size: int = 100
    cursor: str | None = None
```

### 15.2 EventDiagnosticRecord

```python
@dataclass(frozen=True)
class EventDiagnosticRecord:
    event_id: str
    consumer_id: str | None
    status: OutboxStatus | EventDeliveryStatus
    attempt_count: int
    last_error_code: str | None
    last_updated_at: datetime
    requires_intervention: bool
```

### 15.3 EventDiagnosticService protocol

```python
class EventDiagnosticService(Protocol):

    def query(
        self,
        query: EventDiagnosticQuery,
    ) -> "EventDiagnosticQueryResult":
        ...
```

The diagnostic interface is read-only.

It must not expose secrets, full sensitive payloads or unrestricted infrastructure details.

### 15.4 EventDiagnosticQueryResult

```python
@dataclass(frozen=True)
class EventDiagnosticQueryResult:
    records: tuple[EventDiagnosticRecord, ...]
    next_cursor: str | None
    has_more: bool
```

## 16. Internal Repository Contracts

### 16.1 EventLogRepository

```python
class EventLogRepository(Protocol):

    def insert(
        self,
        event: EventRecord,
        transaction: TransactionContext,
    ) -> None:
        ...

    def get(
        self,
        event_id: str,
    ) -> EventRecord | None:
        ...

    def query(
        self,
        query: EventLogQuery,
    ) -> EventLogQueryResult:
        ...
```

`insert` must reject incompatible duplicate identities.

The repository must not expose update or delete operations for event records.

### 16.2 EventContractRegistry

```python
class EventContractRegistry(Protocol):

    def get_contract(
        self,
        event_type: str,
        event_version: str,
    ) -> EventContractDescriptor | None:
        ...

    def validate_payload(
        self,
        event_type: str,
        event_version: str,
        payload: Mapping[str, object],
    ) -> EventPayloadValidationResult:
        ...
```

The registry validates common contract compatibility.

It does not own the business meaning of domain event payloads.

### 16.3 EventAttemptRepository

```python
class EventAttemptRepository(Protocol):

    def record_publication_attempt(
        self,
        attempt: OutboxAttempt,
        transaction: TransactionContext,
    ) -> None:
        ...

    def record_delivery_attempt(
        self,
        attempt: EventDeliveryAttempt,
        transaction: TransactionContext,
    ) -> None:
        ...

    def get_publication_attempts(
        self,
        event_id: str,
    ) -> tuple[OutboxAttempt, ...]:
        ...

    def get_delivery_attempts(
        self,
        delivery_id: str,
    ) -> tuple[EventDeliveryAttempt, ...]:
        ...
```

Attempt history is append-oriented.

A completed attempt must not be rewritten to represent a subsequent retry.

### 16.4 Repository boundaries

All repositories are internal infrastructure contracts.

Application services must use:

- `EventPublisher` for event persistence.
- `EventLog` for permitted event queries.
- Existing EventProcessor integration contracts where processing status is required.

They must not access EventLogRepository, OutboxRepository or EventDeliveryRepository directly.

## 17. Error Handling

### 17.1 PlatformError

All public results reuse the platform's existing `PlatformError` contract.

Event Infrastructure must not introduce a competing global error model.

The error code must be stable and suitable for application-level handling.

Error messages must not expose:

- SQL statements.
- Database paths.
- Credentials.
- Secret values.
- Raw stack traces.
- Sensitive event payloads.

### 17.2 Error categories

The implementation should define stable error codes for at least:

- `EVENT_INVALID`
- `EVENT_TYPE_UNKNOWN`
- `EVENT_VERSION_UNSUPPORTED`
- `EVENT_PRODUCER_UNREGISTERED`
- `EVENT_ID_CONFLICT`
- `EVENT_PERSISTENCE_FAILED`
- `EVENT_PERSISTENCE_UNKNOWN`
- `OUTBOX_CLAIM_CONFLICT`
- `OUTBOX_PUBLICATION_FAILED`
- `OUTBOX_PUBLICATION_UNKNOWN`
- `EVENT_CONSUMER_UNREGISTERED`
- `EVENT_CONSUMER_INCOMPATIBLE`
- `EVENT_DELIVERY_CLAIM_CONFLICT`
- `EVENT_CONSUMER_FAILED`
- `EVENT_CONSUMER_UNKNOWN`
- `EVENT_RETRY_LIMIT_REACHED`
- `EVENT_RECOVERY_REQUIRED`

The codes are examples of the required catalogue entries and must be aligned with the platform error catalogue during implementation.

### 17.3 Exception handling

Infrastructure exceptions must be translated into controlled platform errors at the appropriate boundary.

Unexpected exceptions must not be silently swallowed.

If an exception occurs after a consumer may have produced an effect, the delivery outcome must be treated as uncertain unless the consumer contract establishes a confirmed failure.

## 18. Persistence and Transactional Consistency

### 18.1 Logical persistence records

The MVP requires logical persistence for:

- Event records.
- Outbox records.
- Publication attempts.
- Consumer delivery records.
- Delivery attempts.
- Consumer registration metadata where persistence is required.
- Recovery and intervention history where applicable.

The exact physical table names and schema are implementation details.

### 18.2 Producer transaction

The following records must be persisted in the producer transaction:

- Domain state change.
- Event record.
- Outbox record.

A successful producer operation must not become visible without its mandatory event and Outbox intent.

### 18.3 Publication transaction

The transition from an eligible Outbox record to confirmed publication must coordinate:

- The Outbox state transition.
- The persisted delivery obligations for compatible consumers.
- The corresponding publication attempt outcome.

These changes must be committed consistently.

### 18.4 Consumer processing transaction

The infrastructure must persist delivery status and attempt history.

When the consumer's logical effect and completion record can participate in the same transaction, they should be coordinated.

When that is not possible, the consumer's idempotency and recovery contract must protect against repeated effects.

No global transaction across producer, publication and all consumers is assumed.

### 18.5 SQLite implementation

SQLite is the MVP persistence technology.

Repositories must use the established platform persistence and transaction abstractions.

No public interface may expose SQLite-specific types.

Concurrency controls must be persisted and must remain correct across process restarts.

## 19. Security and Authorization

### 19.1 Producer boundaries

Only registered producers may publish their declared event types.

A producer must not impersonate another component.

### 19.2 Consumer boundaries

Only explicitly registered consumers may receive events.

A consumer must receive only event versions it declares compatible.

### 19.3 Event payload trust

Event payloads are data, not executable instructions.

Consumers must validate payloads and must not treat event content as an authorization grant.

### 19.4 Authorization

Event Infrastructure does not authorize business operations.

A consumer that responds to an event by requesting an operation must use the established Orchestrator and application-service paths.

An event must not bypass:

- Orchestrator authorization.
- Human approval requirements.
- Emergency Stop.
- Domain validation.
- Resource constraints.
- Component lifecycle restrictions.

### 19.5 Sensitive information

Event payloads must minimize sensitive data.

Credentials, secrets and unrestricted personal information must not be persisted in the Event Log.

Diagnostic queries must not expose sensitive payload content by default.

## 20. Integration with Platform Components

### 20.1 ApprovalService

ApprovalService publishes its domain events through EventPublisher.

Its approval state, decision history, operation record and Outbox intent must remain consistent within its transaction.

ApprovalService remains the authority for approval status.

Consumers must query ApprovalService when current approval state is required.

### 20.2 ArtifactRepository

ArtifactRepository publishes artifact events through the same EventPublisher.

Artifact identity and exact version references must be preserved.

The Event Infrastructure must not retrieve or modify artifact content.

### 20.3 GitService

GitService publishes events only after reconciling the corresponding Git operation outcome.

The Git operation and SQLite transaction are not globally atomic.

The existing Git operation records and recovery mechanisms remain authoritative for Git operation reconciliation.

Event Infrastructure must not retry a Git mutation.

### 20.4 WorkflowCoordinator

WorkflowCoordinator may be registered as a consumer of relevant project, task, approval, artifact, Git and execution events.

Event delivery triggers reevaluation.

WorkflowCoordinator must query the responsible services for authoritative state.

Event Infrastructure must not decide workflow progression or invoke agents directly.

### 20.5 Other consumers

Additional platform components may register as consumers when they have a defined event-processing responsibility.

A component must not introduce its own independent Event Log, Outbox or consumer-tracking mechanism.

## 21. MVP Scope and Exclusions

### 21.1 Included

The MVP includes:

- Common immutable event envelope.
- EventPublisher.
- Event Log query interface.
- Transactional Outbox.
- Explicit EventConsumerRegistry.
- EventProcessor.
- Per-consumer delivery records.
- At-least-once delivery.
- Idempotent consumer requirements.
- Aggregate-level ordering.
- Persisted claims and leases.
- Bounded retry and backoff.
- Recovery and reconciliation.
- Diagnostic queries.
- SQLite persistence.
- Structured errors and correlation metadata.

### 21.2 Excluded

The MVP does not require:

- External message brokers.
- Kafka or distributed event streaming.
- Exactly-once delivery.
- Global event ordering.
- Distributed multi-node processing.
- Remote consumer subscriptions.
- Dynamic plugin discovery.
- Automatic replay of arbitrary historical events.
- Event Sourcing as the primary persistence model.
- Automatic Event Log deletion.
- Cross-service global transactions.
- Automatic compensation of consumer side effects.
- General-purpose event transformation pipelines.

## 22. Architectural Invariants

The implementation must preserve these invariants:

1. Every event has one unique immutable identity.
2. Event payloads are immutable after persistence.
3. Event producers own their domain event contracts.
4. EventPublisher participates in the producer transaction.
5. EventPublisher does not commit the producer transaction.
6. Domain state, Event Log record and required Outbox intent are persisted consistently.
7. An equivalent repeated event identity does not create a duplicate event.
8. Reuse of an event identity with incompatible content is rejected.
9. Outbox publication state is separate from consumer delivery state.
10. Delivery is at least once.
11. Exactly-once processing is not guaranteed.
12. Each logical consumer has independent processing records.
13. Consumer identity remains stable across restarts.
14. Consumers use event identity for idempotency.
15. Consumer effects outside the infrastructure transaction require their own idempotency and recovery mechanisms.
16. Event ordering is guaranteed only within applicable aggregate boundaries.
17. Claims and leases use persisted concurrency controls.
18. Lease expiration does not prove that an operation did not occur.
19. Uncertain outcomes remain explicit until reconciled.
20. Persistent failures remain visible and traceable.
21. Recovery preserves event, operation and consumer identities.
22. Events do not grant authorization.
23. Consumers consult authoritative services when current domain state is required.
24. No component introduces an independent Event Log or Outbox mechanism.
25. No global transaction across producers and consumers is assumed.

## 23. Open Design Points for Implementation

The following details must be resolved during implementation planning without weakening the contracts above:

1. Exact canonical event-payload serialization format.
2. Event identity generation strategy.
3. Aggregate sequence allocation mechanism.
4. Concrete transaction-context implementation and repository integration.
5. Physical SQLite schema and indexes.
6. Exact event-contract registration lifecycle.
7. Default policy for event types with no compatible consumer.
8. Exact lease duration and recovery thresholds.
9. Consumer ordering declaration and configuration.
10. Retry limits and backoff configuration.
11. Diagnostic pagination and retention of attempt history.
12. Administrative recovery authorization and audit integration.
13. How consumer processing records participate in transactions owned by application services.

These are implementation details, not reasons to introduce alternative event models or duplicate infrastructure.

## 24. Related Documents

This specification depends on:

- `docs/03-architecture/event-infrastructure-design.md`
- `docs/03-architecture/components.md`
- `docs/03-architecture/architecture-decisions/ADR-006-persistence-events-and-outbox.md`
- `docs/03-architecture/approval-service-design.md`
- `docs/03-architecture/artifact-repository-design.md`
- `docs/03-architecture/git-service-design.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/approval-service-interface.md`
- `docs/04-specifications/artifact-repository-interface.md`
- `docs/04-specifications/git-service-interface.md`
- `docs/04-specifications/workflow-coordinator-interface.md`

The corresponding test strategy must verify these contracts, their consistency and their failure semantics.

---

## 25. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial Event Infrastructure interface specification |

---

**End of document**