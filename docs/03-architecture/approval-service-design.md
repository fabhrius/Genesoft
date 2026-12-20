# ApprovalService — Architectural Design

**Project:** AI-Software-Development-Team  
**Document:** ApprovalService Architectural Design  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Proposed  
**Destination:** `docs/03-architecture/approval-service-design.md`

---

## 1. Purpose

ApprovalService is the platform component responsible for managing human approval requests and their decisions.

Its purpose is to provide a centralized, authoritative and traceable mechanism for requesting, recording, consulting and validating human approvals.

ApprovalService ensures that operations requiring human approval cannot proceed merely because an agent, the Director or another platform component recommends or assumes that an approval has been granted.

The component must preserve the relationship between each approval request and the exact artifact version to which the request applies.

An approval granted for one artifact version must never be automatically extended to a later version.

## 2. Architectural Position

ApprovalService is an independent application component within the platform's application layer.

It owns approval-related business operations and their persistence.

It does not own:

- Project identity or administrative information.
- Project lifecycle phases or operational status.
- Task state, dependencies or activation.
- Artifact content or artifact version creation.
- Agent lifecycle or invocation.
- Workflow progression.
- Authorization policy for the platform.
- User authentication or identity management.
- Technical execution.

The component interacts with other platform services through their declared public interfaces.

### 2.1 Relationship with other components

| Component | Relationship |
|---|---|
| ProjectService | Provides authoritative project information and references |
| WorkflowService | Owns project lifecycle state and validates transitions |
| TaskService | Owns task state and business operations |
| ArtifactRepository | Provides authoritative artifact identity and version information |
| Orchestrator | Controls authorization and coordinates privileged operations |
| WorkflowCoordinator | Coordinates workflow actions and consults approval state |
| EventPublisher | Publishes approval-related events through existing event infrastructure |
| ConfigurationService | Provides applicable platform configuration |
| User interface | Presents approval requests and collects human decisions |

ApprovalService must not introduce alternative implementations of these responsibilities.

## 3. Responsibilities

ApprovalService is responsible for:

1. Creating approval requests.
2. Identifying the exact artifact and version requiring approval.
3. Recording the reason for requesting approval.
4. Recording a summary of the changes or content to be reviewed.
5. Identifying the requesting agent or platform component.
6. Recording the request timestamp.
7. Exposing pending approval requests.
8. Retrieving individual approval records.
9. Recording human decisions.
10. Validating that a decision applies to a pending request.
11. Recording comments associated with a decision.
12. Maintaining approval history.
13. Preserving the identity of the human decision-maker.
14. Preventing duplicate or conflicting decisions.
15. Enforcing optimistic concurrency.
16. Supporting idempotent approval operations.
17. Publishing approval-related events.
18. Supporting recovery of interrupted operations.
19. Providing traceability between approval requests, decisions and artifact versions.

## 4. Non-Responsibilities

ApprovalService must not:

- Approve an artifact automatically.
- Reject an artifact automatically.
- Request changes based solely on an LLM recommendation.
- Treat an agent recommendation as a human decision.
- Infer approval from silence or absence of rejection.
- Modify artifact content.
- Create artifact versions.
- Decide whether an artifact is technically correct.
- Decide whether a task can be activated.
- Advance project lifecycle phases.
- Change project operational status.
- Execute workflow transitions.
- Invoke agents.
- Execute tools.
- Perform technical operations.
- Bypass Orchestrator authorization.
- Authenticate users independently.
- Implement its own user-management system.
- Replace the existing Event Log or Transactional Outbox infrastructure.

ApprovalService records and validates approval decisions. Other components determine what actions may follow those decisions.

## 5. Approval Domain Model

### 5.1 ApprovalRequest

An approval request represents a request for a human decision about a specific artifact version.

Conceptually, it contains:

| Attribute | Description |
|---|---|
| `approval_id` | Unique approval identifier |
| `project_id` | Project associated with the approval |
| `artifact_id` | Exact artifact being reviewed |
| `artifact_version` | Exact version being reviewed |
| `reason` | Reason for requesting approval |
| `summary` | Summary of the content or changes to review |
| `requested_by` | Agent or platform component requesting approval |
| `requested_at` | Request creation timestamp |
| `status` | Current approval status |
| `decision` | Recorded human decision, if any |
| `decided_by` | Identity of the human decision-maker |
| `decided_at` | Decision timestamp |
| `comments` | Comments associated with the decision |
| `version` | Approval record version for optimistic concurrency |

The exact immutable data structures will be defined in the interface specification.

### 5.2 Artifact identity and version

Every approval request must reference:

- A valid project.
- A valid artifact.
- An exact artifact version.

The artifact version is part of the approval's identity and scope.

ApprovalService must not accept a request that identifies only an artifact without specifying the version.

The artifact content itself remains owned by the artifact-management component.

ApprovalService stores the reference and the version required to establish exactly what was submitted for approval.

Where available, an immutable artifact reference or content digest may be retained to strengthen traceability.

The authoritative artifact-management component remains responsible for establishing artifact identity and version validity.

### 5.3 Approval status

The proposed MVP approval statuses are:

| Status | Meaning |
|---|---|
| `PENDING` | The request is awaiting a human decision |
| `APPROVED` | The human decision-maker approved the requested artifact version |
| `REJECTED` | The human decision-maker rejected the requested artifact version |
| `CHANGES_REQUESTED` | The human decision-maker requested modifications before approval |

`APPROVED`, `REJECTED` and `CHANGES_REQUESTED` are terminal decision states for an individual approval request in the MVP.

A new review cycle requires a new approval request.

This preserves the history of the previous decision and prevents a previous approval record from being silently reused.

### 5.4 Approval decision

The supported human decisions are:

- `APPROVE`
- `REJECT`
- `REQUEST_CHANGES`

The decision is recorded together with:

- Approval identifier.
- Decision-maker identity.
- Decision timestamp.
- Optional comments.
- Expected approval record version.
- Relevant request metadata.

The mapping between decision and resulting status is:

| Decision | Resulting status |
|---|---|
| `APPROVE` | `APPROVED` |
| `REJECT` | `REJECTED` |
| `REQUEST_CHANGES` | `CHANGES_REQUESTED` |

ApprovalService must not accept any other decision in the MVP.

### 5.5 Decision immutability

Once a decision has been recorded successfully:

- The decision cannot be overwritten.
- The decision-maker identity cannot be changed.
- The decision timestamp cannot be changed.
- The original comments cannot be silently replaced.
- The approval record remains available for historical consultation.

If a new review is required, a new approval request must be created.

This avoids losing the history of decisions and makes approval records auditable.

## 6. Approval Lifecycle

### 6.1 Request creation

The approval lifecycle begins when an authorized component requests approval for an artifact version.

The request must identify:

- Project.
- Artifact.
- Exact artifact version.
- Reason for approval.
- Review summary.
- Requesting component.
- Request metadata.

ApprovalService validates the request and verifies the relevant references through the responsible components.

If valid, it creates a new approval record with status `PENDING`.

The request must be persisted before the corresponding event is published.

### 6.2 Pending approval

While an approval is pending:

- The request is available for consultation.
- The user interface may present it to an authorized human.
- The artifact version remains fixed.
- No approval is inferred from the passage of time.
- No agent or Director may substitute its own decision.
- WorkflowCoordinator may identify the pending approval as a workflow condition.

ApprovalService does not independently decide which project phase should wait for the approval.

That decision belongs to WorkflowService and WorkflowCoordinator.

### 6.3 Decision recording

A human decision is submitted through the authorized application-service command path.

ApprovalService validates:

1. The approval request exists.
2. The request is still pending.
3. The decision type is supported.
4. The expected approval version is current.
5. The decision-maker identity is available from trusted authorization context.
6. The request metadata is valid.
7. The operation has not already been applied.

If validation succeeds, the decision is persisted.

The approval status is updated according to the decision mapping.

An approval event is published through the existing event infrastructure.

### 6.4 After a decision

After a decision:

- The approval record is available for consultation.
- Its decision is immutable.
- WorkflowCoordinator can reevaluate the affected workflow.
- WorkflowService may validate a subsequent lifecycle transition.
- Other components may use the result according to their responsibilities.

ApprovalService does not directly trigger project progression.

### 6.5 New artifact version

When an artifact is modified and a new version is created:

- The previous approval remains associated with its original version.
- The previous decision remains in the historical record.
- Approval of the previous version does not imply approval of the new version.
- A new approval request is required when the new version requires human approval.

ApprovalService must not automatically change the artifact version associated with an existing request.

## 7. Internal Architecture

ApprovalService should use a small set of internal components with clear responsibilities.

### 7.1 ApprovalApplicationService

The application-service entry point.

Responsibilities:

- Expose the public ApprovalService interface.
- Coordinate request validation.
- Coordinate approval creation.
- Coordinate decision recording.
- Coordinate approval queries.
- Manage transaction boundaries.
- Coordinate event publication.
- Translate internal outcomes into public operation results.

It must not implement unrelated project, artifact or workflow business rules.

### 7.2 ApprovalValidator

Validates approval requests and decisions.

Responsibilities:

- Validate required request fields.
- Validate decision type.
- Validate approval status.
- Validate artifact and project references through authoritative services.
- Verify that the artifact version is explicitly identified.
- Verify that the approval is eligible for the requested operation.
- Validate decision comments and metadata.
- Reject invalid or inconsistent operations.

ApprovalValidator does not make human approval decisions.

### 7.3 ApprovalLifecycleManager

Coordinates approval lifecycle operations.

Responsibilities:

- Create pending approval records.
- Apply valid human decisions.
- Enforce terminal decision states.
- Preserve decision history.
- Coordinate version checks.
- Prevent conflicting state transitions.

It must not independently authorize users.

### 7.4 ApprovalRepository

Provides persistence operations for approval records.

Responsibilities:

- Create approval records.
- Retrieve approval records.
- List approval records according to supported queries.
- Update records using optimistic concurrency.
- Retrieve pending approvals.
- Preserve historical decisions.

The repository must not implement application authorization or user-interface behavior.

### 7.5 ApprovalHistoryRepository

Provides access to the historical record of approval operations and decisions.

Responsibilities:

- Preserve decision history.
- Record relevant operation transitions.
- Support traceability.
- Support audit queries.
- Preserve the relationship between requests and decisions.

The implementation may use a dedicated repository or a compatible persistence model within ApprovalRepository.

The architecture does not require a separate physical database or independent event infrastructure.

### 7.6 ApprovalOperationRepository

Tracks approval operations that require idempotency and recovery.

Responsibilities:

- Identify repeated logical requests.
- Preserve operation references.
- Track operation outcomes.
- Support reconciliation after interruption.
- Prevent duplicate logical decision application.

It must reuse the platform's established operation and idempotency conventions.

A new general-purpose operation framework must not be introduced solely for ApprovalService.

## 8. Dependencies and Interaction Rules

### 8.1 ProjectService

ApprovalService may consult ProjectService to validate project existence and obtain authoritative project information.

It must not maintain a duplicate project model.

### 8.2 Artifact management

ApprovalService must consult the authoritative artifact-management component to validate:

- Artifact existence.
- Project ownership.
- Exact version existence.
- Availability of the artifact version for review.

ApprovalService stores artifact references and version identifiers, not artifact content.

If artifact-management interfaces are not yet finalized, ApprovalService must depend on an explicit abstraction rather than assuming undocumented operations.

### 8.3 Orchestrator

All privileged approval operations must follow the platform's centralized authorization path.

The Orchestrator is responsible for authorization and coordination.

ApprovalService validates business conditions and executes the authorized operation.

The distinction is important:

- Orchestrator determines whether the operation is authorized.
- ApprovalService determines whether the approval operation is valid in its current business state.

ApprovalService must not duplicate the Orchestrator's authorization policy.

### 8.4 WorkflowCoordinator

WorkflowCoordinator may:

- Request approval creation through the authorized command path.
- Retrieve individual approval records.
- List pending approvals.
- Evaluate whether an approval requirement has been satisfied.
- React to approval-related events.

WorkflowCoordinator must not:

- Record approval decisions directly.
- Modify approval state.
- Infer approval from a recommendation.
- Maintain an independent approval database.
- Treat an approval for another artifact version as valid.

### 8.5 WorkflowService

WorkflowService owns project lifecycle state and transitions.

ApprovalService provides authoritative approval information.

WorkflowService decides whether an approval condition is satisfied for a requested lifecycle transition.

ApprovalService must not advance the project lifecycle itself.

### 8.6 User interface

The user interface presents pending approval requests and collects human decisions.

The interface must display enough information to identify the exact artifact version under review.

The interface must not independently update approval state or write directly to the ApprovalRepository.

Human decisions must be submitted through the authorized application-service path.

## 9. Authorization and Trust Boundaries

ApprovalService must distinguish between the identity of the requester and the identity of the decision-maker.

### 9.1 Requester identity

The requester may be:

- A platform component.
- An agent operating through an authorized platform workflow.
- Another authorized internal process.

The requester is not automatically authorized to decide the approval.

### 9.2 Decision-maker identity

The decision-maker must be a human identity obtained from trusted authorization context.

ApprovalService must not accept an arbitrary agent-generated identity as proof of a human decision.

The platform's authorization mechanism must establish whether the human is allowed to make the decision.

ApprovalService records the trusted identity and validates that the request is still pending.

### 9.3 Agent and Director restrictions

The Director and other agents may:

- Recommend that an artifact be approved.
- Explain reasons for approval or rejection.
- Identify potential defects.
- Prepare information for human review.

They may not:

- Submit an approval decision as a human.
- Change the decision-maker identity.
- Bypass the approval interface or authorized command path.
- Convert a recommendation into an approval record.

### 9.4 Defense in depth

Although Orchestrator owns authorization, ApprovalService must validate the integrity of its inputs and reject invalid operations.

For example:

- A decision for a nonexistent approval must be rejected.
- A decision for an already decided approval must be rejected.
- A decision using a stale expected version must be rejected.
- A decision with missing trusted identity must be rejected.

These checks protect the component's integrity without duplicating the platform's authorization policy.

## 10. Persistence and Consistency

### 10.1 Persistence model

ApprovalService must persist:

- Approval request information.
- Artifact identity and version.
- Requesting component identity.
- Request timestamp.
- Current approval status.
- Human decision.
- Decision-maker identity.
- Decision timestamp.
- Comments.
- Record version.
- Operation metadata required for idempotency and recovery.

The initial implementation uses the platform's existing SQLite persistence strategy.

### 10.2 Optimistic concurrency

Approval updates must use optimistic concurrency.

Each approval record has a version.

Operations that modify an approval must include the expected version.

An update must be rejected when the expected version does not match the current persisted version.

This prevents two concurrent decisions from overwriting one another.

A decision must never be silently applied to a newer approval record after a version mismatch.

### 10.3 Atomic decision persistence

Recording a decision must be atomic with respect to:

- Approval status update.
- Decision information.
- Approval history.
- Event publication intent through the existing Transactional Outbox.

A decision must not become visible as successfully recorded if its required persistence operation failed.

The implementation must use the existing Transactional Outbox approach to avoid losing events after a successful database transaction.

### 10.4 Historical preservation

Approval history must preserve:

- The original request.
- The exact artifact version.
- The final human decision.
- The decision-maker identity.
- Decision comments.
- Relevant operation metadata.
- Timestamps.

A later artifact version or approval request must not overwrite historical information.

## 11. Idempotency and Recovery

### 11.1 Idempotent request creation

Approval request creation must support idempotency.

A repeated logical request must not create multiple equivalent pending approvals unintentionally.

The request identity must be derived from explicit request metadata and stable business references.

The exact key-generation strategy must be defined in the interface specification.

Different legitimate approval cycles must remain distinguishable.

For example, an approval request for artifact version 3 must not be confused with a request for version 4.

### 11.2 Idempotent decision recording

Decision recording must also support idempotency.

The implementation must distinguish:

- A duplicate submission of the same logical decision.
- A conflicting decision.
- A new decision attempt after a confirmed rejection.
- An operation whose outcome is unknown.

A duplicate submission must not create a second logical decision or overwrite the original history.

A conflicting decision must be rejected.

### 11.3 Unknown outcomes

A timeout or communication failure does not prove that a decision was not persisted.

When an operation has an uncertain outcome:

- ApprovalService must preserve the operation reference.
- It must not blindly repeat the operation.
- It must inspect authoritative persisted state.
- It must reconcile the operation before reporting a final outcome.

An uncertain operation must not be reported as successfully rejected or approved without evidence.

### 11.4 Recovery

On startup or during explicit recovery, ApprovalService must be able to identify incomplete operations.

Recovery must:

- Retrieve persisted approval records.
- Inspect incomplete operation records.
- Reconcile uncertain outcomes.
- Preserve confirmed decisions.
- Avoid duplicate decision application.
- Re-establish event publication where required by the Outbox mechanism.

Recovery must not invent or infer a human decision.

## 12. Events

ApprovalService publishes approval-related events using the existing EventPublisher and Event Log infrastructure.

The proposed domain events are:

| Event | Meaning |
|---|---|
| `APPROVAL_REQUESTED` | A new approval request was persisted |
| `APPROVAL_APPROVED` | A human approved the requested artifact version |
| `APPROVAL_REJECTED` | A human rejected the requested artifact version |
| `APPROVAL_CHANGES_REQUESTED` | A human requested changes to the artifact |

Events must contain sufficient references to identify:

- Approval.
- Project.
- Artifact.
- Artifact version.
- Request or decision operation.
- Correlation and causation context.

Decision events must preserve the human decision-maker reference and the decision timestamp.

Events must not include unnecessary artifact content or sensitive information.

ApprovalService must not introduce a separate event broker or independent event-consumer tracking system.

### 12.1 Event publication

Event publication must follow the existing Transactional Outbox pattern.

The approval operation and event publication intent must be persisted consistently.

The event may be delivered more than once.

Consumers must therefore use the existing event identity and idempotent-consumer mechanisms.

### 12.2 Event consumers

WorkflowCoordinator is a relevant consumer of approval events.

Upon receiving an approval event, WorkflowCoordinator may reevaluate the affected project.

The event is a trigger for reevaluation; it is not a substitute for consulting the authoritative approval state.

## 13. Errors and Failure Handling

ApprovalService must provide controlled errors for at least the following situations:

- Invalid approval request.
- Project not found.
- Artifact not found.
- Artifact version not found.
- Artifact version does not belong to the specified project.
- Approval not found.
- Approval is not pending.
- Invalid decision.
- Missing decision-maker identity.
- Unauthorized operation.
- Stale approval version.
- Duplicate or conflicting operation.
- Dependency unavailable.
- Persistence failure.
- Unknown operation outcome.
- Recovery required.
- Internal error.

Error codes must be aligned with the platform-wide error catalogue.

Errors must not expose internal database details, secrets or sensitive authorization information.

A version conflict must be distinguishable from an approval that has already received a decision.

An uncertain operation must remain distinguishable from a confirmed rejection or approval.

## 14. Observability

ApprovalService must produce structured logs and relevant operational metrics.

### 14.1 Structured logging

Relevant fields include:

- `approval_id`
- `project_id`
- `artifact_id`
- `artifact_version`
- `operation_id`
- `correlation_id`
- `causation_id`
- Requesting component.
- Decision-maker reference where appropriate.
- Operation type.
- Previous and resulting status.
- Error code.
- Timestamp.

Sensitive information and unnecessary artifact content must not be logged.

### 14.2 Metrics

Initial metrics may include:

- Number of approval requests created.
- Number of pending approvals.
- Number of approvals approved.
- Number of approvals rejected.
- Number of change requests.
- Time spent waiting for human decisions.
- Number of rejected duplicate operations.
- Number of optimistic concurrency conflicts.
- Number of uncertain operations.
- Number of recovery operations.
- Number of dependency failures.

The MVP uses the platform's existing local metrics and diagnostic mechanisms.

External observability infrastructure is not required.

## 15. Configuration

ApprovalService should use the platform's existing configuration system.

Potential configuration parameters include:

- Maximum page size for approval queries.
- Maximum allowed summary length.
- Maximum allowed comments length.
- Operation recovery limits.
- Relevant persistence and transaction settings.

Configuration must be validated during platform initialization.

ApprovalService must not define independent environment or secret-management mechanisms.

The component must not automatically expire pending approvals in the MVP.

Any future expiration policy must be explicit, configurable and compatible with the approval history model.

## 16. Testing Responsibilities

The detailed test strategy will be defined in `approval-service-test-strategy.md`.

At architectural level, testing must cover:

- Approval request validation.
- Artifact and version reference validation.
- Request creation.
- Pending approval queries.
- Decision recording.
- Decision immutability.
- Decision-maker identity preservation.
- Optimistic concurrency.
- Idempotent request creation.
- Idempotent decision recording.
- Conflicting decision handling.
- Event publication.
- Transactional Outbox consistency.
- Persistence recovery.
- Unknown operation reconciliation.
- Authorization boundary enforcement.
- Integration with ProjectService and artifact management.
- Integration with Orchestrator.
- Integration with WorkflowCoordinator and WorkflowService.
- Historical traceability.

Tests must verify that ApprovalService does not implement the responsibilities of dependent components.

## 17. MVP Scope

The initial implementation includes:

- Approval request creation.
- Approval retrieval.
- Pending approval listing.
- Human decision recording.
- Three supported decisions: `APPROVE`, `REJECT` and `REQUEST_CHANGES`.
- Exact artifact-version binding.
- Decision history.
- Optimistic concurrency.
- Idempotent operations.
- SQLite persistence.
- Existing Transactional Outbox integration.
- Approval-related domain events.
- Structured logs and local metrics.
- Recovery of incomplete operations.
- Integration with the Orchestrator authorization path.
- Integration with WorkflowCoordinator.

The MVP does not require:

- Multiple simultaneous approvers.
- Approval quorum policies.
- Approval delegation.
- Approval escalation.
- Automatic approval expiration.
- Scheduled reminders.
- External approval providers.
- Digital signatures.
- Advanced electronic-signature compliance.
- Multi-tenant approval administration.
- Approval templates and configurable approval chains.
- Dynamic approval workflows.
- Independent approval user management.
- A separate distributed event infrastructure.

These capabilities may be considered in future versions.

## 18. Architectural Invariants

The following invariants must always hold:

1. Every approval request identifies one exact artifact version.
2. An approval decision applies only to the version identified by its request.
3. A later artifact version does not inherit an earlier approval.
4. Only a human decision can produce an approval decision.
5. An agent or Director recommendation is not an approval.
6. ApprovalService is the authoritative owner of approval requests and decisions.
7. ApprovalService does not own project lifecycle state.
8. ApprovalService does not own artifact content.
9. ApprovalService does not advance workflow phases.
10. ApprovalService does not activate tasks.
11. Privileged operations follow the centralized Orchestrator authorization path.
12. Approval decisions are immutable once recorded.
13. Concurrent decisions cannot silently overwrite one another.
14. Duplicate operations cannot create duplicate logical decisions.
15. Unknown outcomes must be reconciled before retry.
16. Approval history must remain traceable.
17. Approval events use the existing Event Log and Transactional Outbox infrastructure.
18. WorkflowCoordinator consults authoritative approval information rather than maintaining a duplicate approval state.
19. WorkflowService remains responsible for lifecycle transition validation.
20. No component may infer approval from silence, absence of rejection or an agent recommendation.

## 19. Open Design Points for Interface Specification

The following details must be resolved when preparing the public interface specification:

1. Exact immutable data structures for approval requests and snapshots.
2. Exact operation-result contracts.
3. Request metadata and idempotency-key semantics.
4. Approval query and pagination contracts.
5. Repository update result semantics.
6. Error-code names and alignment with the platform error catalogue.
7. Exact artifact-management interface required for version validation.
8. Exact trusted decision-maker context supplied through the Orchestrator-controlled path.
9. Whether comments are optional for each decision type.
10. Exact recovery interface and operation-tracking contract.
11. Exact event payload contracts.
12. Exact transaction boundaries for decision persistence and Outbox publication.

These points must be resolved in the interface specification without changing the architectural responsibilities established in this document.

---

**End of document**