# WorkflowService Design Amendment

**Document:** `docs/03-architecture/workflow-service-design-amendment.md`  
**Version:** 0.2  
**Date:** 2026-12-22  
**Status:** Approved  
**Applies to:** `workflow-service-design.md` v0.1

---

## 1. Purpose

This amendment updates the architectural interpretation of `workflow-service-design.md` v0.1 to reflect the lifecycle decisions approved through WP-01 to WP-17.

The original design remains preserved as the architectural baseline. This amendment does not replace the entire document or invalidate its architectural principles.

Its purpose is to:

- Incorporate the approved lifecycle decisions into the architectural design.
- Remove the ambiguity created by statements that still describe resolved decisions as pending.
- Clarify the relationship between the architectural design, lifecycle policy documents, interface contracts, and test strategy.
- Identify the implementation clarifications that legitimately remain open.

This amendment must be read together with the original design and the documents listed in Section 7.

## 2. Scope and precedence

This amendment applies specifically to the lifecycle-related content of `workflow-service-design.md` v0.1.

It supplements or supersedes the corresponding passages in the following areas:

| Original design section | Amendment scope |
|---|---|
| Section 5.2 — Phase progression | Sequential phase progression and restrictions |
| Sections 6.2–6.4 — Lifecycle status and transitions | Approved transition matrix and cross-dimensional invariants |
| Section 7.4 — Prerequisites | Phase-specific prerequisite model |
| Section 12.2 — Initial lifecycle state | Initial phase and status |
| Section 22 — Open Design Decisions | Resolution status and remaining implementation clarifications |
| Conclusion and next-step statements | Current documentation status |

The amendment also establishes architectural interpretations for the decisions in WP-01 through WP-17 where necessary.

If a lifecycle-related statement in the original design conflicts with an explicit decision in this amendment, the approved decision described here takes precedence.

The detailed lifecycle policy documents remain authoritative for policy definitions and their approved versions. The interface specification remains authoritative for public contracts. The test strategy remains authoritative for test coverage and traceability.

This amendment does not authorize changes to those documents or introduce new lifecycle decisions.

## 3. Approved lifecycle model

### 3.1 Initial lifecycle state — WP-01

Every newly initialized project starts with the following lifecycle state:

- Phase: `INITIATION`
- Status: `ACTIVE`

The initial state must be established through the normal WorkflowService lifecycle operation and persisted consistently with its lifecycle history and operation outcome.

The initial state must not be inferred from the existence of a project record alone.

### 3.2 Phase progression — WP-02, WP-03 and WP-04

The ordinary lifecycle path is sequential:

`INITIATION → REQUIREMENTS → ARCHITECTURE → IMPLEMENTATION → VALIDATION → DELIVERY`

Ordinary phase transitions must advance to the next phase in this sequence.

The following rules apply:

1. Ordinary backward transitions are not permitted.
2. Ordinary re-entry into a previously completed phase is not permitted.
3. Ordinary phase skipping is not permitted.
4. A phase transition must satisfy the prerequisites applicable to the target phase.
5. An exceptional transition, if supported in the future, requires an explicit authorized policy and must not be treated as an ordinary lifecycle operation.

Finding a design, implementation, or validation error in a later phase does not automatically move the project back to an earlier phase.

Instead, affected artifacts must be revised through the controlled artifact revision, versioning, approval, and revalidation procedures applicable to them.

The project remains in its current lifecycle phase unless a separately authorized lifecycle operation establishes otherwise.

### 3.3 Lifecycle status model — WP-05 and WP-06

Project status is independent of lifecycle phase.

The approved ordinary transition matrix is:

| Current status | Permitted next statuses |
|---|---|
| `ACTIVE` | `WAITING_APPROVAL`, `BLOCKED`, `PAUSED`, `COMPLETED`, `CANCELLED` |
| `WAITING_APPROVAL` | `ACTIVE`, `BLOCKED`, `PAUSED`, `CANCELLED` |
| `BLOCKED` | `ACTIVE`, `PAUSED`, `CANCELLED` |
| `PAUSED` | `ACTIVE`, `CANCELLED` |
| `COMPLETED` | None |
| `CANCELLED` | None |

`COMPLETED` and `CANCELLED` are terminal statuses for ordinary lifecycle operations.

Direct transitions between `WAITING_APPROVAL` and `BLOCKED` are not permitted.

An exceptional administrative correction is governed by the controlled correction procedure described in Section 3.9. It is not an ordinary status transition and must not weaken terminal-state protections.

### 3.4 Cross-dimensional invariants — WP-07

WorkflowService must enforce consistency between the project's phase and status.

The following invariants apply:

- `WAITING_APPROVAL` requires at least one persisted, pending approval request that is required by policy and actually prevents a relevant project action from proceeding.
- `BLOCKED` requires at least one active, verified blocker that prevents ordinary progression.
- `PAUSED` prevents new ordinary project activities but does not establish that existing technical executions have terminated.
- `COMPLETED` is valid only in the `DELIVERY` phase and only when all mandatory completion conditions are satisfied.
- `CANCELLED` prevents ordinary project progression.
- A task-level `BLOCKED` status does not automatically make the project `BLOCKED`.
- A project may have multiple active blockers or multiple pending approvals.
- A project must not leave `BLOCKED` while any blocker that prevents ordinary progression remains active.
- A project must not leave `WAITING_APPROVAL` while any approval that blocks ordinary progression remains pending.

The simultaneous presence of approval and blocker conditions requires an explicit reconciliation strategy. It must not be resolved by introducing an implicit transition between `WAITING_APPROVAL` and `BLOCKED`.

The precise reconciliation behavior remains an implementation clarification, as described in Section 8.

## 4. Lifecycle prerequisites and evidence

### 4.1 Phase-specific prerequisites — WP-08

Each ordinary phase transition must evaluate the prerequisites applicable to the target phase.

Prerequisites are classified as:

- **Mandatory:** must be satisfied for the transition to proceed.
- **Conditional:** apply only when an approved policy or configuration makes them applicable.

Conditional prerequisites must be determined by approved policies and configuration. They must not be selected, waived, or reinterpreted autonomously by agents.

The initial prerequisite model is:

| Transition | Prerequisite categories |
|---|---|
| `INITIATION` → `REQUIREMENTS` | Required initial project information and mandatory initiation tasks |
| `REQUIREMENTS` → `ARCHITECTURE` | Required requirements artifacts, applicable tasks, and applicable approvals |
| `ARCHITECTURE` → `IMPLEMENTATION` | Required architecture artifacts, applicable tasks, and applicable approvals |
| `IMPLEMENTATION` → `VALIDATION` | Completed implementation and integration work, required artifacts, and mandatory implementation tasks |
| `VALIDATION` → `DELIVERY` | Successful mandatory validations, resolved blocking defects, required evidence, and applicable approvals |

The concrete prerequisite definitions and their applicability are governed by the active approved lifecycle policy.

WorkflowService evaluates the applicable prerequisites; it does not delegate the authority to decide whether a prerequisite can be waived to an agent.

### 4.2 Evidence freshness — WP-09

Lifecycle decisions must rely on evidence tied to identifiable versions and authoritative references.

In particular:

- Approval decisions must reference the exact artifact version submitted for approval.
- Validation evidence must identify the exact artifact versions that were validated.
- A change to an artifact may invalidate only evidence that depends on the changed artifact, according to the applicable dependency relationships and policies.
- Evidence freshness and consistency must be checked again when the lifecycle transition is evaluated.
- Missing, unavailable, inconsistent, or unknown evidence must not be treated as proof that a prerequisite is satisfied.

WorkflowService owns the lifecycle decision and its evidence references. It does not become the owner of the artifacts, approval records, or validation results themselves.

## 5. Status-specific lifecycle behavior

### 5.1 WAITING_APPROVAL — WP-10

WorkflowService may set a project to `WAITING_APPROVAL` only when all of the following conditions hold:

1. An approval request has been persisted by ApprovalService.
2. The request references the exact artifact version concerned.
3. The approval is required by the applicable policy.
4. The approval remains pending.
5. The pending approval actually prevents a relevant project action from proceeding.

When multiple approvals block progression, all such approvals must be resolved before the project can return to `ACTIVE`.

The outcome of an approval is interpreted as follows:

- `APPROVED`: the approval condition is satisfied for the exact approved version. The project may return to `ACTIVE` if no other blocking condition remains.
- `REJECTED`: the project may return to `ACTIVE` to permit corrective work, but the rejected version is not approved.
- `CHANGES_REQUESTED`: the project may return to `ACTIVE` to permit the requested changes, but the previous version is not approved.
- `PENDING`: the project remains `WAITING_APPROVAL` while the approval continues to block progression.

An obsolete approval request must be explicitly cancelled or otherwise resolved through ApprovalService. Its history must be retained.

The project status does not determine the state of technical executions. Existing executions remain under ExecutionController control.

### 5.2 BLOCKED — WP-11

A project may be set to `BLOCKED` only when an active, identifiable, verified condition prevents ordinary project progression.

An agent report alone is insufficient evidence for establishing a project-level blocker.

A blocker record must provide, at minimum:

- `blocker_id`
- Project reference
- Category and description
- Authoritative evidence source or reference
- Creation timestamp
- Status: `ACTIVE` or `RESOLVED`
- Resolution information when resolved

Multiple blockers may coexist.

A project may return to `ACTIVE` only when all blockers preventing ordinary progression have been resolved.

A task-level blocker does not automatically become a project-level blocker. WorkflowService must evaluate whether the condition actually prevents project-level progression.

The coexistence of a pending blocking approval and an active blocker must be handled through the explicit reconciliation strategy described in Section 8. The implementation must not silently bypass the approved transition matrix.

### 5.3 PAUSED — WP-12

A project may be paused by:

- The user.
- An authorized administrator.
- An applicable policy requiring human intervention.

An agent may recommend pausing but cannot authorize the operation.

While a project is `PAUSED`:

- No new ordinary project tasks may be initiated.
- No new ordinary agent invocations may be initiated for the project.
- No new ordinary project progression actions may be initiated.
- Explicit diagnostic, query, and recovery operations may still be permitted when authorized.

Existing technical executions remain under ExecutionController control.

A paused project does not imply that running executions have stopped or that their resources have been released.

Resumption requires an authorized operation and a fresh evaluation of the relevant lifecycle conditions.

The only ordinary transitions out of `PAUSED` are:

- `PAUSED` → `ACTIVE`
- `PAUSED` → `CANCELLED`

### 5.4 COMPLETED — WP-13

A project may become `COMPLETED` only when all mandatory completion conditions are satisfied.

At minimum:

1. The project is in phase `DELIVERY`.
2. All mandatory tasks are `COMPLETED`.
3. Mandatory delivery artifacts and their required versions exist.
4. Approvals required for the final artifact versions have been obtained.
5. Mandatory validations have succeeded.
6. No blocking defects or active project blockers remain.
7. No relevant technical execution has unresolved outcome uncertainty.
8. The applicable delivery procedure has been satisfied.

Optional tasks may remain incomplete when their non-mandatory nature is established by policy.

Authorized, accepted non-blocking defects may remain when the applicable policy permits them.

Project completion does not imply production deployment unless deployment is explicitly included in the applicable delivery procedure.

### 5.5 CANCELLED — WP-14

A project may be cancelled by the user or an authorized administrator.

An agent may recommend cancellation but cannot authorize it.

Cancellation must:

- Prevent new ordinary project activities.
- Preserve project artifacts and their version history.
- Preserve task, approval, blocker, and lifecycle history.
- Be coordinated with WorkflowCoordinator.
- Delegate technical execution handling to ExecutionController.
- Leave resource and workspace cleanup to their respective owners.
- Preserve unresolved execution uncertainty rather than assuming termination.

Cancellation is not deletion.

The cancellation record must include:

- Reason.
- Actor.
- Authorization reference.
- Timestamp.
- Previous phase and status.
- Related operation references.

### 5.6 Controlled lifecycle correction — WP-15

Exceptional lifecycle corrections are separate from ordinary lifecycle transitions.

They require explicit authorization and an auditable correction operation.

A correction must preserve:

- Previous lifecycle state.
- Corrected lifecycle state.
- Reason for correction.
- Actor and authorization decision.
- Supporting evidence.
- Timestamp.
- Related operation references.

Lifecycle history must never be overwritten to make a correction appear as an ordinary transition.

Direct database modification is prohibited as a lifecycle correction mechanism.

Corrections must be idempotent and must preserve stricter protections when the affected project is in a terminal status.

### 5.7 Lifecycle policy versioning and migration — WP-16

Lifecycle policies are versioned and immutable once approved and activated.

The policy lifecycle uses the following statuses:

- `DRAFT`
- `APPROVED`
- `ACTIVE`
- `SUPERSEDED`
- `RETIRED`

Only an approved policy version may be activated.

An active policy version must not be modified in place.

Each project retains the lifecycle policy version assigned to it. Activating a new policy version does not automatically change the policy assigned to existing projects.

Policy migration must be explicit and authorized. It must evaluate compatibility and potential effects before changing the project's policy assignment.

Historical lifecycle decisions must remain traceable to the policy version under which they were made.

The detailed migration rules and compatibility outcomes are defined by the approved lifecycle policy and interface documents.

### 5.8 Recovery — WP-17

WorkflowService owns recovery of its own persisted lifecycle state and related consistency conditions.

Recovery must distinguish at least three categories:

1. **Recoverable with sufficient evidence:** a controlled, idempotent repair can be performed.
2. **Unknown outcome:** the operation outcome cannot be established reliably; uncertainty must be preserved and investigated.
3. **Business decision required:** an authorized human or policy decision is necessary before proceeding.

Recovery responsibilities remain separated:

- WorkflowService recovers its own state.
- WorkflowCoordinator coordinates workflow-level recovery.
- Orchestrator retains authorization authority.
- PlatformLifecycleManager coordinates platform-wide recovery.
- Each component remains responsible for its own persistence and internal recovery.

The following rules apply:

- No blind retries.
- A timeout does not prove that an operation terminated.
- Missing evidence must not be interpreted as proof of success or failure.
- Existing state and history must not be overwritten to conceal inconsistencies.
- Recovery must not automatically return a project to `ACTIVE`.
- Uncertain outcomes must remain explicitly represented until resolved with sufficient evidence.

Recovery records must preserve the original operation, detected inconsistency, observed state, supporting evidence, recovery decision, result, and related operation references.

## 6. Architectural responsibility boundaries

The decisions in this amendment do not change the established ownership boundaries.

WorkflowService remains the sole authoritative owner of:

- Project lifecycle phase and status.
- Valid lifecycle transitions.
- Lifecycle prerequisites and their evaluation.
- Lifecycle history and versioning.
- Project-level blocker state.
- Lifecycle policy assignment and migration.
- Lifecycle evidence references and snapshots.
- Lifecycle correction and recovery of its own state.

WorkflowCoordinator coordinates logical workflow progression but does not implement lifecycle rules or directly mutate lifecycle state.

ProjectService owns project identity and administrative information, not lifecycle phase or status.

TaskService owns task state and task transition rules. Task-level state must not be confused with project lifecycle state.

ApprovalService owns approval requests and decisions, including their association with exact artifact versions.

ArtifactRepository owns artifact persistence and versioning.

ExecutionController owns technical execution lifecycle and termination evidence.

Orchestrator retains central authorization authority.

No component may bypass these boundaries by accessing another component's database directly.

## 7. Relationship with other approved documents

This amendment must be interpreted consistently with the following documents:

### 7.1 WorkflowService architecture and policies

- `docs/03-architecture/workflow-service-design.md`
- `docs/03-architecture/workflow-service-lifecycle-policies.md`
- `docs/03-architecture/workflow-service-lifecycle-policies-amendment.md`

The lifecycle policy baseline and its approved amendments define the policy-level details. This design amendment aligns the architectural interpretation with those approved decisions.

### 7.2 WorkflowService interface specifications

- `docs/04-specifications/workflow-service-interface.md` v0.3
- `docs/04-specifications/workflow-service-interface-amendment.md`
- `docs/04-specifications/workflow-service-lifecycle-policy-interface-amendment.md`

The interface specification v0.3 defines the public contracts. This amendment does not replace those contracts or authorize changes to them.

The previously approved interface amendments remain part of the specification history and must continue to be considered where applicable.

### 7.3 WorkflowService quality strategy

- `docs/05-quality/workflow-service-test-strategy.md` v0.2

The test strategy defines the verification approach and traceability for WP-01 through WP-17.

This amendment does not claim that the tests have been implemented or executed. It aligns the architectural design with the approved test scope.

## 8. Remaining implementation clarifications

The lifecycle decisions WP-01 through WP-17 are approved. They must no longer be presented as unresolved architectural decisions.

However, some implementation details remain open and require resolution during detailed design or implementation.

The following list aligns the architectural design with the implementation clarifications identified in Section 29 of `workflow-service-interface.md` v0.3.

These clarifications do not reopen the approved lifecycle decisions.

### 8.1 Simultaneous approval and blocker conditions

The exact reconciliation strategy when a project has both:

- One or more pending approvals that block progression.
- One or more active blockers that prevent progression.

The solution must preserve the approved status transition matrix and must not introduce implicit transitions between `WAITING_APPROVAL` and `BLOCKED`.

The operational representation and resolution sequence must be explicitly defined. Neither approval state nor blocker state may be discarded or treated as resolved merely to permit a status transition.

### 8.2 Cross-component evidence consistency

The concrete mechanism for verifying evidence freshness and consistency across ApprovalService, ArtifactRepository, validation records, TaskService, and other relevant components.

The solution must preserve component ownership and must not rely on direct database access.

Source-version validation, conditional reads, or version-pinning mechanisms may be considered during detailed design.

The implementation must not claim atomic cross-component consistency where no such transaction exists.

### 8.3 WorkflowUnitOfWork implementation

The concrete implementation of `WorkflowUnitOfWork`, including its transaction boundary and persistence coordination for lifecycle state, lifecycle history, operation outcomes, policy assignments, evidence references, blockers, and Outbox intent.

The implementation must preserve the atomicity guarantees established by the interface and test strategy without implying a global transaction across independent components.

The internal contract and atomicity requirements are already established by interface v0.3. The remaining work concerns repository composition, transaction lifecycle, and persistence adapter implementation.

### 8.4 Policy evaluation implementation

The concrete internal representation and evaluation mechanism for mandatory and conditional prerequisites, including how applicable policy versions and configuration are resolved.

This clarification must not change the approved policy ownership or allow agents to waive prerequisites.

The schema, validation, precedence, and activation rules for conditional prerequisite configuration must remain aligned with Configuration Management.

### 8.5 Recovery coordination details

The concrete coordination protocol for recovery involving WorkflowService, WorkflowCoordinator, Orchestrator, and PlatformLifecycleManager.

The protocol must preserve the recovery ownership boundaries and uncertainty rules established by WP-17.

Recovery coordination must not transfer persistence ownership or permit one component to overwrite another component's recovery state.

### 8.6 Blocker registration and resolution integration

The trusted integration contracts through which authoritative components submit blocker evidence and resolution information must be defined.

The implementation must establish:

- Which authoritative components may report blocker conditions.
- How the source component identifies the affected project and condition.
- How evidence references are supplied and validated.
- How blocker resolution is reported.
- How duplicate, delayed, contradictory, or unavailable reports are handled.
- How WorkflowService preserves blocker history and idempotency.

The underlying business state remains owned by the source component.

WorkflowService owns the project-level blocker record and its lifecycle interpretation, but it must not become the owner of the underlying technical or business condition.

Agents may report observations or recommendations, but those reports do not independently establish authoritative blockers.

### 8.7 Policy migration compatibility

The detailed compatibility rules between lifecycle policy versions must be defined.

The implementation must establish how policy versions are compared and how compatibility is evaluated before an authorized migration.

The compatibility result must use the typed contract defined in interface v0.3. The detailed compatibility algorithm, issue catalogue, and policy-version comparison rules remain implementation clarifications.

Migration must fail safely when compatibility cannot be established.

The implementation must preserve the original policy assignment and historical lifecycle decisions if migration is rejected, interrupted, or has an uncertain outcome.

### 8.8 Lifecycle initialization coordination

The exact coordination and recovery flow between ProjectService creation and WorkflowService initialization must be finalized consistently with the existing ownership boundaries.

The design must address:

- Successful project creation followed by successful lifecycle initialization.
- Project creation followed by failed lifecycle initialization.
- An uncertain initialization outcome.
- Duplicate or repeated initialization requests.
- Recovery when the project exists but its lifecycle state cannot be established.
- Consistent operation identifiers and traceability across the involved components.

ProjectService remains the owner of project identity and creation. WorkflowService remains the owner of lifecycle initialization and state.

The coordination mechanism must not create a second lifecycle authority or infer successful initialization merely from project existence.

### 8.9 History retention

Lifecycle history retention, archival, and export remain subject to the platform-wide retention policy.

The implementation must align with the platform's retention rules and must preserve the auditability and traceability required by lifecycle operations.

This clarification does not authorize deleting or rewriting lifecycle history as part of ordinary lifecycle processing.

Pagination and filtering behavior must remain consistent with the public history query contract.

### 8.10 Operation outcome serialization

The persistence representation and reconstruction mechanism for the `LifecycleOperationOutcome` union must be defined.

The implementation must preserve:

- The distinction between each supported outcome variant.
- The information required to reconstruct the public typed result.
- Compatibility with persisted operation records across application restarts.
- Explicit representation of unknown or unresolved outcomes.
- Consistency between the persisted operation outcome and its associated lifecycle state and history.

Serialization must not weaken the typed contract by reducing operation outcomes to unstructured strings or generic objects.

These clarifications do not reopen the approved lifecycle decisions. Their resolution must be documented through the appropriate design, specification, or implementation records.

## 9. Replacement of the original Open Design Decisions section

The original `## 22. Open Design Decisions` section in `workflow-service-design.md` v0.1 must no longer be interpreted as an active list of unresolved lifecycle decisions.

For architectural interpretation, it is superseded by this amendment.

The section's lifecycle-related decisions are now resolved through WP-01 to WP-17 and the approved supporting documents.

The remaining implementation clarifications are those explicitly listed in Section 8 of this amendment.

Any other item in the original section that conflicts with an approved WP decision must be treated as historical text, not as an unresolved decision.

This amendment does not silently resolve unrelated technical questions that have not been explicitly approved.

## 10. Documentation status and next steps

The WorkflowService documentation set now has:

- An architectural design baseline, supplemented by this amendment.
- An approved lifecycle policy baseline and approved amendments.
- An approved public interface specification v0.3 and its amendments.
- An approved test strategy v0.2.

The architectural design and interface specification now identify the same principal implementation clarification areas.

The next documentation work should focus on resolving the remaining implementation clarifications when they become necessary for detailed design or implementation.

The original design v0.1 remains preserved for historical traceability. Its lifecycle-related passages must be interpreted in conjunction with this amendment and the approved policy, interface, and test documents.

No lifecycle decision from WP-01 through WP-17 is reopened by this amendment.

## 11. Version history

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-22 | Approved | Initial amendment aligning the WorkflowService architectural design with approved lifecycle decisions WP-01 through WP-17 and identifying remaining implementation clarifications. |
| 0.2 | 2026-12-22 | Approved | Expanded the implementation clarification catalogue to align with all ten clarification areas identified in WorkflowService interface v0.3. |