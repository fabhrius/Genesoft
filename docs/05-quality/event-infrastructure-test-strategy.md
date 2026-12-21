# Event Infrastructure — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/event-infrastructure-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the test strategy for Event Infrastructure.

The objective is to verify that the infrastructure provides reliable event persistence, publication coordination, consumer delivery, idempotency and recovery while preserving the architectural boundaries established by the platform.

The test suite must demonstrate that:

1. Events are validated and persisted as immutable records.
2. Event Log records and Outbox intents participate in the producer's transaction.
3. EventPublisher never commits or rolls back a producer transaction.
4. Repeated event submissions do not create duplicate logical events.
5. Outbox publication and consumer processing remain separate lifecycles.
6. Delivery obligations are persisted independently for each logical consumer.
7. Repeated deliveries do not produce duplicate logical effects.
8. Concurrent processors cannot claim the same work incorrectly.
9. Aggregate ordering is preserved where required.
10. Retry policies distinguish transient failures from uncertain outcomes.
11. Recovery preserves identities and historical attempt information.
12. Unknown outcomes are never silently interpreted as success or failure.
13. Consumers cannot bypass Orchestrator authorization or authoritative services.
14. Event Infrastructure does not duplicate domain responsibilities.

### 1.1 Scope

The strategy covers:

- Event contract validation.
- EventPublisher.
- Event Log.
- Transactional Outbox.
- Event contract registry.
- Consumer registration and compatibility.
- EventProcessor.
- Event delivery records.
- Consumer idempotency.
- Publication and delivery attempts.
- Retry and backoff.
- Concurrency and ordering.
- Recovery and reconciliation.
- Diagnostic queries.
- SQLite persistence.
- Security and architectural boundaries.
- Integration with existing platform components.

### 1.2 Out of scope

The following responsibilities are tested primarily by their owning components:

- Domain event definitions and business rules.
- Project and task lifecycle.
- Approval lifecycle and human decisions.
- Artifact content and version management.
- Git operations and repository integrity.
- Workspace lifecycle and isolation.
- Workflow progression.
- Agent lifecycle and LLM execution.
- Central authorization and approval policies.
- Consumer-specific business effects.
- User interface behavior.

Event Infrastructure tests may use these components as controlled dependencies and verify their integration contracts, but must not reproduce their internal test suites.

---

## 2. Testing Objectives and Invariants

### 2.1 Event identity and immutability

Tests must demonstrate that:

- Every event has one unique `event_id`.
- Event type and version identify an exact registered contract.
- Persisted event content cannot be modified.
- Event metadata remains consistent after persistence.
- Reuse of an event identity with equivalent content is idempotent.
- Reuse of an event identity with incompatible content is rejected.
- Event Log records are not deleted or rewritten through public interfaces.

### 2.2 Transactional consistency

Tests must demonstrate that:

- Domain state, Event Log record and required Outbox intent are persisted consistently.
- EventPublisher participates in the supplied transaction.
- EventPublisher never commits the transaction.
- EventPublisher never creates an independent transaction.
- Rollback leaves no partially committed event or Outbox record.
- A failed mandatory event persistence prevents the producer operation from being reported as successful.
- An uncertain transaction outcome is reconciled using the original operation and event identities.

### 2.3 Publication lifecycle

Tests must demonstrate that:

- Every persisted event requiring publication has one Outbox record.
- Outbox state transitions follow the defined lifecycle.
- Publication attempts are recorded independently.
- `PUBLISHED` means delivery obligations have been persisted.
- Publication success does not imply consumer processing success.
- Expired claims do not prove that publication did not occur.

### 2.4 Consumer delivery

Tests must demonstrate that:

- Each logical consumer has independent delivery state.
- The pair `(event_id, consumer_id)` is unique.
- The compatible consumer set is resolved and persisted for each event.
- A consumer receives only event versions it supports.
- Duplicate delivery does not duplicate a confirmed logical effect.
- A processed delivery is not executed again.
- Consumer failures and uncertain outcomes remain distinguishable.

### 2.5 Reliability and recovery

Tests must demonstrate that:

- Transient failures can be retried within configured limits.
- Permanent failures are not retried automatically.
- Uncertain outcomes require reconciliation.
- Attempt history is preserved.
- Recovery does not generate new event or delivery identities.
- Recovery does not invent successful processing.
- Unresolved work remains visible and diagnosable.

### 2.6 Architectural boundaries

Tests must demonstrate that:

- Event Infrastructure does not execute business operations independently of consumers.
- Consumers do not receive authorization through event payloads.
- Event Infrastructure does not own domain state.
- Existing services use EventPublisher rather than implementing independent Outbox mechanisms.
- Public contracts do not expose SQLite connections, SQL statements or physical storage paths.

---

## 3. Testing Principles

1. **Contract-first:** Public contracts are tested independently of implementation details.
2. **Deterministic execution:** Tests must not depend on real-time delays, external brokers or nondeterministic consumer behavior.
3. **Explicit transaction ownership:** The producer owns the transaction boundary.
4. **Immutable history:** Persisted events and completed attempts are never silently rewritten.
5. **At-least-once delivery:** Tests must assume that a delivery can occur more than once.
6. **Idempotency:** Duplicate event submissions and deliveries must not duplicate logical effects.
7. **Uncertainty preservation:** Unknown outcomes remain explicit until reconciled.
8. **Concurrency safety:** Claims and state transitions must be protected by persisted concurrency controls.
9. **Failure injection:** Every persistence and processing boundary must support controlled failure simulation.
10. **Responsibility isolation:** Tests must verify that each component delegates business rules to its owner.
11. **No unsafe retries:** Potentially duplicated external effects must be reconciled before retry.
12. **Observable behavior:** Event, operation, correlation and causation identities must remain traceable.
13. **No timing assumptions:** Retry scheduling and lease expiration must use an injected clock.
14. **Real persistence verification:** Transaction and concurrency guarantees must be tested against actual SQLite persistence, not only fakes.

---

## 4. Test Levels and Organization

### 4.1 Test levels

| Level | Objective |
|---|---|
| Contract | Verify public data structures, enums, method signatures and invariants. |
| Unit | Verify validation, state transitions, retry decisions and event-processing logic. |
| Component | Verify interactions among Event Infrastructure internal components. |
| Persistence | Verify SQLite constraints, transaction participation and repository behavior. |
| Concurrency | Verify claims, leases, duplicate submissions and simultaneous transitions. |
| Recovery | Verify interrupted publication, delivery and uncertain outcomes. |
| Integration | Verify producer and consumer interactions with platform services. |
| Security | Verify producer registration, consumer compatibility and authorization boundaries. |
| Architecture | Verify dependency direction and responsibility ownership. |
| System | Verify complete producer-to-consumer event workflows. |

### 4.2 Test doubles

Unit and component tests should use controlled implementations of:

- `FakeEventLogRepository`.
- `FakeOutboxRepository`.
- `FakeEventDeliveryRepository`.
- `FakeEventAttemptRepository`.
- `FakeEventContractRegistry`.
- `FakeEventConsumerRegistry`.
- `FakeEventConsumer`.
- `FakeEventPublisher`.
- `FakeTransactionContext`.
- `FakeEventRetryPolicy`.
- `FakeEventRecoveryService`.
- `FakeClock`.
- `FakeIdentifierProvider`.

Test doubles must support:

- Successful operations.
- Validation rejection.
- Duplicate event identities.
- Incompatible duplicate identities.
- Missing event contracts.
- Unsupported event versions.
- Transaction commit and rollback.
- Persistence failures.
- Commit outcome uncertainty.
- Claim conflicts.
- Expired leases.
- Duplicate deliveries.
- Consumer exceptions.
- Consumer-reported `UNKNOWN`.
- Retry scheduling.
- Permanent failure.
- Interrupted processing.
- Recovery and reconciliation.

Fakes must preserve the semantics of the corresponding public contracts.

A fake must not silently convert `UNKNOWN` into `FAILED`, or `FAILED` into `UNKNOWN`.

### 4.3 Test fixtures

Use deterministic event identities and timestamps.

The canonical fixture set should include:

| Fixture | Description |
|---|---|
| EVT-001 | Valid event with one compatible consumer. |
| EVT-002 | Valid event with multiple compatible consumers. |
| EVT-003 | Valid event with no compatible consumer. |
| EVT-004 | Event with an unsupported event version. |
| EVT-005 | Event with an invalid payload. |
| EVT-006 | Event with an unknown producer. |
| EVT-007 | Event with an invalid aggregate reference. |
| EVT-008 | Event with an existing equivalent identity. |
| EVT-009 | Event with an existing incompatible identity. |
| EVT-010 | Event with a correlation and causation chain. |
| EVT-011 | Event belonging to an aggregate with a previous unresolved event. |
| EVT-012 | Event whose publication outcome is UNKNOWN. |
| EVT-013 | Event whose consumer processing outcome is UNKNOWN. |
| EVT-014 | Event with a deprecated but supported contract version. |

Consumer fixtures should include:

- A consumer supporting the exact event version.
- A consumer supporting a different version only.
- A disabled consumer.
- An unregistered consumer.
- A consumer that succeeds.
- A consumer that fails transiently.
- A consumer that fails permanently.
- A consumer that reports an uncertain outcome.
- A consumer with an idempotent external operation.
- A consumer with an independently recoverable operation.

### 4.4 Isolation

Every test must use independent persistence.

SQLite tests must use temporary databases.

Tests involving filesystem or external service effects must use controlled test implementations.

Tests must not depend on real user accounts, production events or real external services.

---

## 5. Contract Tests

### 5.1 Enumerations

Verify all declared values and semantics of:

- `EventProducerType`.
- `EventTypeVersionStatus`.
- `EventPersistenceStatus`.
- `OutboxStatus`.
- `EventDeliveryStatus`.
- `EventAttemptStatus`.
- `EventFailureCategory`.
- `EventRetryDisposition`.

Verify that:

- Every documented value exists.
- Unsupported values are rejected.
- `UNKNOWN` is distinct from `FAILED`.
- Publication states are not confused with delivery states.
- Attempt states are not confused with logical operation states.
- Terminal or intervention-required states cannot be silently reset.

### 5.2 EventAggregateReference

Verify:

- Non-empty `aggregate_type`.
- Non-empty `aggregate_id`.
- Positive `aggregate_sequence`, when present.
- Explicit absence of aggregate information.
- Rejection of invalid sequence values.
- No aggregate identity inferred from event payload content.

### 5.3 EventRecord

Verify:

- Required event identity.
- Non-empty event type and version.
- Valid producer identity and category.
- Valid aggregate reference.
- Timezone-aware timestamps.
- Required correlation identity.
- Optional causation and operation identities.
- Payload contract compatibility.
- Deep immutability of persisted payload data.
- No publication or delivery state embedded in the event.
- No secret or prohibited sensitive data in the persisted representation.

Verify that `recorded_at` is assigned by infrastructure and is not accepted as authoritative producer input.

### 5.4 EventDraft

Verify:

- Required producer-supplied fields.
- Valid event identity.
- Valid occurrence timestamp.
- Required correlation identity.
- Valid payload.
- No Outbox or consumer status fields.
- Stable event identity across repeated submissions.

Verify that the infrastructure does not silently replace a producer's event identity.

### 5.5 EventContractDescriptor

Verify:

- Exact event type and version.
- Valid producer identity.
- Valid status.
- Non-empty schema reference.
- Rejection of duplicate or contradictory registrations.
- Correct treatment of deprecated versions.
- Unsupported versions are not dispatched to incompatible consumers.

### 5.6 TransactionContext

Verify:

- A valid transaction identity.
- Active and inactive lifecycle states.
- Rejection of event persistence using an inactive transaction.
- No exposure of SQLite-specific implementation details.
- No independent transaction creation by EventPublisher.

### 5.7 EventPublicationResult

Verify:

- `RECORDED` requires an event reference.
- `ALREADY_RECORDED` requires an event reference.
- `REJECTED` does not claim successful persistence.
- `FAILED` represents a confirmed failure.
- `UNKNOWN` preserves the submitted event identity.
- No result claims transaction commit or consumer completion.

### 5.8 EventLogQuery and EventLogQueryResult

Verify:

- Valid optional filters.
- AND semantics for combined filters.
- Valid timezone-aware date ranges.
- Rejection of inverted date ranges.
- Positive bounded page size.
- Opaque cursor handling.
- Stable pagination.
- Consistency between `has_more` and `next_cursor`.
- No unrestricted database query access.

### 5.9 Outbox contracts

Verify:

- `OutboxRecord` state consistency.
- Non-negative attempt count.
- Valid claim metadata.
- Valid retry timestamp.
- Exactly one Outbox identity per event.
- `OutboxAttempt` identity and attempt numbering.
- Historical attempt immutability.
- `OutboxClaimRequest` validation.
- `OutboxClaimResult` contains only successfully claimed records.
- `OutboxPublicationResult` preserves event identity.

### 5.10 Consumer contracts

Verify:

- Stable `consumer_id`.
- Explicit consumer version.
- Explicit supported event contracts.
- No duplicate supported event type/version declarations.
- Disabled consumer behavior.
- `ConsumerProcessingContext` identity consistency.
- Valid `ConsumerProcessingOutcome`.
- Positive bounded retry delay.
- No handler-reported infrastructure claim states.

### 5.11 Delivery contracts

Verify:

- `EventDeliveryRecord` identity.
- Unique `(event_id, consumer_id)` pair.
- Consistent status and claim metadata.
- Valid completion timestamp.
- `UNKNOWN` does not imply successful completion.
- Attempt count is non-negative.
- Historical delivery attempts are immutable.
- Claim request validation.
- No duplicate logical delivery records.

### 5.12 EventProcessor and recovery contracts

Verify:

- Valid batch sizes.
- Required processor identity.
- Timezone-aware processing time.
- Non-negative run counters.
- Correct processing summary counts.
- Recovery query validation.
- Recovery result pagination.
- Recovery items preserve publication and consumer identities.
- Diagnostic queries do not expose sensitive event payloads.

---

## 6. EventPublisher Tests

### 6.1 Successful event persistence

Verify that EventPublisher:

1. Receives a valid EventDraft.
2. Receives an active TransactionContext.
3. Validates the producer and event contract.
4. Validates the payload.
5. Creates an immutable EventRecord.
6. Persists the EventRecord.
7. Persists the corresponding Outbox intent.
8. Returns `RECORDED` with the correct EventReference.
9. Does not commit the transaction.

Verify that the EventRecord and Outbox record are associated with the same event identity.

### 6.2 Producer validation

Test:

- Unknown producer.
- Producer not permitted to publish the event type.
- Unknown event type.
- Unsupported event version.
- Deprecated event version under allowed and prohibited production policies.
- Invalid payload.
- Missing required metadata.
- Invalid aggregate sequence.
- Invalid timestamp.
- Missing correlation identity.

Every invalid request must be rejected without partial persistence.

### 6.3 Duplicate event submission

Test:

1. Submit a new event.
2. Submit the same event identity and equivalent content.
3. Verify `ALREADY_RECORDED`.
4. Verify only one EventRecord exists.
5. Verify only one Outbox record exists.
6. Verify no duplicate publication intent is created.

Also test reuse of the same identity with:

- Different event type.
- Different event version.
- Different producer.
- Different aggregate.
- Different correlation identity.
- Different payload.
- Different causation identity.

Incompatible reuse must be rejected.

Canonical comparison must be deterministic and independent of mapping insertion order.

### 6.4 Transaction ownership

Verify that:

- EventPublisher uses the supplied transaction.
- EventPublisher does not create another transaction.
- EventPublisher does not commit.
- EventPublisher does not roll back.
- A producer rollback removes both the event and Outbox intent.
- A successful producer commit preserves both.
- An inactive transaction is rejected.
- A transaction from an incompatible persistence context is rejected.

### 6.5 Persistence failures

Inject failures at:

- Event record insertion.
- Outbox insertion.
- Transaction validation.
- Serialization.
- Payload validation.
- Repository access.

Verify that no partial event publication intent becomes visible after rollback.

Verify that confirmed failures and uncertain persistence outcomes are reported differently.

### 6.6 Uncertain persistence outcome

Simulate:

1. Event and Outbox records are persisted.
2. The transaction commit response is lost.
3. The producer receives an uncertain outcome.
4. The producer retries with the original event identity.
5. The infrastructure reconciles whether the original records exist.

Verify that:

- No new event identity is generated.
- No duplicate Outbox record is created.
- Equivalent persisted content resolves as `ALREADY_RECORDED`.
- Incompatible content is rejected.
- The producer does not assume commit or rollback without evidence.

---

## 7. Event Log Tests

### 7.1 Event retrieval

Verify:

- Retrieval by exact event identity.
- Existing event.
- Missing event.
- Correct immutable envelope.
- Correct timestamps.
- Correct aggregate reference.
- Correct correlation and causation metadata.
- No mutable internal persistence objects exposed.

### 7.2 Event queries

Verify every supported filter independently and in combination:

- Event type.
- Producer.
- Aggregate type.
- Aggregate identity.
- Correlation identity.
- Operation identity.
- Occurrence time range.

Verify:

- AND semantics.
- Stable ordering.
- Stable cursor pagination.
- No duplicate or missing events across pages.
- Correct behavior when new events are recorded between page requests according to the documented pagination contract.
- Bounded page sizes.

### 7.3 Immutability

Verify that:

- Event records cannot be updated through public EventLog methods.
- Event payloads cannot be mutated through returned snapshots.
- Event history remains available after publication.
- Publication and delivery status changes do not modify the event envelope.

### 7.4 Persistence restart

Persist events, restart the infrastructure and verify:

- Events remain retrievable.
- Identities remain unchanged.
- Ordering metadata remains intact.
- Query behavior remains consistent.
- Event contents remain identical.

---

## 8. Transactional Outbox Tests

### 8.1 Outbox creation

Verify:

- One Outbox record per event.
- Initial status is `PENDING`.
- Initial attempt count is zero.
- No delivery record is created prematurely.
- Event and Outbox record are committed consistently.
- Producer rollback removes both.

### 8.2 State transitions

Test all documented transitions:

| Current status | Expected next status |
|---|---|
| PENDING | CLAIMED |
| CLAIMED | PUBLISHED |
| CLAIMED | RETRY_WAIT |
| CLAIMED | UNKNOWN |
| CLAIMED | FAILED |
| RETRY_WAIT | CLAIMED |
| UNKNOWN | CLAIMED, PUBLISHED, RETRY_WAIT or FAILED |
| FAILED | CLAIMED only through explicit recovery |

Verify:

- Invalid transitions are rejected.
- Stale transitions do not overwrite newer state.
- Concurrent transitions cannot both succeed.
- Every state change is persisted.
- Historical attempts remain intact.

### 8.3 Claim behavior

Test:

- Claim pending records.
- Claim multiple records within batch size.
- Reject invalid batch size.
- Reject invalid lease duration.
- Claim only eligible records.
- Prevent duplicate active claims.
- Prevent a processor from claiming another processor's valid lease.
- Reclaim expired claims only through the defined recovery policy.
- Preserve processor identity and claim timestamps.

### 8.4 Publication attempts

Verify:

- Attempt identity is unique.
- Attempt numbering is sequential for the relevant event.
- Started attempts are recorded.
- Successful attempts become `SUCCEEDED`.
- Confirmed failures become `FAILED`.
- Uncertain outcomes become `UNKNOWN`.
- Historical attempts are not rewritten.
- A new attempt does not erase previous failure information.

### 8.5 Publication outcome

Verify that:

- Publication becomes `PUBLISHED` only after delivery obligations are durably established.
- Outbox publication status is independent of consumer delivery status.
- A successful publication can coexist with pending consumer deliveries.
- A failed consumer does not revert a published Outbox record.
- A publication uncertainty is not treated as confirmed failure.
- Duplicate publication does not create duplicate delivery obligations.

### 8.6 No compatible consumer

Verify the MVP policy when an event has no compatible registered consumer:

- The event remains persisted.
- The Outbox record does not disappear.
- The no-compatible-consumer condition is visible.
- The event is not silently discarded.
- Registration of a compatible consumer does not create duplicate event records.
- Explicit recovery or re-evaluation can establish the required delivery obligations.

---

## 9. Consumer Registry Tests

### 9.1 Registration

Verify:

- Successful registration.
- Registration of multiple consumers.
- Duplicate consumer identity.
- Duplicate event type/version declarations.
- Invalid event contract references.
- Missing handler implementation.
- Unsupported event versions.
- Consumer enable and disable behavior.

### 9.2 Compatibility resolution

Test combinations of:

- Exact event type and version.
- Same event type with another version.
- Deprecated event version.
- Unsupported event version.
- Disabled consumer.
- Unregistered consumer.
- Multiple compatible consumers.

Verify that only explicitly compatible and enabled consumers are selected.

### 9.3 Registration changes

Verify:

- A consumer registered after an event has already established its delivery obligations does not silently receive a new obligation for that historical event.
- Disabling a consumer does not erase existing delivery history.
- A deployment update that preserves logical consumer identity does not create a second logical consumer.
- A changed logical processing responsibility requires a distinct consumer identity.
- Explicit administrative changes to delivery obligations are traceable.

### 9.4 Registry consistency

Verify that incompatible registrations are rejected deterministically.

Verify that concurrent registration and consumer resolution cannot produce an inconsistent consumer set for a single event.

---

## 10. Event Delivery and Consumer Idempotency Tests

### 10.1 Delivery creation

Verify:

- One delivery record per `(event_id, consumer_id)`.
- Correct consumer version.
- Initial status `PENDING`.
- Independent delivery records for multiple consumers.
- No delivery for incompatible consumers.
- No delivery for disabled consumers under the applicable registration policy.
- Persisted consumer set remains stable across retries and recovery.

### 10.2 Successful processing

Verify that EventProcessor:

1. Claims a pending delivery.
2. Validates consumer registration.
3. Validates event-version compatibility.
4. Loads the immutable event.
5. Builds the processing context.
6. Invokes the correct handler.
7. Receives a valid outcome.
8. Persists the attempt result.
9. Marks the delivery `PROCESSED`.
10. Records completion time.

Verify that a processed delivery is not invoked again.

### 10.3 Duplicate delivery

Simulate repeated delivery of the same event to the same consumer.

Verify:

- The same delivery identity is used.
- The same logical processing identity is used.
- A confirmed `PROCESSED` delivery is not executed again.
- A duplicate claim cannot create another logical delivery.
- The consumer's idempotency mechanism prevents duplicate business effects if repeated invocation occurs after an uncertain outcome.

### 10.4 Independent consumers

For one event with multiple compatible consumers, verify:

- Each consumer has an independent delivery record.
- Each consumer has independent attempt history.
- One consumer's failure does not change another consumer's successful result.
- One consumer's retry does not reset another consumer.
- One consumer's `UNKNOWN` does not imply another consumer's uncertainty.
- The event remains immutable throughout processing.

### 10.5 Consumer-reported outcomes

Test every supported outcome:

- `PROCESSED`.
- `RETRY_WAIT`.
- `FAILED`.
- `UNKNOWN`.

Verify:

- `PROCESSED` is recorded only after confirmed logical completion.
- `RETRY_WAIT` schedules a valid retry.
- `FAILED` represents a confirmed permanent failure.
- `UNKNOWN` preserves uncertainty.
- Invalid outcomes are rejected.
- Retry delay is validated.
- Handler exceptions are translated without inventing a confirmed outcome.

### 10.6 Consumer exceptions

Simulate:

- Exception before any effect.
- Exception after a confirmed local effect.
- Exception after an external request was sent.
- Timeout while an external operation may still be running.
- Exception while persisting the consumer result.

Verify that the infrastructure does not assume all exceptions mean no effect occurred.

Where the outcome cannot be established, the delivery must remain `UNKNOWN` or enter reconciliation.

### 10.7 Consumer effect consistency

Test two categories:

**Transactional consumer effect**

- Consumer effect and completion record share a transaction.
- Both commit.
- Both roll back.
- Failure during completion persistence does not leave a falsely completed delivery.

**External consumer effect**

- External operation succeeds but acknowledgement is lost.
- External operation fails before execution.
- External operation outcome is unknown.
- Consumer recovery queries the authoritative service.
- Repeated invocation uses the original operation identity or idempotency key.

Verify that Event Infrastructure does not claim to provide atomicity over an external effect.

---

## 11. EventProcessor Tests

### 11.1 Processing cycle

Verify that `process_pending`:

- Validates its request.
- Uses bounded publication and delivery batches.
- Processes only eligible work.
- Records the correct counters.
- Does not run indefinitely.
- Does not process unregistered consumers.
- Does not exceed configured concurrency limits.
- Preserves correlation and operation identities.

### 11.2 Publication phase

Verify the sequence:

1. Claim Outbox record.
2. Load EventRecord.
3. Resolve compatible consumers.
4. Persist delivery obligations.
5. Confirm Outbox publication.
6. Preserve publication attempt history.

Inject failure between every step.

Verify that retries and recovery do not duplicate delivery obligations.

### 11.3 Delivery phase

Verify the sequence:

1. Claim delivery.
2. Validate consumer compatibility.
3. Load event.
4. Invoke consumer.
5. Record attempt outcome.
6. Update delivery status.

Inject failure between every step.

Verify that a partially completed sequence cannot be interpreted as successful processing.

### 11.4 Processing summaries

Verify:

- Correct Outbox status.
- Correct delivery list.
- Correct counts for pending, processing, processed, unknown and failed.
- No double counting.
- No inference of global completion from publication status.
- Consistent results after process restart.

---

## 12. Retry and Backoff Tests

### 12.1 Retry policy

Verify that retry decisions are deterministic for:

- Transient infrastructure failure.
- Permanent infrastructure failure.
- Consumer failure.
- Validation failure.
- Contract incompatibility.
- Concurrency conflict.
- Timeout.
- Unknown outcome.
- Retry limit reached.

### 12.2 Backoff

Using a fake clock, verify:

- Correct next-attempt timestamp.
- Increasing delay according to configured policy.
- Maximum delay.
- Maximum attempt count.
- No retry before scheduled time.
- Retry eligibility at the scheduled time.
- No dependence on actual sleeping or wall-clock timing.

### 12.3 Retry eligibility

Verify:

- Transient confirmed failures may be retried.
- Permanent failures are not retried automatically.
- Validation errors are not retried without a relevant correction.
- Unsupported contracts are not retried blindly.
- Unknown outcomes require reconciliation.
- Retry limit exhaustion becomes visible and diagnosable.

### 12.4 Publication retry versus delivery retry

Verify that:

- Publication retry affects Outbox state only.
- Consumer retry affects the corresponding delivery only.
- A delivery retry does not republish the event.
- A publication retry does not reset already processed consumers.
- Retry counters and attempt histories remain independent.

---

## 13. Concurrency and Ordering Tests

### 13.1 Concurrent event submission

Simulate simultaneous submissions with:

- Different event identities.
- Equivalent event identities.
- Same event identity with incompatible content.

Verify:

- One logical event per identity.
- No duplicate Outbox record.
- Incompatible reuse is rejected.
- Transaction consistency is preserved.
- Results are deterministic.

### 13.2 Concurrent Outbox claims

Run multiple processors against the same SQLite database.

Verify:

- A valid claim belongs to only one processor.
- Batch limits are respected.
- Concurrent claims do not return duplicate active ownership.
- Claim expiration is persisted.
- Stale processors cannot overwrite a newer claim.
- Database locking or transaction conflicts are handled safely.

### 13.3 Concurrent delivery claims

Run multiple processors against the same pending delivery set.

Verify:

- A delivery cannot have two valid simultaneous owners.
- A processed delivery cannot be reclaimed.
- Expired claims enter the correct recovery path.
- A stale processor cannot overwrite a newer delivery state.

### 13.4 Concurrent state transitions

Simulate competing attempts to:

- Mark an Outbox record published.
- Schedule a publication retry.
- Mark an Outbox record unknown.
- Mark a delivery processed.
- Schedule a delivery retry.
- Mark a delivery failed.

Verify that conditional transitions prevent contradictory results.

### 13.5 Aggregate ordering

Create several events for the same aggregate and consumer.

Verify:

- Aggregate sequence is respected.
- A later event is not processed while an earlier event remains unresolved when ordering is required.
- A failed earlier event blocks subsequent events according to the defined policy.
- Different aggregates can be processed concurrently.
- No global ordering is imposed.

### 13.6 Sequence validation

Verify:

- Positive aggregate sequences.
- Duplicate sequence detection.
- Invalid sequence progression.
- Concurrent sequence allocation behavior.
- Reconciliation after a transaction failure during sequence allocation.

The producing component owns aggregate sequence allocation. Event Infrastructure verifies the applicable contract and does not independently invent domain sequence values.

---

## 14. Recovery Tests

### 14.1 Outbox recovery

Simulate process termination:

- Before claim.
- After claim.
- During publication.
- After delivery records are created.
- Before Outbox status is updated.
- After publication succeeds but before confirmation is recorded.

Verify:

- Expired claims are detected.
- Publication uncertainty is preserved.
- Existing delivery obligations are reused.
- No duplicate logical publication is created.
- Attempt history remains intact.
- Recovery does not assume publication failed merely because acknowledgement was lost.

### 14.2 Delivery recovery

Simulate process termination:

- Before claim.
- After claim.
- Before consumer invocation.
- During consumer execution.
- After consumer effect but before acknowledgement.
- After acknowledgement but before delivery status persistence.

Verify:

- Confirmed completed deliveries remain completed.
- Expired processing claims are reconciled.
- Potentially completed external effects remain `UNKNOWN` until established.
- No blind retry duplicates a non-idempotent effect.
- Consumer recovery contracts are invoked where required.

### 14.3 Recovery idempotency

Repeat recovery operations with the same identities.

Verify:

- No duplicate event.
- No duplicate Outbox record.
- No duplicate delivery.
- No duplicate attempt identity.
- No duplicate logical consumer effect.
- Previously confirmed outcomes remain unchanged.

### 14.4 Recovery pagination

Verify:

- Stable bounded recovery queries.
- Correct filtering by event and consumer.
- Correct inclusion of expired claims.
- Correct inclusion of unknown outcomes.
- No missing or duplicate recovery candidates across pages.

### 14.5 Manual intervention

Verify that manual recovery actions:

- Identify the exact event.
- Identify the consumer when applicable.
- Record the requested action.
- Record the authorized actor.
- Record the reason.
- Preserve previous attempts.
- Do not silently reset history.
- Require the appropriate authorization path.

Event Infrastructure must not independently authorize administrative recovery.

---

## 15. Diagnostic Tests

Verify that diagnostic queries can identify:

- Pending publication.
- Claimed publication.
- Retry waiting.
- Unknown publication outcome.
- Failed publication.
- Pending consumer delivery.
- Processing delivery.
- Processed delivery.
- Unknown consumer outcome.
- Failed consumer delivery.
- Expired claims.
- Retry exhaustion.
- Missing compatible consumers.

Verify:

- Correct filtering.
- Stable pagination.
- Correct attempt counts.
- Correct last error codes.
- Correct timestamps.
- Correct intervention indicators.
- No sensitive payload exposure.
- No direct database or filesystem details.

Diagnostics must not modify operational state.

---

## 16. Persistence and SQLite Integration Tests

### 16.1 Repository persistence

Verify actual persistence for:

- Event records.
- Outbox records.
- Publication attempts.
- Delivery records.
- Delivery attempts.
- Consumer registration metadata, where persisted.
- Recovery and intervention history.

Verify uniqueness constraints and foreign-key relationships where applicable.

### 16.2 Transaction integration

Use a real SQLite transaction context.

Verify:

1. Domain state, event and Outbox intent commit together.
2. Rollback removes all changes.
3. EventPublisher does not commit independently.
4. EventPublisher does not create a separate connection or transaction that escapes rollback.
5. Multiple repository operations participate in the same transaction.
6. Incompatible transaction contexts are rejected.
7. Transaction failures preserve explicit uncertainty where the outcome cannot be established.

### 16.3 Publication transaction

Verify that:

- Delivery obligations and Outbox publication status are committed consistently.
- A rollback does not leave a published Outbox record without its required delivery records.
- Repeated publication processing does not duplicate delivery records.
- Concurrent publication transactions cannot establish contradictory delivery sets.

### 16.4 Persistence restart

After closing and reopening the database, verify:

- Event records remain available.
- Outbox states remain correct.
- Delivery states remain correct.
- Claim ownership and expiration are recoverable.
- Attempt history remains intact.
- Recovery candidates are correctly identified.
- No in-memory state is required to reconstruct persisted processing status.

### 16.5 Database failure injection

Simulate:

- Database unavailable.
- Write failure.
- Transaction rollback.
- Lock contention.
- Constraint violation.
- Disk-full or equivalent write failure.
- Interrupted process during commit.
- Uncertain commit response.

Verify controlled errors and correct uncertainty handling.

### 16.6 Query performance and indexes

Verify that bounded queries remain practical for expected MVP volumes.

Test indexes supporting:

- Event identity.
- Event type and version.
- Aggregate identity and sequence.
- Correlation identity.
- Operation identity.
- Outbox status and next-attempt time.
- Delivery status and next-attempt time.
- Consumer identity.
- Claim expiration.

Performance tests must use representative datasets and must not impose premature distributed-scaling requirements.

---

## 17. Security Tests

### 17.1 Producer registration

Verify:

- Registered producers can publish only permitted event types.
- Unknown producers are rejected.
- Producers cannot impersonate other components.
- Event payload fields cannot override producer identity.
- Producer registration does not grant business authorization.

### 17.2 Consumer registration

Verify:

- Only registered consumers receive delivery work.
- Disabled consumers do not receive new processing claims.
- Incompatible consumers are rejected.
- Consumer identity cannot be forged through event payload data.
- Consumer registration changes do not erase delivery history.

### 17.3 Authorization boundaries

Use a controlled consumer that attempts to perform an operation requiring Orchestrator authorization.

Verify that:

- Event delivery does not grant permission.
- The consumer must use the established authorized operation path.
- Human approval requirements remain enforced.
- Emergency Stop remains effective.
- Event payload instructions cannot bypass domain validation.

### 17.4 Payload security

Verify:

- Payload schema validation.
- Rejection of prohibited sensitive data according to the event contract policy.
- No secrets in error messages or diagnostic records.
- No arbitrary code execution from payload content.
- Safe serialization and deserialization.
- Bounded payload size according to configured platform limits.

### 17.5 Diagnostic access

Verify that diagnostic interfaces expose only authorized operational information.

They must not expose:

- Credentials.
- Secrets.
- Raw database details.
- Unrestricted personal data.
- Internal stack traces.
- Sensitive event payloads by default.

---

## 18. Integration Tests with Platform Components

### 18.1 ApprovalService

Verify that ApprovalService:

- Persists approval state and event intent consistently.
- Uses the common EventPublisher.
- Preserves approval and event identities.
- Does not create a private Outbox mechanism.
- Does not report a successful mandatory state transition when event persistence fails.

Event delivery and consumer processing remain the responsibility of Event Infrastructure.

### 18.2 ArtifactRepository

Verify that ArtifactRepository:

- Persists artifact state and event intent consistently.
- Publishes exact artifact identity and version references.
- Does not include unnecessary artifact content in event payloads.
- Uses the common EventPublisher.
- Does not duplicate Event Log or Outbox functionality.

### 18.3 GitService

Verify that GitService:

- Publishes events only after reconciling the Git operation outcome.
- Preserves Git operation and event identities.
- Does not publish confirmed success for an unresolved Git mutation.
- Does not rely on Event Infrastructure to retry Git mutations.
- Uses the common EventPublisher.

### 18.4 WorkflowCoordinator

Verify that WorkflowCoordinator:

- Receives only explicitly registered compatible events.
- Uses event delivery as a trigger for reevaluation.
- Queries authoritative services for current state.
- Does not treat event payloads as authorization.
- Does not create duplicate logical coordination actions after repeated delivery.
- Preserves correlation and causation identities.

### 18.5 Additional producers and consumers

For every new producer or consumer, integration tests must verify:

- Event contract registration.
- Producer and consumer identity.
- Version compatibility.
- Event payload validation.
- Idempotency behavior.
- Error and uncertainty propagation.
- Authorization boundaries.
- Recovery behavior.

A new component must not introduce an independent Event Log, Outbox or consumer-tracking implementation.

---

## 19. Architectural Tests

Verify that:

- Application services depend on `EventPublisher`, not infrastructure repositories.
- Consumers depend on their required application-service contracts.
- Event Infrastructure does not depend on domain-specific services.
- Event Infrastructure does not own domain state transitions.
- Public interfaces do not expose SQLite types.
- Public interfaces do not expose physical database paths.
- EventProcessor does not contain consumer business rules.
- EventPublisher does not commit producer transactions.
- Event Log does not expose event mutation.
- Consumer processing cannot bypass Orchestrator.
- No component duplicates Outbox or delivery tracking.
- Event publication and delivery status remain independent.

Architecture tests should inspect imports, dependency graphs and public interfaces where practical.

---

## 20. End-to-End System Scenarios

The system test suite must include at least the following complete scenarios.

### Scenario A — Successful producer and consumer

1. A producer changes domain state.
2. The producer records an event through EventPublisher.
3. Domain state, Event Log and Outbox intent commit together.
4. EventProcessor claims the Outbox record.
5. Compatible consumer delivery is persisted.
6. Outbox becomes `PUBLISHED`.
7. EventProcessor claims the delivery.
8. Consumer processes the event.
9. Delivery becomes `PROCESSED`.
10. Diagnostic queries show consistent final state.

### Scenario B — Producer transaction rollback

1. Producer changes domain state.
2. EventPublisher records the event and Outbox intent.
3. Producer transaction rolls back.
4. Verify no successful domain change, EventRecord or Outbox record remains visible.

### Scenario C — Duplicate producer request

1. Producer submits an event.
2. Persistence succeeds.
3. Producer does not receive confirmation.
4. Producer retries with the same event identity.
5. Infrastructure resolves the duplicate.
6. Verify one EventRecord and one Outbox record.

### Scenario D — Multiple independent consumers

1. One event is published.
2. Two compatible consumers are registered.
3. Two delivery records are created.
4. First consumer succeeds.
5. Second consumer fails transiently.
6. First delivery remains `PROCESSED`.
7. Second delivery enters `RETRY_WAIT`.
8. Second consumer retries and succeeds.
9. Both histories remain independent.

### Scenario E — Publication uncertainty

1. Outbox record is claimed.
2. Delivery obligations are persisted.
3. Publication confirmation is interrupted.
4. Processor restarts.
5. Recovery examines persisted state.
6. Delivery obligations are not duplicated.
7. Outbox reaches a reconciled state without inventing success.

### Scenario F — Consumer effect uncertainty

1. Consumer invokes an external operation.
2. External operation may succeed.
3. Consumer acknowledgement is lost.
4. Delivery becomes `UNKNOWN`.
5. Recovery queries the authoritative service.
6. Consumer determines the actual operation outcome.
7. Delivery is reconciled without duplicating the external effect.

### Scenario G — Aggregate ordering

1. Several events are recorded for one aggregate.
2. First event becomes unresolved.
3. A later event becomes available.
4. Verify later processing respects the aggregate ordering requirement.
5. An unrelated aggregate can still progress.

### Scenario H — No compatible consumer

1. An event is published without a compatible consumer.
2. Event and Outbox records remain persisted.
3. The condition becomes visible in diagnostics.
4. A compatible consumer is registered.
5. Explicit re-evaluation establishes delivery obligations.
6. Verify no duplicate event or delivery records.

### Scenario I — Concurrent processors

1. Multiple processors start against the same database.
2. Several Outbox and delivery records are eligible.
3. Processors claim work concurrently.
4. Verify exclusive valid claims.
5. Verify no duplicate logical delivery.
6. Verify all persisted states remain consistent after completion.

### Scenario J — Recovery after process restart

1. Several publication and delivery operations are in progress.
2. The process terminates unexpectedly.
3. Infrastructure restarts.
4. Recovery identifies incomplete operations.
5. Confirmed outcomes remain confirmed.
6. Uncertain outcomes remain uncertain until reconciled.
7. No historical event or attempt is rewritten.

---

## 21. Failure Injection Matrix

The following matrix establishes the minimum failure-injection coverage.

| Failure point | Expected behavior |
|---|---|
| Event validation | Reject without persistence. |
| Event Log insertion | Roll back producer transaction. |
| Outbox insertion | Roll back producer transaction. |
| Producer transaction commit | Preserve or reconcile uncertainty. |
| Outbox claim | Do not process without a valid claim. |
| Consumer resolution | Preserve event and expose failure. |
| Delivery record creation | Do not mark publication complete prematurely. |
| Outbox status update | Reconcile without duplicate delivery obligations. |
| Consumer invocation before effect | Confirm failure only when no effect occurred. |
| Consumer invocation after possible effect | Preserve uncertainty. |
| Consumer acknowledgement persistence | Reconcile consumer outcome. |
| Retry scheduling | Preserve previous attempt and current state. |
| Lease expiration | Reconcile; do not assume operation did not occur. |
| Recovery query | Report controlled failure without modifying history. |
| Diagnostic query | Return controlled failure without changing operational state. |
| SQLite restart | Reconstruct state from persistence. |

Each failure-injection test must verify both the returned result and the persisted state.

---

## 22. Test Data and Coverage Requirements

### 22.1 Minimum event coverage

The test suite must cover:

- At least two event types.
- At least two event contract versions.
- At least two producers.
- At least three logical consumers.
- Multiple events for one aggregate.
- Multiple independent aggregates.
- Events with and without causation identity.
- Events with and without operation identity.
- Events with multiple delivery outcomes.

### 22.2 Minimum state-transition coverage

Every documented Outbox and EventDeliveryStatus transition must have:

- A successful transition test.
- An invalid transition test.
- A concurrency test where applicable.
- A persistence/restart test where applicable.
- A recovery test for uncertain or interrupted transitions.

### 22.3 Minimum idempotency coverage

Idempotency must be tested at:

- Event persistence.
- Outbox creation.
- Outbox publication.
- Delivery creation.
- Consumer processing.
- Recovery.
- Manual intervention.

### 22.4 Coverage expectations

Coverage should focus on critical behavior rather than only line percentages.

The implementation should aim for:

- Complete public contract validation coverage.
- Complete documented state-transition coverage.
- Complete error and uncertainty-path coverage for critical operations.
- High branch coverage for retry and recovery decisions.
- Explicit integration coverage for producer transaction consistency.
- Explicit concurrency coverage against real SQLite persistence.

No percentage alone is sufficient evidence of correctness.

---

## 23. Test Execution and Automation

### 23.1 Test organization

The test suite should be organized into independent groups:

- `tests/contracts/event_infrastructure/`
- `tests/unit/event_infrastructure/`
- `tests/component/event_infrastructure/`
- `tests/persistence/event_infrastructure/`
- `tests/concurrency/event_infrastructure/`
- `tests/recovery/event_infrastructure/`
- `tests/integration/event_infrastructure/`
- `tests/security/event_infrastructure/`
- `tests/architecture/event_infrastructure/`
- `tests/system/event_infrastructure/`

The exact directory structure may follow the repository's established testing conventions.

### 23.2 Deterministic dependencies

Tests must inject:

- Clock.
- Identifier provider.
- Transaction implementation.
- Repositories.
- Consumer registry.
- Consumer handlers.
- Retry policy.
- Persistence failure controls.

No test should depend on arbitrary `sleep()` calls to establish correctness.

### 23.3 Continuous integration

The normal automated test pipeline should execute:

1. Contract tests.
2. Unit tests.
3. Component tests.
4. Persistence tests.
5. Architecture tests.
6. Integration tests using local controlled dependencies.

Concurrency, recovery and failure-injection suites must also run automatically, either in the main pipeline or in a clearly defined extended pipeline.

System tests may run as a separate stage if their setup is more expensive.

### 23.4 Test isolation and cleanup

- Every test must own its database and temporary resources.
- Test execution must not share mutable state between cases.
- Failed tests must not leave active processors or background workers.
- Temporary files and databases must be cleaned up.
- Parallel test execution must not introduce cross-test interference.

---

## 24. Acceptance Criteria

Event Infrastructure is ready for implementation acceptance when:

1. All public contract tests pass.
2. EventPublisher transaction-participation tests pass.
3. Producer state, Event Log and Outbox consistency is demonstrated against SQLite.
4. Event identity idempotency is demonstrated.
5. Outbox and delivery lifecycles are independently verified.
6. Consumer registration and compatibility tests pass.
7. Duplicate delivery does not duplicate logical effects in the supported consumer scenarios.
8. Concurrent claim tests pass against real persistence.
9. Aggregate ordering tests pass.
10. Retry and backoff tests pass with deterministic time.
11. Unknown outcomes are preserved and reconciled correctly.
12. Recovery does not duplicate events, delivery obligations or logical consumer effects.
13. Security and authorization boundary tests pass.
14. Producer and consumer integration tests pass.
15. Architectural dependency tests pass.
16. All critical failure-injection scenarios have documented results.
17. No unresolved critical test failure remains.
18. Test results and known limitations are documented.

---

## 25. Known Risks and Implementation Dependencies

The following details require attention during implementation because they affect testability and correctness.

### 25.1 TransactionContext integration

The transaction abstraction must be shared by the producer's repositories and Event Infrastructure.

Tests must prove that the same underlying transaction is used without exposing SQLite-specific details in public contracts.

### 25.2 Commit uncertainty

The implementation must define how an uncertain SQLite commit outcome is reconciled using stable operation and event identities.

A test double alone is insufficient; the behavior must also be validated with the actual persistence implementation and controlled interruption scenarios.

### 25.3 Consumer effect idempotency

Event Infrastructure can prevent duplicate logical delivery records, but it cannot guarantee exactly-once external effects.

Every consumer with external side effects must define its own idempotency and recovery tests.

### 25.4 Consumer registration snapshot

The implementation must define the transaction and concurrency boundary used to resolve and persist the compatible consumer set.

Tests must ensure that concurrent registration changes cannot silently alter an already established event's delivery obligations.

### 25.5 Aggregate sequence

The producing component owns aggregate sequence allocation.

The implementation must define how Event Infrastructure validates sequence consistency and reports gaps or duplicates without assuming ownership of domain sequencing.

### 25.6 Lease recovery

The lease policy must distinguish expired ownership from confirmed operation termination.

Tests must verify that an expired claim does not automatically authorize a retry of a potentially completed external effect.

### 25.7 No-compatible-consumer policy

The interface defines a visible unresolved condition as the MVP default.

The implementation must define its persisted representation and explicit re-evaluation mechanism.

---

## 26. Related Documents

This strategy depends on:

- `docs/03-architecture/event-infrastructure-design.md`
- `docs/04-specifications/event-infrastructure-interface.md`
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

The implementation must also follow the shared platform testing conventions and error contracts.

---

## 27. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial Event Infrastructure test strategy |

---

**End of document**