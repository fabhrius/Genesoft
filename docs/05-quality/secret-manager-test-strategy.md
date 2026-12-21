# SecretManager — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/secret-manager-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved  
**Related documents:**
- `docs/03-architecture/secret-manager-design.md`
- `docs/04-specifications/secret-manager-interface.md`

---

## 1. Purpose

This document defines the testing strategy for SecretManager.

Its purpose is to verify that SecretManager securely manages secret values throughout their lifecycle and provides controlled delivery to authorized platform components and execution environments.

The strategy covers:

- Secret creation and metadata management.
- Immutable secret versions.
- Secret replacement and revocation.
- Authorization grant validation.
- Grant scope and replay protection.
- In-process secret delivery.
- Container secret delivery.
- Delivery revocation and cleanup.
- Encryption and storage integrity.
- Idempotency and optimistic concurrency.
- Persistence and Transactional Outbox consistency.
- Recovery after interruptions and uncertain outcomes.
- Integration with platform components.
- Security, isolation and information leakage prevention.

SecretManager is a security-sensitive component. Passing functional tests alone is insufficient for acceptance.

Security invariants, lifecycle correctness and recovery behavior are mandatory acceptance criteria.

## 2. Testing Principles

### 2.1 Test contracts, not implementation details

Tests must verify the public contracts and architectural responsibilities.

Internal implementation may change without requiring public contract changes, provided all established invariants remain satisfied.

### 2.2 Security invariants take priority

A test failure involving secret disclosure, unauthorized delivery, grant scope expansion or unsafe cleanup is critical.

Such failures cannot be accepted as minor functional defects.

### 2.3 Test both positive and negative scenarios

Every security-sensitive operation must have tests for:

- Valid authorized use.
- Invalid input.
- Missing resources.
- Unauthorized access.
- Expired or revoked authorization.
- Conflicting state.
- Repeated requests.
- Confirmed infrastructure failure.
- Unknown outcomes.

### 2.4 Treat uncertainty explicitly

Tests must distinguish:

- Confirmed success.
- Confirmed rejection.
- Confirmed failure.
- Pending operation.
- Unknown operation outcome.

An unknown outcome must never be silently interpreted as success, failure or safe cleanup.

### 2.5 Test information leakage at boundaries

Secret values must be absent from all ordinary platform outputs, including errors, events, logs, diagnostics and snapshots.

Tests must inspect actual serialized and recorded output, not merely check that the intended fields are absent from dataclasses.

### 2.6 Recovery is part of normal operation

Recovery tests must be designed alongside ordinary operation tests.

They must not be postponed until after the functional implementation is considered complete.

### 2.7 Avoid external dependencies in ordinary tests

Unit and integration tests must use deterministic fakes and isolated storage.

Docker and operating-system-specific key protection require dedicated infrastructure integration tests.

---

## 3. Test Objectives

The test suite must demonstrate that:

1. Secret values are never exposed through ordinary public contracts.
2. Secret metadata and historical versions remain consistent.
3. Secret replacement creates a new immutable version.
4. Revocation prevents new authorized deliveries.
5. Orchestrator remains the sole authorization authority.
6. Invalid, expired, revoked or replayed grants are rejected.
7. Grants cannot be reused outside their authorized scope.
8. Delivery is bound to an exact consumer, target, mechanism and execution context.
9. In-process delivery exposes material only to the trusted consumer boundary.
10. Container delivery uses execution-specific opaque access references.
11. Physical host paths and unrestricted storage references are never exposed.
12. Delivery revocation and cleanup require appropriate evidence.
13. Unknown execution outcomes preserve delivery uncertainty.
14. Encrypted storage and metadata remain consistent after failures.
15. Idempotency prevents duplicate logical operations.
16. Optimistic concurrency prevents silent overwrites.
17. Recovery reconciles interrupted operations without inventing outcomes.
18. Events and logs never disclose secret material.
19. Shared EventPublisher and Outbox contracts are respected.
20. Integrations preserve the responsibilities of Orchestrator, LLMService, ExecutionController and WorkspaceManager.

---

## 4. Test Levels

### 4.1 Unit tests

Verify individual domain services and internal operations:

- SecretCatalogService.
- SecretStorageService.
- SecretProtectionService.
- SecretAuthorizationValidator.
- SecretDeliveryCoordinator.
- SecretRecoveryService.

Unit tests use deterministic fakes for external dependencies.

### 4.2 Contract tests

Verify:

- Public request and result structures.
- Enum values and status semantics.
- Required fields and validation.
- Immutable value objects.
- Result consistency.
- Error sanitization.
- Public facade behavior.
- Internal port compatibility.

Contract tests must prevent accidental exposure of secret material through future interface changes.

### 4.3 Integration tests

Verify real interactions between:

- SecretManager and SQLite.
- SecretManager and encrypted storage.
- SecretManager and the cryptographic protection adapter.
- SecretManager and EventPublisher.
- SecretManager and trusted delivery adapters.
- SecretManager and recovery infrastructure.

### 4.4 Security tests

Verify:

- Authorization enforcement.
- Grant integrity and replay protection.
- Scope isolation.
- Secret material confidentiality.
- Storage protection.
- Filesystem and container isolation.
- Logging and diagnostic sanitization.
- Revocation behavior.

### 4.5 Recovery and fault-injection tests

Simulate interruption at every relevant boundary between:

- SQLite transactions.
- Encrypted file persistence.
- Cryptographic operations.
- In-process consumer invocation.
- Container delivery preparation.
- Delivery revocation.
- Physical cleanup.
- Event publication.

### 4.6 Cross-component tests

Verify the boundaries with:

- Orchestrator.
- Configuration Management.
- LLMService.
- AgentManager.
- ExecutionController.
- WorkspaceManager.
- Event Infrastructure.

These tests verify integration responsibilities rather than duplicating the complete test suites of other components.

### 4.7 System and end-to-end tests

Verify complete user and platform workflows, from protected secret entry to authorized delivery, revocation and recovery.

---

## 5. Test Fixtures

The test suite must provide reusable fixtures.

### 5.1 Secret fixtures

| Fixture | Description |
|---|---|
| SEC-001 | Active secret with initial version. |
| SEC-002 | Active secret with multiple immutable versions. |
| SEC-003 | Revoked secret. |
| SEC-004 | Secret with no optional description. |
| SEC-005 | Secret with permitted metadata. |
| SEC-006 | Secret with invalid or prohibited metadata. |
| SEC-007 | Secret with corrupted encrypted material. |
| SEC-008 | Secret with missing encrypted material. |
| SEC-009 | Secret with multiple active deliveries. |
| SEC-010 | Secret with unresolved delivery operations. |

### 5.2 Secret input fixtures

Provide:

- Valid protected input.
- Empty input.
- Invalid input representation.
- Already-consumed input.
- Input whose encryption operation fails.
- Input containing recognizable sentinel material for leakage detection.
- Input with binary data where supported.

Test values must be synthetic and must never contain real credentials.

### 5.3 Authorization grant fixtures

| Fixture | Description |
|---|---|
| GRANT-001 | Valid in-process grant. |
| GRANT-002 | Valid container execution grant. |
| GRANT-003 | Expired grant. |
| GRANT-004 | Revoked grant. |
| GRANT-005 | Invalid integrity proof. |
| GRANT-006 | Grant for another secret. |
| GRANT-007 | Grant for another consumer. |
| GRANT-008 | Grant for another execution. |
| GRANT-009 | Grant for another project. |
| GRANT-010 | Grant for another delivery mechanism. |
| GRANT-011 | Grant bound to an exact historical version. |
| GRANT-012 | Grant without an explicit version. |
| GRANT-013 | Previously consumed grant. |
| GRANT-014 | Grant with unknown validation status. |
| GRANT-015 | Grant with incompatible target type. |
| GRANT-016 | Grant with invalid or missing execution association. |

### 5.4 Delivery fixtures

Provide:

- In-process delivery to an authorized consumer.
- Container delivery to an authorized execution.
- Delivery in `PREPARING`.
- Delivery in `ACTIVE`.
- Delivery in `REVOCATION_PENDING`.
- Delivery in `CLEANUP_PENDING`.
- Delivery in `CLEANED`.
- Delivery in `FAILED`.
- Delivery in `UNKNOWN`.

### 5.5 Execution fixtures

Provide trusted execution evidence for:

- Confirmed successful termination.
- Confirmed failed execution with process termination confirmed.
- Confirmed active execution.
- Timeout without termination evidence.
- Unknown execution outcome.
- Execution infrastructure unavailable.
- Conflicting or invalid evidence.

### 5.6 Infrastructure fixtures

Provide deterministic fakes for:

- SecretCatalogRepository.
- SecretOperationRepository.
- SecretDeliveryRepository.
- SecretStoragePort.
- SecretProtectionPort.
- SecretAuthorizationValidatorPort.
- InProcessSecretDeliveryPort.
- ContainerSecretDeliveryPort.
- ExecutionSecretDeliveryPort.
- EventPublisher.
- Clock.
- Identifier generation.

Fakes must support controlled failures and explicit side-effect reporting.

---

## 6. Domain and Contract Tests

### 6.1 Domain enumeration tests

**SEC-UT-001** Verify all `SecretStatus` values.

**SEC-UT-002** Verify all `SecretOperationStatus` values.

**SEC-UT-003** Verify all `SecretDeliveryStatus` values.

**SEC-UT-004** Verify all supported `SecretDeliveryMechanism` values.

**SEC-UT-005** Verify all supported `SecretDeliveryTargetType` values.

**SEC-UT-006** Verify all `SecretErrorCode` values.

**SEC-UT-007** Verify invalid enum values are rejected during deserialization or input validation.

**SEC-UT-008** Verify persisted enum values can be reconstructed without changing their meaning.

### 6.2 Value object tests

**SEC-UT-009** Verify `SecretReference` requires a valid identifier.

**SEC-UT-010** Verify `SecretVersionReference` requires a valid secret identifier.

**SEC-UT-011** Verify secret version numbers must be positive.

**SEC-UT-012** Verify `SecretMetadata` cannot be modified after creation.

**SEC-UT-013** Verify metadata mappings cannot be mutated through an exposed internal reference.

**SEC-UT-014** Verify `SecretVersionMetadata` contains no secret value.

**SEC-UT-015** Verify delivery snapshots contain no secret material.

**SEC-UT-016** Verify operation references do not grant access.

**SEC-UT-017** Verify result objects cannot be used to retrieve secret material.

**SEC-UT-018** Verify sanitized error objects do not expose raw internal exceptions.

### 6.3 Request validation tests

**SEC-UT-019** Reject missing secret names.

**SEC-UT-020** Reject invalid purpose values.

**SEC-UT-021** Reject invalid identifiers.

**SEC-UT-022** Reject invalid metadata structures.

**SEC-UT-023** Reject prohibited metadata fields containing secret material.

**SEC-UT-024** Reject invalid idempotency keys.

**SEC-UT-025** Reject invalid correlation identifiers.

**SEC-UT-026** Reject invalid page sizes.

**SEC-UT-027** Reject malformed pagination cursors.

**SEC-UT-028** Verify request validation does not consume `SecretInput` prematurely.

---

## 7. Secret Creation Tests

### 7.1 Successful creation

**SEC-UT-029** Create a secret with valid protected input.

**SEC-UT-030** Verify a stable secret identifier is generated.

**SEC-UT-031** Verify initial version is `1`.

**SEC-UT-032** Verify status is `ACTIVE`.

**SEC-UT-033** Verify metadata is persisted.

**SEC-UT-034** Verify encrypted material is persisted.

**SEC-UT-035** Verify plaintext material is not persisted.

**SEC-UT-036** Verify the operation is marked `COMPLETED` only after the required persistence steps succeed.

**SEC-UT-037** Verify `SECRET_CREATED` is published through the shared EventPublisher.

**SEC-UT-038** Verify the result contains metadata but not secret material.

### 7.2 Invalid creation

**SEC-UT-039** Reject creation with invalid trusted user context.

**SEC-UT-040** Reject creation with missing protected input.

**SEC-UT-041** Reject creation with already-consumed input.

**SEC-UT-042** Reject creation when metadata validation fails.

**SEC-UT-043** Reject creation when encryption fails.

**SEC-UT-044** Reject creation when encrypted storage reports a confirmed failure.

**SEC-UT-045** Verify failed creation does not leave an active metadata record referencing missing encrypted material.

**SEC-UT-046** Verify error messages do not disclose the input value.

### 7.3 Creation idempotency

**SEC-UT-047** Repeat a completed creation request with the same idempotency key.

**SEC-UT-048** Verify the original logical secret is returned.

**SEC-UT-049** Verify no second secret is created.

**SEC-UT-050** Reuse an idempotency key with incompatible request content.

**SEC-UT-051** Verify incompatible reuse is rejected.

**SEC-UT-052** Verify a repeated request with an unknown original outcome does not create a duplicate secret.

**SEC-UT-053** Verify idempotency survives component reconstruction.

---

## 8. Secret Lookup and Listing Tests

### 8.1 Metadata lookup

**SEC-UT-054** Retrieve an existing active secret.

**SEC-UT-055** Retrieve a revoked secret for historical inspection.

**SEC-UT-056** Return not found for a nonexistent secret.

**SEC-UT-057** Verify lookup never retrieves or decrypts the secret value.

**SEC-UT-058** Verify metadata lookup does not invoke SecretProtectionPort.

### 8.2 Listing

**SEC-UT-059** List active secrets.

**SEC-UT-060** List revoked secrets.

**SEC-UT-061** Filter by purpose.

**SEC-UT-062** Combine supported filters.

**SEC-UT-063** Verify pagination returns no duplicate entries.

**SEC-UT-064** Verify pagination does not skip entries under the documented ordering rules.

**SEC-UT-065** Verify cursor validation.

**SEC-UT-066** Verify listing never exposes encrypted or plaintext material.

**SEC-UT-067** Verify unauthorized callers cannot list the secret catalog.

### 8.3 Historical versions

**SEC-UT-068** Retrieve metadata for an existing version.

**SEC-UT-069** Return not found for a nonexistent version.

**SEC-UT-070** Verify historical version metadata remains unchanged after replacement.

**SEC-UT-071** Verify historical version lookup does not decrypt material.

**SEC-UT-072** Verify version lookup does not implicitly resolve `latest`.

---

## 9. Secret Replacement Tests

### 9.1 Successful replacement

**SEC-UT-073** Replace an active secret with valid input.

**SEC-UT-074** Verify a new immutable version is created.

**SEC-UT-075** Verify the previous version remains unchanged.

**SEC-UT-076** Verify the current version reference advances.

**SEC-UT-077** Verify metadata concurrency version increments.

**SEC-UT-078** Verify the new value is encrypted before persistence.

**SEC-UT-079** Verify `SECRET_VERSION_REPLACED` is published.

**SEC-UT-080** Verify the result contains the new version reference but no value.

### 9.2 Replacement rejection

**SEC-UT-081** Reject replacement of a nonexistent secret.

**SEC-UT-082** Reject replacement of a revoked secret.

**SEC-UT-083** Reject replacement with a stale metadata version.

**SEC-UT-084** Reject replacement with invalid protected input.

**SEC-UT-085** Reject replacement when encryption fails.

**SEC-UT-086** Reject replacement when encrypted storage fails.

**SEC-UT-087** Verify the previous current version remains valid after a confirmed replacement failure.

**SEC-UT-088** Verify no partial metadata update becomes visible.

### 9.3 Replacement idempotency and concurrency

**SEC-UT-089** Repeat a completed replacement with the same idempotency key.

**SEC-UT-090** Verify no additional version is created.

**SEC-UT-091** Reuse the same idempotency key with incompatible input.

**SEC-UT-092** Verify incompatible reuse is rejected.

**SEC-UT-093** Execute two replacements using the same expected metadata version.

**SEC-UT-094** Verify only one update succeeds.

**SEC-UT-095** Verify the losing operation receives a conflict result.

**SEC-UT-096** Verify the final current version is consistent with persisted history.

**SEC-UT-097** Simulate an unknown replacement outcome.

**SEC-UT-098** Verify recovery identifies the actual current version without guessing.

---

## 10. Secret Revocation Tests

### 10.1 Successful revocation

**SEC-UT-099** Revoke an active secret.

**SEC-UT-100** Verify its status becomes `REVOKED`.

**SEC-UT-101** Verify metadata concurrency version increments.

**SEC-UT-102** Verify `SECRET_REVOKED` is published.

**SEC-UT-103** Verify historical versions remain inspectable.

**SEC-UT-104** Verify no new delivery can start after revocation.

**SEC-UT-105** Verify existing delivery records remain available.

**SEC-UT-106** Verify active and uncertain delivery counts are reported consistently.

### 10.2 Revocation rejection and idempotency

**SEC-UT-107** Reject revocation of a nonexistent secret.

**SEC-UT-108** Reject revocation with a stale metadata version.

**SEC-UT-109** Verify repeated revocation with the same idempotency key returns the original result.

**SEC-UT-110** Verify incompatible reuse of a revocation idempotency key is rejected.

**SEC-UT-111** Verify concurrent replacement and revocation cannot produce contradictory secret state.

**SEC-UT-112** Verify a revoked secret cannot become active through an ordinary replacement operation.

### 10.3 Active delivery behavior

**SEC-UT-113** Revoke a secret with an active in-process delivery.

**SEC-UT-114** Verify no new in-process delivery is permitted.

**SEC-UT-115** Revoke a secret with an active container delivery.

**SEC-UT-116** Verify active delivery associations remain tracked.

**SEC-UT-117** Verify SecretManager does not claim that process memory has been cleared.

**SEC-UT-118** Verify emergency response is coordinated through Orchestrator rather than initiated as an unauthorized execution-control operation.

---

## 11. Authorization Grant Tests

Authorization is one of the most security-sensitive areas of SecretManager.

Tests must verify both grant authenticity and exact scope enforcement.

### 11.1 Grant integrity

**SEC-UT-119** Accept a valid grant.

**SEC-UT-120** Reject a grant with an invalid integrity proof.

**SEC-UT-121** Reject a grant with an unknown issuer key.

**SEC-UT-122** Reject a grant with a modified secret identifier.

**SEC-UT-123** Reject a grant with a modified consumer identifier.

**SEC-UT-124** Reject a grant with a modified target identifier.

**SEC-UT-125** Reject a grant with a modified execution identifier.

**SEC-UT-126** Reject a grant with a modified delivery mechanism.

**SEC-UT-127** Reject a grant with an expired validity period.

**SEC-UT-128** Reject a grant with a revoked authorization status.

**SEC-UT-129** Reject a grant whose validation status is `UNKNOWN`.

### 11.2 Scope enforcement

**SEC-UT-130** Reject a grant for another secret.

**SEC-UT-131** Reject a grant for another consumer.

**SEC-UT-132** Reject a grant for another target.

**SEC-UT-133** Reject a grant for another project.

**SEC-UT-134** Reject a grant for another task.

**SEC-UT-135** Reject a grant for another execution.

**SEC-UT-136** Reject a grant for another delivery mechanism.

**SEC-UT-137** Reject a grant with incompatible target type.

**SEC-UT-138** Reject a grant when request and grant identities differ.

**SEC-UT-139** Verify a caller cannot override grant scope through request parameters.

**SEC-UT-140** Verify a secret reference alone never authorizes delivery.

### 11.3 Version binding

**SEC-UT-141** Accept a grant bound to the current exact version.

**SEC-UT-142** Accept an authorized grant bound to an eligible historical version.

**SEC-UT-143** Reject a grant referencing a nonexistent version.

**SEC-UT-144** Verify a grant without an explicit version resolves the current version only once.

**SEC-UT-145** Replace the secret after a delivery has pinned its version.

**SEC-UT-146** Verify the existing delivery continues referencing its original version.

**SEC-UT-147** Verify a prepared delivery never silently switches to a newer version.

### 11.4 Grant reuse and replay

**SEC-UT-148** Accept a grant within its permitted use scope.

**SEC-UT-149** Reject use beyond its permitted reuse count.

**SEC-UT-150** Reject reuse for a different consumer.

**SEC-UT-151** Reject reuse for a different execution.

**SEC-UT-152** Reject reuse for a different delivery mechanism.

**SEC-UT-153** Replay a completed delivery request using the same operation identity.

**SEC-UT-154** Verify the original result is returned without creating another delivery.

**SEC-UT-155** Replay the grant with a different idempotency key and a new delivery request.

**SEC-UT-156** Verify unauthorized replay is rejected.

**SEC-UT-157** Execute concurrent delivery requests against a grant with a bounded use count.

**SEC-UT-158** Verify grant consumption is enforced atomically.

**SEC-UT-159** Simulate uncertainty during grant consumption.

**SEC-UT-160** Verify recovery does not permit an additional unauthorized use.

---

## 12. In-Process Delivery Tests

### 12.1 Successful delivery

**SEC-UT-161** Deliver a secret to a trusted authorized consumer.

**SEC-UT-162** Verify grant validation occurs before decryption.

**SEC-UT-163** Verify secret lifecycle validation occurs before delivery.

**SEC-UT-164** Verify the exact authorized version is retrieved.

**SEC-UT-165** Verify encrypted material integrity is checked.

**SEC-UT-166** Verify decryption occurs only within the trusted delivery boundary.

**SEC-UT-167** Verify the consumer receives the material through the callback.

**SEC-UT-168** Verify the public delivery result contains no material.

**SEC-UT-169** Verify delivery state is persisted.

**SEC-UT-170** Verify successful consumption is recorded.

### 12.2 Consumer isolation

**SEC-UT-171** Reject an unregistered or unauthorized consumer.

**SEC-UT-172** Verify a different component cannot receive the material.

**SEC-UT-173** Verify callback exceptions are sanitized.

**SEC-UT-174** Verify secret material is not included in callback exception messages.

**SEC-UT-175** Verify the callback cannot obtain a reusable retrieval capability.

**SEC-UT-176** Verify `SecretMaterial` cannot be serialized through ordinary application mechanisms.

**SEC-UT-177** Verify its representation and diagnostic output do not expose the value.

**SEC-UT-178** Verify the material is not retained by the delivery coordinator after callback completion, to the extent supported by the implementation.

**SEC-UT-179** Verify no secret value is added to AgentExecutionSnapshot or ContextBuilder output.

### 12.3 Failure and uncertainty

**SEC-UT-180** Fail decryption before consumer invocation.

**SEC-UT-181** Fail consumer invocation with a confirmed failure.

**SEC-UT-182** Simulate a consumer outcome that cannot be established.

**SEC-UT-183** Verify uncertain consumer outcomes are not blindly retried.

**SEC-UT-184** Verify an unknown delivery remains tracked.

**SEC-UT-185** Verify recovery does not invoke the consumer a second time without reconciliation.

**SEC-UT-186** Verify a confirmed pre-delivery failure does not create a false active delivery.

### 12.4 LLMService integration

**SEC-UT-187** Verify provider initialization receives credentials through the trusted delivery path.

**SEC-UT-188** Verify LLMService retains only the provider's necessary credential reference or protected runtime state.

**SEC-UT-189** Verify provider configuration pins the exact secret version used.

**SEC-UT-190** Verify agent messages and tool results never contain provider credentials.

**SEC-UT-191** Verify provider initialization failure is distinguished from uncertain provider initialization.

**SEC-UT-192** Verify SecretManager does not manage provider lifecycle or retry provider requests.

---

## 13. Container Delivery Tests

### 13.1 Preparation

**SEC-UT-193** Prepare a container delivery for an authorized execution.

**SEC-UT-194** Verify the grant is validated before preparation.

**SEC-UT-195** Verify the exact secret version is pinned.

**SEC-UT-196** Verify the returned access reference is opaque.

**SEC-UT-197** Verify the access reference is bound to the expected execution.

**SEC-UT-198** Verify access is read-only.

**SEC-UT-199** Verify no host filesystem path is returned.

**SEC-UT-200** Verify the secret delivery is separate from WorkspaceManager storage.

**SEC-UT-201** Verify the secret material is not included in workspace files or ordinary artifacts.

### 13.2 Isolation

**SEC-UT-202** Reject access from another execution.

**SEC-UT-203** Reject access from another container.

**SEC-UT-204** Reject access after descriptor expiration.

**SEC-UT-205** Reject access after delivery revocation.

**SEC-UT-206** Verify the access descriptor cannot be reused for another secret.

**SEC-UT-207** Verify the access descriptor cannot be converted into a physical host path through the public interface.

**SEC-UT-208** Verify ordinary workspace operations cannot expose the secret delivery storage.

**SEC-UT-209** Verify secret material cannot be committed through GitService using the ordinary workspace workflow.

**SEC-UT-210** Verify unrelated workspaces and containers cannot inspect delivery material.

### 13.3 Preparation failure

**SEC-UT-211** Fail before temporary material creation.

**SEC-UT-212** Fail during encrypted material retrieval.

**SEC-UT-213** Fail during decryption.

**SEC-UT-214** Fail during temporary file creation.

**SEC-UT-215** Fail after file creation but before access activation.

**SEC-UT-216** Fail after infrastructure activation but before operation confirmation.

**SEC-UT-217** Verify partial material is not reported as an active delivery.

**SEC-UT-218** Verify unknown preparation outcomes retain their operation identity.

**SEC-UT-219** Verify recovery inspects the physical state before retrying or cleaning up.

### 13.4 Execution integration

**SEC-UT-220** Verify ExecutionController coordinates secret delivery before the execution starts.

**SEC-UT-221** Verify execution cannot start when required delivery preparation is rejected.

**SEC-UT-222** Verify execution cannot start when delivery preparation remains unresolved.

**SEC-UT-223** Verify ExecutionController receives no plaintext secret value through ordinary execution request fields.

**SEC-UT-224** Verify the execution adapter uses only the opaque access reference.

**SEC-UT-225** Verify SecretManager does not start, terminate or supervise the execution process.

**SEC-UT-226** Verify the approved WorkspaceManagerPort remains unchanged unless a separately approved amendment is introduced.

---

## 14. Delivery Revocation and Cleanup Tests

### 14.1 Revocation

**SEC-UT-227** Revoke an active in-process delivery.

**SEC-UT-228** Revoke an active container delivery.

**SEC-UT-229** Verify repeated revocation is idempotent.

**SEC-UT-230** Verify revocation of a nonexistent delivery returns the documented error.

**SEC-UT-231** Verify revocation of an already cleaned delivery does not create contradictory state.

**SEC-UT-232** Verify revocation failure is represented accurately.

**SEC-UT-233** Verify an unknown revocation outcome remains unresolved.

**SEC-UT-234** Verify no new access is granted while revocation is pending.

**SEC-UT-235** Verify successful revocation does not falsely claim that previously read process memory has been erased.

### 14.2 Evidence validation

**SEC-UT-236** Accept valid trusted termination evidence.

**SEC-UT-237** Reject evidence from an untrusted source.

**SEC-UT-238** Reject evidence with an invalid reference.

**SEC-UT-239** Reject evidence associated with another execution.

**SEC-UT-240** Reject evidence with inconsistent execution status.

**SEC-UT-241** Reject caller-provided assertions without trusted evidence.

**SEC-UT-242** Verify `TIMED_OUT` alone does not permit cleanup.

**SEC-UT-243** Verify `UNKNOWN` alone does not permit cleanup.

**SEC-UT-244** Verify an active execution cannot be treated as terminated.

### 14.3 Cleanup

**SEC-UT-245** Clean an eligible delivery with valid evidence.

**SEC-UT-246** Verify cleanup is performed through the trusted adapter.

**SEC-UT-247** Verify `CLEANED` is persisted only after confirmed cleanup.

**SEC-UT-248** Verify cleanup result contains no physical path.

**SEC-UT-249** Reject cleanup without evidence.

**SEC-UT-250** Reject cleanup with invalid evidence.

**SEC-UT-251** Verify repeated cleanup is idempotent.

**SEC-UT-252** Verify cleanup of another execution's delivery is rejected.

**SEC-UT-253** Verify cleanup does not delete workspace or artifact data.

**SEC-UT-254** Verify cleanup does not affect unrelated secret deliveries.

**SEC-UT-255** Verify a cleanup operation with unknown outcome remains unresolved.

**SEC-UT-256** Verify a second cleanup request does not blindly repeat an uncertain physical deletion.

---

## 15. Cryptographic and Storage Tests

### 15.1 Encryption

**SEC-UT-257** Verify encryption produces authenticated encrypted material.

**SEC-UT-258** Verify different encryption operations do not persist plaintext.

**SEC-UT-259** Verify decryption recovers the original test value.

**SEC-UT-260** Verify tampered ciphertext fails integrity validation.

**SEC-UT-261** Verify wrong key material fails safely.

**SEC-UT-262** Verify unsupported encryption parameters are rejected.

**SEC-UT-263** Verify cryptographic errors are sanitized.

**SEC-UT-264** Verify plaintext does not appear in SQLite metadata.

**SEC-UT-265** Verify encryption keys are not persisted in plaintext alongside encrypted secret values.

### 15.2 Key protection

**SEC-UT-266** Verify the key protection adapter is invoked when required.

**SEC-UT-267** Verify protected key material can be recovered in an authorized environment.

**SEC-UT-268** Verify key protection failure prevents secret delivery.

**SEC-UT-269** Verify a missing or inaccessible protection key does not trigger plaintext fallback.

**SEC-UT-270** Verify key metadata does not expose key material.

**SEC-UT-271** Verify unsupported key-protection environments fail closed.

### 15.3 Encrypted storage

**SEC-UT-272** Store encrypted material successfully.

**SEC-UT-273** Retrieve encrypted material successfully.

**SEC-UT-274** Reject retrieval of a nonexistent version.

**SEC-UT-275** Detect missing encrypted files.

**SEC-UT-276** Detect corrupted encrypted files.

**SEC-UT-277** Verify storage references cannot escape the managed storage boundary.

**SEC-UT-278** Verify one secret cannot overwrite another secret's encrypted version.

**SEC-UT-279** Verify deleting an eligible encrypted version cannot affect unrelated versions.

**SEC-UT-280** Verify physical storage paths are not returned through public contracts.

### 15.4 Windows DPAPI integration

The MVP uses Windows DPAPI for initial key protection.

Dedicated tests must verify:

**SEC-IT-001** Protect key material using the selected DPAPI mode.

**SEC-IT-002** Recover key material in the expected Windows user or machine context.

**SEC-IT-003** Reject recovery in an unauthorized context.

**SEC-IT-004** Verify protected key material remains protected when stored on disk.

**SEC-IT-005** Verify application restart does not expose plaintext keys in ordinary persistence.

**SEC-IT-006** Verify missing or corrupted protected key material prevents secret use.

**SEC-IT-007** Verify backup and restore behavior follows the documented protection context.

These tests must run in a controlled Windows environment.

---

## 16. Persistence, Concurrency and Idempotency Tests

### 16.1 SQLite persistence

**SEC-UT-281** Persist secret metadata.

**SEC-UT-282** Persist immutable version metadata.

**SEC-UT-283** Persist operation records.

**SEC-UT-284** Persist delivery records.

**SEC-UT-285** Reconstruct all records after component restart.

**SEC-UT-286** Verify operation history remains consistent.

**SEC-UT-287** Verify revoked status survives restart.

**SEC-UT-288** Verify unresolved delivery states survive restart.

### 16.2 Optimistic concurrency

**SEC-UT-289** Execute concurrent metadata updates with the same expected version.

**SEC-UT-290** Verify stale updates are rejected.

**SEC-UT-291** Verify only one current version exists after concurrent replacements.

**SEC-UT-292** Execute concurrent revocation and delivery preparation.

**SEC-UT-293** Verify no delivery becomes active after revocation has been committed.

**SEC-UT-294** Verify delivery creation and grant consumption are atomic with respect to concurrent requests.

### 16.3 Idempotency

**SEC-UT-295** Verify idempotency for creation.

**SEC-UT-296** Verify idempotency for replacement.

**SEC-UT-297** Verify idempotency for revocation.

**SEC-UT-298** Verify idempotency for delivery preparation.

**SEC-UT-299** Verify idempotency for delivery revocation.

**SEC-UT-300** Verify idempotency for cleanup.

**SEC-UT-301** Verify idempotency records survive restart.

**SEC-UT-302** Verify the same key cannot be reused across incompatible operation types.

**SEC-UT-303** Verify concurrent duplicate requests resolve to one logical operation.

**SEC-UT-304** Verify unknown outcomes preserve the original idempotency identity.

---

## 17. Event and Observability Tests

### 17.1 Event publication

**SEC-UT-305** Verify `SECRET_CREATED` is emitted after successful creation.

**SEC-UT-306** Verify `SECRET_VERSION_REPLACED` is emitted after successful replacement.

**SEC-UT-307** Verify `SECRET_REVOKED` is emitted after successful revocation.

**SEC-UT-308** Verify delivery events correspond to persisted delivery state.

**SEC-UT-309** Verify unknown outcomes emit the appropriate uncertainty event.

**SEC-UT-310** Verify failed operations do not emit false success events.

**SEC-UT-311** Verify event payloads contain the correct identifiers and correlation references.

**SEC-UT-312** Verify events contain no secret values or encrypted material.

**SEC-UT-313** Verify events contain no authorization integrity proofs.

**SEC-UT-314** Verify events contain no physical temporary paths.

### 17.2 Transactional Outbox

**SEC-UT-315** Verify producer state and Outbox intent are committed consistently.

**SEC-UT-316** Simulate Outbox persistence failure.

**SEC-UT-317** Verify the producer operation does not claim successful publication when required persistence failed.

**SEC-UT-318** Simulate publication interruption after Outbox persistence.

**SEC-UT-319** Verify publication recovery does not duplicate the logical event.

**SEC-UT-320** Verify SecretManager uses the shared EventPublisher.

**SEC-UT-321** Verify SecretManager does not introduce an independent Event Log or Outbox.

### 17.3 Logging and diagnostics

**SEC-UT-322** Verify secret values never appear in structured logs.

**SEC-UT-323** Verify encryption keys never appear in logs.

**SEC-UT-324** Verify callback exceptions are sanitized.

**SEC-UT-325** Verify storage exceptions are sanitized.

**SEC-UT-326** Verify diagnostic reports contain no decrypted material.

**SEC-UT-327** Verify temporary physical paths are not exposed in public diagnostics.

**SEC-UT-328** Verify secret values do not appear in tracing attributes or metric labels.

**SEC-UT-329** Verify error serialization does not reveal secret material.

**SEC-UT-330** Verify `repr` and debug formatting of protected input and material objects do not expose values.

---

## 18. Recovery and Fault-Injection Strategy

Recovery tests are critical because SecretManager coordinates SQLite, encrypted storage, cryptographic operations and external delivery infrastructure.

### 18.1 Creation interruption

Inject failures at these points:

1. Before operation record creation.
2. After operation record creation.
3. During encryption.
4. After encryption but before encrypted storage persistence.
5. During encrypted storage persistence.
6. After encrypted material persistence but before metadata persistence.
7. After metadata persistence but before operation completion.
8. After operation completion but before Outbox publication.
9. During Outbox publication.

Verify:

- No active secret references missing encrypted material.
- Partial creation remains identifiable.
- Original operation identity is preserved.
- Recovery does not create duplicate secrets.
- Orphaned encrypted material is handled safely.
- Events are not fabricated.
- Repeated recovery is idempotent.

### 18.2 Replacement interruption

Inject failures:

1. Before new encryption.
2. During encryption.
3. After encrypted material persistence.
4. Before metadata version update.
5. During metadata version update.
6. After metadata update but before operation completion.
7. During Outbox publication.

Verify:

- The previous version remains immutable.
- The current version reference is never guessed.
- An incomplete version is not exposed as current.
- Recovery identifies the persisted operation outcome.
- Repeated recovery does not create another version.
- No contradictory version history is produced.

### 18.3 Revocation interruption

Inject failures:

1. Before metadata update.
2. During metadata update.
3. After status update but before operation completion.
4. During active-delivery inspection.
5. During event publication.
6. During emergency response coordination.

Verify:

- Secret status is reconciled accurately.
- No new delivery is permitted once revocation is committed.
- Existing deliveries remain tracked.
- Unknown revocation outcomes are preserved.
- Recovery does not claim that active process memory has been cleared.
- Orchestrator remains responsible for execution response decisions.

### 18.4 In-process delivery interruption

Inject failures:

1. Before grant validation.
2. During grant validation.
3. After grant validation but before decryption.
4. During encrypted material retrieval.
5. During integrity verification.
6. During decryption.
7. Immediately before consumer invocation.
8. During consumer invocation.
9. After consumer invocation but before delivery state persistence.
10. During event publication.

Verify:

- Invalid grants never reach decryption.
- Invalid ciphertext never reaches the consumer.
- Secret material is not exposed in failure reports.
- Consumer invocation is not blindly repeated after an uncertain outcome.
- Delivery state remains recoverable.
- Grant consumption is reconciled without exceeding its permitted use scope.
- Recovery does not invent successful consumption.

### 18.5 Container delivery interruption

Inject failures:

1. Before temporary storage creation.
2. During temporary storage creation.
3. After material decryption but before file persistence.
4. During file persistence.
5. After file creation but before access activation.
6. After access activation but before operation confirmation.
7. During access revocation.
8. During physical cleanup.
9. After physical cleanup but before state persistence.
10. During Outbox publication.

Verify:

- Partial delivery is never reported as confirmed active access.
- Temporary material remains isolated.
- Uncertain access is not exposed to another execution.
- Recovery identifies physical and logical state.
- Cleanup does not cross storage boundaries.
- Unknown cleanup outcomes remain unresolved.
- A delivery is not marked `CLEANED` without confirmation.

### 18.6 Execution uncertainty

Simulate ExecutionController reporting:

- Confirmed successful termination.
- Confirmed failed execution with process stopped.
- Timeout without termination evidence.
- Unknown execution outcome.
- Infrastructure unavailable.
- Conflicting execution evidence.

Verify:

1. Confirmed termination with valid evidence permits eligible cleanup.
2. Timeout alone does not permit cleanup.
3. Unknown execution outcome preserves delivery association.
4. New access is not granted through an unresolved delivery.
5. Recovery consults trusted execution infrastructure.
6. No secret cleanup is inferred from an ordinary process error.
7. Recovery does not falsely report that process memory has been cleared.

### 18.7 Recovery idempotency

Run recovery repeatedly against identical conditions.

Verify:

- No duplicate operations are created.
- No extra grant consumption occurs.
- No duplicate deliveries are created.
- No unsafe cleanup is repeated.
- No unresolved delivery becomes active without evidence.
- No unknown operation is converted to success without reconciliation.
- No contradictory lifecycle events are published.

---

## 19. Security and Information Leakage Tests

These tests are mandatory and must be considered release-blocking.

### 19.1 Secret disclosure matrix

Use a recognizable synthetic sentinel value in all relevant tests.

Verify that the value does not appear in:

| Surface | Required result |
|---|---|
| SecretMetadata | Absent |
| SecretVersionMetadata | Absent |
| CreateSecretResult | Absent |
| ReplaceSecretResult | Absent |
| RevokeSecretResult | Absent |
| SecretDeliveryResult | Absent |
| SecretDeliverySnapshot | Absent |
| SecretOperationResult | Absent |
| SecretError | Absent |
| Event payloads | Absent |
| Structured logs | Absent |
| Trace attributes | Absent |
| Metrics labels | Absent |
| Diagnostics | Absent |
| Agent execution snapshots | Absent |
| ContextBuilder output | Absent |
| Tool requests and results | Absent |
| Git commits and artifacts | Absent |
| Workspace metadata | Absent |

The test must inspect actual serialized output and captured records.

### 19.2 Authorization attack scenarios

Test:

- Forged grant.
- Modified grant.
- Expired grant.
- Revoked grant.
- Replayed grant.
- Grant used by another consumer.
- Grant used by another execution.
- Grant used for another secret.
- Grant used for another mechanism.
- Grant with mismatched project or task.
- Grant with unknown status.
- Concurrent grant consumption.
- Agent-provided arbitrary grant object.

All unauthorized scenarios must fail closed.

### 19.3 Storage attack scenarios

Test:

- Direct access to encrypted files.
- Attempts to retrieve plaintext through storage interfaces.
- Path traversal.
- Symbolic-link escape where applicable.
- Access outside the managed secret storage root.
- Corrupted ciphertext.
- Replaced encrypted files.
- Cross-secret file substitution.
- Missing key protection material.
- Unauthorized key recovery.

No scenario may cause a silent plaintext fallback.

### 19.4 Delivery attack scenarios

Test:

- Access reference replay.
- Access reference substitution.
- Cross-execution descriptor use.
- Cross-container descriptor use.
- Access after revocation.
- Access after expiration.
- Access through a different consumer.
- Attempt to convert opaque reference into a physical path.
- Attempt to access delivery files through WorkspaceManager.
- Attempt to include delivery files in Git operations.

### 19.5 Agent boundary tests

Verify agents cannot:

- List secrets.
- Read secret metadata without an authorized platform use case.
- Read secret material.
- Create secrets.
- Replace secrets.
- Revoke secrets.
- Validate arbitrary grants as trusted.
- Access encryption keys.
- Access internal storage ports.
- Obtain physical secret delivery paths.

Agents may request a capability through an approved workflow, but the platform must independently authorize and execute it.

---

## 20. Cross-Component Integration Tests

### 20.1 Orchestrator

Verify:

- Orchestrator makes authorization decisions.
- SecretManager validates grants.
- SecretManager does not independently approve access.
- Grants contain the required scope.
- Invalid grant requests are rejected.
- Emergency revocation coordination is delegated correctly.
- Human approval requirements cannot be bypassed by agents.
- SecretManager cannot expand a grant.

### 20.2 Configuration Management

Verify:

- Configuration stores `SecretReference` values.
- Configuration snapshots contain no secret values.
- SecretManager validates reference existence and semantic compatibility.
- Configuration Management does not decrypt secrets.
- Configuration changes do not silently modify already running execution delivery associations.
- Production secrets cannot be accessed from development or test contexts without explicit authorization.

### 20.3 LLMService

Verify:

- Provider initialization uses the trusted in-process delivery boundary.
- Exact secret version is pinned to provider configuration.
- Provider lifecycle remains owned by LLMService.
- SecretManager does not perform provider retries.
- Provider initialization errors do not expose credentials.
- Provider shutdown and secret delivery cleanup are coordinated through the appropriate platform lifecycle.

### 20.4 AgentManager and ContextBuilder

Verify:

- AgentManager never receives secret values in execution snapshots.
- ContextBuilder never includes secret values in agent context.
- Agents cannot retrieve credentials through tool results.
- Agent-generated content cannot forge a trusted delivery grant.
- Secret references in configuration do not become implicit agent capabilities.

### 20.5 ExecutionController

Verify:

- ExecutionController coordinates delivery preparation for authorized container executions.
- Required delivery preparation completes before execution starts.
- Unknown preparation outcome prevents unsafe execution.
- ExecutionController supplies trusted termination evidence.
- SecretManager does not control process lifecycle.
- ExecutionController cannot claim cleanup without adapter confirmation.
- The approved ExecutionController contracts remain unchanged unless explicitly amended.

### 20.6 WorkspaceManager

Verify:

- Secret material is stored separately from workspace content.
- Workspace preparation does not implicitly grant secret access.
- Workspace cleanup does not replace secret delivery cleanup.
- Secret cleanup does not delete workspace data.
- Workspace snapshots contain no secret values or physical delivery paths.
- Existing Git access contracts are unaffected.

### 20.7 Event Infrastructure

Verify:

- SecretManager publishes through the shared EventPublisher.
- Outbox intent is persisted consistently with producer state.
- Consumers receive no secret material.
- Events do not authorize operations.
- At-least-once publication does not produce duplicate logical secret operations.
- Unknown outcomes remain represented accurately.

---

## 21. End-to-End Test Scenarios

### 21.1 Create and inspect a secret

1. Submit a synthetic secret through the protected input boundary.
2. Create the secret.
3. Verify initial version.
4. Retrieve metadata.
5. Inspect encrypted storage.
6. Verify plaintext is absent from SQLite and logs.
7. Verify the creation event contains metadata only.

### 21.2 Replace a secret

1. Create a secret.
2. Record its initial version.
3. Replace the value.
4. Verify a new immutable version exists.
5. Verify the previous version remains unchanged.
6. Verify the current version advances.
7. Verify an authorized delivery can use the exact new version.

### 21.3 Authorized in-process delivery

1. Create an active secret.
2. Obtain a trusted grant from the Orchestrator test double.
3. Submit a delivery request.
4. Verify grant scope.
5. Deliver to an authorized consumer.
6. Verify the consumer receives the material.
7. Verify the public result contains no value.
8. Verify delivery state and event records.

### 21.4 Reject unauthorized delivery

1. Create an active secret.
2. Prepare a grant for consumer A.
3. Submit a delivery request from consumer B.
4. Verify rejection.
5. Verify no decryption occurs.
6. Verify no delivery is created.
7. Verify the failure is sanitized.

### 21.5 Container delivery and cleanup

1. Create a secret.
2. Obtain an execution-specific grant.
3. Prepare delivery for execution A.
4. Verify opaque access reference.
5. Verify execution A can access the intended material.
6. Verify execution B cannot access it.
7. Confirm execution A termination through trusted evidence.
8. Revoke access.
9. Clean the delivery.
10. Verify cleanup confirmation and final state.

### 21.6 Revocation with an active execution

1. Create a secret.
2. Prepare an active container delivery.
3. Revoke the secret.
4. Verify new delivery requests are rejected.
5. Verify the active delivery remains tracked.
6. Verify Orchestrator is notified.
7. Simulate execution termination or approved intervention.
8. Revoke delivery access.
9. Supply trusted evidence.
10. Verify cleanup completes only after confirmation.

### 21.7 Recovery after platform restart

1. Create a secret.
2. Start a delivery operation.
3. Interrupt the process at a controlled failure point.
4. Reconstruct SecretManager using the same persistent storage.
5. Run recovery.
6. Verify operation identity and state.
7. Verify delivery and encrypted storage consistency.
8. Verify no duplicate operation is created.
9. Run recovery again.
10. Verify idempotent behavior.

### 21.8 Prevent secret leakage

1. Create a secret with a unique synthetic sentinel value.
2. Execute creation, replacement, delivery, revocation and cleanup.
3. Capture results, events, logs, exceptions, traces and diagnostics.
4. Serialize all ordinary public outputs.
5. Search every captured surface for the sentinel.
6. Verify no occurrence exists outside the explicitly authorized trusted consumer boundary.

---

## 22. Performance and Reliability Tests

Performance testing must focus on the expected local MVP workload.

### 22.1 Metadata operations

Measure:

- Create metadata latency.
- Metadata lookup latency.
- Listing latency.
- Version lookup latency.
- Revocation latency.

### 22.2 Cryptographic operations

Measure:

- Encryption latency.
- Decryption latency.
- Key protection and recovery latency.
- Behavior with multiple concurrent operations.

Do not weaken encryption or integrity verification to improve throughput.

### 22.3 Delivery operations

Measure:

- Grant validation latency.
- In-process delivery latency.
- Container preparation latency.
- Revocation latency.
- Cleanup latency.

Separate platform coordination time from filesystem and infrastructure adapter time.

### 22.4 Concurrency and contention

Measure and verify:

- Concurrent secret creation.
- Concurrent replacement.
- Concurrent revocation and delivery preparation.
- Concurrent grant consumption.
- Concurrent cleanup.
- Recovery while other operations are pending.

The primary acceptance criterion is consistency and security, not maximum throughput.

No fixed numerical performance target is established at this stage. Targets should be defined after representative local workloads are available.

---

## 23. Test Infrastructure and Tooling

### 23.1 Database fixtures

Provide:

- In-memory SQLite for isolated tests where appropriate.
- Temporary file-backed SQLite for persistence and restart tests.
- Transaction failure injection.
- Concurrent transaction scenarios.
- Outbox failure injection.

File-backed SQLite must be used for tests that verify component reconstruction.

### 23.2 Encrypted storage fixtures

Provide:

- Isolated temporary secret storage root.
- Multiple independent secret versions.
- Corrupted ciphertext fixtures.
- Missing file fixtures.
- Permission failure fixtures.
- Path traversal fixtures.
- Partial write and deletion scenarios.

Tests must never use actual credentials.

### 23.3 Cryptographic fixtures

Provide:

- Deterministic test keys.
- Controlled key protection adapter.
- Encryption and decryption failure injection.
- Integrity verification failure injection.
- Wrong-key scenarios.
- Key recovery interruption scenarios.

Production cryptographic algorithms must not be replaced by insecure test algorithms in production code.

### 23.4 Consumer fixtures

Provide:

- Authorized in-process consumer.
- Unauthorized consumer.
- Consumer that completes successfully.
- Consumer that fails before consuming material.
- Consumer that fails after receiving material.
- Consumer with an uncertain outcome.
- Consumer that attempts serialization or logging.

### 23.5 Execution fixtures

Provide:

- Fake ExecutionController.
- Fake execution adapter.
- Fake container delivery adapter.
- Trusted termination evidence factory.
- Execution uncertainty scenarios.
- Temporary material cleanup controls.

### 23.6 Leakage detection

Provide a reusable test utility that:

1. Generates unique synthetic sentinel values.
2. Captures public results.
3. Captures structured logs and events.
4. Captures exceptions and diagnostic output.
5. Serializes eligible outputs.
6. Searches for the sentinel.
7. Reports the exact surface where leakage occurred without printing the sentinel itself.

The utility must never print the test secret in its own failure report.

---

## 24. Test Coverage and Quality Gates

### 24.1 Functional coverage

Every public SecretManager method must have:

- Successful scenario coverage.
- Invalid input coverage.
- Relevant lifecycle conflict coverage.
- Failure coverage.
- Idempotency coverage where applicable.
- Persistence coverage where applicable.

### 24.2 Security coverage

All critical security invariants must have explicit tests.

No critical security invariant may be accepted solely on the basis of code review.

### 24.3 Lifecycle coverage

Every `SecretStatus`, `SecretOperationStatus` and `SecretDeliveryStatus` must have representative tests.

Every permitted transition must have at least one positive test.

Every prohibited transition must have at least one negative test.

### 24.4 Recovery coverage

Every identified interruption boundary must have a deterministic fault-injection test.

Unknown outcomes must have explicit tests demonstrating preservation of uncertainty.

### 24.5 Isolation coverage

Mandatory isolation tests include:

- Secret-to-secret storage isolation.
- Consumer isolation.
- Project and task scope isolation.
- Execution isolation.
- Container isolation.
- Workspace separation.
- Git and artifact separation.
- Host filesystem containment.

### 24.6 Release acceptance criteria

SecretManager is eligible for MVP acceptance only when:

1. All public interface contracts are implemented and tested.
2. Secret values never appear in ordinary public results.
3. Secret values never appear in logs, events, diagnostics or exceptions.
4. Immutable version semantics are verified.
5. Revocation prevents new deliveries.
6. Authorization grants are authenticated and scope-checked.
7. Replay protection and bounded grant use are enforced.
8. In-process delivery is restricted to trusted consumers.
9. Container delivery is execution-specific and opaque.
10. No public contract exposes physical host paths.
11. Cleanup requires trusted evidence.
12. Timeout and unknown execution states do not authorize cleanup.
13. SQLite and encrypted storage remain consistent.
14. Idempotency and optimistic concurrency tests pass.
15. Recovery tests pass for all critical interruption boundaries.
16. Transactional Outbox integration tests pass.
17. Orchestrator integration tests confirm centralized authorization.
18. ExecutionController and WorkspaceManager boundaries remain intact.
19. Windows DPAPI integration tests pass in the supported environment.
20. No unresolved critical or high-severity security or data-loss defect remains.

---

## 25. Test Execution Strategy

### 25.1 During development

Recommended order:

1. Domain and contract tests.
2. Secret metadata and version tests.
3. Encryption and storage adapter tests.
4. Authorization grant tests.
5. In-process delivery tests.
6. Container delivery tests.
7. Revocation and cleanup tests.
8. Persistence and concurrency tests.
9. Recovery and fault-injection tests.
10. Security and leakage tests.

### 25.2 Before component integration

Run:

1. Complete public interface test suite.
2. Authorization and grant replay tests.
3. Encryption and storage integration tests.
4. Delivery isolation tests.
5. Cleanup evidence tests.
6. Recovery tests.
7. EventPublisher and Outbox integration tests.

### 25.3 Before MVP release

Run:

1. Full SecretManager test suite.
2. Windows DPAPI integration suite.
3. In-process delivery integration tests.
4. Container delivery integration tests in the supported environment.
5. Cross-component integration tests.
6. Complete leakage detection suite.
7. Persistence restart and recovery scenarios.
8. Concurrency and idempotency scenarios.
9. Final security review.
10. All release acceptance criteria.

The ordinary test suite must not require network access, live external provider credentials or production secrets.

Infrastructure-specific integration tests may require controlled Docker and Windows environments.

---

## 26. Test Reporting

Test reports should identify:

- Test identifier.
- Test level.
- Component or internal service.
- Contract or invariant being verified.
- Scenario and expected behavior.
- Actual result.
- Failure classification.
- Secret identifier where safe.
- Secret version reference where safe.
- Delivery identifier.
- Execution identifier where applicable.
- Operation identifier.
- Correlation identifier.
- Injected interruption point where applicable.

Reports must never include:

- Secret values.
- Encryption keys.
- Decrypted material.
- Authorization integrity proofs.
- Temporary physical paths.
- Raw cryptographic exception details.
- Credentials or provider configuration containing sensitive values.

Security test failures must identify the affected output surface without reproducing the leaked value.

---

## 27. Deferred Testing Considerations

The following areas require additional tests when their implementation contracts are finalized:

1. Exact cryptographic key hierarchy and rotation protocol.
2. Historical encrypted version retention and secure deletion.
3. Exact grant signing and authenticity mechanism.
4. Grant bounded-use count and atomic consumption protocol.
5. Concrete `SecretMaterial` implementation and lifetime guarantees.
6. Exact ownership and invocation point of `ExecutionSecretDeliveryPort`.
7. Detailed mapping of execution termination evidence to cleanup evidence.
8. Container temporary storage and mount configuration.
9. Host restart and orphaned temporary material cleanup.
10. Backup and restore of protected key material.
11. Audit retention and metadata retention policy.
12. Protected secret-entry UI implementation.
13. Concrete authorization grant revocation propagation.
14. Provider credential rotation behavior for already initialized LLM provider instances.

These deferred tests must not weaken the mandatory security, isolation, uncertainty and cleanup invariants established by this strategy.

---

## 28. Status and Change Control

This document defines version `0.1` of the SecretManager test strategy.

It is submitted for review and approval.

Changes to public contracts, authorization semantics, secret delivery mechanisms, lifecycle behavior or security invariants must be reflected in the corresponding architecture and interface documents before this test strategy is updated.

Implementation-specific test details may evolve as long as the quality objectives and mandatory acceptance criteria remain satisfied.

---

## 29. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial SecretManager test strategy |

---

**End of document**