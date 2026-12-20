# LLMService — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** LLMService Test Strategy  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Proposed — pending review  
**Location:** `docs/05-quality/llm-service-test-strategy.md`

## 1. Purpose

This document defines the testing strategy for `LLMService`.

Its purpose is to verify that LLMService provides reliable, provider-independent communication between platform components and LLM providers while preserving the architectural boundaries and operational guarantees defined in the architecture and interface specifications.

The strategy covers:

- Public contract validation.
- Request admission and lifecycle.
- Model selection and provider compatibility.
- Provider instance resolution.
- Scheduling and concurrency.
- Idempotency.
- Technical retries and recovery.
- Complete responses and streaming.
- Cancellation.
- Persistence and transactional events.
- Security and isolation.
- Error handling and observability.
- Architectural boundaries.
- Integration and system scenarios.

The strategy distinguishes deterministic tests from tests that require a real provider. External-provider tests must not be necessary for the normal CI pipeline.

## 2. Related documents

The following documents define the requirements against which these tests must be evaluated:

- `docs/03-architecture/llm-service-design.md`
- `docs/04-specifications/llm-service-interface.md`
- `docs/04-specifications/llm-provider-adapter-interface.md`
- `docs/04-specifications/agent-manager-interface.md`
- `docs/04-specifications/model-selection-interface.md`
- `docs/03-architecture/components.md`
- `docs/03-architecture/architecture-by-layers.md`
- `docs/03-architecture/dependency-inversion.md`

The test implementation must use the actual public contracts of dependent components. It must not introduce duplicate implementations of their business rules.

## 3. Testing principles

### 3.1 Contract-driven testing

Tests must verify observable contract behavior rather than private implementation details.

Internal implementation may change without requiring changes to public contract tests, provided that the externally observable semantics remain unchanged.

### 3.2 Deterministic execution

Unit and component tests must use controlled implementations of:

- Provider adapters.
- Provider instance management.
- Request scheduling.
- Persistence.
- Time and timeout handling.
- Event publication.
- Retry and backoff policies.

Tests must not depend on real network timing or external provider availability unless explicitly classified as integration tests.

### 3.3 Explicit uncertainty

Tests must distinguish:

- Confirmed failure.
- Confirmed completion.
- Confirmed cancellation.
- Unknown outcome.

An unknown outcome must never be interpreted as a confirmed failure or success.

### 3.4 Historical integrity

Persisted requests, attempts and results must preserve their historical meaning.

A new attempt must not overwrite an earlier attempt. A fallback must not modify the identity or history of an earlier request.

### 3.5 Architectural isolation

LLMService tests must verify that responsibilities remain with their owning components.

LLMService must not implement model selection, context construction, tool authorization, tool execution or global resource management.

### 3.6 No dependency on paid services

The default test suite must be executable without paid APIs, external credentials or public internet access.

Local providers such as Ollama may be used in explicitly configured integration tests.

## 4. Test levels

### 4.1 Unit tests

Verify individual classes and isolated behaviors.

Examples:

- Request validation.
- Request fingerprint calculation.
- Error normalization.
- Retry classification.
- Backoff calculation.
- Stream event sequencing.
- Response validation.
- Provider capability checks.

Dependencies are replaced with controlled fakes or mocks.

### 4.2 Contract tests

Verify that implementations comply with the declared interfaces.

The common provider adapter contract tests must be reusable across adapter implementations.

Tests conditional on declared capabilities must be skipped when those capabilities are not supported. Unsupported behavior must not be simulated to obtain a passing result.

### 4.3 Component tests

Verify LLMService together with its internal components and repositories.

Examples:

- Request admission and scheduling.
- Provider instance resolution.
- Attempt lifecycle.
- Idempotency under concurrency.
- Persistence consistency.
- Cancellation and recovery.

### 4.4 Integration tests

Verify communication with real infrastructure or real provider adapters.

Examples:

- SQLite persistence.
- Transactional Outbox integration.
- Local Ollama communication.
- Provider-specific streaming.
- Provider availability checks.

These tests must be explicitly configurable.

### 4.5 System tests

Verify complete scenarios involving LLMService and its platform dependencies, using controlled implementations wherever possible.

The objective is to validate end-to-end behavior without requiring every test to communicate with a real external provider.

## 5. Test infrastructure and controlled dependencies

The implementation should provide test implementations for the following dependencies.

| Dependency | Test implementation |
|---|---|
| `LLMProviderAdapter` | Configurable fake adapter |
| `ProviderAdapterRegistry` | In-memory registry |
| `ProviderInstanceManager` | Controlled instance manager |
| `LLMRequestScheduler` | Deterministic scheduler |
| Request repository | In-memory and SQLite implementations |
| Attempt repository | In-memory and SQLite implementations |
| Result repository | In-memory and SQLite implementations |
| EventPublisher / Outbox | Controlled event publisher |
| Clock | Controllable clock |
| Retry policy | Deterministic policy implementation |

The fake provider adapter must support configurable behavior, including:

- Successful complete response.
- Successful streaming response.
- Invalid response.
- Provider error.
- Authentication error.
- Rate limit.
- Connection failure.
- Timeout before processing.
- Timeout after possible processing.
- Delayed response.
- Cancellation confirmed.
- Cancellation not supported.
- Cancellation with uncertain outcome.
- Partial stream followed by failure.
- Concurrent requests.
- Provider recovery after temporary failure.

The fake must expose enough control to reproduce timing and failure conditions deterministically.

## 6. Public contract tests

### 6.1 Request validation

Verify that LLMService accepts valid requests and rejects invalid ones.

Tests must cover:

- Missing request identifier.
- Invalid contract version.
- Missing model selection.
- Invalid message structure.
- Invalid generation parameters.
- Invalid tool definitions.
- Invalid response format.
- Invalid timeout.
- Invalid priority.
- Invalid correlation metadata.
- Unsupported parameter combinations.
- Empty or malformed required fields.

Invalid requests must be rejected before provider communication.

### 6.2 Immutable request contracts

Verify that:

- Request data cannot be modified after acceptance.
- Nested collections cannot be modified through external references.
- Provider adaptation does not mutate the logical request.
- The persisted request preserves its original semantic content.
- A retry uses the same logical request unless a separately authorized new request is created.

### 6.3 Response contracts

Verify that valid responses contain:

- Correct request identity.
- Correct model selection reference.
- Normalized content.
- Normalized tool-call proposals.
- Valid finish reason.
- Usage information when available.
- Provider metadata when permitted.
- Consistent correlation identity.

Invalid or incomplete responses must not be delivered as successful results.

### 6.4 Tool-call response semantics

Verify that:

- Tool calls are represented as proposals.
- Tool-call arguments preserve their structured content.
- Incomplete tool-call fragments are not exposed as complete calls.
- Invalid tool-call structures are rejected or reported according to the response contract.
- LLMService never executes a tool.
- LLMService never authorizes a tool call.

### 6.5 Contract version compatibility

Verify that:

- Supported contract versions are accepted.
- Unsupported versions are rejected.
- Incompatible adapter versions cannot be used.
- Version mismatches produce stable error codes.
- Existing requests retain the contract versions associated with their execution.

## 7. Request admission and lifecycle tests

### 7.1 Successful admission

Verify that a valid request:

1. Is validated.
2. Is checked for idempotency.
3. Is checked against admission limits.
4. Is persisted.
5. Is registered with the scheduler.
6. Receives the expected accepted state.

The service must not contact the provider before successful admission and dispatch.

### 7.2 Admission rejection

Verify rejection when:

- The service is not accepting new requests.
- The scheduler is unavailable.
- The queue is full.
- The request is invalid.
- The model selection is invalid.
- Required capabilities are unsupported.
- The request exceeds configured admission limits.

A rejected request must not create an unintended provider invocation.

### 7.3 Lifecycle transitions

Verify all supported transitions:

- `PENDING`
- `VALIDATING`
- `RUNNING`
- `RETRY_WAIT`
- `COMPLETED`
- `FAILED`
- `CANCELLATION_REQUESTED`
- `CANCELLED`
- `UNKNOWN`

Tests must verify both permitted and prohibited transitions.

A terminal state must not be changed by a late response or duplicate event unless an explicitly defined reconciliation operation establishes a valid outcome.

### 7.4 Attempt lifecycle

Verify:

- Attempt creation before provider invocation.
- Correct request and provider-instance references.
- Correct model selection reference.
- Start and completion timestamps.
- Correct attempt status.
- Correct retry numbering.
- Preservation of previous attempts.
- No attempt creation when admission fails before dispatch.

### 7.5 Request and attempt separation

Verify that:

- One logical request may have multiple technical attempts.
- Attempts remain individually identifiable.
- A new attempt does not overwrite a previous attempt.
- Request status reflects the authoritative outcome of its attempts.
- A fallback is not represented as an ordinary technical retry of the original model selection.

## 8. Model selection and provider compatibility tests

### 8.1 Model selection reference

Verify that LLMService:

- Accepts a previously resolved model selection.
- Preserves the selected model identity and version.
- Rejects invalid or unavailable selections.
- Does not independently choose another model.
- Does not modify the selected model to satisfy unsupported capabilities.

### 8.2 Capability compatibility

Test combinations of:

- Streaming support.
- Cancellation support.
- Tool calling support.
- Structured output support.
- Availability-check support.

Verify that a request requiring an unsupported capability is rejected before provider execution.

### 8.3 Adapter capability versus model capability

Verify that adapter capabilities and model capabilities are checked independently.

An adapter supporting a capability does not prove that the selected model supports it.

Likewise, a model declaring a capability does not prove that the selected adapter can implement it.

### 8.4 Capability mismatch during execution

Simulate a capability mismatch discovered after initial admission.

Verify that:

- The provider is not invoked with unsupported behavior.
- The failure is normalized.
- Reservations are released safely.
- The request and diagnostic history preserve the reason.

## 9. Provider instance management tests

### 9.1 Instance resolution

Verify that LLMService resolves the correct provider instance using the approved provider configuration and adapter version.

Test:

- Active instance available.
- Provider unavailable.
- Instance not initialized.
- Instance closing.
- Adapter version unavailable.
- Configuration version mismatch.
- Multiple historical instances.

### 9.2 Instance replacement

Verify that:

- New requests use the newly activated instance after the activation boundary.
- Existing requests may finish using the previous instance.
- The previous instance is not closed while operations still depend on it.
- Failed initialization does not activate the new instance.
- Instance replacement does not rewrite request or attempt history.

### 9.3 Provider isolation

Verify that:

- Failure of one provider does not corrupt requests assigned to another.
- Cancellation of one invocation does not affect other invocations.
- Provider-specific circuit state is not accidentally shared between unrelated providers.
- Instance replacement does not silently reset provider-level circuit state.

### 9.4 Instance recovery

Simulate platform restart with persisted provider instances.

Verify that previous connections are not reused, new instances receive new identities, and requests are not dispatched through instances that have not completed initialization.

## 10. Scheduler and concurrency tests

### 10.1 Scheduling order

Verify scheduling according to:

- Effective priority.
- Request age.
- Aging policy.
- Fairness rules.
- Configured concurrency limits.

Tests must use a controllable clock and deterministic scheduling conditions.

### 10.2 Concurrency limits

Verify limits at the supported scopes:

- Global LLMService limit.
- Provider limit.
- Agent limit.

Requests must not exceed configured limits.

### 10.3 Capacity reservation

Verify that:

- Capacity is reserved atomically.
- A request cannot consume the same reservation twice.
- Reservations are released after confirmed completion or failure.
- Waiting requests do not consume active execution capacity unnecessarily.
- Uncertain remote operations do not cause premature release where the reservation is still required by the applicable policy.

### 10.4 Concurrent admission

Submit multiple requests simultaneously.

Verify:

- Unique request identities.
- Correct queue state.
- No duplicate dispatch.
- No lost accepted request.
- No concurrency limit violation.
- Consistent persistence under concurrent admission.

### 10.5 Scheduler failure

Simulate:

- Scheduler unavailable during admission.
- Scheduler failure after request persistence.
- Failure during dispatch.
- Duplicate dispatch notification.
- Scheduler restart with pending requests.

Verify that accepted requests can be reconciled without accidental duplicate provider execution.

## 11. Idempotency tests

### 11.1 Same key and same fingerprint

Submit the same logical request more than once using the same idempotency identity.

Verify that:

- Only one logical request is created.
- The same request identity is returned.
- No duplicate provider attempt is created.
- The original result is reused when completed.

### 11.2 Same key and different fingerprint

Reuse an idempotency key with different semantic request content.

Verify:

- `LLM_IDEMPOTENCY_CONFLICT`.
- The original request remains unchanged.
- No additional provider invocation occurs.

### 11.3 Concurrent duplicate requests

Submit simultaneous requests with the same idempotency identity and fingerprint.

Verify that key reservation is atomic and only one logical request is admitted.

### 11.4 Duplicate during execution

Repeat a request while the original is `RUNNING`.

Verify that the duplicate does not create another provider invocation and receives the appropriate existing-request reference or status.

### 11.5 Duplicate after completion

Verify that the persisted result is returned without contacting the provider again.

### 11.6 Duplicate after failure

Verify that the duplicate receives the original logical request outcome according to the interface contract and does not independently start another execution.

### 11.7 Duplicate with unknown outcome

Verify that an `UNKNOWN` request remains protected against blind duplication.

### 11.8 Fingerprint correctness

Verify that the fingerprint changes when semantically relevant input changes, including:

- Model selection identity or version.
- Messages.
- Effective parameters.
- Tool definitions.
- Response format.
- Relevant request options.

Verify that irrelevant transport metadata does not accidentally create a different logical request.

### 11.9 Identity scope

Verify that idempotency is scoped by the trusted agent and project identity.

Caller-provided identity fields must not override the trusted execution context.

## 12. Retry and backoff tests

### 12.1 Retryable failures

Verify that explicitly retryable technical failures follow the configured retry policy.

Test:

- Connection failure.
- Temporary provider unavailability.
- Rate limit.
- Retry-After handling.
- Temporary provider error.

### 12.2 Non-retryable failures

Verify that the service does not retry:

- Invalid requests.
- Authentication failures.
- Unsupported capabilities.
- Invalid model selection.
- Invalid response format where retry cannot correct the problem.
- Other explicitly non-retryable failures.

### 12.3 Backoff calculation

Verify:

- Exponential backoff.
- Jitter bounds.
- Maximum delay.
- Maximum attempt count.
- Maximum total request time.
- Retry-After precedence where applicable.

Use deterministic random values in unit tests.

### 12.4 Retry budget

Verify that retries respect:

- Per-request maximum attempts.
- Global policy limits.
- Remaining request timeout.
- Provider limits.
- Available scheduler capacity.

A request must not remain in `RETRY_WAIT` beyond its permitted lifetime without an explicit outcome.

### 12.5 Retry history

Verify that each retry creates a new attempt with a distinct identity.

The previous attempt's status, timestamps and error information must remain unchanged.

### 12.6 Retry after partial streaming

Verify that once content has been emitted, the service does not transparently restart generation and concatenate a new response with the previous partial output.

Unless a provider offers a specifically supported and validated resume mechanism, a partial stream followed by failure must terminate through the defined error or uncertainty path.

### 12.7 Unknown outcomes

Verify that connection loss, timeout or interruption after possible provider processing does not trigger an unsafe retry.

A retry is permitted only when the applicable remote idempotency or reconciliation guarantee establishes that duplication cannot occur, or when an explicit authorized recovery decision permits it.

## 13. Complete response tests

### 13.1 Successful generation

Verify that a valid provider response:

- Is received.
- Is normalized.
- Is validated.
- Is persisted.
- Produces the correct request and attempt states.
- Is returned to the caller.

### 13.2 Invalid provider response

Test:

- Malformed response structure.
- Missing required fields.
- Invalid finish reason.
- Invalid tool-call structure.
- Invalid usage information.
- Mismatched request identity.
- Unexpected model identity.

Invalid responses must not be delivered as successful results.

### 13.3 Response normalization

Verify that provider-specific representations are normalized consistently without losing relevant semantic information.

Provider-specific metadata must not replace common contract fields.

### 13.4 Late response

Simulate a response arriving after timeout or cancellation has been requested.

Verify that the service reconciles the response against the authoritative request state and does not create contradictory terminal outcomes.

## 14. Streaming tests

### 14.1 Successful stream

Verify the complete event sequence:

1. `STREAM_STARTED`.
2. Zero or more content or tool-call delta events.
3. Exactly one terminal event.

Verify that sequence numbers are monotonically increasing and events are delivered in order.

### 14.2 Content fragments

Verify:

- Correct fragment ordering.
- No silent fragment loss.
- Correct request identity.
- Correct event timestamps.
- Correct final content reconstruction where the provider contract permits it.

### 14.3 Tool-call fragments

Verify that:

- Partial tool-call data remains incomplete.
- Fragments are associated with the correct tool-call index and identity.
- Argument fragments are combined in the correct order.
- Only complete and validated calls are exposed as proposals.
- No tool is executed by LLMService.

### 14.4 Terminal events

Verify that:

- A stream has at most one definitive terminal event.
- No ordinary content event follows a terminal event.
- A completed stream cannot later become failed.
- A failed stream cannot later become completed without a separately defined reconciliation operation.

### 14.5 Backpressure

Simulate a slow consumer.

Verify that:

- The internal buffer remains bounded.
- Backpressure is applied.
- Fragments are not silently discarded.
- A configured buffer limit produces a controlled terminal failure.
- Other streams remain unaffected.

### 14.6 Consumer interruption

Simulate consumer cancellation or disconnection.

Verify that the service applies the defined cancellation behavior and preserves uncertainty when remote processing cannot be confirmed as stopped.

### 14.7 Streaming failure

Test failures:

- Before the first fragment.
- After the first fragment.
- During content delivery.
- During tool-call delivery.
- At terminal event delivery.

Verify that partial output is not incorrectly presented as a complete successful response.

### 14.8 Unsupported streaming

Verify that a request requiring streaming is rejected when the selected adapter or model does not support it.

The service must not simulate streaming by artificially splitting a completed response.

## 15. Cancellation tests

### 15.1 Cancellation before dispatch

Cancel a request while it is pending.

Verify that:

- It is not dispatched.
- Its final cancellation status is consistent.
- No provider attempt is created.
- Capacity and queue state are updated correctly.

### 15.2 Cancellation during execution

Cancel a running request.

Verify that:

- Cancellation is recorded.
- The adapter receives the cancellation request when supported.
- Confirmed remote cancellation is distinguished from a local connection closure.
- The request reaches the appropriate state.

### 15.3 Cancellation after completion

Cancel a completed request.

Verify `ALREADY_COMPLETED` and preserve the completed result.

### 15.4 Unsupported remote cancellation

Use an adapter without remote cancellation support.

Verify that the service does not claim the provider stopped processing merely because local consumption ended.

### 15.5 Repeated cancellation

Submit repeated cancellation requests.

Verify idempotency and consistent results.

### 15.6 Cancellation uncertainty

Simulate a cancellation request followed by loss of provider communication.

Verify that the result remains uncertain when remote cancellation cannot be confirmed.

### 15.7 Cancellation isolation

Run multiple requests concurrently and cancel one.

Verify that unrelated requests continue normally and their stream buffers, attempts and provider operations are unaffected.

## 16. Persistence tests

### 16.1 Request persistence

Verify persistence and retrieval of:

- Request identity.
- Contract version.
- Model selection reference.
- Semantic request data.
- Idempotency metadata.
- Correlation metadata.
- Priority.
- Lifecycle status.
- Timestamps.

### 16.2 Attempt persistence

Verify that each attempt is independently persisted and that historical attempts remain immutable.

### 16.3 Result persistence

Verify that:

- Completed results can be retrieved.
- Results correspond to the correct request.
- Duplicate result persistence does not create conflicting records.
- Incomplete results are not exposed as completed responses.

### 16.4 Atomicity

Simulate persistence failures during:

- Request creation.
- Attempt creation.
- Attempt status update.
- Request status update.
- Result persistence.
- Outbox event persistence.

Verify that the component does not report a successful committed transition when its required persistent data or event intent is missing.

### 16.5 Concurrent updates

Verify optimistic concurrency or equivalent protection against stale updates.

Concurrent updates must not silently overwrite newer request or attempt state.

### 16.6 Repository isolation

Verify that LLMService uses its repository contracts and does not directly modify tables owned by other components.

## 17. Event and Outbox tests

### 17.1 Event generation

Verify that the appropriate events are generated for supported transitions, including:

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

Events must include the required event identity, schema version, request reference and correlation metadata.

### 17.2 Transactional consistency

Verify that state transitions and corresponding Outbox event intent are persisted consistently within the relevant transaction.

### 17.3 Event delivery failure

Simulate an event delivery failure.

Verify that:

- The already committed request outcome is not reversed.
- The Outbox retains responsibility for delivery.
- Event delivery can be retried without creating a duplicate logical transition.

### 17.4 Duplicate delivery

Verify that duplicate event delivery does not cause duplicate logical processing by consumers.

### 17.5 Event ordering

Verify ordering where explicitly guaranteed by the Event Log infrastructure.

Do not assume global ordering across independent requests or providers.

### 17.6 Event content safety

Verify that events do not contain:

- Credentials.
- Secrets.
- Full prompts unless explicitly authorized by a separate secure data contract.
- Unnecessary private content.
- Provider headers or sensitive connection information.

## 18. Recovery tests

### 18.1 Recovery of pending requests

Restart the service with persisted `PENDING` requests.

Verify that eligible requests can be recovered and rescheduled without creating duplicates.

### 18.2 Recovery during validation

Interrupt processing during `VALIDATING`.

Verify that the service repeats the required validation before provider communication.

### 18.3 Recovery during execution

Interrupt the service while a request is `RUNNING`.

Verify that the request becomes `UNKNOWN` unless authoritative evidence establishes a different outcome.

### 18.4 Recovery during retry wait

Interrupt the service while a request is `RETRY_WAIT`.

Verify that the next eligible attempt is scheduled according to the persisted retry policy and timing.

### 18.5 Recovery during cancellation

Interrupt processing while a request is `CANCELLATION_REQUESTED`.

Verify that cancellation is reconciled and uncertainty is preserved when confirmation is unavailable.

### 18.6 Recovery of completed requests

Verify that completed requests and results are restored without another provider invocation.

### 18.7 Recovery of unknown requests

Verify that:

- Unknown requests are not blindly retried.
- Available provider reconciliation is used where supported.
- Remote idempotency guarantees are respected.
- Requests remain `UNKNOWN` when no authoritative resolution is available.
- An authorized recovery decision is required when appropriate.

### 18.8 Recovery idempotency

Repeated recovery must not:

- Create duplicate attempts.
- Create duplicate results.
- Modify historical attempts.
- Create duplicate logical events.
- Dispatch the same uncertain operation again without an applicable guarantee.
- Release resources prematurely.

### 18.9 Recovery boundaries

Verify that LLMService recovery does not:

- Change agent execution state directly.
- Change task or project state.
- Select another model autonomously.
- Execute tool calls.
- Authorize fallback.
- Modify AgentManager-owned records.

Those responsibilities remain with the respective components and the Orchestrator.

## 19. Security tests

### 19.1 Trusted execution context

Verify that agent, project and execution identity are obtained from the trusted platform execution context.

Caller-provided values must not override trusted identity.

### 19.2 Request isolation

Verify that a request belonging to one execution or agent cannot be retrieved or controlled by another without explicit authorization.

### 19.3 Provider credentials

Verify that:

- Credentials are supplied only through the approved secret-management mechanism.
- Credentials are not part of public request contracts.
- Credentials are not returned in provider errors.
- Credentials are not written to ordinary logs or events.
- Credentials are not exposed through diagnostic queries.

### 19.4 Sensitive request data

Verify that messages, prompts and provider responses are handled according to the applicable data-access and retention policies.

Logs and events must not expose complete request content unnecessarily.

### 19.5 Provider response as untrusted input

Verify that provider output cannot:

- Modify platform authorization.
- Change execution limits.
- Change model selection.
- Execute tools directly.
- Modify provider configuration.
- Override approved policies.

### 19.6 Tool-call security boundary

Verify that tool-call proposals remain untrusted model output.

LLMService must not interpret a proposed tool call as authorization to execute it.

### 19.7 Error disclosure

Verify that public errors do not expose:

- Credentials.
- Internal filesystem paths.
- Database statements.
- Stack traces.
- Sensitive provider configuration.
- Unnecessary private request content.

## 20. Error handling tests

### 20.1 Error categories

Verify normalization of all declared error categories and codes in the LLMService interface.

Tests must cover at least:

- Invalid request.
- Invalid contract version.
- Invalid model selection.
- Unsupported capability.
- Unauthorized request.
- Service unavailable.
- Queue full.
- Queue timeout.
- Provider unavailable.
- Provider instance unavailable.
- Connection error.
- Timeout.
- Authentication error.
- Rate limit.
- Model error.
- Provider error.
- Invalid response.
- Idempotency conflict.
- Request not found.
- Cancellation unsupported.
- Cancellation failed.
- Stream backpressure limit.
- Unknown operation outcome.
- Recovery required.
- Internal error.

### 20.2 Error mapping

Verify that provider-specific errors map to stable platform error codes without losing the information required for diagnostics.

### 20.3 Recovery classification

Verify that retry classification is deterministic and consistent with the configured policy.

A classification of `RETRYABLE` must not independently authorize a retry when the operation outcome is uncertain.

### 20.4 Error distinction

Verify that the following conditions remain distinguishable:

- Invalid request versus provider rejection.
- Provider unavailable versus model unavailable.
- Timeout before dispatch versus timeout after possible dispatch.
- Confirmed failure versus unknown outcome.
- Local cancellation versus confirmed remote cancellation.
- Unsupported capability versus temporary provider failure.

### 20.5 Error safety

Verify that public error messages are controlled and do not reveal implementation details or secrets.

## 21. Observability tests

### 21.1 Structured logging

Verify that relevant logs include appropriate metadata:

- `request_id`
- `attempt_id`
- `provider_id`
- `provider_instance_id`
- `model_selection_id`
- `agent_id`, when available through trusted context
- `project_id`, when available through trusted context
- `execution_id`, when available through trusted context
- `correlation_id`
- request status
- attempt status
- duration
- error code

### 21.2 Sensitive information

Verify that logs do not contain:

- Credentials.
- Secret values.
- Authorization headers.
- Unnecessary complete prompts.
- Unnecessary complete provider responses.
- Sensitive provider configuration.

### 21.3 Metrics

Verify correct accounting of:

- Requests accepted.
- Requests rejected.
- Requests completed.
- Requests failed.
- Requests cancelled.
- Requests unknown.
- Attempts.
- Retries.
- Queue depth.
- Queue waiting time.
- Provider latency.
- Token usage when available.
- Rate-limit responses.
- Provider availability.
- Stream failures.
- Cancellation outcomes.

### 21.4 Correlation and tracing

Verify that correlation identifiers remain consistent across:

- AgentManager request.
- LLMService admission.
- Scheduler dispatch.
- Provider attempt.
- Result persistence.
- Outbox event.
- AgentManager response.

Provider-specific identifiers may be recorded as metadata but must not replace platform request identities.

## 22. Architectural boundary tests

### 22.1 AgentManager

Verify that:

- AgentManager invokes LLMService through its public contract.
- AgentRuntime supplies trusted execution context.
- LLMService does not own agent iteration or execution lifecycle.
- LLMService does not modify AgentManager-owned execution records.
- LLMService returns technical outcomes without deciding the agent's next action.

The integration tests must also verify the mapping between the normalized technical `LLMResponse` and the higher-level AgentManager response semantics.

The distinction between a technical model response and an AgentManager-level discriminator such as `FINAL_RESPONSE`, `ACTION_PROPOSAL`, `CONTINUE` or `ERROR` must remain explicit.

### 22.2 ModelSelector and ModelRegistry

Verify that:

- ModelSelector resolves the model selection.
- ModelRegistry provides model definitions and capabilities.
- LLMService validates the supplied selection and technical compatibility.
- LLMService does not select a replacement model autonomously.
- LLMService does not change model selection during a technical retry.

### 22.3 ContextBuilder

Verify that LLMService:

- Receives the request content or references prepared by the caller.
- Does not retrieve project context independently.
- Does not construct AgentContext.
- Does not modify context snapshots.

### 22.4 Orchestrator

Verify that:

- Orchestrator remains the authority for authorization and operational policy.
- LLMService does not authorize tool calls.
- LLMService does not authorize functional fallback.
- LLMService does not elevate request priority or execution limits beyond authorized values.
- Technical retry policy remains distinct from functional recovery decisions.

### 22.5 ToolManager

Verify that:

- LLMService never invokes ToolManager.
- LLMService never executes tool proposals.
- Tool-call output is returned as normalized proposal data.
- Tool authorization and execution remain outside LLMService.

### 22.6 ResourceManager

Verify that:

- ResourceManager retains authority over global local-resource budgets.
- LLMService applies its own provider concurrency and external quota limits.
- LLMService does not independently allocate or release global CPU/RAM reservations.
- Provider-specific limits do not override platform maxima.

### 22.7 Event infrastructure

Verify that LLMService uses the established EventPublisher, Event Log and Outbox contracts.

It must not introduce a duplicate global event-delivery mechanism or bypass the established event infrastructure.

### 22.8 Persistence boundaries

Verify that LLMService does not directly modify repositories or tables owned by:

- AgentManager.
- ModelRegistry.
- ProjectService.
- TaskService.
- ArtifactRepository.
- ApprovalService.
- Orchestrator.

### 22.9 Dependency direction

Verify that:

- Application and domain contracts do not depend on concrete provider SDKs.
- Provider-specific implementations remain behind adapter interfaces.
- Infrastructure dependencies are injected through abstractions.
- No circular component dependencies are introduced.

## 23. System tests

### Scenario A — Successful complete response

1. Prepare a valid model selection.
2. Register a compatible provider adapter.
3. Initialize an active provider instance.
4. Submit a valid LLM request through the public interface.
5. Verify request admission.
6. Verify scheduling and dispatch.
7. Verify attempt creation.
8. Return a valid provider response.
9. Verify response normalization.
10. Verify request and attempt completion.
11. Retrieve the persisted result.
12. Verify correlation and historical records.

### Scenario B — Invalid request

1. Submit a request with an invalid contract.
2. Verify rejection.
3. Verify no provider attempt is created.
4. Verify no provider communication occurs.
5. Verify the expected normalized error.

### Scenario C — Unsupported capability

1. Select an adapter without streaming support.
2. Submit a request requiring streaming.
3. Verify rejection before provider invocation.
4. Verify the capability mismatch is recorded.

### Scenario D — Idempotent concurrent admission

1. Submit multiple identical requests concurrently with the same idempotency identity.
2. Verify that only one logical request is created.
3. Verify that only one provider invocation is dispatched.
4. Verify that all callers receive a consistent reference to the logical request.

### Scenario E — Idempotency conflict

1. Submit a valid request.
2. Reuse its idempotency identity with different semantic content.
3. Verify `LLM_IDEMPOTENCY_CONFLICT`.
4. Verify that the original request remains unchanged.
5. Verify that no additional provider invocation occurs.

### Scenario F — Technical retry

1. Submit a valid request.
2. Simulate a retryable provider connection failure.
3. Verify that the first attempt is recorded.
4. Verify that the request enters `RETRY_WAIT`.
5. Advance the controlled clock.
6. Verify that a new attempt is created.
7. Return a successful response.
8. Verify that the request completes and both attempts remain available.

### Scenario G — Non-retryable authentication failure

1. Submit a valid request.
2. Simulate provider authentication failure.
3. Verify that the request fails.
4. Verify that no technical retry is scheduled.
5. Verify that the public error does not expose credentials.

### Scenario H — Unknown provider outcome

1. Submit a valid request.
2. Simulate loss of communication after the provider may have processed it.
3. Verify that the request becomes `UNKNOWN`.
4. Verify that no blind retry occurs.
5. Attempt recovery.
6. Verify that the request remains unknown without authoritative evidence.
7. Verify that an explicit authorized recovery decision is required when applicable.

### Scenario I — Successful streaming

1. Submit a valid streaming request.
2. Return a sequence of content fragments.
3. Verify event ordering and sequence numbers.
4. Verify content reconstruction.
5. Verify exactly one terminal event.
6. Verify the final request outcome.

### Scenario J — Streaming backpressure

1. Start a streaming request.
2. Make the consumer slower than the provider.
3. Verify bounded buffering.
4. Verify that fragments are not silently discarded.
5. Exceed the configured backpressure threshold.
6. Verify controlled stream termination.
7. Verify that other streams remain unaffected.

### Scenario K — Partial stream failure

1. Start a streaming request.
2. Deliver several content fragments.
3. Simulate provider failure.
4. Verify that partial output is not presented as a completed response.
5. Verify that the stream terminates with the appropriate error.
6. Verify that no transparent retry concatenates a different generation.

### Scenario L — Cancellation before dispatch

1. Admit a request.
2. Keep it pending in the scheduler.
3. Cancel the request.
4. Verify that it is not dispatched.
5. Verify that no provider attempt exists.
6. Verify consistent cancellation state.

### Scenario M — Cancellation during execution

1. Start a provider request.
2. Submit a cancellation request.
3. Simulate confirmed remote cancellation.
4. Verify the normalized cancellation result.
5. Verify resource release after the applicable confirmation.

### Scenario N — Cancellation with uncertain remote outcome

1. Start a provider request.
2. Submit cancellation.
3. Simulate local connection closure without remote confirmation.
4. Verify that the service does not claim confirmed remote cancellation.
5. Verify that uncertainty is preserved.

### Scenario O — Provider instance replacement

1. Start requests using an active provider instance.
2. Initialize a replacement instance.
3. Activate the replacement.
4. Submit additional requests.
5. Verify that new requests use the replacement.
6. Verify that existing requests may complete on the original instance.
7. Verify that the original instance closes only when safe.

### Scenario P — Recovery after restart

1. Admit several requests.
2. Persist requests in different lifecycle states.
3. Simulate platform interruption.
4. Restart LLMService.
5. Recover the persisted state.
6. Verify that pending requests are handled according to policy.
7. Verify that running requests become `UNKNOWN` when their outcomes cannot be established.
8. Verify that completed results are not regenerated.
9. Verify that no duplicate attempts are created.

### Scenario Q — Event delivery failure

1. Complete a valid request.
2. Persist its result and corresponding Outbox event.
3. Simulate event delivery failure.
4. Verify that the completed result remains available.
5. Verify that the event remains eligible for delivery.
6. Verify that duplicate delivery does not create duplicate logical completion.

### Scenario R — Provider isolation

1. Configure two independent providers.
2. Start requests against both.
3. Simulate failure of one provider.
4. Verify that requests assigned to the other provider continue normally.
5. Verify independent instance and circuit state.
6. Verify that failure information is attributed to the correct provider.

### Scenario S — Security and tool-call boundary

1. Submit a request that produces a tool-call proposal.
2. Return a structured tool-call response.
3. Verify that LLMService normalizes and returns the proposal.
4. Verify that no tool is executed.
5. Verify that the proposal cannot modify authorization or execution limits.
6. Verify that the proposal is passed to the responsible platform component for subsequent validation and authorization.

### Scenario T — AgentManager integration

1. Start an AgentManager-controlled execution.
2. Have AgentRuntime submit a request through LLMService.
3. Verify trusted execution and agent identity association.
4. Verify that LLMService returns a normalized technical response.
5. Verify that AgentManager performs its own response interpretation and execution-flow decisions.
6. Verify that neither component duplicates the other's lifecycle records.
7. Verify that the agent cannot bypass AgentRuntime to contact a provider directly.

## 24. Test coverage and quality criteria

### 24.1 Functional coverage

Every public method must have tests for:

- Successful behavior.
- Invalid input.
- Missing resources.
- Dependency failure.
- Persistence failure.
- Concurrent invocation where applicable.
- Unknown outcomes where applicable.

### 24.2 Lifecycle coverage

Every supported request and attempt transition must have:

- A positive test where allowed.
- A negative test where prohibited.
- Persistence verification.
- Recovery verification where relevant.

### 24.3 Capability coverage

Every declared adapter capability must have:

- A positive test when supported.
- A rejection or unsupported-behavior test when not supported.
- Integration verification where applicable.

### 24.4 Reliability coverage

Tests must explicitly cover:

- Duplicate admission.
- Concurrent admission.
- Duplicate dispatch.
- Retry boundaries.
- Timeout boundaries.
- Cancellation races.
- Partial streaming failures.
- Persistence interruptions.
- Event delivery failures.
- Recovery after restart.
- Unknown outcomes.

### 24.5 Recommended coverage targets

| Test category | Target |
|---|---:|
| Public contract validation | 95% |
| Lifecycle transitions | 100% |
| Idempotency branches | 100% |
| Capability validation | 100% |
| Retry decision branches | 95% |
| Cancellation decision branches | 95% |
| Streaming lifecycle branches | 95% |
| Persistence and recovery branches | 90% |
| Error mapping | 95% |
| Security boundary tests | 100% |

Line coverage is supplementary. Critical invariants require explicit behavioral tests regardless of the measured line coverage.

### 24.6 Quality gates

The component must not be accepted if:

- Invalid requests can reach a provider.
- Duplicate logical requests can create unintended duplicate provider invocations.
- Idempotency conflicts can modify an existing request.
- Technical retries can overwrite attempt history.
- Unknown outcomes can be blindly retried.
- Unsupported capabilities can be silently simulated.
- Partial streams can be presented as completed responses.
- Stream fragments can be silently discarded.
- Local connection closure can be reported as confirmed remote cancellation.
- Provider responses can execute tools or change authorization.
- Provider failures can corrupt unrelated requests.
- Historical results can be modified.
- Request state and required Outbox event intent can become inconsistent.
- Recovery can create duplicate attempts or results.
- LLMService can bypass ModelSelector, Orchestrator or ToolManager responsibilities.
- Secrets can appear in logs, events or public errors.

## 25. Test execution strategy

### 25.1 Development cycle

During implementation:

1. Run public contract tests after changing contracts.
2. Run request validation tests after changing admission logic.
3. Run model and capability tests after changing compatibility checks.
4. Run scheduler and concurrency tests after changing scheduling.
5. Run idempotency tests after changing request identity or fingerprint logic.
6. Run retry tests after changing failure classification or retry policy.
7. Run streaming tests after changing event normalization or buffering.
8. Run cancellation tests after changing provider cancellation behavior.
9. Run persistence tests after changing repository behavior.
10. Run recovery tests after changing lifecycle or restart handling.
11. Run architectural boundary tests after changing component dependencies.
12. Run the complete suite before accepting a component change.

### 25.2 Continuous integration

The CI pipeline should execute:

1. Static type checking.
2. Linting and formatting.
3. Public contract tests.
4. Unit tests.
5. Provider adapter contract tests using fakes.
6. Component tests.
7. Persistence tests.
8. Idempotency and concurrency tests.
9. Retry and recovery tests.
10. Streaming and cancellation tests.
11. Security tests.
12. Architectural boundary tests.
13. System tests using controlled dependencies.

Real-provider integration tests should be a separate configurable pipeline stage.

### 25.3 Test environment

Use isolated temporary persistence and controlled provider implementations.

Tests must not require:

- Production credentials.
- Production request data.
- External paid APIs.
- Public network access.
- Persistent production provider configuration.

### 25.4 Test isolation

Each test must use independent request, attempt and correlation identifiers.

Tests must clean up temporary persistence, streams, provider instances and other allocated resources even when execution fails or is interrupted.

### 25.5 Failure injection

The implementation must provide controlled test seams for:

- Provider communication failures.
- Delayed responses.
- Cancellation races.
- Scheduler interruption.
- Persistence failures.
- Outbox failures.
- Process interruption.
- Recovery uncertainty.

Test-only controls must not become publicly accessible application capabilities.

## 26. Acceptance criteria

LLMService is considered ready for implementation acceptance when:

1. All public contract tests pass.
2. Request admission and validation are verified.
3. Model selection references and capabilities are validated correctly.
4. Provider instance resolution and replacement are verified.
5. Scheduler limits and concurrency rules are enforced.
6. Idempotency prevents duplicate logical requests and provider invocations.
7. Idempotency conflicts preserve the original request.
8. Technical retries preserve complete attempt history.
9. Unknown outcomes cannot trigger unsafe automatic retries.
10. Complete responses are normalized and validated.
11. Tool-call proposals remain unexecuted and unauthorized.
12. Streaming event ordering and terminal-state rules are verified.
13. Backpressure is bounded and does not silently discard content.
14. Partial streams cannot be misrepresented as completed responses.
15. Cancellation distinguishes local interruption from confirmed remote cancellation.
16. Persistence preserves request, attempt and result integrity.
17. Outbox event intent is consistent with committed state transitions.
18. Recovery does not create duplicate attempts or results.
19. Provider failures remain isolated.
20. Trusted execution context is preserved.
21. Secrets and sensitive data are not exposed through logs, events or public errors.
22. AgentManager integration preserves the boundary between technical LLM responses and agent execution decisions.
23. Architectural boundary tests pass.
24. All critical quality gates are satisfied.
25. The complete deterministic test suite passes in CI.
26. Required provider-specific integration tests pass for each adapter version being enabled.

## 27. Future testing considerations

The following areas may require additional tests as the platform evolves:

- Provider-specific performance and load benchmarks.
- Long-running streaming stability.
- Token accounting accuracy across providers.
- Advanced provider-side idempotency and reconciliation.
- Provider failover and configuration migration.
- Multiple simultaneous provider instances.
- Advanced fairness and scheduling policies.
- Extended fault-injection and chaos testing.
- Distributed deployment and multi-process coordination.

These areas must not be treated as implemented capabilities merely because they are included as future testing considerations.

## 28. Document history

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-20 | Initial test strategy for LLMService. |

---

**End of document**