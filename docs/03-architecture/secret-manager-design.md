# SecretManager — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/secret-manager-design.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

SecretManager is the platform component responsible for the secure storage, lifecycle management and controlled delivery of sensitive values, including credentials, API keys, tokens and other secrets.

Its purpose is to provide platform components with access to the specific secrets they require without exposing secret values to agents, ordinary configuration, logs, events or unauthorized execution environments.

SecretManager is an independent security component.

It does not replace Orchestrator authorization, Configuration Management, LLMService, WorkspaceManager or ExecutionController.

The design follows the security principles already established in:

- `docs/03-architecture/components.md`
- `docs/03-architecture/configuration-management-design.md`
- `docs/04-specifications/configuration-management-interface.md`
- `docs/04-specifications/workspace-manager-interface.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/04-specifications/llm-provider-adapter-interface.md`

## 2. Architectural Principles

SecretManager follows these principles.

### 2.1 Secret ownership

SecretManager is the sole authoritative owner of secret values and their lifecycle.

Other components may retain stable references to secrets but must not maintain independent copies of the authoritative secret records.

### 2.2 Centralized authorization

Orchestrator retains authority over whether a component or execution may use a particular secret.

SecretManager does not independently decide whether an agent, task or operation is authorized.

It verifies that the request to access a secret is accompanied by valid authorization established through the trusted platform authorization flow.

### 2.3 Least privilege

Every secret access must be limited to the minimum required scope.

A grant must identify the secret, authorized consumer or execution, applicable project and permitted purpose.

Authorization for one execution must not implicitly authorize another execution.

### 2.4 No direct agent access

Agents cannot:

- List stored secrets.
- Retrieve secret values.
- Create, modify or revoke secrets.
- Access the encryption key.
- Access the secret storage infrastructure.
- Obtain reusable credentials through tool results or execution context.

An agent may propose that a particular operation requires a secret. The platform must resolve and authorize that requirement independently.

### 2.5 Secret value isolation

Secret values must never appear in:

- Ordinary configuration files.
- Configuration snapshots.
- Agent context.
- LLM prompts or responses.
- Tool arguments or tool results.
- Application events.
- Technical logs.
- Diagnostic reports.
- Exception messages.
- Persistent execution snapshots.

Stable secret references and non-sensitive metadata may be retained where required.

### 2.6 Controlled delivery

A secret must only be delivered to a trusted consumer through an explicit, bounded delivery mechanism.

The delivery mechanism must not expose unrestricted storage access or reusable secret references to agents.

### 2.7 Explicit lifecycle and revocation

Secret creation, replacement, revocation and delivery are explicit operations.

Revocation prevents new grants and deliveries.

The handling of already delivered secrets must follow an explicit execution and security policy.

### 2.8 Recoverability

Secret metadata, encrypted storage and delivery records must survive application restarts.

An interrupted operation must not be interpreted as successful merely because its result cannot be retrieved.

Unknown outcomes must be reconciled before potentially destructive or security-sensitive operations are repeated.

---

## 3. Scope and Responsibilities

### 3.1 Responsibilities

SecretManager is responsible for:

1. Secure storage of secret values.
2. Encryption and decryption through a protected key-management abstraction.
3. Secret identity and metadata management.
4. Secret creation and replacement.
5. Secret revocation.
6. Secret lookup by stable identifier.
7. Validation of secret lifecycle status.
8. Validation of authorization grants issued by the trusted platform.
9. Controlled secret delivery to authorized consumers.
10. Tracking delivery operations and their lifecycle.
11. Cleanup of temporary secret material.
12. Recovery of interrupted secret operations.
13. Protection of secret values in diagnostics and persistence.
14. Reporting operational status without exposing secret material.

### 3.2 Explicit exclusions

SecretManager does not own:

| Responsibility | Authoritative owner |
|---|---|
| Authorization decisions | Orchestrator |
| Human interaction and secret entry | Platform console |
| Human approval records | ApprovalService |
| Ordinary configuration and configuration references | Configuration Management |
| Provider and model definitions | ModelRegistry |
| Provider instance lifecycle | LLMService |
| Agent definitions and implementations | AgentRegistry |
| Agent invocation lifecycle | AgentManager |
| Technical process lifecycle | ExecutionController |
| Workspace storage and workspace lifecycle | WorkspaceManager |
| Docker process isolation | Execution infrastructure |
| Event Log and Outbox | Event Infrastructure |

SecretManager must not duplicate these responsibilities.

### 3.3 MVP scope

The MVP supports:

- Locally stored secrets.
- SQLite metadata persistence.
- Encrypted secret values in local storage.
- Windows DPAPI as the initial operating-system protection mechanism.
- An interchangeable key-protection abstraction.
- Explicit secret creation, replacement and revocation.
- Controlled delivery to trusted platform components.
- Temporary file-based delivery to authorized containers.
- Recovery and cleanup after unexpected shutdowns.

The design must permit additional operating-system protection mechanisms and alternative secret storage implementations in the future.

---

## 4. Domain Model

SecretManager maintains the authoritative identity and lifecycle of each secret.

### 4.1 Secret

A secret represents one logical sensitive value.

Its identity remains stable across replacement operations.

The logical secret record contains:

- `secret_id`
- `name`
- `description`
- `purpose`
- `status`
- `created_at`
- `updated_at`
- `version`
- `metadata`

The secret value is stored separately from the metadata.

Secret metadata must not contain credentials or other sensitive values.

### 4.2 Secret identity

`secret_id` is a stable opaque identifier.

It must not contain:

- The secret value.
- A password.
- An API key.
- A provider credential.
- An encryption key.
- Sensitive information encoded in a readable form.

A secret identifier is a reference, not an authorization capability.

Knowing a `secret_id` must never be sufficient to retrieve or use the corresponding secret.

### 4.3 Secret lifecycle

The initial lifecycle includes:

- `ACTIVE`
- `REVOKED`

`ACTIVE` means the secret may be considered for new authorized uses.

`REVOKED` means the secret cannot be granted for new uses or new deliveries.

A revoked secret remains identifiable for historical inspection and audit.

Revocation must not silently delete historical metadata or rewrite previous delivery records.

### 4.4 Secret replacement

Replacing a secret value creates a new secret version while preserving the logical `secret_id`.

Each version must be distinguishable.

The implementation must ensure that:

- New deliveries use the current active version.
- Existing deliveries retain their original version reference.
- Historical records never expose the old value.
- A replacement does not modify the contents of an existing encrypted version.
- Failed or uncertain replacement operations are reconciled before another replacement is attempted.

The exact version-numbering and retention policies are defined in the interface specification.

### 4.5 Secret metadata and authorization scope

The platform must be able to associate a secret with its permitted usage scope.

Relevant information may include:

- Project associations.
- Intended consumer or component.
- Permitted purpose.
- Execution associations where applicable.
- Creation and revocation history.

These associations do not constitute authorization by themselves.

Orchestrator remains responsible for evaluating the actual operation and granting access.

---

## 5. High-Level Architecture

SecretManager is organized into several logical capabilities.

### 5.1 SecretManager facade

The public application facade exposes the supported secret-management use cases.

It coordinates:

- Secret metadata operations.
- Secret value storage.
- Encryption and decryption.
- Authorization grant validation.
- Secret delivery.
- Operation tracking.
- Recovery.

It does not expose internal repositories, encryption keys or physical storage locations.

### 5.2 SecretCatalogService

Responsible for secret identity and metadata lifecycle.

Responsibilities:

- Create secret records.
- Retrieve secret metadata.
- List authorized metadata records.
- Replace secret versions.
- Revoke secrets.
- Validate lifecycle transitions.
- Enforce optimistic concurrency.

It never returns secret values.

### 5.3 SecretStorageService

Responsible for secure persistence of encrypted secret values.

Responsibilities:

- Store encrypted secret versions.
- Retrieve encrypted values for authorized internal operations.
- Preserve version integrity.
- Prevent unauthorized storage access.
- Handle storage failures and uncertain outcomes.

The storage service must not expose physical storage paths through public contracts.

### 5.4 SecretProtectionService

Responsible for encryption and decryption through an abstract key-protection mechanism.

Responsibilities:

- Protect secret values before persistence.
- Recover the protected encryption material when required.
- Decrypt values only within an authorized delivery operation.
- Validate encryption metadata and integrity.
- Handle key availability and protection failures.

It must not expose encryption keys to application services or agents.

### 5.5 SecretAuthorizationValidator

Validates the trusted authorization information supplied by the platform.

It checks:

- Grant authenticity.
- Grant validity.
- Secret identity and version constraints.
- Consumer identity.
- Project and execution scope.
- Permitted purpose.
- Expiration and revocation constraints.
- Grant reuse restrictions where applicable.

It does not create or approve authorization grants.

The authorization decision remains the responsibility of Orchestrator.

### 5.6 SecretDeliveryCoordinator

Coordinates the controlled delivery of a secret to an authorized consumer.

Responsibilities:

- Validate the authorization grant.
- Confirm that the secret remains active.
- Retrieve the exact authorized secret version.
- Request secure delivery through the appropriate delivery adapter.
- Record delivery metadata.
- Track delivery status.
- Revoke or clean up delivery material when appropriate.
- Preserve uncertainty when delivery or cleanup cannot be confirmed.

It must not return secret values through general-purpose application results.

### 5.7 SecretRecoveryService

Responsible for recovery of interrupted operations and abandoned delivery material.

Responsibilities:

- Inspect incomplete operations.
- Reconcile delivery status.
- Identify expired or abandoned delivery records.
- Request cleanup of temporary material.
- Preserve uncertain operations.
- Prevent reuse of revoked or invalid delivery references.

Recovery must not assume that an unresponsive process has stopped consuming a secret.

---

## 6. Logical Architecture Diagram

```mermaid
flowchart TD
    User[User] --> Console[Platform Console]
    Console --> OR[Orchestrator]

    OR --> SM[SecretManager]

    SM --> Catalog[SecretCatalogService]
    SM --> Storage[SecretStorageService]
    SM --> Protection[SecretProtectionService]
    SM --> Authorization[SecretAuthorizationValidator]
    SM --> Delivery[SecretDeliveryCoordinator]
    SM --> Recovery[SecretRecoveryService]

    Catalog --> Metadata[(SQLite Metadata)]
    Storage --> Encrypted[(Encrypted Secret Storage)]
    Protection --> KeyProtection[OS Key Protection]
    Delivery --> DeliveryAdapter[Secret Delivery Adapters]

    OR --> LLM[LLMService]
    LLM --> Provider[Provider Adapter]

    OR --> EC[ExecutionController]
    EC --> Docker[Execution Infrastructure]
    Docker --> Container[Authorized Container]

    DeliveryAdapter --> Provider
    DeliveryAdapter --> Container

    SM --> Events[EventPublisher]
    Events --> EventLog[Event Infrastructure]
```

The diagram represents logical relationships rather than a requirement that every component directly invokes every other component.

In particular:

- SecretManager does not authorize operations.
- Orchestrator coordinates the authorization flow.
- LLMService remains responsible for provider instances.
- ExecutionController remains responsible for technical process lifecycle.
- Docker remains behind the execution infrastructure boundary.

---

## 7. Secret Storage and Encryption

### 7.1 Separation of metadata and values

Secret metadata and encrypted secret values must be stored separately.

SQLite stores operational metadata, including:

- Secret identity.
- Secret name and purpose.
- Lifecycle status.
- Version references.
- Creation and modification timestamps.
- Authorization scope metadata.
- Delivery operation references.
- Correlation and operation identities.

The secret value must not be stored in plaintext in SQLite.

### 7.2 Encrypted storage

The secret value is encrypted before persistence.

The encrypted representation must include sufficient metadata to support:

- Encryption algorithm identification.
- Encryption format version.
- Protected key reference.
- Initialization or nonce information where required.
- Integrity verification.
- Secret version association.

The implementation must use an established cryptographic library and authenticated encryption.

It must not implement its own cryptographic algorithms.

### 7.3 Key protection

The MVP uses Windows DPAPI to protect the encryption key or key-encryption material.

The architecture introduces an abstract key-protection interface so that the implementation is not coupled to DPAPI.

The abstraction must support:

- Protecting key material.
- Recovering protected key material.
- Reporting unavailable or invalid protection state.
- Handling operating-system protection failures.
- Identifying the protection mechanism and its version.

The protected key material must not be stored alongside plaintext secrets.

The exact key hierarchy and rotation strategy remain implementation decisions to be specified.

### 7.4 Encryption boundaries

Encryption and decryption must occur within trusted platform infrastructure.

Secret values must not be passed through:

- Generic logging facilities.
- Event publishers.
- Configuration serializers.
- Agent context builders.
- General-purpose diagnostic objects.

Decryption should occur as close as practical to the authorized delivery boundary.

### 7.5 Storage failure and integrity

If encrypted data is corrupted, missing or cannot be decrypted:

- The secret must not be returned.
- The operation must report a controlled failure.
- Sensitive cryptographic details must not appear in user-facing errors.
- Diagnostics may contain a stable error category and operation reference.
- The original encrypted data must not be overwritten automatically.

An integrity failure must never be interpreted as an empty or valid secret.

---

## 8. Secret Creation and Replacement

### 8.1 Creation

Only an authenticated user acting through the trusted platform interface may introduce a new secret in the MVP.

The creation flow is:

1. The user selects the secret purpose and scope.
2. The platform receives the secret value through a protected input mechanism.
3. The platform creates a secret creation request.
4. SecretManager validates the request and the trusted user context.
5. SecretManager generates the logical secret identity.
6. SecretProtectionService encrypts the value.
7. SecretStorageService persists the encrypted version.
8. SecretCatalogService persists the metadata.
9. The operation is completed and its result is returned without the secret value.

The secret value must not be copied into ordinary application logs or event payloads during this process.

### 8.2 Replacement

A replacement creates a new immutable secret version.

The replacement flow must:

1. Identify the existing secret.
2. Verify that the secret is eligible for replacement.
3. Verify the expected metadata version.
4. Encrypt the new value.
5. Persist the new encrypted version.
6. Update the current active version reference atomically within the applicable persistence boundary.
7. Preserve historical version references.
8. Record the operation outcome.

The replacement must not expose the previous or new value in its result.

### 8.3 Atomicity

Metadata and encrypted value persistence must not produce an active secret version whose encrypted value is missing or invalid.

Where metadata and encrypted storage cannot participate in the same physical transaction, the implementation must use an explicit operation lifecycle and recovery mechanism.

An uncertain replacement must not cause the platform to assume that either the old or new version is active without reconciliation.

---

## 9. Authorization Model

### 9.1 Orchestrator authority

Orchestrator is responsible for deciding whether a requested secret use is permitted.

The authorization decision must consider, as applicable:

- Authenticated requesting identity.
- Project identity.
- Task identity.
- Execution identity.
- Consumer component.
- Secret identity.
- Secret purpose.
- Operation type.
- Environment.
- Current security policy.
- Human approval requirements.

An agent proposal is not an authorization decision.

### 9.2 Authorization grant

Following a successful authorization decision, Orchestrator provides SecretManager with a trusted authorization grant.

The grant should identify at least:

- Grant identity.
- Secret identity.
- Authorized consumer.
- Project identity where applicable.
- Task or execution identity where applicable.
- Permitted purpose.
- Permitted delivery mechanism or target.
- Expiration or validity constraints.
- Authorization policy or decision reference.
- Correlation identity.

The grant must be issued through a trusted platform boundary.

An arbitrary object supplied by an agent must never be accepted as a valid grant.

### 9.3 Grant validation

SecretManager validates the grant before releasing or delivering a secret.

The validation must establish:

1. The grant was issued by the trusted authorization mechanism.
2. The grant identifies the requested secret.
3. The requesting consumer matches the authorized consumer.
4. The project and execution associations match.
5. The intended purpose is permitted.
6. The grant is within its validity period.
7. The secret is still active.
8. The requested secret version is compatible with the grant.
9. The grant has not been invalidated or consumed where single-use semantics apply.

SecretManager does not expand the grant's permissions.

### 9.4 Grant isolation

A grant for one consumer or execution must not be reused for another.

Grant identifiers must not be treated as secret values, but they must still be protected as authorization artifacts.

They must not be exposed to agents unless a specific contract explicitly requires a safe reference.

### 9.5 Human authorization

Where the operation requires human approval, Orchestrator must verify the corresponding ApprovalService decision before issuing the grant.

SecretManager must not replace human approval with its own policy decision.

---

## 10. Secret Delivery Architecture

Secret delivery is a distinct operation from secret storage and authorization.

A successful authorization does not automatically mean that the secret has been delivered.

### 10.1 Delivery principles

Every delivery must be:

- Explicitly requested.
- Bound to one authorized consumer or execution.
- Associated with a specific secret version.
- Limited to the minimum required lifetime.
- Tracked independently from the secret's lifecycle.
- Revocable or cleanable where the delivery mechanism permits it.

A secret delivery reference must not be equivalent to a reusable secret value.

### 10.2 Trusted in-process consumers

Some platform components require secret values to initialize external clients or establish authenticated connections.

Examples include:

- LLM provider adapters.
- Other trusted infrastructure adapters.

The secret must be delivered through a narrowly scoped trusted interface.

The receiving component must:

- Use the value only for the authorized purpose.
- Avoid retaining unnecessary copies.
- Avoid logging the value.
- Avoid including it in exceptions or diagnostic output.
- Release references and temporary buffers where practical.

Python cannot guarantee reliable zeroization of all immutable string objects or copies.

The design must therefore minimize the lifetime and number of in-memory copies rather than claim perfect memory erasure.

### 10.3 Container delivery

Containers may require credentials for an explicitly authorized task.

The MVP uses protected temporary files rather than general-purpose environment variables.

The logical delivery flow is:

1. Orchestrator authorizes the execution to use a specific secret.
2. ExecutionController coordinates the technical execution.
3. SecretManager validates the corresponding authorization grant.
4. SecretManager retrieves the authorized secret version.
5. A trusted delivery adapter creates temporary protected delivery material.
6. The execution infrastructure exposes the material only to the intended container.
7. The container receives read-only access.
8. The delivery is associated with the execution identity.
9. After confirmed termination, the delivery material is revoked and cleaned.
10. The delivery operation records the cleanup outcome.

The physical host path must never be exposed through public contracts or agent context.

### 10.4 Delivery isolation

Temporary secret material must:

- Be isolated from ordinary workspace files.
- Be accessible only to the authorized execution.
- Use restrictive filesystem permissions.
- Be mounted read-only where supported.
- Avoid inclusion in workspace archives or Git operations.
- Avoid inclusion in build artifacts or application logs.
- Be removed after confirmed termination.
- Be identifiable for recovery after an unexpected shutdown.

The implementation must verify that the container cannot use the delivery reference to access another secret or another execution's delivery material.

### 10.5 No general-purpose secret mounts

The platform must not provide a general directory containing all project secrets.

Each delivery must contain only the secrets explicitly authorized for that operation.

The same principle applies to trusted in-process consumers: a component must not receive unrestricted access to the entire secret catalog.

---

## 11. Revocation and Active Deliveries

Revocation is a security-sensitive operation because secret values may already have been delivered.

### 11.1 New operations

Once revocation is confirmed:

- No new grant may be issued for the secret.
- No new delivery may begin.
- Pending delivery operations must be reconciled.
- New secret resolution attempts must be rejected.

### 11.2 Existing deliveries

Revocation does not automatically prove that a secret has been removed from a process that already received it.

The platform must distinguish:

- Secret lifecycle status.
- Delivery status.
- Consumer or execution status.
- Cleanup status.

These are separate states and must not be collapsed into one status.

### 11.3 Revocation policy

The platform must define an explicit policy for already active deliveries.

Possible actions include:

- Allowing an already authorized operation to finish.
- Requesting termination of the affected execution.
- Revoking the delivery mechanism immediately where technically possible.
- Requiring human intervention when the actual exposure state is uncertain.

The decision belongs to Orchestrator and the applicable security policy.

SecretManager performs the requested revocation and delivery cleanup operations but does not independently decide whether a running task must be terminated.

### 11.4 Emergency revocation

The architecture must support an emergency revocation path.

An emergency revocation may require:

1. Preventing new uses immediately.
2. Identifying active delivery records.
3. Notifying Orchestrator.
4. Requesting termination or isolation of affected executions.
5. Revoking temporary delivery access.
6. Preserving uncertain states until reconciliation.
7. Recording the final known outcome.

A failed cleanup must not restore the secret to `ACTIVE`.

---

## 12. Delivery Lifecycle and Recovery

### 12.1 Delivery records

Every delivery must have an operational record containing non-sensitive information such as:

- Delivery identity.
- Secret identity.
- Secret version reference.
- Consumer identity.
- Project and execution references.
- Authorization grant reference.
- Delivery mechanism.
- Delivery status.
- Creation and expiration timestamps.
- Revocation and cleanup timestamps.
- Operation and correlation identities.

The record must never contain the delivered secret value.

### 12.2 Delivery states

The exact public enumeration will be defined in the interface specification.

The design must distinguish at least:

- Requested.
- Preparing.
- Delivered.
- Revocation requested.
- Revoked.
- Cleanup pending.
- Cleaned.
- Failed.
- Unknown.

A delivery in `UNKNOWN` must not be treated as safely cleaned.

### 12.3 Recovery after application shutdown

On startup, SecretRecoveryService inspects incomplete delivery records.

It must identify:

- Deliveries that were being prepared.
- Deliveries that may have completed but whose result was not persisted.
- Deliveries associated with executions that are still running.
- Deliveries associated with executions whose status is unknown.
- Temporary material that may have been abandoned.
- Revocation operations interrupted before completion.

### 12.4 Execution uncertainty

ExecutionController already defines that `TIMED_OUT` and `UNKNOWN` do not establish process termination.

SecretManager must respect that rule.

If an execution may still be consuming a secret:

- The delivery must not be considered safely cleaned.
- The associated delivery reference must remain unavailable for unrelated executions.
- The platform must attempt to reconcile execution state.
- Cleanup must not be reported as successful without sufficient evidence.
- The secret must not be re-delivered merely because the original operation result is unavailable.

### 12.5 Cleanup evidence

Cleanup must be based on trusted infrastructure observations.

A caller-provided statement that a file or container has been removed is not sufficient evidence by itself.

The delivery adapter must provide evidence appropriate to its mechanism.

The exact evidence contract will be defined during interface design and aligned with ExecutionController's existing termination-evidence model.

---

## 13. Persistence Architecture

### 13.1 Technology

The MVP uses:

- SQLite for secret metadata and operational records.
- Encrypted local storage for secret values.
- Windows DPAPI for initial key protection.

The physical organization of encrypted storage must remain an infrastructure implementation detail.

### 13.2 Logical persistence responsibilities

The persistence model must support:

| Logical record | Purpose |
|---|---|
| Secret metadata | Identity, name, purpose and lifecycle |
| Secret version | Immutable version reference and encrypted-value association |
| Protected key metadata | Protection mechanism and key references |
| Secret operation | Creation, replacement and revocation tracking |
| Authorization reference | Reference to the trusted authorization decision |
| Delivery record | Delivery lifecycle and consumer association |
| Delivery operation | Preparation, revocation and cleanup tracking |
| Recovery metadata | Information required to reconcile incomplete operations |

The exact SQLite schema is deferred to implementation.

### 13.3 Transaction boundaries

Secret metadata and encrypted values must be coordinated so that an active version never references missing or invalid encrypted content.

Delivery operations and their metadata must preserve operation identity across interruptions.

SecretManager must not assume a global transaction across:

- SQLite.
- Encrypted storage.
- Docker.
- ExecutionController.
- External provider clients.

Partial outcomes must be represented explicitly.

### 13.4 Idempotency

Mutating operations must support explicit idempotency semantics.

This includes:

- Secret creation.
- Secret replacement.
- Secret revocation.
- Delivery preparation.
- Delivery revocation.
- Delivery cleanup.

An uncertain operation must be reconciled using its original operation identity.

A new idempotency key must not be generated merely to repeat an operation whose outcome is unknown.

---

## 14. Events and Observability

### 14.1 Event publication

SecretManager uses the shared EventPublisher and Event Infrastructure.

It must not create its own Event Log, Outbox or consumer delivery mechanism.

Potential events include:

- `SECRET_CREATED`
- `SECRET_VERSION_REPLACED`
- `SECRET_REVOKED`
- `SECRET_DELIVERY_REQUESTED`
- `SECRET_DELIVERY_COMPLETED`
- `SECRET_DELIVERY_FAILED`
- `SECRET_DELIVERY_REVOKED`
- `SECRET_DELIVERY_CLEANED`
- `SECRET_DELIVERY_UNKNOWN`
- `SECRET_RECOVERY_REQUIRED`

The final event catalogue will be defined in the interface specification.

### 14.2 Event payload protection

Events may contain:

- Secret identity.
- Secret version reference.
- Delivery identity.
- Operation identity.
- Consumer and execution references where appropriate.
- Lifecycle status.
- Correlation and causation references.

Events must never contain:

- Secret values.
- Encryption keys.
- Plaintext credentials.
- Decrypted material.
- Authorization artifacts that permit secret retrieval.
- Temporary filesystem paths.
- Sensitive provider connection details.

Events report persisted facts; they do not authorize secret use.

### 14.3 Technical logging

Logs may include:

- Operation identity.
- Secret identity.
- Secret version reference.
- Delivery identity.
- Consumer identity.
- Error category.
- Correlation identity.
- Operation status.

Logs must never contain secret values or cryptographic key material.

Exception handling must prevent sensitive values from being included in traceback messages or formatted error details.

### 14.4 Diagnostics

Diagnostics should distinguish:

- Secret metadata unavailable.
- Encrypted value unavailable.
- Key protection unavailable.
- Integrity verification failure.
- Authorization grant invalid.
- Secret revoked.
- Delivery preparation failed.
- Delivery outcome unknown.
- Cleanup pending.
- Cleanup outcome unknown.

Diagnostic reports must provide enough information for recovery without revealing sensitive data.

---

## 15. Integration with Other Components

### 15.1 Orchestrator

Orchestrator:

- Determines whether a secret may be used.
- Verifies the relevant project, task and execution context.
- Applies security policy.
- Verifies human approval where required.
- Issues trusted authorization grants.
- Coordinates revocation and emergency response.

SecretManager validates and executes the authorized secret operation.

It does not authorize agents independently.

### 15.2 Configuration Management

Configuration Management may store stable secret identifiers in configuration values.

It must not:

- Resolve secret values.
- Decrypt secrets.
- Deliver secrets.
- Store encrypted secret values.
- Duplicate secret metadata.

Semantic validation of a secret reference is delegated to SecretManager.

Configuration snapshots retain the secret reference, never the secret value.

### 15.3 LLMService

LLMService owns provider instance configuration and lifecycle.

Provider adapters do not obtain or manage secrets independently.

The integration flow is:

1. Orchestrator authorizes the required provider credential use.
2. LLMService requests the authorized secret through the platform integration.
3. SecretManager validates the grant and retrieves the appropriate secret version.
4. The trusted provider initialization path receives only the required credential material.
5. The provider adapter uses the credential without exposing it to the agent or tool loop.

A provider configuration change must not silently alter an already running provider instance.

A new instance must use the appropriate active configuration and secret version.

The precise interaction between provider instance creation, secret version pinning and credential rotation will be specified in the interface design.

### 15.4 AgentManager and agents

AgentManager may coordinate an operation requiring a secret through Orchestrator.

Agents must never receive secret values through:

- AgentExecutionSnapshot.
- ContextBuilder.
- LLM request messages.
- Tool results.
- Agent logs.

The platform must not interpret an agent-generated secret identifier as authorization.

### 15.5 ExecutionController

ExecutionController remains responsible for the technical execution lifecycle.

SecretManager provides controlled secret delivery capabilities required by authorized executions.

The integration must preserve:

- Exact execution identity.
- Exact secret version.
- Explicit delivery lifecycle.
- Evidence-based cleanup.
- Execution uncertainty handling.

Any additional execution-adapter dependency must be introduced through a narrow port and coordinated with the existing ExecutionController interface.

This design does not silently modify the approved `WorkspaceManagerPort` or `ExecutionAdapter` contracts.

### 15.6 WorkspaceManager

Secret delivery storage must remain separate from ordinary workspace storage.

WorkspaceManager continues to own workspace lifecycle and filesystem isolation.

SecretManager must not use ordinary workspace files as a general-purpose secret store.

A secret delivery must not become part of:

- Git commits.
- Workspace source archives.
- ArtifactRepository content.
- Build outputs.
- Project backups that are not explicitly protected for secret storage.

Workspace cleanup and secret delivery cleanup are separate responsibilities.

### 15.7 Event Infrastructure

SecretManager publishes events through the common EventPublisher.

Consumers use event references to coordinate operations through authorized component interfaces.

Event delivery never grants secret access.

---

## 16. Security Architecture

### 16.1 Minimum privilege

Only the platform processes and users that require a specific capability receive it.

The secret catalog, encrypted storage, key protection and delivery mechanisms must have separate access boundaries where practical.

### 16.2 User input protection

The console must provide a protected secret-entry mechanism.

The secret must not be displayed again after successful creation or replacement.

The console must not persist the secret in:

- Browser or application history.
- Ordinary local configuration.
- Debug output.
- Automatically captured form diagnostics.
- Clipboard contents without explicit user action.

### 16.3 Memory exposure

Secret values should remain in memory only for the shortest practical period.

The implementation should:

- Avoid unnecessary copies.
- Avoid global variables and shared mutable state.
- Avoid retaining values in long-lived objects.
- Release references after use.
- Avoid serialization.
- Avoid exception messages containing values.

The platform must not claim guaranteed memory zeroization where Python runtime behavior cannot provide it.

### 16.4 Filesystem protection

Encrypted storage and temporary delivery material must use restrictive permissions.

The implementation must protect against:

- Unauthorized file access.
- Path traversal.
- Symbolic-link attacks.
- Accidental inclusion in project repositories.
- Unauthorized copying.
- Insecure temporary-file creation.
- Exposure through backup or diagnostic tools.

### 16.5 Container protection

Container delivery must enforce:

- Execution-specific access.
- Read-only delivery where possible.
- Restricted filesystem visibility.
- No unrestricted host paths.
- No access to other executions' delivery material.
- Controlled cleanup.
- Minimum container privileges.

Docker is not assumed to provide perfect isolation. The platform must apply the established execution security policies.

### 16.6 Environment isolation

Secrets associated with `DEVELOPMENT`, `TEST` and `PRODUCTION` must remain isolated according to platform policy.

Development and test executions must not obtain production credentials through ordinary configuration overrides or agent proposals.

The active environment is determined by trusted platform context.

### 16.7 Revocation security

Revocation must prevent new secret use even if an old configuration snapshot still references the secret.

A configuration snapshot containing a valid-looking reference does not override the current secret lifecycle status.

### 16.8 Backup protection

Backups containing encrypted secret values or protected key metadata must receive appropriate protection.

A backup must not be considered safely restorable merely because the encrypted files were copied.

Recovery must verify that the necessary operating-system protection material remains available.

The exact backup and restore procedure will be defined in the platform backup and recovery design.

---

## 17. Error Handling

SecretManager returns controlled results and stable error categories.

Possible categories include:

- `SECRET_NOT_FOUND`
- `SECRET_REVOKED`
- `SECRET_VERSION_NOT_FOUND`
- `INVALID_SECRET_REQUEST`
- `UNAUTHORIZED_SECRET_ACCESS`
- `INVALID_AUTHORIZATION_GRANT`
- `EXPIRED_AUTHORIZATION_GRANT`
- `SECRET_STORAGE_ERROR`
- `SECRET_INTEGRITY_ERROR`
- `KEY_PROTECTION_ERROR`
- `SECRET_ENCRYPTION_ERROR`
- `SECRET_DECRYPTION_ERROR`
- `DELIVERY_PREPARATION_FAILED`
- `DELIVERY_REVOCATION_FAILED`
- `DELIVERY_CLEANUP_FAILED`
- `OPERATION_CONFLICT`
- `OPERATION_UNKNOWN`

Error results must not contain:

- Secret values.
- Encryption keys.
- Decrypted data.
- Sensitive storage paths.
- Raw cryptographic exception messages.

Unknown outcomes must remain distinguishable from known failures.

A failed delivery cleanup must not be reported as successful merely because the cleanup request was accepted.

---

## 18. Testing Strategy Alignment

The architecture requires testing at the following levels:

1. **Contract tests:** public request, result, status and identity contracts.
2. **Unit tests:** lifecycle, encryption coordination, authorization validation and delivery decisions.
3. **Component tests:** SecretManager facade and internal service interactions.
4. **Persistence tests:** metadata, encrypted values, version integrity and transaction boundaries.
5. **Concurrency tests:** replacement, revocation, delivery and competing operations.
6. **Recovery tests:** interrupted operations, application restart and abandoned temporary material.
7. **Security tests:** authorization bypass, secret leakage, storage access and filesystem isolation.
8. **Integration tests:** Orchestrator, Configuration Management, LLMService, ExecutionController, Docker and Event Infrastructure.
9. **System tests:** end-to-end secret creation, authorized use, revocation and recovery.

The test strategy will define concrete test cases and fixtures after the interface contracts have been established.

---

## 19. MVP Boundaries

The MVP includes:

- One local SecretManager implementation.
- SQLite metadata persistence.
- Encrypted local secret storage.
- Windows DPAPI key protection.
- Stable secret identifiers.
- Immutable secret versions.
- `ACTIVE` and `REVOKED` lifecycle states.
- User-controlled secret creation and replacement.
- Orchestrator-issued authorization grants.
- Controlled trusted in-process delivery.
- Execution-specific temporary file delivery.
- Read-only container access.
- Delivery tracking and cleanup.
- Recovery after unexpected shutdown.
- Structured diagnostics without secret values.

The MVP does not require:

- Cloud secret vault integration.
- Distributed secret management.
- Enterprise-wide identity federation.
- Hardware Security Module integration.
- Automatic credential rotation with external providers.
- Dynamic secret generation.
- Automatic certificate issuance.
- General-purpose secrets synchronization.
- Kubernetes secret management.
- Distributed execution environments.
- Automatic revocation of credentials at external providers.

These capabilities may be considered later without changing the core ownership and authorization boundaries.

---

## 20. Architectural Decisions and Open Questions

The following decisions require further specification or implementation-level analysis.

### 20.1 Key hierarchy and rotation

The architecture establishes DPAPI as the initial protection mechanism.

The exact key hierarchy, encryption-key rotation process, recovery behavior and migration between protection mechanisms remain to be specified.

### 20.2 Secret version retention

The policy for retaining old encrypted secret versions must be defined.

It must balance recovery and audit requirements against the risk of retaining credentials that are no longer needed.

### 20.3 Authorization grant representation

The exact grant contract remains open.

It must define:

- Grant authenticity.
- Grant expiration.
- Single-use or bounded reuse.
- Consumer binding.
- Execution binding.
- Secret-version binding.
- Revocation behavior.
- Replay protection.

### 20.4 In-process delivery interface

The exact interface for delivering secret material to trusted consumers must be specified.

It should minimize copies and avoid returning secret values through general-purpose public result objects.

### 20.5 Container delivery integration

The existing ExecutionController and ExecutionAdapter contracts do not yet define a dedicated secret-delivery descriptor.

The implementation must determine the narrowest extension required to coordinate secret delivery with the trusted execution infrastructure.

This must not introduce physical host paths into public contracts.

### 20.6 Revocation during active execution

The policy for active deliveries must be made explicit.

In particular:

- Whether ordinary revocation allows existing executions to finish.
- Which emergency conditions require termination.
- How execution termination evidence is obtained.
- What happens when the process state is unknown.

### 20.7 Temporary material cleanup

The implementation must define:

- Temporary storage location.
- Permission model.
- Container mount mechanism.
- Cleanup evidence.
- Recovery after host restart.
- Behavior when Docker or the host filesystem is unavailable.

### 20.8 Backup and restore

The platform must define how encrypted values and DPAPI-protected key material are backed up and restored.

A backup that cannot be decrypted in the intended recovery environment must be treated as incomplete.

### 20.9 Audit and retention

The exact retention period for secret metadata, version references, authorization references and delivery records remains open.

Secret values must never be retained in audit records.

### 20.10 Secret entry and replacement interface

The console and application contracts must define how users submit secret values without exposing them to ordinary logs, browser persistence or generated diagnostics.

---

## 21. Summary of Architectural Responsibilities

| Component | Main responsibility |
|---|---|
| Orchestrator | Authorization decisions and coordination |
| SecretManager | Secret ownership, storage, lifecycle and controlled delivery |
| SecretCatalogService | Secret metadata and version lifecycle |
| SecretStorageService | Encrypted value persistence |
| SecretProtectionService | Encryption and key-protection abstraction |
| SecretAuthorizationValidator | Validation of trusted authorization grants |
| SecretDeliveryCoordinator | Controlled delivery and delivery lifecycle |
| SecretRecoveryService | Recovery and cleanup |
| Configuration Management | Ordinary configuration and stable secret references |
| LLMService | Provider instance lifecycle and credential consumption |
| ExecutionController | Technical execution lifecycle |
| WorkspaceManager | Workspace lifecycle and storage isolation |
| Execution infrastructure | Container isolation and trusted delivery mechanism |
| Event Infrastructure | Common event persistence and publication |

---

## 22. Final Architectural Position

SecretManager is a security-critical infrastructure component.

Its responsibility is not simply to encrypt and store passwords.

It must preserve the complete security boundary between:

1. The user who owns and manages credentials.
2. Orchestrator, which decides whether a use is authorized.
3. SecretManager, which stores and delivers the authorized value.
4. Trusted platform components, which consume the value for a specific purpose.
5. Agents and generated applications, which must not gain unrestricted access to the platform's secret store.

The architecture deliberately separates authorization, storage, delivery and execution lifecycle.

This separation allows the platform to evolve its encryption mechanism, delivery infrastructure and provider integrations without weakening the central security model.