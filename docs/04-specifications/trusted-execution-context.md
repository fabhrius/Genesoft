# TrustedExecutionContext — Specification

**Project:** AI-Software-Development-Team  
**Document:** Trusted Execution Context Specification  
**Version:** 0.1  
**Date:** 2026-12-26  
**Status:** Approved  
**Destination:** `docs/04-specifications/trusted-execution-context.md`

---

## 1. Purpose

This document defines the `TrustedExecutionContext` contract used by application services that require authenticated actor identity and effective authorization information established by the trusted platform execution boundary.

The contract establishes:

- Which information the context carries.
- Which component is responsible for creating it.
- How its authenticity is established and preserved.
- How it is bound to an authorized operation and project scope.
- How it relates to request metadata.
- Which information must never be included.
- How application services must validate and consume it.

The context is a shared application-level contract. It does not belong to a particular business domain or infrastructure implementation.

## 2. Design Principles

The contract follows these principles:

1. **Centralized authorization:** Orchestrator remains responsible for effective authorization.
2. **Trusted provenance:** Context is created only inside the trusted platform execution boundary.
3. **Explicit authorization:** The context identifies the operation that was authorized.
4. **Explicit scope:** Authorization is bound to a defined project scope or platform-wide scope.
5. **Minimal information:** Only information required to establish identity, authorization, and scope is included.
6. **Immutability:** Context instances are immutable after creation.
7. **No duplicated metadata:** Request metadata and trusted execution context have separate responsibilities.
8. **No implicit authority:** Possessing a context does not grant permissions beyond the specific authorized operation and scope it represents.
9. **Defense in depth:** Application services validate that the context matches the requested operation and target entity.
10. **No independent authorization:** Application services do not replace Orchestrator or independently calculate effective permissions.

## 3. Architectural Position

`TrustedExecutionContext` belongs to the shared application contracts:

`src/ai_software_development_team/application/shared/security/`

It is consumed by application services that require trusted authorization information.

The Orchestrator and trusted platform execution infrastructure are responsible for establishing the context.

The dependency direction is:

1. The external entry point obtains authenticated identity from trusted authentication infrastructure.
2. The Orchestrator receives the request through its controlled entry point.
3. AuthorizationService evaluates effective authorization.
4. Platform admission and applicable safety restrictions are evaluated separately.
5. When the operation is authorized and admissible, trusted platform code creates the context.
6. The Orchestrator passes the context to the responsible application service.
7. The application service validates the context against the requested operation and its target scope.

The context must never be constructed from arbitrary user input, agent-generated content, or untrusted request fields.

## 4. Data Contract

### 4.1 TrustedExecutionContext

The initial contract contains the following fields:

```python
@dataclass(frozen=True)
class TrustedExecutionContext:
    actor_id: str
    authorized_operation: str
    project_id: str | None
    authorization_decision_reference: str
```

### 4.2 Field Definitions

| Field | Type | Meaning |
|---|---|---|
| `actor_id` | `str` | Authenticated identity of the actor on whose behalf the operation is executed. |
| `authorized_operation` | `str` | Stable identifier of the operation explicitly authorized by Orchestrator. |
| `project_id` | `str \| None` | Project scope to which the authorization applies. `None` represents a platform-wide scope. |
| `authorization_decision_reference` | `str` | Reference to the persisted authorization decision that established the authorization. |

All string fields must be non-empty and contain valid identifiers.

Whitespace-only values are invalid.

The contract must reject invalid field types.

### 4.3 Actor Identity

`actor_id` identifies the authenticated actor established by the trusted authentication boundary.

It must not be obtained from:

- A request's arbitrary `actor_id` field.
- Agent-generated content.
- Director proposals.
- User-supplied authorization metadata.

The actor identity must remain traceable to the authorization decision.

This contract does not prescribe the internal identity format or authentication provider.

### 4.4 Authorized Operation

`authorized_operation` identifies the specific operation that AuthorizationService allowed.

It is distinct from `operation_id`.

- `authorized_operation` identifies the type of action that was authorized.
- `operation_id` identifies one particular execution or request instance.

For example, two different requests may have different `operation_id` values while referring to the same `authorized_operation`.

The initial WorkflowService operation identifiers are:

| Identifier | Meaning |
|---|---|
| `WORKFLOW_INITIALIZE` | Initialize a project's lifecycle. |
| `WORKFLOW_EVALUATE_TRANSITION` | Evaluate whether a lifecycle transition is permitted. |
| `WORKFLOW_REQUEST_PHASE_TRANSITION` | Request a phase transition. |
| `WORKFLOW_REQUEST_STATUS_TRANSITION` | Request an operational-status transition. |
| `WORKFLOW_CORRECT_STATE` | Request a controlled lifecycle correction. |
| `WORKFLOW_MIGRATE_POLICY` | Request a lifecycle policy migration. |

These identifiers are stable contract values, not user-facing descriptions.

Their implementation must use a controlled definition rather than arbitrary strings supplied by callers.

Adding or changing an operation identifier requires an explicit contract update.

### 4.5 Project Scope

`project_id` identifies the scope for which the operation was authorized.

Two scope categories are supported:

- **Project-scoped:** `project_id` contains the exact project identifier.
- **Platform-wide:** `project_id` is `None`.

A platform-wide scope does not automatically authorize project-specific operations.

For WorkflowService:

- Every operation using this context must have a project scope.
- `project_id` must not be `None`.
- The context's `project_id` must exactly match the `project_id` in the corresponding request.

A mismatch must cause rejection.

The broader contract permits platform-wide scope because other application services may legitimately require authorization for platform-level operations.

### 4.6 Authorization Decision Reference

`authorization_decision_reference` identifies the persistent audit record of the authorization decision.

The reference allows the platform to trace:

- The authenticated actor.
- The requested operation.
- The applicable project and execution scope.
- The authorization decision and its reason.
- The relevant policy or permission configuration.
- The correlation identity associated with the request.

The context contains only the reference.

It must not duplicate the complete authorization audit record.

The reference is not itself a permission, credential, or independently usable capability.

## 5. Request Metadata Separation

Request metadata and `TrustedExecutionContext` have different responsibilities.

### 5.1 Request Metadata

Request metadata belongs to the operation request or its associated operation record.

Depending on the operation, it includes:

- `operation_id`
- `correlation_id`
- `causation_id`
- `expected_version`
- `idempotency_key`

These fields identify and describe the requested operation.

They are not authorization credentials.

### 5.2 Trusted Execution Context

The trusted context carries:

- Authenticated actor identity.
- Authorized operation identity.
- Project scope.
- Authorization decision reference.

These fields establish the authorization information supplied by the trusted platform boundary.

### 5.3 Correlation Identity

`correlation_id` remains exclusively in request metadata.

It must not be duplicated inside `TrustedExecutionContext`.

The combination of the operation request and trusted context preserves the correlation information required by the platform.

The authorization audit record must retain the applicable correlation identity.

This interpretation satisfies both requirements:

- WorkflowService section 3.8, which prohibits unnecessary duplication between request metadata and trusted context.
- WorkflowService section 25, which requires state-changing operations to preserve correlation information.

### 5.4 Operation Identity

`operation_id` remains exclusively in the request or operation record.

It must not be confused with `authorized_operation`.

The former identifies an individual operation instance; the latter identifies the authorized action.

## 6. Immutability and Trust

### 6.1 Immutability

`TrustedExecutionContext` must be immutable after construction.

The implementation must prevent ordinary modification of its fields after creation.

A frozen dataclass is the initial implementation approach.

### 6.2 Immutability Does Not Establish Trust

Immutability protects the integrity of an existing object against accidental modification.

It does not establish that the object was created by a trusted component.

A Python object or serialized representation can be constructed by arbitrary code unless the architecture controls its creation and use.

Therefore:

- A frozen dataclass is not a security boundary.
- A valid object shape does not prove trusted provenance.
- External payloads must never be deserialized directly into a trusted context.
- Only the trusted Orchestrator execution path may create contexts for application-service invocation.

Trust is established by the controlled execution architecture, not by the Python data structure alone.

## 7. Authorization and Operational Admissibility

Authorization and operational admissibility remain separate decisions.

AuthorizationService evaluates whether the actor may perform the requested operation.

PlatformAdmissionController and the applicable safety controls evaluate whether the operation may proceed under current platform conditions.

The context is created only after the required authorization and admission checks succeed.

It does not replace:

- AuthorizationService.
- PlatformAdmissionController.
- EmergencyStopController.
- Application-service business validation.

A valid authorization context does not override an active Emergency Stop or other applicable safety restriction.

Current security revocations and restrictions must be evaluated by the trusted execution boundary before authorizing a new invocation.

## 8. Application-Service Validation

Application services receiving `TrustedExecutionContext` must validate its binding to the request.

At minimum, validation includes:

1. The context is present.
2. The context has the expected contract type.
3. `actor_id` is valid.
4. `authorized_operation` matches the operation being invoked.
5. The scope matches the target entity.
6. `authorization_decision_reference` is valid and non-empty.

For WorkflowService, the service must additionally ensure:

- The context is project-scoped.
- The context project matches the request project.
- The authorized operation matches the invoked WorkflowService method.

A mismatch must be rejected using the applicable platform error contract.

WorkflowService validates the context binding but does not independently calculate effective permissions.

## 9. Context Lifecycle

A context represents the authorization established for a particular invocation.

The trusted platform boundary creates it after the required checks.

It is passed explicitly to the application service and is not stored as mutable global or session state.

It must not be:

- Reconstructed from an agent task context.
- Retrieved from an agent's persistent memory.
- Reused to authorize a different operation.
- Reused for a different project scope.
- Treated as a permanent authorization grant.

A subsequent operation requires its own authorization evaluation and corresponding trusted execution context.

This specification does not introduce an independent expiration mechanism. Current revocations and security restrictions are handled by the trusted authorization boundary before a new invocation is admitted.

## 10. Explicitly Excluded Information

The context must not contain:

- Passwords.
- Access tokens.
- API keys.
- Encryption keys.
- Secret values.
- Raw credentials.
- Complete permission lists.
- Role collections.
- Agent definitions.
- Agent task context.
- LLM prompts or conversation history.
- Project lifecycle state.
- Business entities or domain objects.
- Request-specific `operation_id`.
- Request-specific `correlation_id`.
- Request-specific `causation_id`.
- Expected lifecycle version.
- Idempotency keys.

These values belong to their respective authentication, authorization, request, domain, or execution contracts.

## 11. Relationship with Agent Context

`TrustedExecutionContext` must not be confused with `AgentContext`.

They serve different purposes.

| Aspect | TrustedExecutionContext | AgentContext |
|---|---|---|
| Purpose | Preserve trusted authorization information. | Supply relevant information for an agent task. |
| Consumer | Application services and trusted platform components. | Agent invocation. |
| Creation | Trusted Orchestrator execution boundary. | ContextBuilder. |
| Contains actor identity | Yes | Not as an authorization authority. |
| Contains authorization decision reference | Yes | No. |
| Contains task information | No | Yes. |
| Contains project information | Only project scope | Relevant project context. |
| Grants permissions | No | No. |

AgentContext is governed by the stateless-agent and explicit-context architecture decision (ADR-004).

An agent must never create, modify, or supply `TrustedExecutionContext`.

## 12. Error Handling

Invalid or mismatched trusted context must result in an explicit rejection.

The platform must distinguish at least:

- Missing context.
- Invalid context structure.
- Invalid actor identity.
- Unauthorized operation binding.
- Project-scope mismatch.
- Invalid authorization decision reference.

The implementation must use the established `PlatformError` contract and applicable stable error codes.

It must not expose credentials, secrets, internal authorization data, or sensitive details in user-facing error messages.

A context validation failure must not cause an operation to proceed without authorization.

## 13. Audit and Traceability

The authorization decision remains the authoritative audit record.

The application operation record and lifecycle history preserve their own operation and correlation references according to their respective specifications.

Where applicable, audit records must permit the platform to relate:

- Actor identity.
- Authorized operation.
- Project scope.
- Authorization decision reference.
- Operation identity.
- Correlation identity.
- Causation identity.

The context itself is not a replacement for operation history or authorization audit persistence.

## 14. Security Requirements

1. Only trusted platform code may construct contexts used for application-service invocation.
2. External callers and agents cannot submit trusted contexts.
3. Application services must validate operation and scope binding.
4. Contexts must not be serialized into agent-visible content.
5. Contexts must not contain secrets or raw credentials.
6. A context cannot authorize a different operation or project.
7. Application services must not infer authorization from actor identity alone.
8. Missing, invalid, or unverifiable context must fail closed.
9. Emergency Stop and current security restrictions cannot be bypassed through a context.
10. Authorization decision references must remain traceable to persistent audit records.

## 15. Relationship with Other Specifications

This contract complements the following approved documents:

- `docs/04-specifications/workflow-service-interface.md`
- `docs/04-specifications/orchestrator-interface.md`
- `docs/03-architecture/orchestrator-design.md`
- `docs/03-architecture/architecture-decisions/ADR-004-stateless-agents-and-explicit-context.md`

The following existing requirements remain authoritative:

- WorkflowService is not an authorization service.
- Orchestrator remains responsible for effective authorization.
- Trusted actor identity must originate from the trusted platform execution boundary.
- Request metadata and trusted execution context must not duplicate information unnecessarily.
- AgentContext is built separately by ContextBuilder.
- Business validation remains the responsibility of the owning application service.

If a future change introduces a conflict with an approved specification, the affected specifications must be amended explicitly.

## 16. Implementation Scope

The initial implementation must include:

1. The shared `TrustedExecutionContext` immutable data contract.
2. Validation of its fields and basic structural invariants.
3. Tests for valid and invalid construction.
4. Tests for immutability.
5. Tests for operation and project-scope binding rules where implemented by the consuming service.

The initial implementation does not include:

- Authentication provider integration.
- Authorization policy evaluation.
- Authorization audit persistence.
- Cryptographic signing of context objects.
- Token or credential management.
- Context expiration or refresh.
- Agent context construction.

These responsibilities remain with their respective platform components.

---

**End of document**