# LLMService — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** LLMService Interface Specification  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Proposed — pending review  
**Location:** `docs/04-specifications/llm-service-interface.md`

## 1. Purpose and scope

This document defines the public interface and the principal internal contracts of `LLMService`.

`LLMService` provides a provider-independent communication interface between platform components, particularly `AgentManager`, and Large Language Model (LLM) providers.

It coordinates:

- Request admission and validation.
- Idempotency.
- Request scheduling and execution.
- Provider instance resolution.
- Complete responses and streaming.
- Cancellation.
- Technical retries and recovery.
- Request status and result retrieval.
- Error normalization and traceability.

The document complements:

- `docs/03-architecture/llm-service-design.md`
- `docs/04-specifications/llm-provider-adapter-interface.md`
- `docs/04-specifications/agent-manager-interface.md`
- `docs/04-specifications/model-selection-interface.md`

It does not redefine the contracts owned by those components.

## 2. Contract conventions

### 2.1 General conventions

The interfaces are conceptual Python contracts.

Implementation may use concrete asynchronous libraries, validation mechanisms and persistence technologies, provided that the defined semantics are preserved.

All public contracts must be versioned.

Identifiers are opaque strings and must not expose internal database identifiers.

Timestamps use a consistent timezone-aware representation.

Collections are represented as immutable values at public contract boundaries.

### 2.2 Asynchronous operations

Provider communication is potentially slow and must not block the platform's event loop.

Operations that may involve provider communication or waiting for completion use asynchronous methods.

Read-only operations over already available persisted information may use synchronous methods internally if doing so does not block the execution environment.

### 2.3 Error representation

Errors use the platform's `PlatformError` contract.

An error code identifies the failure category. Consumers must not classify errors by parsing their descriptive messages.

`retryable=True` indicates technical retry possibility. It does not authorize an automatic retry.

An uncertain outcome must never be interpreted as a confirmed failure.

## 3. Public LLMService API

### 3.1 Interface definition

```python
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator


class LLMService(ABC):

    @abstractmethod
    async def generate(
        self,
        request: "LLMRequest"
    ) -> "LLMResponse":
        ...

    @abstractmethod
    async def stream(
        self,
        request: "LLMRequest"
    ) -> AsyncIterator["LLMStreamEvent"]:
        ...

    @abstractmethod
    async def cancel(
        self,
        request_id: str,
        request_metadata: "LLMOperationMetadata"
    ) -> "LLMCancellationResult":
        ...

    @abstractmethod
    def get_request(
        self,
        request_id: str
    ) -> "LLMRequestSnapshot | None":
        ...

    @abstractmethod
    def get_request_status(
        self,
        request_id: str
    ) -> "LLMRequestStatusSnapshot | None":
        ...

    @abstractmethod
    def get_request_result(
        self,
        request_id: str
    ) -> "LLMRequestResult | None":
        ...
```

The interface exposes two execution modes:

- `generate`: obtains a complete normalized response.
- `stream`: obtains normalized incremental events.

Both use the same logical request and execution lifecycle.

The caller does not need to know which provider adapter or provider instance is used.

### 3.2 `generate`

Accepts a logical request and returns its complete normalized response.

Conceptual behavior:

1. Validate the request structure and contract version.
2. Validate the supplied model selection and request constraints.
3. Resolve the idempotency identity.
4. Check whether the request can be admitted.
5. Persist the accepted request.
6. Submit it to `LLMRequestScheduler`.
7. Wait for execution or a definitive terminal outcome.
8. Return the normalized response.

The operation may remain pending while waiting for scheduling capacity.

It must respect the request's effective time budget and the platform's execution limits.

A completed duplicate request may return its previously persisted result without contacting the provider again.

If the outcome is uncertain, the method must not fabricate a definitive failure or initiate an unsafe duplicate execution.

The implementation must expose the uncertainty through the normalized result/error contract.

### 3.3 `stream`

Starts or continues a streaming generation and exposes normalized events through an asynchronous iterator.

The method follows the same admission, idempotency, model compatibility and execution rules as `generate`.

The stream must:

- Preserve event ordering.
- Assign monotonically increasing sequence numbers within the request.
- Apply configured backpressure.
- Avoid silently discarding fragments.
- Report a terminal event or a normalized error.
- Preserve request and correlation identifiers.

A streaming request must not be silently converted into a simulated stream when the provider does not support streaming.

If streaming is unsupported, the request is rejected with an explicit capability error.

The final stream event must identify successful completion, failure or cancellation.

### 3.4 `cancel`

Requests cancellation of a previously admitted request.

The operation is idempotent.

Its behavior depends on the current request state:

| Current state | Expected behavior |
|---|---|
| `PENDING` | Remove from scheduling queue and confirm cancellation if removal succeeds. |
| `VALIDATING` | Prevent dispatch when cancellation can be safely established. |
| `RUNNING` | Request cancellation through the active adapter when supported. |
| `RETRY_WAIT` | Cancel the pending retry. |
| `COMPLETED` | Return `ALREADY_COMPLETED`. |
| `FAILED` | Return the existing terminal outcome. |
| `CANCELLED` | Return the existing cancellation outcome. |
| `UNKNOWN` | Preserve uncertainty; do not claim cancellation. |

Closing a local connection does not establish that the remote provider stopped processing.

If remote cancellation cannot be confirmed, the request must remain in an appropriate uncertain state.

### 3.5 Query operations

#### `get_request`

Returns the persisted request snapshot, including its identity, selected model reference, current state and traceability metadata.

It does not return unrestricted prompt or response content.

#### `get_request_status`

Returns the current operational status and version of the request.

It is intended for monitoring and coordination.

#### `get_request_result`

Returns the available result.

A result may be:

- Still unavailable because execution is pending or running.
- A definitive successful response.
- A definitive failure.
- A cancellation result.
- An uncertain outcome requiring reconciliation.

Historical results must not be rewritten to reflect subsequent recovery attempts.

### 3.6 Access and authorization

All public operations require an authorized execution context.

The caller must not be allowed to:

- Impersonate another agent.
- Submit requests for another project without authorization.
- Exceed its execution limits.
- Change platform-level retry or provider policies.
- Select an arbitrary provider instance.
- Access another execution's private requests or results.

`LLMService` validates the technical and contextual constraints applicable to the request.

The Orchestrator remains responsible for operational authorization and policy decisions.

## 4. LLMRequest

### 4.1 Structure

`LLMRequest` represents one logical request to an LLM.

```python
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class LLMRequest:
    request_id: str
    contract_version: str

    model_selection: "ModelSelection"

    messages: tuple["LLMMessage", ...]
    parameters: Mapping[str, object]

    tools: tuple["LLMToolDefinition", ...]
    response_format: "LLMResponseFormat | None"

    timeout: float

    execution_id: str
    iteration_id: str
    agent_id: str
    project_id: str

    correlation_id: str
    idempotency_key: str | None

    priority: "LLMRequestPriority"
```

The concrete message, tool and response-format structures must follow the versioned platform contracts.

### 4.2 Field semantics

- `request_id`: unique logical request identifier.
- `contract_version`: version of the request contract.
- `model_selection`: immutable selection produced by `ModelSelector`.
- `messages`: ordered input messages.
- `parameters`: effective inference parameters.
- `tools`: tool definitions exposed to the model, not executable platform permissions.
- `response_format`: optional structured response requirement.
- `timeout`: maximum applicable request execution budget.
- `execution_id`: owning AgentManager execution.
- `iteration_id`: agent iteration associated with the request.
- `agent_id`: requesting agent identity.
- `project_id`: project scope.
- `correlation_id`: end-to-end traceability identifier.
- `idempotency_key`: optional key for logical request deduplication.
- `priority`: priority previously authorized by the platform.

The request must not contain provider credentials, secret values or arbitrary provider connection details.

### 4.3 Model selection

The supplied `ModelSelection` must be resolved before execution.

`LLMService` must not silently replace it with another model.

The selection remains fixed for the logical request and its technical retries.

A different model requires a new selection and a separately authorized invocation.

### 4.4 Priority

Supported values:

- `LOW`
- `NORMAL`
- `HIGH`
- `CRITICAL`

The priority is an input to scheduling, not permission to bypass limits.

The scheduler may calculate an effective priority through Aging without modifying the original request priority.

## 5. LLMResponse

### 5.1 Structure

```python
@dataclass(frozen=True)
class LLMResponse:
    request_id: str
    contract_version: str

    model_selection_id: str

    content: object | None
    tool_calls: tuple["LLMToolCall", ...]

    finish_reason: str

    usage: "LLMUsage | None"
    provider_metadata: Mapping[str, object] | None

    correlation_id: str
```

### 5.2 Semantics

`content` contains the normalized model response.

`tool_calls` contains structured proposals returned by the model.

These proposals are not authorized or executed by `LLMService`.

`finish_reason` identifies why generation ended.

`usage` contains normalized token or resource usage when available.

`provider_metadata` contains only controlled, non-sensitive technical metadata.

### 5.3 Response invariants

1. The response belongs to exactly one logical request.
2. The model selection reference matches the selection used for the attempt.
3. The correlation identifier is preserved.
4. The response conforms to the declared contract version.
5. Invalid or incomplete responses cannot be reported as successful.
6. Tool proposals are not interpreted as platform authorization.
7. Sensitive provider information must not be exposed.

## 6. Request and attempt status contracts

### 6.1 LLMRequestStatus

Supported states:

- `PENDING`
- `VALIDATING`
- `RUNNING`
- `RETRY_WAIT`
- `COMPLETED`
- `FAILED`
- `CANCELLATION_REQUESTED`
- `CANCELLED`
- `UNKNOWN`

`UNKNOWN` represents an unresolved outcome.

It must not be treated as equivalent to `FAILED` or automatically converted into a terminal state.

### 6.2 LLMAttemptStatus

Supported states:

- `PENDING`
- `RUNNING`
- `COMPLETED`
- `FAILED`
- `CANCELLED`
- `UNKNOWN`

Each attempt represents one technical interaction with a provider.

Attempts are sequential within one logical request.

A retry creates a new attempt; it does not overwrite the previous attempt.

### 6.3 LLMAttempt

```python
@dataclass(frozen=True)
class LLMAttempt:
    attempt_id: str
    request_id: str

    provider_instance_id: str
    model_selection_id: str

    started_at: object | None
    completed_at: object | None

    status: "LLMAttemptStatus"

    retry_number: int
    error: "PlatformError | None"
```

The attempt records the provider instance and model selection actually used.

The historical attempt remains immutable after its outcome has been recorded.

### 6.4 State transitions

Request transitions must respect the lifecycle defined in the architecture design.

Principal transitions include:

- `PENDING` → `VALIDATING`, `CANCELLED` or `FAILED`.
- `VALIDATING` → `RUNNING`, `PENDING`, `FAILED` or `CANCELLED`.
- `RUNNING` → `COMPLETED`, `FAILED`, `RETRY_WAIT`, `CANCELLATION_REQUESTED` or `UNKNOWN`.
- `RETRY_WAIT` → `PENDING`, `CANCELLED` or `FAILED`.
- `CANCELLATION_REQUESTED` → `CANCELLED`, `COMPLETED` or `UNKNOWN`.

`UNKNOWN` requires reconciliation before any operation that could duplicate external effects.

The implementation must reject invalid state transitions.

## 7. LLMRequestSnapshot

### 7.1 Structure

```python
@dataclass(frozen=True)
class LLMRequestSnapshot:
    request_id: str
    contract_version: str

    execution_id: str
    iteration_id: str
    agent_id: str
    project_id: str

    model_selection_id: str

    status: "LLMRequestStatus"
    request_version: int

    created_at: object
    started_at: object | None
    completed_at: object | None

    correlation_id: str

    current_attempt_id: str | None
    attempt_count: int

    error: "PlatformError | None"
```

The snapshot provides operational information without exposing unrestricted request content.

### 7.2 Invariants

- `request_id` is immutable.
- `request_version` increases when the persisted request state changes.
- `attempt_count` corresponds to the persisted attempt history.
- `current_attempt_id` references an attempt belonging to the request.
- Historical timestamps are not rewritten.
- The snapshot does not imply that a request with state `UNKNOWN` has failed.

## 8. LLMRequestResult

### 8.1 Structure

```python
@dataclass(frozen=True)
class LLMRequestResult:
    request_id: str
    status: "LLMRequestStatus"

    response: LLMResponse | None
    error: "PlatformError | None"

    current_attempt_id: str | None
    operation_uncertain: bool
```

### 8.2 Consistency rules

- `COMPLETED` requires a valid `LLMResponse`.
- `FAILED` requires a normalized error.
- `CANCELLED` does not require a provider response.
- `UNKNOWN` must explicitly preserve uncertainty.
- A result must not contain contradictory definitive success and failure information.
- A retry must be traceable through the associated attempt history.

## 9. LLMStreamEvent

### 9.1 Structure

```python
@dataclass(frozen=True)
class LLMStreamEvent:
    request_id: str
    event_type: "LLMStreamEventType"

    sequence: int
    timestamp: object

    data: Mapping[str, object]
    error: "PlatformError | None"
```

### 9.2 Event types

The initial vocabulary is:

- `STREAM_STARTED`
- `CONTENT_DELTA`
- `TOOL_CALL_DELTA`
- `STREAM_COMPLETED`
- `STREAM_FAILED`
- `STREAM_CANCELLED`

The event sequence is assigned by `LLMService`.

The provider adapter must not independently assign the global sequence.

### 9.3 Event invariants

1. Events belong to one request.
2. Sequence numbers are monotonically increasing.
3. Events are delivered in sequence order.
4. A stream has at most one definitive terminal event.
5. A terminal event cannot be followed by ordinary content events.
6. Partial tool-call fragments are not executable tool requests.
7. Stream errors use normalized platform error contracts.

### 9.4 Backpressure

The stream must use a bounded internal buffer.

When the consumer is slower than the provider, the implementation applies backpressure according to the configured policy.

It must not silently discard content fragments.

If the provider cannot be slowed and the buffer limit is exceeded, the stream is terminated through a controlled error path.

## 10. LLMCancellationResult

### 10.1 Structure

```python
@dataclass(frozen=True)
class LLMCancellationResult:
    request_id: str

    status: "LLMCancellationStatus"

    remote_cancellation_confirmed: bool
    result_uncertain: bool

    completed_at: object | None
    error: "PlatformError | None"
```

### 10.2 Status values

- `CANCELLED`
- `CANCELLATION_REQUESTED`
- `ALREADY_COMPLETED`
- `NOT_FOUND`
- `FAILED`
- `UNKNOWN`

### 10.3 Invariants

1. `remote_cancellation_confirmed=True` requires evidence that the remote operation was cancelled.
2. Closing a local connection is not sufficient evidence.
3. `result_uncertain=True` prevents the caller from assuming that the provider stopped processing.
4. A repeated cancellation request must not create contradictory results.
5. Cancellation does not imply rollback of provider-side effects.

## 11. LLMOperationMetadata

```python
@dataclass(frozen=True)
class LLMOperationMetadata:
    correlation_id: str
    idempotency_key: str | None
```

This metadata identifies and correlates control operations such as cancellation.

The execution identity and authorization context must be supplied through the platform's trusted execution context, not arbitrary caller-provided values.

## 12. Idempotency contract

### 12.1 Scope

The idempotency scope is:

`agent_id + project_id + idempotency_key`

The request fingerprint must include all semantically relevant input:

- Model selection identity and version.
- Messages.
- Effective parameters.
- Tool definitions.
- Response format.
- Relevant request options.

### 12.2 Repeated requests

For an existing idempotency identity:

| Existing request | Required behavior |
|---|---|
| Same fingerprint, `COMPLETED` | Return the persisted result. |
| Same fingerprint, `RUNNING` | Do not start another attempt. |
| Same fingerprint, `PENDING` | Return/reference the existing request. |
| Same fingerprint, `RETRY_WAIT` | Preserve the existing retry lifecycle. |
| Same fingerprint, `FAILED` | Return the existing failure. |
| Same fingerprint, `CANCELLED` | Return the existing cancellation. |
| Same fingerprint, `UNKNOWN` | Preserve uncertainty and require reconciliation. |
| Different fingerprint | Reject with `IDEMPOTENCY_CONFLICT`. |

The reservation of an idempotency key must be atomic.

A repeated request must not initiate a new logical execution merely because the original caller did not receive its response.

### 12.3 Key retention

Keys remain reserved while the request is active and for a configurable retention period after a definitive terminal outcome.

Requests in `UNKNOWN` must not expire until their outcome is resolved.

## 13. Retry and recovery contract

### 13.1 Technical retries

Technical retries are owned by `LLMService`.

They may occur for eligible transient failures when:

- The error classification permits retry.
- The configured attempt limit has not been reached.
- The total time budget permits another attempt.
- The retry is safe with respect to the external operation's outcome.

The strategy uses Exponential Backoff with Jitter and respects provider `Retry-After` information when available.

### 13.2 Recovery

Recovery is distinct from technical retry.

`AgentManager` evaluates the execution context and the Orchestrator retains operational authorization.

`LLMService` exposes technical state and recovery information but does not independently authorize functional continuation.

### 13.3 Fallback

Fallback requires a new model selection.

Responsibilities:

- `LLMService` identifies and classifies the technical failure.
- `AgentManager` evaluates whether fallback should be considered.
- The Orchestrator authorizes the new invocation.
- `ModelSelector` resolves a configured compatible alternative.
- `LLMService` executes the new request.

The original request and attempts remain unchanged.

### 13.4 Unknown outcomes

An `UNKNOWN` request must not be retried automatically unless remote idempotency or another reliable reconciliation mechanism establishes that repeating the operation is safe.

If the provider offers no way to establish the outcome, uncertainty is preserved for an authorized recovery decision.

## 14. Error contract

### 14.1 Error codes

The initial LLMService error catalogue includes:

| Code | Meaning |
|---|---|
| `LLM_INVALID_REQUEST` | Request structure or values are invalid. |
| `LLM_INVALID_CONTRACT_VERSION` | Request contract version is unsupported. |
| `LLM_MODEL_SELECTION_INVALID` | Model selection is invalid or incompatible. |
| `LLM_CAPABILITY_NOT_SUPPORTED` | Required operation is not supported. |
| `LLM_UNAUTHORIZED_REQUEST` | Request is not authorized by the established platform path. |
| `LLM_SERVICE_UNAVAILABLE` | Service cannot accept or execute requests. |
| `LLM_QUEUE_FULL` | Scheduling queue has reached its configured limit. |
| `LLM_QUEUE_TIMEOUT` | Request expired while waiting in the queue. |
| `LLM_PROVIDER_UNAVAILABLE` | Selected provider is unavailable. |
| `LLM_PROVIDER_INSTANCE_UNAVAILABLE` | No usable provider instance is available. |
| `LLM_CONNECTION_ERROR` | Provider communication failed. |
| `LLM_TIMEOUT` | Execution exceeded its applicable time budget. |
| `LLM_AUTHENTICATION_ERROR` | Provider authentication failed. |
| `LLM_RATE_LIMIT` | Provider rate limit was reached. |
| `LLM_MODEL_ERROR` | Provider reported a model execution error. |
| `LLM_PROVIDER_ERROR` | Provider returned another normalized technical failure. |
| `LLM_RESPONSE_ERROR` | Provider response is invalid or cannot be normalized. |
| `LLM_IDEMPOTENCY_CONFLICT` | Idempotency key was reused with incompatible request data. |
| `LLM_REQUEST_NOT_FOUND` | Request does not exist or is not accessible. |
| `LLM_CANCELLATION_UNSUPPORTED` | Remote cancellation is not supported. |
| `LLM_CANCELLATION_FAILED` | Cancellation could not be completed. |
| `LLM_STREAM_BACKPRESSURE_LIMIT` | Streaming buffer limit was exceeded. |
| `LLM_OPERATION_OUTCOME_UNKNOWN` | Final provider outcome cannot be established. |
| `LLM_RECOVERY_REQUIRED` | Explicit reconciliation or recovery is required. |
| `LLM_INTERNAL_ERROR` | Unexpected internal failure. |

The catalogue may evolve compatibly. Existing error codes must not change meaning.

### 14.2 Error classification

Errors may be classified as:

- `RETRYABLE`
- `NON_RETRYABLE`
- `CONDITIONAL`
- `UNKNOWN`

The classification describes technical recovery possibilities.

It does not constitute authorization to retry or initiate fallback.

### 14.3 Sensitive information

Errors returned to agents must not expose:

- Provider credentials.
- API keys or tokens.
- Sensitive HTTP headers.
- Internal connection details that reveal secrets.
- Unrestricted stack traces.
- Confidential request or response content.

Protected internal diagnostics may retain additional information under platform security policies.

## 15. Internal component contracts

The following contracts describe responsibilities inside LLMService. They are not public agent-facing interfaces.

### 15.1 LLMRequestScheduler

Responsibilities:

- Admit and maintain pending requests.
- Apply priority, Aging and fairness.
- Enforce configured queue limits.
- Check provider availability and circuit state.
- Reserve and release capacity.
- Claim requests for execution.
- Recover scheduling state after restart.

Conceptual operations:

```python
class LLMRequestScheduler(ABC):

    @abstractmethod
    def admit(
        self,
        request: LLMRequest
    ) -> "LLMSchedulingResult":
        ...

    @abstractmethod
    def claim_next(
        self
    ) -> "LLMScheduledRequest | None":
        ...

    @abstractmethod
    def cancel_pending(
        self,
        request_id: str
    ) -> "LLMSchedulingResult":
        ...

    @abstractmethod
    def release_reservation(
        self,
        reservation_id: str,
        reason: str
    ) -> None:
        ...

    @abstractmethod
    def recover(
        self
    ) -> "LLMSchedulerRecoveryResult":
        ...
```

The scheduler does not execute provider requests, resolve adapters or make model selections.

### 15.2 ProviderInstanceManager

Responsibilities:

- Resolve an active provider instance for a model selection.
- Manage provider instance lifecycle.
- Preserve configuration version identity.
- Support gradual instance replacement.
- Coordinate safe closure and recovery.

Conceptual operations:

```python
class ProviderInstanceManager(ABC):

    @abstractmethod
    async def get_active_instance(
        self,
        selection: "ModelSelection"
    ) -> "ProviderInstanceHandle":
        ...

    @abstractmethod
    async def initialize(
        self
    ) -> "ProviderInitializationResult":
        ...

    @abstractmethod
    async def close(
        self
    ) -> "ProviderLifecycleResult":
        ...
```

`ProviderInstanceHandle` is a runtime reference to an initialized instance and its adapter.

It must not expose provider credentials to callers.

### 15.3 ProviderAdapterRegistry

The registry resolves adapter implementations by explicit identity and version.

It does not create provider instances or manage their lifecycle.

Conceptual operations:

```python
class ProviderAdapterRegistry(ABC):

    @abstractmethod
    def resolve(
        self,
        adapter_id: str,
        adapter_version: str
    ) -> "LLMProviderAdapter":
        ...

    @abstractmethod
    def get_definition(
        self,
        adapter_id: str,
        adapter_version: str
    ) -> "AdapterDefinition | None":
        ...
```

Only registered and compatible adapter versions may be resolved.

### 15.4 LLMRequestRepository

Owns persistence of logical requests and their state transitions.

Conceptual operations:

```python
class LLMRequestRepository(ABC):

    @abstractmethod
    def create(
        self,
        request: LLMRequest
    ) -> "LLMRepositoryResult":
        ...

    @abstractmethod
    def get(
        self,
        request_id: str
    ) -> "LLMRequestSnapshot | None":
        ...

    @abstractmethod
    def update_status(
        self,
        request_id: str,
        expected_version: int,
        status: "LLMRequestStatus"
    ) -> "LLMRepositoryResult":
        ...
```

The repository guarantees atomic state transitions and optimistic concurrency.

### 15.5 LLMAttemptRepository

Owns the persisted history of technical attempts.

Conceptual operations:

```python
class LLMAttemptRepository(ABC):

    @abstractmethod
    def create(
        self,
        attempt: LLMAttempt
    ) -> "LLMRepositoryResult":
        ...

    @abstractmethod
    def get(
        self,
        attempt_id: str
    ) -> "LLMAttempt | None":
        ...

    @abstractmethod
    def list_for_request(
        self,
        request_id: str
    ) -> tuple[LLMAttempt, ...]:
        ...
```

Attempt history is append-oriented. Previous attempts are not overwritten by later attempts.

### 15.6 LLMResultRepository

Owns persistence and retrieval of completed normalized results.

It must distinguish:

- No result yet.
- A definitive result.
- A result that is incomplete or uncertain.

Sensitive content is stored only according to approved data and retention policies.

### 15.7 EventPublisher

LLMService reuses the existing platform event infrastructure and Transactional Outbox.

The component must not introduce a separate event transport or duplicate the platform Event Log.

## 16. Event contracts

### 16.1 Initial event types

The initial event vocabulary includes:

- `LLM_REQUEST_ACCEPTED`
- `LLM_REQUEST_STARTED`
- `LLM_REQUEST_COMPLETED`
- `LLM_REQUEST_FAILED`
- `LLM_REQUEST_CANCELLED`
- `LLM_REQUEST_UNKNOWN`
- `LLM_ATTEMPT_STARTED`
- `LLM_ATTEMPT_COMPLETED`
- `LLM_ATTEMPT_FAILED`
- `LLM_RETRY_SCHEDULED`
- `LLM_REQUEST_RECOVERED`

### 16.2 Event invariants

Events must:

- Have unique identifiers.
- Identify the logical request.
- Include applicable attempt and correlation identifiers.
- Include contract and event versions.
- Represent confirmed persisted transitions.
- Avoid sensitive request and response content.
- Be persisted through the existing Outbox where required.

An event must not claim that a provider operation completed successfully when its outcome is uncertain.

### 16.3 Event ownership

LLMService owns request and attempt lifecycle events.

The scheduler may produce its own internal scheduling events under its established component contract.

Consumers must use the existing event-consumer idempotency mechanism.

## 17. Persistence and consistency

### 17.1 Ownership

LLMService owns the persistence of:

- Logical request metadata.
- Request lifecycle state.
- Attempt history.
- Normalized results.
- Idempotency records.
- Recovery information.

The scheduler owns its operational scheduling state and reservations according to its component boundary.

ProviderInstanceManager owns provider instance lifecycle metadata.

### 17.2 Atomicity

A persisted state transition and its corresponding event intent must be committed consistently within the relevant SQLite transaction.

Cross-component operations must not assume a global transaction.

They use explicit states, idempotent operations and recovery.

### 17.3 Restart behavior

After restart:

- `PENDING` requests may be recovered if still valid and authorized.
- `VALIDATING` requests repeat the necessary validations.
- Previously `RUNNING` requests become `UNKNOWN` until reconciled.
- `RETRY_WAIT` requests preserve their retry schedule and remaining budget.
- Terminal requests are not automatically executed again.
- Uncertain requests remain unresolved until sufficient evidence exists.

Provider connections are recreated; persisted runtime objects are never reused.

## 18. Security and isolation

1. Agents never access provider adapters directly.
2. Provider credentials are managed through `SecretManager`.
3. Only the minimum necessary secret values are provided to adapters.
4. Request access is restricted by execution, agent and project scope.
5. A request cannot be used to access another execution's private information.
6. Logs and events must not contain credentials or unrestricted prompt content.
7. Model tool-call proposals remain untrusted input.
8. LLMService does not authorize or execute tool calls.
9. Provider configuration changes require the platform's approved configuration process.
10. Runtime changes must not silently alter an already running request.

## 19. Observability and diagnostics

The interface must preserve traceability through:

- `request_id`
- `attempt_id`
- `execution_id`
- `iteration_id`
- `agent_id`
- `project_id`
- `model_selection_id`
- `provider_instance_id`
- `correlation_id`

Diagnostic information may include:

- Current request state.
- Attempt history.
- Queue wait duration.
- Provider and model references.
- Normalized error classifications.
- Retry and recovery history.
- Usage information when available.

Diagnostic access is read-only and subject to authorization.

No diagnostic operation may modify request or attempt state.

## 20. Compatibility and evolution

The public interface is versioned.

Compatible additions may introduce optional fields or new event types without changing existing meanings.

Incompatible changes require a new contract version.

A running request retains the contract and model selection versions with which it was admitted.

Adapters declare their supported contract version and compatibility.

The platform must not silently reinterpret persisted historical requests using incompatible contracts.

## 21. Explicitly excluded responsibilities

LLMService does not:

- Select the agent to execute.
- Construct agent context.
- Select a model independently of ModelSelector.
- Authorize tool calls.
- Execute tools.
- Decide functional fallback autonomously.
- Authorize recovery decisions.
- Manage local CPU/RAM resources owned by ResourceManager.
- Own project or task business rules.
- Modify model assignments or provider configuration.
- Expose provider credentials to agents.

## 22. Acceptance criteria

The interface is acceptable when:

1. AgentManager can request complete and streaming generations through a stable contract.
2. Provider-specific details remain hidden behind adapters.
3. Request admission and final completion are distinguishable.
4. Request and attempt identities remain separate.
5. Idempotency prevents duplicate logical requests.
6. Technical retries create traceable new attempts.
7. Uncertain outcomes are preserved and not automatically repeated.
8. Cancellation does not claim remote confirmation without evidence.
9. Streaming preserves order and applies bounded backpressure.
10. Model selection remains fixed for an admitted request.
11. Tool proposals are never executed by LLMService.
12. Errors use stable normalized codes.
13. Persistence and Outbox events remain consistent.
14. Recovery after restart preserves the request and attempt history.
15. Access is restricted to authorized execution and project scopes.
16. The contract remains compatible with AgentManager and the provider adapter interface.

## 23. Related documents

- `docs/03-architecture/llm-service-design.md`
- `docs/04-specifications/llm-provider-adapter-interface.md`
- `docs/04-specifications/agent-manager-interface.md`
- `docs/04-specifications/model-selection-interface.md`
- `docs/03-architecture/agent-manager-design.md`
- `docs/03-architecture/components.md`
- `docs/04-specifications/agent-contracts.md`

## 24. Version history

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-20 | Initial public and internal interface specification. |
