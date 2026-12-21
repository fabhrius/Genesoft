# SecretManager — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/secret-manager-interface.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved  
**Related architecture:** `docs/03-architecture/secret-manager-design.md`

---

## 1. Purpose

This document defines the public contracts, domain types, operation semantics and internal integration ports of SecretManager.

It translates the approved SecretManager architecture into implementable interfaces.

The specification establishes contracts for:

- Secret metadata management.
- Secret creation and replacement.
- Secret revocation.
- Secret version identification.
- Authorization grant validation.
- Trusted in-process secret delivery.
- Execution-specific container delivery.
- Delivery revocation and cleanup.
- Operation tracking.
- Recovery.
- Persistence and event publication.

The specification must remain consistent with the existing platform contracts and architectural boundaries.

## 2. Contract Design Principles

### 2.1 Secret value isolation

Secret values must never be returned through ordinary application results.

The following must never contain secret values:

- Secret metadata snapshots.
- Secret operation results.
- Delivery results.
- Delivery snapshots.
- Events.
- Logs.
- Diagnostics.
- Exceptions.
- Agent execution snapshots.
- Tool results.

The interface may accept secret material during user-controlled creation and replacement operations, and trusted delivery adapters may receive it through narrowly scoped mechanisms.

Neither operation may expose secret material through serializable platform contracts.

### 2.2 Centralized authorization

Orchestrator is the only component responsible for authorization decisions.

SecretManager accepts only trusted authorization grants issued through the platform authorization boundary.

SecretManager validates grants but does not create, approve, expand or infer authorization.

### 2.3 Explicit identities

Every operation uses stable identifiers for the relevant secret, version, delivery, execution and operation.

A secret identifier is not an authorization capability.

A delivery identifier is not a reusable secret-access token.

### 2.4 Explicit outcomes

Operations must distinguish:

- Confirmed success.
- Confirmed rejection.
- Confirmed failure.
- Pending execution.
- Unknown outcome.

An unknown outcome must not be converted into success or failure without sufficient evidence.

### 2.5 Immutable historical records

Secret versions and completed operation records preserve their historical identity.

Replacing a secret does not modify an existing version.

Revoking a secret does not rewrite previous delivery records.

### 2.6 Narrow integration contracts

SecretManager must use narrow interfaces for cryptographic protection, storage, authorization validation and delivery.

It must not expose internal repositories or infrastructure details through its public facade.

---

## 3. Domain Enumerations

### 3.1 SecretStatus

```python
class SecretStatus(Enum):
    ACTIVE = "ACTIVE"
    REVOKED = "REVOKED"
```

Semantics:

- `ACTIVE`: eligible for new authorized uses.
- `REVOKED`: cannot be used for new grants or deliveries.

A revoked secret remains available for historical metadata inspection.

### 3.2 SecretOperationStatus

```python
class SecretOperationStatus(Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

| Status | Meaning |
|---|---|
| PENDING | Operation has been accepted but is not complete. |
| COMPLETED | Operation completed successfully. |
| REJECTED | Operation was rejected before the requested effect was performed. |
| FAILED | Failure is confirmed. |
| UNKNOWN | The operation outcome cannot currently be established. |

`REJECTED` and `FAILED` must not be used interchangeably.

### 3.3 SecretDeliveryStatus

```python
class SecretDeliveryStatus(Enum):
    PREPARING = "PREPARING"
    ACTIVE = "ACTIVE"
    REVOCATION_PENDING = "REVOCATION_PENDING"
    CLEANUP_PENDING = "CLEANUP_PENDING"
    CLEANED = "CLEANED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `PREPARING`: delivery preparation is in progress.
- `ACTIVE`: delivery has been confirmed and may be consumed.
- `REVOCATION_PENDING`: revocation has been requested but is not confirmed.
- `CLEANUP_PENDING`: delivery material is awaiting cleanup.
- `CLEANED`: cleanup has been confirmed.
- `FAILED`: a confirmed delivery or lifecycle failure occurred.
- `UNKNOWN`: the delivery state cannot currently be established.

A delivery in `UNKNOWN` must not be treated as cleaned or reusable.

### 3.4 SecretDeliveryMechanism

```python
class SecretDeliveryMechanism(Enum):
    IN_PROCESS = "IN_PROCESS"
    CONTAINER_FILE = "CONTAINER_FILE"
```

The MVP supports these two mechanisms.

Additional mechanisms require explicit contracts and security review.

### 3.5 SecretDeliveryTargetType

```python
class SecretDeliveryTargetType(Enum):
    TRUSTED_COMPONENT = "TRUSTED_COMPONENT"
    EXECUTION = "EXECUTION"
```

### 3.6 SecretErrorCode

```python
class SecretErrorCode(Enum):
    SECRET_NOT_FOUND = "SECRET_NOT_FOUND"
    SECRET_REVOKED = "SECRET_REVOKED"
    SECRET_VERSION_NOT_FOUND = "SECRET_VERSION_NOT_FOUND"
    INVALID_SECRET_REQUEST = "INVALID_SECRET_REQUEST"

    UNAUTHORIZED_SECRET_ACCESS = "UNAUTHORIZED_SECRET_ACCESS"
    INVALID_AUTHORIZATION_GRANT = "INVALID_AUTHORIZATION_GRANT"
    EXPIRED_AUTHORIZATION_GRANT = "EXPIRED_AUTHORIZATION_GRANT"
    REPLAYED_AUTHORIZATION_GRANT = "REPLAYED_AUTHORIZATION_GRANT"

    SECRET_STORAGE_ERROR = "SECRET_STORAGE_ERROR"
    SECRET_INTEGRITY_ERROR = "SECRET_INTEGRITY_ERROR"
    KEY_PROTECTION_ERROR = "KEY_PROTECTION_ERROR"
    SECRET_ENCRYPTION_ERROR = "SECRET_ENCRYPTION_ERROR"
    SECRET_DECRYPTION_ERROR = "SECRET_DECRYPTION_ERROR"

    DELIVERY_PREPARATION_FAILED = "DELIVERY_PREPARATION_FAILED"
    DELIVERY_REVOCATION_FAILED = "DELIVERY_REVOCATION_FAILED"
    DELIVERY_CLEANUP_FAILED = "DELIVERY_CLEANUP_FAILED"

    OPERATION_CONFLICT = "OPERATION_CONFLICT"
    OPERATION_NOT_FOUND = "OPERATION_NOT_FOUND"
    OPERATION_UNKNOWN = "OPERATION_UNKNOWN"

    INVALID_DELIVERY_EVIDENCE = "INVALID_DELIVERY_EVIDENCE"
    DELIVERY_NOT_FOUND = "DELIVERY_NOT_FOUND"
    DELIVERY_NOT_ACTIVE = "DELIVERY_NOT_ACTIVE"

    INTERNAL_ERROR = "INTERNAL_ERROR"
```

Error details must never contain secret values, decrypted material, encryption keys or raw cryptographic exception messages.

---

## 4. Common Value Objects

### 4.1 SecretReference

Identifies a logical secret.

```python
@dataclass(frozen=True)
class SecretReference:
    secret_id: str
```

The reference does not grant access.

### 4.2 SecretVersionReference

Identifies an exact immutable secret version.

```python
@dataclass(frozen=True)
class SecretVersionReference:
    secret_id: str
    version: int
```

Version numbers are positive integers.

A reference must always identify one exact version.

An implicit `latest` version is not permitted in delivery requests.

### 4.3 SecretMetadata

Contains non-sensitive information about a secret.

```python
@dataclass(frozen=True)
class SecretMetadata:
    secret_id: str
    name: str
    description: str | None
    purpose: str
    status: SecretStatus
    current_version: int
    metadata: Mapping[str, object]
    created_at: datetime
    updated_at: datetime
    version: int
```

`version` represents the optimistic-concurrency version of the metadata record.

`current_version` identifies the currently active secret value version.

The `metadata` mapping must contain only explicitly permitted non-sensitive metadata.

Implementations must not expose a mutable internal mapping through this object.

### 4.4 SecretVersionMetadata

```python
@dataclass(frozen=True)
class SecretVersionMetadata:
    reference: SecretVersionReference
    created_at: datetime
    operation_id: str
    status: SecretOperationStatus
```

This object contains no encrypted or plaintext secret value.

### 4.5 SecretError

```python
@dataclass(frozen=True)
class SecretError:
    code: SecretErrorCode
    message: str
    retryable: bool
    operation_id: str | None
    correlation_id: str | None
```

`message` must be sanitized.

`retryable` indicates whether the operation may be retried according to its contract. It does not authorize a retry when the outcome is unknown.

### 4.6 OperationReference

```python
@dataclass(frozen=True)
class SecretOperationReference:
    operation_id: str
```

An operation reference identifies an operation for status inspection and recovery.

It does not provide access to secret material.

---

## 5. Protected Secret Input

### 5.1 SecretInput

Creation and replacement require a value supplied through the trusted platform console.

The value must not be represented as an ordinary serializable application field.

The interface uses a dedicated protected input object.

```python
class SecretInput:
    """Non-serializable, short-lived secret input."""

    def consume(self, consumer: SecretInputConsumer) -> None:
        ...
```

The object must:

- Be created only by the trusted secret-entry boundary.
- Avoid exposing the value through `repr`.
- Avoid ordinary serialization.
- Avoid logging and diagnostic formatting.
- Prevent repeated consumption unless explicitly required by the implementation.
- Release references after the operation where practical.

```python
class SecretInputConsumer(Protocol):
    def accept(self, value: bytes) -> None:
        ...
```

The concrete implementation must minimize unnecessary copies.

Python cannot guarantee complete memory zeroization. The implementation must not claim otherwise.

The `SecretInput` object must not be persisted or included in an event.

### 5.2 Input ownership

The platform console is responsible for receiving the value through a protected input mechanism.

SecretManager is responsible for validating and consuming the input during the authorized creation or replacement operation.

The console must not retain the value after submission.

---

## 6. Secret Creation Contracts

### 6.1 CreateSecretRequest

```python
@dataclass(frozen=True)
class CreateSecretRequest:
    name: str
    description: str | None
    purpose: str
    metadata: Mapping[str, object]
    secret_input: SecretInput
    idempotency_key: str
    correlation_id: str
```

The request must be supplied by a trusted platform application context.

The caller identity must not be accepted as an arbitrary agent-provided string.

### 6.2 CreateSecretResult

```python
@dataclass(frozen=True)
class CreateSecretResult:
    status: SecretOperationStatus
    secret: SecretMetadata | None
    error: SecretError | None
    operation_id: str | None
```

The result never contains the secret value.

### 6.3 Creation semantics

Creation must:

1. Validate the trusted user context.
2. Validate name, purpose and metadata.
3. Validate the idempotency key.
4. Consume the protected input.
5. Generate a stable `secret_id`.
6. Generate the initial immutable secret version.
7. Encrypt the value.
8. Persist encrypted material.
9. Persist metadata and operation state.
10. Publish the corresponding event through EventPublisher.
11. Return metadata and operation status.

The initial version number is `1`.

If persistence or event coordination has an uncertain outcome, the result must preserve that uncertainty.

A retry with the same idempotency key must resolve the original logical operation rather than create another secret.

---

## 7. Secret Lookup and Listing Contracts

### 7.1 GetSecretRequest

```python
@dataclass(frozen=True)
class GetSecretRequest:
    reference: SecretReference
```

### 7.2 GetSecretResult

```python
@dataclass(frozen=True)
class GetSecretResult:
    secret: SecretMetadata | None
    error: SecretError | None
```

This operation returns metadata only.

It does not return secret material.

A revoked secret remains retrievable for authorized historical inspection.

### 7.3 SecretListQuery

```python
@dataclass(frozen=True)
class SecretListQuery:
    status: SecretStatus | None
    purpose: str | None
    page_size: int
    cursor: str | None
```

### 7.4 SecretListResult

```python
@dataclass(frozen=True)
class SecretListResult:
    items: tuple[SecretMetadata, ...]
    next_cursor: str | None
    error: SecretError | None
```

Listing must be restricted to trusted platform administrative use cases.

Agents must never receive unrestricted catalog access.

Pagination must be stable and use an opaque cursor.

The ordering and cursor semantics must be deterministic for a given query and persisted state.

---

## 8. Secret Replacement Contracts

### 8.1 ReplaceSecretRequest

```python
@dataclass(frozen=True)
class ReplaceSecretRequest:
    reference: SecretReference
    expected_metadata_version: int
    secret_input: SecretInput
    idempotency_key: str
    correlation_id: str
```

### 8.2 ReplaceSecretResult

```python
@dataclass(frozen=True)
class ReplaceSecretResult:
    status: SecretOperationStatus
    secret: SecretMetadata | None
    created_version: SecretVersionReference | None
    error: SecretError | None
    operation_id: str | None
```

### 8.3 Replacement semantics

Replacement must:

1. Verify that the secret exists.
2. Verify that it is `ACTIVE`.
3. Validate the expected metadata version.
4. Consume the protected input.
5. Encrypt the new value.
6. Persist a new immutable version.
7. Update the current version reference.
8. Increment metadata concurrency version.
9. Record the operation outcome.
10. Publish `SECRET_VERSION_REPLACED`.

The previous encrypted version must not be modified.

The new version number is the previous current version plus one.

Replacement must fail with `OPERATION_CONFLICT` when the expected metadata version is stale.

An uncertain replacement must be reconciled using its original operation identity.

The implementation must not guess which version is current after an interrupted operation.

### 8.4 Historical version lookup

```python
@dataclass(frozen=True)
class GetSecretVersionRequest:
    reference: SecretVersionReference
```

```python
@dataclass(frozen=True)
class GetSecretVersionResult:
    version: SecretVersionMetadata | None
    error: SecretError | None
```

This operation returns version metadata only.

It never returns the encrypted or decrypted value.

Historical versions are not automatically eligible for new delivery.

A new delivery must use the exact version authorized by the grant.

---

## 9. Secret Revocation Contracts

### 9.1 RevokeSecretRequest

```python
@dataclass(frozen=True)
class RevokeSecretRequest:
    reference: SecretReference
    expected_metadata_version: int
    reason: str
    idempotency_key: str
    correlation_id: str
```

The reason must not contain the secret value or sensitive credential material.

### 9.2 RevokeSecretResult

```python
@dataclass(frozen=True)
class RevokeSecretResult:
    status: SecretOperationStatus
    secret: SecretMetadata | None
    active_delivery_count: int
    error: SecretError | None
    operation_id: str | None
```

### 9.3 Revocation semantics

Revocation:

- Changes the secret lifecycle to `REVOKED`.
- Prevents new deliveries.
- Prevents new grants from being validated successfully for new use.
- Preserves historical versions and delivery records.
- Identifies existing active or uncertain deliveries.
- Reports the number of outstanding deliveries.

Revocation does not prove that an already delivered credential has disappeared from a process or provider instance.

The decision to terminate an execution or apply emergency response belongs to Orchestrator.

SecretManager coordinates the resulting delivery revocation and cleanup operations.

Revocation is idempotent for the same logical operation.

A repeated request with a different expected metadata version must not silently overwrite a concurrent update.

---

## 10. Authorization Grant Contracts

### 10.1 SecretAuthorizationGrant

The grant represents a trusted authorization decision made by Orchestrator.

```python
@dataclass(frozen=True)
class SecretAuthorizationGrant:
    grant_id: str
    secret_reference: SecretReference
    secret_version: SecretVersionReference | None

    consumer_id: str
    target_type: SecretDeliveryTargetType
    target_id: str

    project_id: str | None
    task_id: str | None
    execution_id: str | None

    purpose: str
    mechanism: SecretDeliveryMechanism

    issued_at: datetime
    expires_at: datetime

    authorization_decision_reference: str
    correlation_id: str

    issuer_key_id: str
    integrity_proof: bytes
```

`integrity_proof` represents a trusted authenticity mechanism.

The concrete signing or authentication technology is an implementation decision.

The grant must be verifiable by SecretManager through a trusted platform mechanism.

The grant must not be constructed or modified by an agent.

### 10.2 Grant version semantics

If `secret_version` is provided, the grant is bound to that exact version.

If it is absent, the grant permits SecretManager to resolve the current active version once, during the authorized delivery preparation operation.

The resolved version must then be pinned in the resulting delivery record.

An already prepared delivery must never silently switch to a newer secret version.

### 10.3 Grant reuse policy

The MVP uses bounded grant reuse.

A grant may authorize only the delivery operations explicitly associated with its target and consumer.

The grant cannot be reused across different executions, projects, consumers or delivery mechanisms.

The grant's permitted reuse count and operation association must be enforced by SecretManager.

A grant that has been consumed beyond its permitted scope must be rejected.

### 10.4 Grant revocation and replay protection

The platform must maintain enough trusted authorization state to reject grants that have been invalidated.

A grant identity must be unique.

Replaying a completed delivery request with the same operation identity must return the original operation result.

Reusing the same grant to create a different unauthorized delivery must be rejected.

### 10.5 SecretAuthorizationValidatorPort

```python
class SecretAuthorizationValidatorPort(Protocol):

    def validate(
        self,
        grant: SecretAuthorizationGrant,
        request: "SecretDeliveryRequest",
    ) -> "GrantValidationResult":
        ...

    def get_grant_status(
        self,
        grant_id: str,
    ) -> "GrantStatusResult":
        ...
```

The validator verifies authenticity and validity.

It does not issue grants or make authorization decisions.

### 10.6 Grant validation results

```python
class GrantValidationStatus(Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    EXPIRED = "EXPIRED"
    REVOKED = "REVOKED"
    CONSUMED = "CONSUMED"
    UNKNOWN = "UNKNOWN"
```

```python
@dataclass(frozen=True)
class GrantValidationResult:
    status: GrantValidationStatus
    error: SecretError | None
```

An `UNKNOWN` grant status must not be treated as valid.

---

## 11. Secret Delivery Domain Contracts

### 11.1 SecretDeliveryRequest

```python
@dataclass(frozen=True)
class SecretDeliveryRequest:
    secret_reference: SecretReference
    grant: SecretAuthorizationGrant

    consumer_id: str
    target_type: SecretDeliveryTargetType
    target_id: str

    mechanism: SecretDeliveryMechanism
    idempotency_key: str
    correlation_id: str
```

The request must be consistent with the grant.

The caller cannot override the grant's scope by supplying different target or consumer values.

### 11.2 SecretDeliverySnapshot

```python
@dataclass(frozen=True)
class SecretDeliverySnapshot:
    delivery_id: str
    secret_reference: SecretReference
    secret_version: SecretVersionReference

    consumer_id: str
    target_type: SecretDeliveryTargetType
    target_id: str

    mechanism: SecretDeliveryMechanism
    status: SecretDeliveryStatus

    grant_id: str
    operation_id: str

    created_at: datetime
    updated_at: datetime
    correlation_id: str
```

The snapshot must not contain:

- Secret values.
- Encryption keys.
- Plaintext material.
- Reusable authorization artifacts.
- Physical storage paths.
- Container host paths.

### 11.3 SecretDeliveryResult

```python
@dataclass(frozen=True)
class SecretDeliveryResult:
    status: SecretOperationStatus
    delivery: SecretDeliverySnapshot | None
    error: SecretError | None
    operation_id: str | None
```

This result confirms operation state, not the availability of the raw secret value to the caller.

---

## 12. Trusted In-Process Delivery

### 12.1 Purpose

Trusted in-process delivery supports platform components such as LLM provider adapters that require credentials during initialization or use.

The secret value must not pass through the agent loop or a general-purpose application result.

### 12.2 SecretMaterialConsumer

```python
class SecretMaterialConsumer(Protocol):

    def consume_secret(
        self,
        material: "SecretMaterial",
    ) -> None:
        ...
```

`SecretMaterial` is a short-lived, non-serializable object available only to the trusted consumer callback.

It must not expose:

- A general-purpose serialization method.
- A persistent storage reference.
- A reusable retrieval token.
- A public representation containing the value.

Its internal access mechanism must be restricted to the delivery adapter and trusted consumer implementation.

The callback must complete synchronously within the controlled delivery boundary.

Long-running asynchronous operations must not retain a reference to the material beyond the callback contract.

### 12.3 InProcessSecretDeliveryPort

```python
class InProcessSecretDeliveryPort(Protocol):

    def deliver(
        self,
        request: "InProcessSecretDeliveryRequest",
        consumer: SecretMaterialConsumer,
    ) -> "InProcessSecretDeliveryResult":
        ...
```

### 12.4 InProcessSecretDeliveryRequest

```python
@dataclass(frozen=True)
class InProcessSecretDeliveryRequest:
    delivery_id: str
    secret_reference: SecretReference
    secret_version: SecretVersionReference
    consumer_id: str
    operation_id: str
    correlation_id: str
```

The secret value is supplied to the consumer through the callback, not through this request or its result.

### 12.5 InProcessSecretDeliveryResult

```python
@dataclass(frozen=True)
class InProcessSecretDeliveryResult:
    status: SecretOperationStatus
    error: SecretError | None
    consumed_at: datetime | None
```

### 12.6 In-process delivery semantics

The delivery flow must:

1. Validate the grant.
2. Confirm secret status.
3. Resolve and pin the exact version.
4. Retrieve encrypted material.
5. Verify integrity.
6. Decrypt within the trusted delivery boundary.
7. Invoke the authorized consumer.
8. Release references to the material after callback completion.
9. Persist delivery outcome.

The consumer must not log or persist the material.

If the consumer fails, SecretManager must distinguish a confirmed failure from an uncertain consumer outcome.

A consumer that may have initialized an external provider must not be blindly invoked again after an unknown outcome.

### 12.7 LLMService integration

LLMService remains responsible for provider instance lifecycle.

The provider initialization path must receive credentials only through the trusted in-process delivery boundary.

The provider instance must retain the exact configuration and secret version references used during initialization.

AgentManager and agents must never receive the credential.

---

## 13. Container Secret Delivery

### 13.1 Purpose

Container delivery provides execution-specific secret material to an authorized container without exposing host filesystem paths.

The delivery material is separate from WorkspaceManager storage.

### 13.2 Opaque delivery descriptor

```python
@dataclass(frozen=True)
class ContainerSecretAccess:
    delivery_id: str
    execution_id: str
    access_reference: str
    secret_version: SecretVersionReference
    access_mode: str
    expires_at: datetime
```

`access_reference` is an opaque platform-managed descriptor.

It must not encode or reveal a physical host path.

The descriptor is bound to one execution and one delivery.

The MVP supports read-only access.

The descriptor is not an authorization grant and cannot be used to request a different secret.

### 13.3 ContainerSecretDeliveryRequest

```python
@dataclass(frozen=True)
class ContainerSecretDeliveryRequest:
    delivery_id: str
    execution_id: str
    secret_reference: SecretReference
    secret_version: SecretVersionReference
    operation_id: str
    correlation_id: str
```

### 13.4 ContainerSecretDeliveryResult

```python
@dataclass(frozen=True)
class ContainerSecretDeliveryResult:
    status: SecretOperationStatus
    access: ContainerSecretAccess | None
    error: SecretError | None
    operation_id: str | None
```

The result contains no secret value and no physical path.

### 13.5 ContainerSecretDeliveryPort

```python
class ContainerSecretDeliveryPort(Protocol):

    def prepare_delivery(
        self,
        request: ContainerSecretDeliveryRequest,
    ) -> ContainerSecretDeliveryResult:
        ...

    def revoke_delivery(
        self,
        request: "ContainerSecretDeliveryRevocationRequest",
    ) -> "ContainerSecretDeliveryRevocationResult":
        ...

    def cleanup_delivery(
        self,
        request: "ContainerSecretDeliveryCleanupRequest",
    ) -> "ContainerSecretDeliveryCleanupResult":
        ...

    def get_delivery_status(
        self,
        delivery_id: str,
    ) -> "ContainerSecretDeliveryStatusResult":
        ...
```

The concrete adapter is part of trusted execution infrastructure.

It must not be exposed directly to agents or generated applications.

### 13.6 Container delivery security

The adapter must enforce:

- Execution-specific access.
- Read-only access.
- Restrictive filesystem permissions.
- No unrestricted host paths.
- No access from unrelated containers.
- No inclusion in ordinary workspace content.
- No inclusion in Git commits or artifacts.
- Cleanup after confirmed execution termination.
- Recovery after application or host interruption.

The delivery mechanism must not use ordinary environment variables as the general secret transport.

### 13.7 ExecutionController integration

ExecutionController remains the owner of technical process lifecycle.

The existing approved `WorkspaceManagerPort` and `ExecutionAdapter` contracts must not be silently changed.

A dedicated narrow port is introduced for coordinating secret delivery with trusted execution infrastructure.

```python
class ExecutionSecretDeliveryPort(Protocol):

    def prepare_secret_delivery(
        self,
        request: ContainerSecretDeliveryRequest,
    ) -> ContainerSecretDeliveryResult:
        ...

    def revoke_secret_delivery(
        self,
        request: ContainerSecretDeliveryRevocationRequest,
    ) -> ContainerSecretDeliveryRevocationResult:
        ...

    def cleanup_secret_delivery(
        self,
        request: ContainerSecretDeliveryCleanupRequest,
    ) -> ContainerSecretDeliveryCleanupResult:
        ...

    def get_secret_delivery_status(
        self,
        delivery_id: str,
    ) -> ContainerSecretDeliveryStatusResult:
        ...
```

This port is a proposed integration boundary.

Its exact implementation ownership and the point at which ExecutionController invokes it must be reconciled with the execution infrastructure design before implementation.

It does not transfer process lifecycle authority to SecretManager.

---

## 14. Delivery Revocation and Cleanup

### 14.1 RevokeSecretDeliveryRequest

```python
@dataclass(frozen=True)
class RevokeSecretDeliveryRequest:
    delivery_id: str
    reason: str
    idempotency_key: str
    correlation_id: str
```

### 14.2 RevokeSecretDeliveryResult

```python
@dataclass(frozen=True)
class RevokeSecretDeliveryResult:
    status: SecretOperationStatus
    delivery: SecretDeliverySnapshot | None
    error: SecretError | None
    operation_id: str | None
```

Revocation prevents further access through the delivery mechanism where the infrastructure supports it.

Revocation does not prove that previously read material has disappeared from process memory.

### 14.3 Cleanup evidence

Cleanup requires trusted evidence appropriate to the delivery mechanism.

```python
@dataclass(frozen=True)
class SecretDeliveryCleanupEvidence:
    evidence_reference: str
    evidence_type: str
    observed_at: datetime
    execution_status: str | None
```

The evidence must originate from a trusted platform or infrastructure adapter.

A caller-provided statement that cleanup has occurred is insufficient.

For container delivery, `execution_status` must be consistent with the trusted execution termination evidence.

`TIMED_OUT` and `UNKNOWN` do not establish process termination.

### 14.4 Cleanup request

```python
@dataclass(frozen=True)
class CleanupSecretDeliveryRequest:
    delivery_id: str
    evidence: SecretDeliveryCleanupEvidence
    idempotency_key: str
    correlation_id: str
```

### 14.5 Cleanup result

```python
@dataclass(frozen=True)
class CleanupSecretDeliveryResult:
    status: SecretOperationStatus
    delivery: SecretDeliverySnapshot | None
    error: SecretError | None
    operation_id: str | None
```

### 14.6 Cleanup semantics

Cleanup must:

1. Verify the delivery identity.
2. Validate trusted evidence.
3. Verify the execution association where applicable.
4. Request physical cleanup through the appropriate adapter.
5. Confirm the adapter outcome.
6. Persist the delivery state.
7. Publish the corresponding lifecycle event.

The delivery may become `CLEANED` only after cleanup is confirmed.

An accepted cleanup request is not proof that cleanup has completed.

If the outcome is unknown, the delivery remains unresolved.

---

## 15. Delivery and Operation Queries

### 15.1 GetSecretDeliveryRequest

```python
@dataclass(frozen=True)
class GetSecretDeliveryRequest:
    delivery_id: str
```

### 15.2 GetSecretDeliveryResult

```python
@dataclass(frozen=True)
class GetSecretDeliveryResult:
    delivery: SecretDeliverySnapshot | None
    error: SecretError | None
```

### 15.3 GetSecretOperationRequest

```python
@dataclass(frozen=True)
class GetSecretOperationRequest:
    operation_id: str
```

### 15.4 GetSecretOperationResult

```python
@dataclass(frozen=True)
class GetSecretOperationResult:
    status: SecretOperationStatus | None
    error: SecretError | None
```

These operations return metadata and status only.

They never return secret material.

---

## 16. Recovery Contracts

### 16.1 SecretRecoveryQuery

```python
@dataclass(frozen=True)
class SecretRecoveryQuery:
    operation_statuses: tuple[SecretOperationStatus, ...]
    delivery_statuses: tuple[SecretDeliveryStatus, ...]
    page_size: int
    cursor: str | None
```

### 16.2 SecretRecoveryItem

```python
@dataclass(frozen=True)
class SecretRecoveryItem:
    operation_id: str
    delivery_id: str | None
    status: SecretOperationStatus
    delivery_status: SecretDeliveryStatus | None
    execution_id: str | None
    correlation_id: str
```

### 16.3 SecretRecoveryResult

```python
@dataclass(frozen=True)
class SecretRecoveryResult:
    items: tuple[SecretRecoveryItem, ...]
    next_cursor: str | None
    error: SecretError | None
```

### 16.4 Recovery semantics

Recovery must:

- Inspect incomplete operations.
- Preserve operation and delivery identities.
- Reconcile delivery status with trusted infrastructure.
- Identify abandoned temporary material.
- Avoid re-delivering a secret when the previous delivery outcome is unknown.
- Avoid declaring cleanup successful without evidence.
- Preserve active delivery associations for executions that may still be running.
- Prevent reuse of unresolved delivery identities.
- Support explicit operator intervention when automatic reconciliation is insufficient.

Recovery must not automatically retry an operation that may already have produced an external effect.

### 16.5 Recovery execution

Recovery is initiated by trusted platform lifecycle management.

It must not be callable by an agent.

Recovery results contain only operational metadata and sanitized errors.

---

## 17. Public SecretManager Interface

The public facade coordinates the supported use cases.

```python
class SecretManager(Protocol):

    def create_secret(
        self,
        request: CreateSecretRequest,
    ) -> CreateSecretResult:
        ...

    def get_secret(
        self,
        request: GetSecretRequest,
    ) -> GetSecretResult:
        ...

    def list_secrets(
        self,
        query: SecretListQuery,
    ) -> SecretListResult:
        ...

    def replace_secret(
        self,
        request: ReplaceSecretRequest,
    ) -> ReplaceSecretResult:
        ...

    def get_secret_version(
        self,
        request: GetSecretVersionRequest,
    ) -> GetSecretVersionResult:
        ...

    def revoke_secret(
        self,
        request: RevokeSecretRequest,
    ) -> RevokeSecretResult:
        ...

    def deliver_secret(
        self,
        request: SecretDeliveryRequest,
    ) -> SecretDeliveryResult:
        ...

    def revoke_delivery(
        self,
        request: RevokeSecretDeliveryRequest,
    ) -> RevokeSecretDeliveryResult:
        ...

    def cleanup_delivery(
        self,
        request: CleanupSecretDeliveryRequest,
    ) -> CleanupSecretDeliveryResult:
        ...

    def get_delivery(
        self,
        request: GetSecretDeliveryRequest,
    ) -> GetSecretDeliveryResult:
        ...

    def get_operation(
        self,
        request: GetSecretOperationRequest,
    ) -> GetSecretOperationResult:
        ...

    def recover(
        self,
        query: SecretRecoveryQuery,
    ) -> SecretRecoveryResult:
        ...
```

### 17.1 Facade boundaries

The facade:

- Validates request structure.
- Coordinates domain services.
- Enforces lifecycle invariants.
- Invokes trusted internal ports.
- Persists operation state.
- Publishes events through EventPublisher.
- Returns sanitized results.

It does not:

- Make authorization decisions.
- Expose secret values through general-purpose results.
- Manage provider instances.
- Manage execution lifecycle.
- Manage workspace lifecycle.
- Expose storage paths or encryption keys.

### 17.2 Delivery facade behavior

`deliver_secret` coordinates the selected delivery mechanism.

For `IN_PROCESS`, it must invoke the trusted in-process delivery path.

For `CONTAINER_FILE`, it must coordinate the execution-specific delivery adapter.

The facade returns a delivery snapshot and operation status, never the secret value.

The in-process callback and container adapter are internal trusted dependencies. They are not general-purpose public endpoints for agents.

---

## 18. Internal Infrastructure Contracts

### 18.1 SecretStoragePort

```python
class SecretStoragePort(Protocol):

    def store(
        self,
        request: "EncryptedSecretStoreRequest",
    ) -> "SecretStorageResult":
        ...

    def retrieve(
        self,
        request: "EncryptedSecretRetrieveRequest",
    ) -> "EncryptedSecretRetrieveResult":
        ...

    def delete_version(
        self,
        request: "EncryptedSecretDeleteRequest",
    ) -> "SecretStorageResult":
        ...

    def get_status(
        self,
        request: "SecretStorageStatusQuery",
    ) -> "SecretStorageStatusResult":
        ...
```

This port operates on encrypted representations only.

It must not return decrypted values.

Physical storage paths remain private to its implementation.

### 18.2 SecretProtectionPort

```python
class SecretProtectionPort(Protocol):

    def encrypt(
        self,
        request: "SecretEncryptionRequest",
    ) -> "SecretEncryptionResult":
        ...

    def decrypt(
        self,
        request: "SecretDecryptionRequest",
    ) -> "SecretDecryptionResult":
        ...
```

This is an internal trusted port.

Decryption results must be consumed only by the delivery coordinator and must not be exposed through the public SecretManager facade.

The implementation uses authenticated encryption and an abstract key-protection mechanism.

### 18.3 SecretCatalogRepository

```python
class SecretCatalogRepository(Protocol):

    def create(
        self,
        request: "SecretRecordCreateRequest",
    ) -> SecretMetadata:
        ...

    def get(
        self,
        secret_id: str,
    ) -> SecretMetadata | None:
        ...

    def list(
        self,
        query: SecretListQuery,
    ) -> SecretListResult:
        ...

    def update(
        self,
        request: "SecretRecordUpdateRequest",
    ) -> SecretMetadata:
        ...

    def get_version(
        self,
        reference: SecretVersionReference,
    ) -> SecretVersionMetadata | None:
        ...
```

The repository persists metadata only.

It must not store plaintext secret values.

### 18.4 SecretOperationRepository

```python
class SecretOperationRepository(Protocol):

    def create(
        self,
        request: "SecretOperationCreateRequest",
    ) -> None:
        ...

    def get(
        self,
        operation_id: str,
    ) -> "SecretOperationRecord | None":
        ...

    def update(
        self,
        request: "SecretOperationUpdateRequest",
    ) -> None:
        ...

    def find_incomplete(
        self,
        query: SecretRecoveryQuery,
    ) -> SecretRecoveryResult:
        ...
```

Operation records must preserve idempotency identity and correlation information.

### 18.5 SecretDeliveryRepository

```python
class SecretDeliveryRepository(Protocol):

    def create(
        self,
        request: "SecretDeliveryCreateRequest",
    ) -> SecretDeliverySnapshot:
        ...

    def get(
        self,
        delivery_id: str,
    ) -> SecretDeliverySnapshot | None:
        ...

    def update(
        self,
        request: "SecretDeliveryUpdateRequest",
    ) -> SecretDeliverySnapshot:
        ...

    def find_by_execution(
        self,
        execution_id: str,
    ) -> tuple[SecretDeliverySnapshot, ...]:
        ...

    def find_incomplete(
        self,
        query: SecretRecoveryQuery,
    ) -> SecretRecoveryResult:
        ...
```

The repository stores delivery metadata and state, never secret values or physical delivery paths.

### 18.6 EventPublisher

SecretManager uses the shared EventPublisher contract.

It must not implement an independent Event Log or Outbox.

Event persistence must participate in the applicable producer transaction according to the approved Event Infrastructure interface.

---

## 19. Event Contracts

### 19.1 Secret lifecycle events

The following event types are proposed:

| Event | Meaning |
|---|---|
| `SECRET_CREATED` | A new secret was created. |
| `SECRET_VERSION_REPLACED` | A new immutable version became current. |
| `SECRET_REVOKED` | A secret was revoked. |

### 19.2 Delivery lifecycle events

| Event | Meaning |
|---|---|
| `SECRET_DELIVERY_REQUESTED` | A delivery operation was accepted. |
| `SECRET_DELIVERY_COMPLETED` | Delivery preparation or in-process consumption was confirmed. |
| `SECRET_DELIVERY_FAILED` | A delivery failure was confirmed. |
| `SECRET_DELIVERY_REVOKED` | Delivery access was successfully revoked. |
| `SECRET_DELIVERY_CLEANED` | Cleanup was confirmed. |
| `SECRET_DELIVERY_UNKNOWN` | Delivery outcome remains unresolved. |
| `SECRET_RECOVERY_REQUIRED` | Recovery or intervention is required. |

### 19.3 Event payload

Events may include:

- Secret identifier.
- Exact secret version reference.
- Delivery identifier.
- Operation identifier.
- Consumer identity.
- Execution identity where applicable.
- Delivery mechanism.
- Lifecycle status.
- Correlation and causation references.
- Occurrence timestamp.

Events must never contain:

- Secret values.
- Encryption keys.
- Decrypted material.
- Authorization grants or their integrity proofs.
- Physical temporary paths.
- Provider credentials.
- Sensitive cryptographic exception details.

### 19.4 Event semantics

Events report persisted facts.

They do not authorize access or replace authoritative SecretManager queries.

Consumers must use the relevant service contracts to establish current state.

---

## 20. Persistence and Transaction Semantics

### 20.1 Persistence responsibilities

The MVP uses:

- SQLite for metadata and operational records.
- Encrypted local storage for secret values.
- Protected key metadata for the selected key-protection mechanism.

The exact physical schema is an implementation concern.

### 20.2 Atomic creation and replacement

An active secret version must never reference missing or invalid encrypted material.

Where SQLite and encrypted storage cannot participate in one transaction, SecretManager must use explicit operation states and recovery.

An incomplete replacement must not cause the current version reference to be guessed.

### 20.3 Idempotency

The following operations require idempotency:

- Create secret.
- Replace secret.
- Revoke secret.
- Prepare delivery.
- Revoke delivery.
- Cleanup delivery.

Idempotency keys are scoped to the operation type and logical caller context.

A repeated request with the same key and equivalent content returns the original logical operation.

Reuse of a key with incompatible content must be rejected.

### 20.4 Optimistic concurrency

Secret metadata updates use an expected metadata version.

Concurrent updates must not silently overwrite each other.

The repository must enforce the version check atomically.

### 20.5 Unknown outcomes

If an operation may have produced an effect but confirmation is unavailable:

- Its status becomes `UNKNOWN`.
- Its operation identity is preserved.
- Its idempotency key remains associated with the original operation.
- Recovery reconciles the outcome.
- A new operation must not be created merely to bypass uncertainty.

---

## 21. Security and Access Boundaries

### 21.1 Trusted callers

The public SecretManager facade is available only to trusted platform components.

The platform must validate caller identity through its established execution and authorization context.

Agent-generated identity fields are not trusted.

### 21.2 Agent restrictions

Agents cannot:

- Call secret creation, replacement or revocation operations.
- List the secret catalog.
- Retrieve secret values.
- Construct valid authorization grants.
- Invoke internal storage or protection ports.
- Obtain physical delivery paths.
- Reuse delivery descriptors across executions.

An agent may propose a secret requirement through its normal task or tool interaction.

The platform resolves and authorizes that requirement independently.

### 21.3 Error and logging restrictions

Every public and internal result must be safe to log after ordinary sanitization.

Implementations must not include secret values in:

- `repr`.
- Exception text.
- Traceback messages.
- Event payloads.
- Structured log fields.
- Metrics labels.
- Diagnostic reports.

### 21.4 Environment isolation

Secret references and grants must be validated against the trusted environment context.

Development and test executions must not access production credentials through configuration overrides or agent proposals.

### 21.5 Revocation behavior

Revocation prevents new uses.

Existing deliveries remain tracked until their access is revoked or cleanup is confirmed.

Emergency revocation may require Orchestrator to request execution termination or provider shutdown.

SecretManager performs the resulting delivery operations but does not own execution termination.

---

## 22. Error Handling

### 22.1 Error result rules

An operation result must contain either:

- A valid result consistent with its status.
- A sanitized error describing a confirmed rejection or failure.
- An explicit unknown or pending state with an operation reference.

A successful status must not coexist with an error indicating that the requested effect failed.

### 22.2 Retryability

Retryability depends on the operation and its outcome.

Examples:

| Situation | Retry behavior |
|---|---|
| Invalid request | Do not retry without changing the request. |
| Stale metadata version | Re-read and submit a new intentional operation. |
| Confirmed transient storage failure | Retry according to operation policy. |
| Unknown creation outcome | Reconcile using original idempotency key. |
| Unknown delivery outcome | Inspect original delivery before retry. |
| Unknown cleanup outcome | Reconcile infrastructure state before retry. |
| Invalid or expired grant | Obtain a new authorization decision. |
| Revoked secret | Do not create a new delivery. |

An `UNKNOWN` outcome must never be blindly retried.

---

## 23. Integration Boundaries

### 23.1 Orchestrator

Orchestrator:

- Makes authorization decisions.
- Validates project, task and execution context.
- Applies policy and approval requirements.
- Issues trusted grants.
- Coordinates emergency revocation.

SecretManager validates grants and executes authorized operations.

### 23.2 Configuration Management

Configuration Management stores `SecretReference` values.

It does not resolve or decrypt secret material.

Semantic validation of references is delegated to SecretManager.

Configuration snapshots retain references only.

### 23.3 LLMService

LLMService owns provider lifecycle.

It uses trusted in-process delivery to initialize provider adapters.

Provider instances pin the configuration and secret version used during initialization.

### 23.4 ExecutionController

ExecutionController owns technical execution lifecycle.

A narrow `ExecutionSecretDeliveryPort` coordinates container delivery.

No physical host path is exposed.

The existing approved `ExecutionAdapter` and `WorkspaceManagerPort` contracts remain unchanged until an explicit amendment is approved.

### 23.5 WorkspaceManager

Secret delivery storage is separate from workspaces.

WorkspaceManager remains responsible for workspace lifecycle.

Secret delivery cleanup is not delegated to ordinary workspace cleanup.

### 23.6 Event Infrastructure

SecretManager uses the common EventPublisher and existing Outbox infrastructure.

It does not create a separate event persistence mechanism.

---

## 24. Contract Invariants

The implementation must preserve the following invariants:

1. SecretManager is the sole authoritative owner of secret values.
2. Secret identifiers are references, not capabilities.
3. Secret versions are immutable.
4. Secret metadata never contains plaintext secret values.
5. Public results never return secret values.
6. Agents never receive secret material.
7. Orchestrator owns authorization decisions.
8. SecretManager validates trusted grants before delivery.
9. Grants are bound to their authorized consumer and target.
10. A grant cannot silently expand its scope.
11. Exact secret versions are pinned to deliveries.
12. A revoked secret cannot receive new deliveries.
13. Revocation does not imply that existing process memory has been cleared.
14. In-process delivery uses a narrow trusted consumer boundary.
15. Container delivery uses an opaque execution-specific descriptor.
16. Physical host paths are never exposed through public contracts.
17. Secret delivery storage is separate from WorkspaceManager storage.
18. `TIMED_OUT` and `UNKNOWN` do not prove process termination.
19. Cleanup requires trusted evidence.
20. Unknown operations retain their original identity.
21. Idempotency is required for mutating operations.
22. Metadata concurrency is protected through optimistic versioning.
23. Events and logs never contain secret values.
24. Event delivery does not grant authorization.
25. SecretManager does not own provider or execution lifecycle.
26. No independent Event Log or Outbox is introduced.
27. Recovery must not invent successful delivery or cleanup.
28. A delivery result is not a reusable authorization capability.

---

## 25. Open Implementation Decisions

The following matters require further implementation-level decisions and must not be silently assumed:

1. **Cryptographic key hierarchy:** exact data-encryption key and key-encryption key arrangement, rotation and migration.
2. **Version retention:** retention period and secure deletion policy for historical encrypted versions.
3. **Grant authenticity:** concrete signature or trusted in-process authenticity mechanism.
4. **Grant reuse:** exact bounded-use semantics and atomic consumption protocol.
5. **SecretMaterial implementation:** concrete in-process representation and callback enforcement.
6. **Container delivery adapter:** exact ownership and invocation point within execution infrastructure.
7. **Cleanup evidence:** mapping between trusted execution termination evidence and secret delivery cleanup evidence.
8. **Temporary storage:** protected location, permissions, mount configuration and host-restart recovery.
9. **Backup and restore:** DPAPI protection material and recovery-environment requirements.
10. **Audit retention:** retention rules for metadata, grant references and delivery records.
11. **Secret input UI:** concrete protected console submission mechanism.
12. **Atomic persistence:** exact coordination between SQLite and encrypted filesystem storage.

These decisions do not weaken the interface invariants established in this specification.

---

## 26. Related Documents

- `docs/03-architecture/secret-manager-design.md`
- `docs/03-architecture/configuration-management-design.md`
- `docs/04-specifications/configuration-management-interface.md`
- `docs/04-specifications/workspace-manager-interface.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/04-specifications/llm-service-interface.md`
- `docs/04-specifications/llm-provider-adapter-interface.md`
- `docs/03-architecture/event-infrastructure-design.md`
- `docs/04-specifications/event-infrastructure-interface.md`

---

## 27. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial SecretManager interface specification |

---

**End of document**