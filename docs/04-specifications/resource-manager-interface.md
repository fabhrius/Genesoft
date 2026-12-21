# ResourceManager — Public Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** ResourceManager Public Interface Specification  
**Version:** 0.1  
**Status:** Approved  
**Date:** 2026-12-21  
**Destination:** `docs/04-specifications/resource-manager-interface.md`

---

## 1. Purpose

This document defines the public interface and domain contracts of the `ResourceManager` component.

It establishes the operations available to platform components for:

- Requesting resource reservations.
- Releasing confirmed reservations.
- Retrieving reservation information.
- Querying resource availability.
- Retrieving the effective resource budget.

The specification translates the responsibilities established in:

- `docs/03-architecture/resource-manager-design.md`

It also defines the concrete dependency contract required by:

- `docs/04-specifications/execution-controller-interface.md`

The interface must preserve the existing architectural separation between resource allocation and technical execution management.

## 2. Interface Design Principles

The public interface follows these principles:

1. **Explicit contracts:** All operations use defined request and result types.
2. **Immutable data:** Public request, result and snapshot objects are immutable.
3. **Typed resource dimensions:** Resource quantities have explicit dimensions and canonical units.
4. **Atomic allocation:** Mandatory resource dimensions are reserved together or not at all.
5. **Idempotent operations:** Repeated requests must not duplicate reservations or releases.
6. **Safe release:** Resource capacity is returned only when release is established as safe.
7. **Explicit uncertainty:** Unknown outcomes remain distinguishable from confirmed outcomes.
8. **Consistent accounting:** All reservation changes pass through ResourceManager.
9. **Version traceability:** Reservations identify the budget configuration under which they were created.
10. **Controlled errors:** Operations use the platform's established error contracts.
11. **No infrastructure leakage:** Public contracts do not expose Docker-specific types or implementation details.
12. **No duplicated authority:** Consumers cannot modify accounting or bypass reservation validation.

## 3. Public Interface Overview

ResourceManager exposes the following logical operations:

| Operation | Purpose |
|---|---|
| `reserve` | Request an atomic resource reservation |
| `release` | Request the safe release of an existing reservation |
| `get_reservation` | Retrieve a complete reservation snapshot |
| `get_reservation_status` | Retrieve the current reservation status |
| `get_availability` | Query currently allocatable resources |
| `get_budget` | Retrieve the effective resource budget |

The public interface does not expose internal repositories, accounting services, monitoring implementations or infrastructure adapters.

Budget modifications are performed through the platform's configuration mechanisms. ResourceManager validates and applies the effective configuration; it does not introduce an independent configuration-management API.

## 4. Resource Domain Types

### 4.1 ResourceDimension

Identifies a resource category managed by ResourceManager.

```python
from enum import Enum, auto


class ResourceDimension(Enum):
    CPU_MILLICORES = auto()
    MEMORY_BYTES = auto()
    STORAGE_BYTES = auto()
    CONTAINERS = auto()
    CONCURRENCY = auto()
```

The enum identifies both the resource category and its canonical unit.

The initial canonical units are:

| Dimension | Unit |
|---|---|
| `CPU_MILLICORES` | Millicores |
| `MEMORY_BYTES` | Bytes |
| `STORAGE_BYTES` | Bytes |
| `CONTAINERS` | Integer count |
| `CONCURRENCY` | Integer count |

Conversions must be explicit and performed at defined boundaries.

A quantity must never be interpreted using an implicit or inferred unit.

### 4.2 ResourceVector

Represents quantities across one or more resource dimensions.

```python
from typing import Mapping


ResourceVector = Mapping[ResourceDimension, int]
```

Each quantity must be a non-negative integer.

A vector must not contain duplicate resource dimensions.

Zero quantities may be normalized by the implementation.

An omitted dimension means that the request does not reserve that resource dimension. It does not mean unlimited capacity.

The implementation must treat resource vectors as immutable snapshots, even though the abstract mapping type does not guarantee immutability by itself.

### 4.3 ResourceRequirements

Defines the resource quantities requested for an execution.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class ResourceRequirements:

    required: ResourceVector

    optional: ResourceVector
```

`required` contains dimensions that must be allocated for the reservation to succeed.

`optional` contains additional dimensions that may be allocated when sufficient capacity is available.

The allocation rules are:

1. All required dimensions must be available.
2. Required dimensions are allocated atomically.
3. Optional dimensions are allocated only when the complete optional vector can be granted.
4. If the optional vector cannot be granted in full, it is omitted without rejecting an otherwise valid mandatory reservation.
5. The result must explicitly report the effective allocation.

The MVP does not support partial allocation of an individual resource quantity.

An empty required vector is valid only when the applicable execution policy explicitly permits a reservation without mandatory resource requirements.

### 4.4 ResourceAllocation

Represents the effective quantities granted by ResourceManager.

```python
@dataclass(frozen=True)
class ResourceAllocation:

    quantities: ResourceVector
```

The allocation contains the quantities actually reserved.

It may differ from the original request when optional resources are omitted.

It must never exceed the requested quantities.

It must never exceed the effective allocatable budget.

### 4.5 ResourceBudgetSnapshot

Represents an immutable view of the effective resource budget.

```python
from datetime import datetime


@dataclass(frozen=True)
class ResourceBudgetSnapshot:

    budget_version: str

    configured_capacity: ResourceVector

    safety_margin: ResourceVector

    effective_capacity: ResourceVector

    updated_at: datetime
```

The fields have the following meanings:

- `budget_version`: identity of the effective budget configuration.
- `configured_capacity`: configured maximum quantities.
- `safety_margin`: capacity excluded from allocation.
- `effective_capacity`: capacity available to the platform accounting model.
- `updated_at`: timestamp of the effective configuration.

For each dimension:

`effective_capacity = configured_capacity - safety_margin`

All values must be valid and internally consistent.

Physical machine capacity is not equivalent to configured capacity.

The implementation must not silently increase the configured budget based on operating-system measurements.

### 4.6 ResourceAvailabilitySnapshot

Represents the current allocatable capacity.

```python
@dataclass(frozen=True)
class ResourceAvailabilitySnapshot:

    budget_version: str

    effective_capacity: ResourceVector

    reserved_capacity: ResourceVector

    available_capacity: ResourceVector

    observed_usage: ResourceVector | None

    observed_at: datetime
```

The snapshot distinguishes:

- Effective capacity.
- Persisted reserved capacity.
- Available capacity.
- Observed physical usage, when available.

For each dimension:

`available_capacity = effective_capacity - reserved_capacity`

Observed usage must not be substituted for reserved capacity.

Transient differences between observed usage and reserved capacity must be reported diagnostically rather than silently modifying accounting.

A snapshot is a point-in-time observation. It is not a guarantee that a later reservation will succeed.

## 5. Reservation Contracts

### 5.1 ReservationStatus

Defines the reservation lifecycle.

```python
class ReservationStatus(Enum):

    PENDING = auto()

    RESERVED = auto()

    RELEASE_PENDING = auto()

    RELEASED = auto()

    REJECTED = auto()

    UNKNOWN = auto()
```

The statuses have the following meaning:

| Status | Meaning |
|---|---|
| `PENDING` | Reservation processing has started but allocation is not confirmed |
| `RESERVED` | Resource allocation is confirmed and accounted for |
| `RELEASE_PENDING` | Release has been requested but is not confirmed |
| `RELEASED` | Resources have been safely released |
| `REJECTED` | Reservation request was rejected |
| `UNKNOWN` | Actual reservation outcome cannot currently be established |

`UNKNOWN` must never be interpreted as `RELEASED`.

A reservation in `PENDING`, `RELEASE_PENDING` or `UNKNOWN` must be handled conservatively.

### 5.2 ResourceReservationSnapshot

Represents the persisted state of a reservation.

```python
@dataclass(frozen=True)
class ResourceReservationSnapshot:

    reservation_id: str

    execution_id: str

    project_id: str | None

    requested_requirements: ResourceRequirements

    allocation: ResourceAllocation | None

    status: ReservationStatus

    budget_version: str

    idempotency_key: str

    created_at: datetime

    updated_at: datetime

    correlation_id: str

    operation_id: str | None
```

The reservation identifier remains stable throughout its lifecycle.

The snapshot must preserve the original request and the effective allocation.

The implementation must not rewrite historical allocation information when a reservation changes state.

An allocation is required for a confirmed `RESERVED` reservation.

The allocation may be absent for a rejected or not-yet-confirmed reservation.

### 5.3 ResourceReservationRequest

Requests a resource reservation for a technical execution.

```python
@dataclass(frozen=True)
class ResourceReservationRequest:

    execution_id: str

    project_id: str | None

    requirements: ResourceRequirements

    idempotency_key: str

    correlation_id: str
```

The `execution_id` identifies the technical execution that will consume the resources.

The `project_id` provides project-level traceability where applicable.

The `idempotency_key` identifies the logical reservation request.

The `correlation_id` links the operation with the originating platform flow.

The request does not grant authorization to execute a process.

ExecutionController remains responsible for execution admission and scheduling.

ResourceManager validates structural consistency and reservation eligibility, but does not replace the Orchestrator's authorization responsibilities.

### 5.4 ResourceReservationResult

Represents the result of a reservation operation.

```python
@dataclass(frozen=True)
class ResourceReservationResult:

    status: ReservationStatus

    reservation: ResourceReservationSnapshot | None

    error: "PlatformError | None"

    operation_id: str | None
```

The result must satisfy the following conditions:

- `RESERVED`: a confirmed reservation snapshot must be returned.
- `REJECTED`: a controlled error must explain the rejection.
- `PENDING`: an operation reference must be available when asynchronous processing is required.
- `UNKNOWN`: the operation reference and available diagnostic information must be preserved.
- Other states must be returned only when they represent a valid result of the requested operation.

The result must not claim that resources have been reserved when allocation has not been confirmed.

## 6. Release Contracts

### 6.1 ResourceReleaseEvidence

Represents evidence associated with a release request.

```python
@dataclass(frozen=True)
class ResourceReleaseEvidence:

    evidence_reference: str

    evidence_type: str

    observed_at: datetime
```

The evidence reference identifies information that ResourceManager or its recovery integration can inspect.

Examples include:

- Confirmed execution termination.
- Confirmed container termination.
- Infrastructure reconciliation evidence.

The evidence is not itself an authorization grant or proof that resources are safe to release.

ResourceManager must apply the established safety and reconciliation rules before returning capacity to the available budget.

The evidence type must belong to an explicitly supported set. Arbitrary caller-provided descriptions must not be treated as trusted evidence.

### 6.2 ResourceReleaseRequest

Requests the release of a reservation.

```python
@dataclass(frozen=True)
class ResourceReleaseRequest:

    reservation_id: str

    execution_id: str

    idempotency_key: str

    evidence: ResourceReleaseEvidence

    correlation_id: str
```

The request identifies the exact reservation and its associated execution.

A caller cannot release a reservation by providing only an execution identifier.

The request must not permit a caller to force release of an uncertain reservation.

### 6.3 ResourceReleaseResult

Represents the outcome of a release request.

```python
@dataclass(frozen=True)
class ResourceReleaseResult:

    status: ReservationStatus

    reservation: ResourceReservationSnapshot | None

    error: "PlatformError | None"

    operation_id: str | None
```

Possible outcomes include:

- `RELEASED`: release is confirmed and accounting has been updated.
- `RELEASE_PENDING`: release is being processed.
- `UNKNOWN`: release outcome cannot be established.
- `RESERVED`: release was not accepted and the reservation remains active.
- `REJECTED`: release request was invalid or incompatible with the current reservation state.

Repeated release requests must not subtract the same allocation more than once.

If the release outcome is uncertain, the capacity must remain conservatively accounted for until reconciliation establishes the actual state.

## 7. Query Contracts

### 7.1 ResourceReservationQuery

```python
@dataclass(frozen=True)
class ResourceReservationQuery:

    reservation_id: str

    correlation_id: str | None = None
```

The query identifies one exact reservation.

The optional correlation identifier provides diagnostic context and must not change the identity of the reservation being queried.

### 7.2 ResourceReservationQueryResult

```python
@dataclass(frozen=True)
class ResourceReservationQueryResult:

    reservation: ResourceReservationSnapshot | None

    error: "PlatformError | None"
```

If the reservation does not exist, the result must represent the not-found condition using the established platform error contract.

### 7.3 ResourceReservationStatusQuery

```python
@dataclass(frozen=True)
class ResourceReservationStatusQuery:

    reservation_id: str
```

### 7.4 ResourceReservationStatusResult

```python
@dataclass(frozen=True)
class ResourceReservationStatusResult:

    status: ReservationStatus | None

    error: "PlatformError | None"
```

The status query provides a lightweight alternative to retrieving the complete reservation snapshot.

### 7.5 ResourceAvailabilityQuery

```python
@dataclass(frozen=True)
class ResourceAvailabilityQuery:

    dimensions: tuple[ResourceDimension, ...] | None = None
```

When dimensions are provided, the result contains the requested dimensions.

When omitted, the result contains all dimensions managed by the current budget.

### 7.6 ResourceAvailabilityResult

```python
@dataclass(frozen=True)
class ResourceAvailabilityResult:

    availability: ResourceAvailabilitySnapshot | None

    error: "PlatformError | None"
```

Availability information is advisory.

A successful query does not reserve resources or guarantee future availability.

Consumers requiring an allocation must use `reserve`.

### 7.7 ResourceBudgetQuery

```python
@dataclass(frozen=True)
class ResourceBudgetQuery:

    include_safety_margin: bool = True
```

### 7.8 ResourceBudgetResult

```python
@dataclass(frozen=True)
class ResourceBudgetResult:

    budget: ResourceBudgetSnapshot | None

    error: "PlatformError | None"
```

The budget query returns the effective budget snapshot.

It does not modify configuration.

## 8. ResourceManager Public Protocol

The public facade exposes the following interface:

```python
from typing import Protocol


class ResourceManager(Protocol):

    def reserve(
        self,
        request: ResourceReservationRequest
    ) -> ResourceReservationResult:
        ...

    def release(
        self,
        request: ResourceReleaseRequest
    ) -> ResourceReleaseResult:
        ...

    def get_reservation(
        self,
        query: ResourceReservationQuery
    ) -> ResourceReservationQueryResult:
        ...

    def get_reservation_status(
        self,
        query: ResourceReservationStatusQuery
    ) -> ResourceReservationStatusResult:
        ...

    def get_availability(
        self,
        query: ResourceAvailabilityQuery
    ) -> ResourceAvailabilityResult:
        ...

    def get_budget(
        self,
        query: ResourceBudgetQuery
    ) -> ResourceBudgetResult:
        ...
```

The public protocol is intentionally limited to operations required by platform consumers.

Internal accounting, monitoring, recovery and infrastructure coordination remain implementation responsibilities.

## 9. ExecutionController Dependency Port

ExecutionController is the primary consumer of reservation operations.

Its dependency contract must use the same request and result types defined in this document.

The previous conceptual `ResourceManagerPort` is therefore refined as follows:

```python
class ResourceManagerPort(Protocol):

    def reserve(
        self,
        request: ResourceReservationRequest
    ) -> ResourceReservationResult:
        ...

    def release(
        self,
        request: ResourceReleaseRequest
    ) -> ResourceReleaseResult:
        ...

    def get_reservation_status(
        self,
        query: ResourceReservationStatusQuery
    ) -> ResourceReservationStatusResult:
        ...
```

The port intentionally exposes only the operations required by ExecutionController.

It does not expose budget configuration or internal resource accounting.

ExecutionController must:

1. Build a reservation request using its exact `execution_id`.
2. Submit the request through ResourceManagerPort.
3. Persist the returned reservation identifier in its execution record.
4. Avoid process startup until mandatory resource allocation is confirmed.
5. Preserve the reservation reference during execution recovery.
6. Request release using the exact reservation and execution identities.
7. Preserve uncertainty when reservation or release outcomes are not confirmed.

ExecutionController must not calculate or maintain global reserved capacity.

The public ResourceManager facade and its dependency port must use the same domain contracts. An adapter may be used where dependency-inversion boundaries require it, but it must not alter the semantics of the operations.

## 10. Idempotency and Concurrency

### 10.1 Reservation idempotency

Every reservation request must include an idempotency key.

The idempotency identity must be scoped to the relevant execution and operation.

Repeated requests with the same identity and equivalent content must return the existing operation or reservation outcome.

They must not create additional reservations.

Reusing an idempotency key with materially different request content must return a controlled conflict.

The exact request fingerprint algorithm is an implementation detail and must be defined in the test strategy and implementation design.

### 10.2 Release idempotency

Release requests must also include an idempotency key.

Repeated requests must not release the same reservation more than once.

A request for a reservation already in `RELEASED` must return its known released outcome without modifying accounting again.

### 10.3 Concurrent operations

Concurrent reservations must be evaluated against consistent accounting state.

The implementation must prevent two reservations from consuming the same available capacity.

Reservation creation and accounting updates must be atomic.

Concurrent updates to the same reservation must use the platform's established concurrency-control mechanisms.

A stale update must not silently overwrite a newer reservation state.

## 11. Reservation Lifecycle and Operation Outcomes

The following lifecycle rules apply:

1. A new reservation may enter `PENDING` before allocation is confirmed.
2. A successful allocation transitions to `RESERVED`.
3. A request that cannot be allocated transitions to `REJECTED`.
4. A valid release request may transition to `RELEASE_PENDING`.
5. A confirmed release transitions to `RELEASED`.
6. An unresolved outcome may transition to `UNKNOWN`.
7. An uncertain reservation must remain accounted for conservatively.
8. Reconciliation may establish a known outcome, but must preserve the historical operation record.

The interface must not expose arbitrary state-transition operations.

Consumers request business operations; ResourceManager validates and applies the corresponding transitions.

## 12. Error Handling

Operations must use the platform's established `PlatformError` contract.

ResourceManager must not introduce an independent error hierarchy.

The following error codes are proposed for ResourceManager-specific conditions:

| Error code | Description |
|---|---|
| `RESOURCE_REQUEST_INVALID` | Resource request is structurally invalid |
| `RESOURCE_REQUIREMENTS_INVALID` | Resource quantities or dimensions are invalid |
| `RESOURCE_BUDGET_INVALID` | Effective resource budget is invalid |
| `RESOURCE_UNAVAILABLE` | Required resources cannot be allocated |
| `RESOURCE_RESERVATION_NOT_FOUND` | Reservation does not exist |
| `RESOURCE_RESERVATION_CONFLICT` | Reservation operation conflicts with existing state |
| `RESOURCE_IDEMPOTENCY_CONFLICT` | Idempotency key was reused with different request content |
| `RESOURCE_RELEASE_NOT_SAFE` | Available evidence does not establish safe release |
| `RESOURCE_RELEASE_CONFLICT` | Release is incompatible with the reservation state |
| `RESOURCE_STATE_UNKNOWN` | Reservation outcome cannot currently be established |
| `RESOURCE_ACCOUNTING_CONFLICT` | Accounting consistency could not be maintained |
| `RESOURCE_ENFORCEMENT_FAILED` | Required infrastructure enforcement could not be confirmed |
| `RESOURCE_RECONCILIATION_REQUIRED` | Reservation requires reconciliation |
| `RESOURCE_CONCURRENCY_CONFLICT` | Concurrent update conflict |

Errors must include sufficient diagnostic context without exposing secrets, credentials or sensitive infrastructure information.

The error catalogue may be extended without changing the fundamental interface semantics.

## 13. Events and Persistence Boundaries

The public interface does not expose persistence operations.

ResourceManager owns its internal persistence boundaries, including reservation records, budget snapshots and accounting consistency.

Where state changes and event publication must be atomic, the implementation must use the platform's Transactional Outbox mechanism.

The architecture defines the following relevant event types:

- `RESOURCE_RESERVATION_CREATED`
- `RESOURCE_RESERVATION_REJECTED`
- `RESOURCE_RESERVATION_RELEASE_REQUESTED`
- `RESOURCE_RESERVATION_RELEASED`
- `RESOURCE_RESERVATION_UNKNOWN`
- `RESOURCE_BUDGET_CHANGED`
- `RESOURCE_RECONCILIATION_REQUIRED`
- `RESOURCE_RECONCILIATION_COMPLETED`
- `RESOURCE_ENFORCEMENT_FAILED`

Event payloads must contain stable identifiers and relevant version references.

The public interface does not provide a generic event-publishing operation.

## 14. Recovery and Reconciliation Boundary

ResourceManager internally coordinates recovery through its recovery service.

The public interface does not allow arbitrary callers to force reservation reconciliation.

Recovery may use:

- Persisted reservation state.
- Associated execution identity.
- ExecutionController information.
- Infrastructure observations.
- Docker adapter observations.

A reservation must not be marked `RELEASED` solely because its associated execution record is missing.

If process termination cannot be established, the reservation remains conservatively accounted for.

Recovery operations must be idempotent and traceable.

The exact recovery coordination protocol is an implementation concern shared with ExecutionController and the infrastructure adapters.

## 15. Resource Enforcement Boundary

The public contracts describe resource quantities independently of the execution infrastructure.

Docker-specific configuration must remain inside infrastructure adapters.

ResourceManager provides the effective allocation associated with a reservation.

ExecutionController coordinates application of the relevant execution configuration through its execution infrastructure.

A confirmed reservation does not, by itself, prove that Docker successfully applied the required limits.

Enforcement failures must be represented explicitly and must prevent unsafe execution startup according to the execution lifecycle contract.

## 16. Security and Trust Boundaries

ResourceManager receives requests from trusted platform components.

Nevertheless, all public inputs must be validated.

The implementation must verify:

- Required identifiers are present and valid.
- Resource quantities are non-negative.
- Resource dimensions are supported.
- Idempotency identities are valid.
- Reservation and execution identities match.
- Release evidence uses a supported evidence type.
- Queries do not expose reservations outside the caller's permitted scope.

An agent must not receive direct authority to modify resource budgets or release arbitrary reservations.

A reservation identifier is not an authorization token.

ResourceManager must not log secrets or unrestricted infrastructure configuration.

## 17. Compatibility and Evolution

The interface must support future resource dimensions without requiring changes to the fundamental reservation lifecycle.

Adding a resource dimension requires:

1. Defining its canonical unit.
2. Defining its validation rules.
3. Defining its accounting behavior.
4. Defining its enforcement or monitoring behavior, where applicable.
5. Updating the relevant compatibility and test contracts.

Changes to public request or result semantics must follow the platform's contract-versioning policy.

The MVP does not require distributed resource allocation or cross-host reservations.

## 18. MVP Scope

The initial implementation must support:

- Typed resource dimensions and canonical units.
- Required and optional resource requirements.
- Atomic multi-dimensional reservation.
- Reservation lifecycle and status queries.
- Idempotent reservation and release.
- Global budget accounting.
- Availability queries.
- Effective budget queries.
- Safe release and explicit uncertainty.
- Persistent reservation state.
- Concurrency control.
- Transactional Outbox integration.
- Recovery and reconciliation through internal services.
- CPU and memory enforcement coordination with Docker.
- Structured diagnostics.

The following remain outside the initial public interface:

- Distributed resource allocation.
- Kubernetes resource scheduling.
- Cloud resource provisioning.
- Automatic autoscaling.
- Dynamic reclamation of unused reservations.
- Provider quotas and LLM rate limits.
- Arbitrary caller-triggered reconciliation.
- Direct infrastructure control by consumers.

## 19. Related Documents

- `docs/03-architecture/components.md`
- `docs/03-architecture/resource-manager-design.md`
- `docs/03-architecture/execution-controller-design.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/03-architecture/workspace-manager-design.md`
- `docs/04-specifications/workspace-manager-interface.md`
- Platform error contracts.
- Platform configuration contracts.
- Transactional Outbox and Event Log specifications.

## 20. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial public interface specification |