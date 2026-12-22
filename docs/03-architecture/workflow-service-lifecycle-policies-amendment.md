# WorkflowService — Lifecycle Policies Decisions Amendment

**Project:** AI-Software-Development-Team  
**Document type:** Architecture / Business Policies Amendment  
**Version:** 0.1  
**Date:** 2026-12-22  
**Status:** Approved  
**Destination:** `docs/03-architecture/workflow-service-lifecycle-policies-amendment.md`

---

## 1. Purpose

This document consolidates the lifecycle policy decisions explicitly approved for WorkflowService.

It supplements:

- `docs/03-architecture/workflow-service-design.md`
- `docs/03-architecture/workflow-service-lifecycle-policies.md`
- `docs/04-specifications/workflow-service-interface.md`
- `docs/05-quality/workflow-service-test-strategy.md`

The original lifecycle policies document remains preserved as the source of the initial policy proposals.

This amendment records the decisions that resolve WP-01 through WP-17.

The purpose is to establish an authoritative basis for the subsequent consolidation of the WorkflowService interface and test strategy.

## 2. Decision Status

All seventeen policy decisions have been explicitly approved.

| Decision | Subject | Status |
|---|---|---|
| WP-01 | Initial lifecycle state | APPROVED |
| WP-02 | Forward phase transitions | APPROVED |
| WP-03 | Backward and repeated phase transitions | APPROVED |
| WP-04 | Skipped phase transitions | APPROVED |
| WP-05 | Operational-status transition matrix | APPROVED |
| WP-06 | Terminal status semantics | APPROVED |
| WP-07 | Cross-dimensional invariants | APPROVED |
| WP-08 | Phase-specific prerequisites | APPROVED |
| WP-09 | Prerequisite evidence freshness | APPROVED |
| WP-10 | WAITING_APPROVAL semantics | APPROVED |
| WP-11 | BLOCKED semantics | APPROVED |
| WP-12 | PAUSED semantics | APPROVED |
| WP-13 | COMPLETED conditions | APPROVED |
| WP-14 | CANCELLED conditions | APPROVED |
| WP-15 | Controlled lifecycle corrections | APPROVED |
| WP-16 | Policy version activation and retention | APPROVED |
| WP-17 | Recovery of inconsistent lifecycle state | APPROVED |

## 3. Initial Lifecycle State — WP-01

A newly initialized project starts with:

- Phase: `INITIATION`
- Operational status: `ACTIVE`

WorkflowService owns lifecycle initialization.

Project creation and lifecycle initialization are separate responsibilities. The existence of a project does not prove that its lifecycle has already been initialized.

The implementation must distinguish:

- Existing and initialized project.
- Existing but uninitialized project.
- Nonexistent project.
- Project whose lifecycle state cannot be reliably retrieved.

An initialization failure must not be represented as a successfully initialized lifecycle.

## 4. Phase Transition Policy — WP-02, WP-03 and WP-04

### 4.1 Ordinary forward progression

The ordinary phase progression is strictly sequential:

`INITIATION → REQUIREMENTS → ARCHITECTURE → IMPLEMENTATION → VALIDATION → DELIVERY`

A transition requires satisfaction of all applicable prerequisites.

### 4.2 Backward transitions

Ordinary phase transitions must not move a project to an earlier phase.

A project cannot ordinarily re-enter a phase it has already left.

### 4.3 Corrections discovered during later phases

A defect discovered during a later project phase does not automatically cause the project to transition to an earlier phase.

Corrections must use controlled artifact revision and revalidation procedures.

For example, an architectural defect discovered during `VALIDATION` must be addressed by revising the affected architectural artifacts, preserving their previous versions, applying applicable approval requirements, and repeating affected validations.

The project remains in `VALIDATION` during this process.

This establishes a strict distinction between:

- Project lifecycle progression.
- Artifact revision and version history.
- Approval lifecycle.
- Validation and revalidation activities.

A new artifact version does not inherit approvals automatically from a previous version.

### 4.4 Skipped phases

Ordinary transitions must not skip phases.

A future exception mechanism, if required, must be explicit, authorized, policy-controlled, and auditable.

No arbitrary phase skipping is permitted.

## 5. Operational-Status Transition Matrix — WP-05

The approved ordinary transition matrix is:

| Current status | Permitted target statuses |
|---|---|
| `ACTIVE` | `WAITING_APPROVAL`, `BLOCKED`, `PAUSED`, `COMPLETED`, `CANCELLED` |
| `WAITING_APPROVAL` | `ACTIVE`, `BLOCKED`, `PAUSED`, `CANCELLED` |
| `BLOCKED` | `ACTIVE`, `PAUSED`, `CANCELLED` |
| `PAUSED` | `ACTIVE`, `CANCELLED` |
| `COMPLETED` | None |
| `CANCELLED` | None |

This matrix defines permitted transition candidates. It does not eliminate the need to validate the conditions and authorization applicable to each transition.

There are no direct ordinary transitions between:

- `WAITING_APPROVAL` and `BLOCKED`.
- `BLOCKED` and `WAITING_APPROVAL`.

The current condition must first be resolved through a permitted transition before another operational condition can be established.

## 6. Terminal Statuses — WP-06

`COMPLETED` and `CANCELLED` are terminal and irreversible through ordinary operations.

### 6.1 COMPLETED

A project may enter `COMPLETED` only after reaching `DELIVERY` and satisfying all approved completion conditions.

### 6.2 CANCELLED

A project may enter `CANCELLED` only through an authorized cancellation operation.

### 6.3 Terminal restrictions

After entering either terminal status:

- Ordinary phase transitions are prohibited.
- Ordinary operational-status transitions are prohibited.
- Subsequent events must not automatically reopen the project.
- Historical lifecycle information must remain preserved.

Exceptional administrative correction remains possible only through the controlled correction mechanism defined in WP-15.

## 7. Cross-Dimensional Invariants — WP-07

The phase and operational status are independent lifecycle dimensions, but their combination must satisfy the following invariants.

| Operational status | Required invariant |
|---|---|
| `ACTIVE` | Ordinary progression may continue subject to phase prerequisites and platform restrictions. |
| `WAITING_APPROVAL` | At least one pending approval genuinely prevents a required workflow action. |
| `BLOCKED` | At least one identifiable, active, verified blocker prevents progression. |
| `PAUSED` | New ordinary workflow activities must not be initiated. |
| `COMPLETED` | The project is in `DELIVERY` and satisfies all completion conditions. |
| `CANCELLED` | Ordinary workflow progression is prohibited. |

Additional rules:

1. A reported problem is not sufficient evidence of a blocker.
2. A blocker must be supported by authoritative evidence.
3. A task-level `BLOCKED` status does not automatically imply project-level `BLOCKED`.
4. `PAUSED` does not prove that technical executions have terminated.
5. The phase and status combination must be checked whenever a lifecycle transition is applied.

## 8. Phase-Specific Prerequisites — WP-08

Every ordinary phase transition must evaluate its applicable prerequisites.

Prerequisites are classified as:

- `MANDATORY`: always required.
- `CONDITIONAL`: required when an applicable policy and configuration determine that the condition applies.

Conditional prerequisites must be determined exclusively through approved policies and configuration.

Agents cannot decide independently which prerequisites apply or may be omitted.

Project configuration may customize conditional requirements only within the restrictions established by platform policies.

### 8.1 Candidate prerequisite matrix

| Transition | Prerequisites |
|---|---|
| `INITIATION → REQUIREMENTS` | Required initial project information and mandatory initiation tasks. |
| `REQUIREMENTS → ARCHITECTURE` | Requirements artifacts, mandatory requirements tasks, and applicable approvals. |
| `ARCHITECTURE → IMPLEMENTATION` | Architecture artifacts, mandatory architecture tasks, and applicable architecture approvals. |
| `IMPLEMENTATION → VALIDATION` | Completed implementation and integration work, required artifacts, and mandatory implementation tasks. |
| `VALIDATION → DELIVERY` | Successful mandatory validations, resolution of blocking defects, required evidence, and applicable approvals. |

The precise set of mandatory and conditional prerequisites must be represented by approved policy definitions.

### 8.2 Authoritative evidence sources

| Evidence | Authoritative owner |
|---|---|
| Project existence and administrative information | ProjectService |
| Task status | TaskService |
| Artifact identity and versions | ArtifactRepository |
| Approval requests and decisions | ApprovalService |
| Technical execution termination | ExecutionController |
| Lifecycle policy evaluation and transition decision | WorkflowService |

WorkflowService must not access another component's database directly.

It must use the established narrow query ports and public contracts.

### 8.3 Evaluation outcomes

The evaluation must distinguish:

- Prerequisite satisfied.
- Prerequisite unsatisfied.
- Required evidence unavailable.
- Evidence inconsistent.
- Evidence unknown or unverifiable.

Missing, unavailable, inconsistent, or uncertain evidence must never be interpreted as satisfaction.

An unsatisfied prerequisite is a business outcome. An unavailable dependency is an inability to evaluate. They must not be conflated.

## 9. Evidence Freshness — WP-09

### 9.1 Exact-version references

Versioned evidence must identify the exact artifact version to which it applies.

Approvals must refer to an exact artifact version and must never transfer automatically to subsequent versions.

Validation evidence must identify the artifact and code versions that were validated.

### 9.2 Selective invalidation

Changes must invalidate only evidence affected by the changed information and its dependencies.

Examples:

- Revising an architectural artifact invalidates approvals that refer to its previous version.
- An unrelated requirements approval is not automatically invalidated.
- Modifying code after validation invalidates the affected validation results.
- An administrative project-information change does not automatically invalidate technical test evidence.

Evidence dependencies must be explicit and traceable.

### 9.3 Transition-time verification

Before applying a transition, WorkflowService must verify:

1. Required evidence still exists.
2. Evidence references and versions are identifiable.
3. Required approvals match the exact artifact versions.
4. Validation results correspond to the required versions.
5. No subsequent changes invalidate the evidence.
6. Required dependencies remain available.

The implementation must protect the transition against concurrent modifications that would invalidate the evidence between evaluation and application.

A previously successful evidence evaluation must not be treated as permanently valid.

### 9.4 Evidence snapshot

Each successful transition must preserve a record of the evidence used, including:

- Evidence identifier.
- Authoritative source component.
- Object identifier.
- Exact version, where applicable.
- Evaluation result.
- Applicable policy version.
- Evaluation timestamp.

WorkflowService stores references and evaluation information, not copies of complete artifacts.

The implementation must define the consistency mechanism that protects this evidence snapshot and the transition from concurrent changes.

## 10. WAITING_APPROVAL — WP-10

A project enters `WAITING_APPROVAL` when an ApprovalService request:

1. Exists and is persisted.
2. Refers to a specific artifact version.
3. Is required for a workflow action.
4. Remains pending.
5. Actually prevents the workflow from progressing.

The mere existence of a pending approval request is insufficient.

### 10.1 Multiple approvals

A project remains `WAITING_APPROVAL` while at least one required, progress-blocking approval remains pending.

Resolving one approval does not permit a return to `ACTIVE` while other blocking approvals remain pending.

### 10.2 Approval outcomes

| Approval outcome | Proposed workflow consequence |
|---|---|
| `APPROVED` | Return to `ACTIVE` when no other blocking approvals remain. |
| `REJECTED` | Return to `ACTIVE` to permit the required corrective work, without authorizing use of the rejected artifact version. |
| `CHANGES_REQUESTED` | Return to `ACTIVE` to perform requested changes, without treating the previous version as approved. |
| `PENDING` | Remain `WAITING_APPROVAL` while the request remains blocking. |

A corrected artifact must use its normal versioning and approval procedures.

### 10.3 Obsolete or unnecessary requests

A pending request that is no longer necessary must be resolved or cancelled through an explicit operation.

Its history must be retained.

Pending requests must not become silently orphaned.

### 10.4 Technical execution independence

`WAITING_APPROVAL` does not necessarily mean all technical activities have stopped.

ExecutionController remains responsible for the lifecycle of technical executions.

## 11. BLOCKED — WP-11

`BLOCKED` represents an active, identifiable, verifiable condition that prevents ordinary workflow progression.

Examples include:

- An unavailable essential external dependency.
- A technical defect preventing continuation.
- A mandatory task blocked by an active condition.
- An inconsistency that prevents safe continuation.
- An unavailable essential resource.

An agent report alone is not sufficient evidence.

### 11.1 Blocker records

Each blocker must retain:

- `blocker_id`.
- Affected project.
- Category and description.
- Authoritative evidence source.
- Evidence reference.
- Creation timestamp.
- Status: `ACTIVE` or `RESOLVED`.
- Resolution information.

Multiple blockers may coexist.

### 11.2 Resolution

Resolving one blocker does not automatically resolve the project-level blocked condition.

The project may return to `ACTIVE` only when every blocker preventing progression has been resolved.

Resolution must be supported by evidence from the authoritative source.

### 11.3 Independence from other lifecycle states

A blocker is a record independent of the project's operational status.

A task-level blocker does not automatically become a project-level blocker.

The interaction between an existing `WAITING_APPROVAL` condition and the appearance of an independent blocker must respect the approved transition matrix. The precedence and handling of simultaneous conditions require an explicit implementation rule; no direct `WAITING_APPROVAL → BLOCKED` transition is permitted.

## 12. PAUSED — WP-12

`PAUSED` represents an intentional suspension of ordinary project workflow.

### 12.1 Authorization

A pause may be requested by:

- The user.
- An authorized administrator.
- An applicable platform policy requiring human intervention.

An agent may recommend a pause but cannot directly authorize or apply it.

### 12.2 Behavior while paused

While the project is paused:

- No new ordinary tasks are initiated.
- No new ordinary agent invocations are initiated for the workflow.
- No new ordinary project actions are authorized.
- Explicitly authorized diagnostic, query, and recovery operations remain possible.
- Existing tasks, artifacts, approvals, and evidence remain preserved.

### 12.3 Technical executions

Pausing the workflow does not establish that technical executions have terminated.

The coordination process must:

1. Request suspension of new workflow activities.
2. Ask ExecutionController to evaluate ongoing executions.
3. Apply the applicable interruption or completion policies.
4. Preserve uncertain execution outcomes.
5. Avoid claiming technical termination without authoritative evidence.

ExecutionController remains responsible for technical execution lifecycle management.

### 12.4 Resumption

Permitted ordinary exits are:

- `PAUSED → ACTIVE`
- `PAUSED → CANCELLED`

Resumption requires authorization and reevaluation of:

- Lifecycle consistency.
- Platform and execution safety.
- Dependency availability.
- Evidence freshness.
- Pending task eligibility.

Previous executions must not resume automatically.

## 13. COMPLETED — WP-13

`COMPLETED` represents verified project delivery.

The following conditions are mandatory:

1. The project is in `DELIVERY`.
2. All mandatory tasks are `COMPLETED`.
3. All mandatory delivery artifacts exist and have identifiable versions.
4. Required approvals correspond to the final artifact versions.
5. Mandatory validations have completed successfully.
6. No blocking defects remain unresolved.
7. No active blocker prevents delivery.
8. No relevant technical execution has an unresolved uncertain outcome.
9. The applicable delivery procedure has been satisfied.

### 13.1 Non-blocking conditions

The following do not necessarily prevent completion:

- Optional tasks still pending.
- Non-mandatory agent recommendations.
- Known non-blocking defects whose acceptance has been explicitly authorized and documented.
- Administrative activities outside the project's delivery workflow.

### 13.2 Completion evidence

WorkflowService must preserve references to:

- Final delivered artifacts.
- Applicable approvals.
- Validation evidence.
- Prerequisite evaluation results.
- Applicable lifecycle policy version.
- Completion timestamp and lifecycle version.

`COMPLETED` does not imply production deployment.

Delivery may consist of source code, documentation, tests, and other agreed artifacts prepared for use.

## 14. CANCELLED — WP-14

`CANCELLED` represents authorized early termination of the ordinary project workflow.

### 14.1 Authorization

Cancellation may be requested by the user or an authorized administrator.

An agent may recommend cancellation but cannot perform it independently.

Orchestrator validates the applicable authorization before the operation is permitted.

### 14.2 Cancellation behavior

Cancellation must:

1. Prevent new ordinary project activities.
2. Cause WorkflowCoordinator to coordinate workflow termination.
3. Cause ExecutionController to manage ongoing technical executions.
4. Preserve artifacts and their version history.
5. Preserve task and approval history.
6. Preserve outstanding blocker information and cancellation circumstances.
7. Request resource and workspace handling through their responsible components.

### 14.3 Uncertain executions

Cancellation does not prove technical execution termination.

If termination is unknown:

- The execution remains uncertain.
- Resources must not be released based solely on logical cancellation.
- Recovery remains the responsibility of the authoritative component.

### 14.4 Cancellation record

The cancellation record must preserve:

- Reason.
- Requesting actor.
- Authorization decision.
- Timestamp.
- Previous project phase.
- Previous operational status.
- References to termination and cleanup operations.
- Results of those operations.

### 14.5 Cancellation and deletion

Cancellation does not delete the project or its data.

Any future deletion capability must be a separate operation governed by its own authorization and retention policies.

## 15. Controlled Lifecycle Corrections — WP-15

Lifecycle corrections are exceptional operations.

They must not become an alternative ordinary phase-transition mechanism.

### 15.1 Principles

- Existing lifecycle history must never be overwritten.
- Direct database modifications are prohibited.
- Explicit authorization is required.
- Previous and corrected states must remain traceable.
- Corrections must be idempotent.
- Historical evidence must not be falsified or retrospectively altered.

### 15.2 Correction categories

**State correction**

Repairs a lifecycle state that does not represent the authorized and evidenced reality.

**Consistency repair**

Reconciles incomplete or inconsistent operations.

**Terminal-state correction**

Provides exceptional administrative correction for `COMPLETED` or `CANCELLED` projects.

Terminal-state corrections require stricter authorization and controls.

### 15.3 Responsibility boundaries

- WorkflowService owns lifecycle state modification.
- Orchestrator validates and authorizes the operation.
- WorkflowCoordinator coordinates necessary activities but does not modify lifecycle state directly.
- Artifact modifications follow normal ArtifactRepository versioning and ApprovalService procedures.

### 15.4 Correction history

Each correction must preserve:

- Operation identifier.
- Previous state.
- Corrected state.
- Reason.
- Requesting actor.
- Authorization decision.
- Supporting evidence.
- Timestamp.
- Related repair-operation references.

## 16. Policy Versioning and Activation — WP-16

Lifecycle policies are versioned and immutable.

### 16.1 Policy lifecycle

The policy lifecycle uses:

- `DRAFT`
- `APPROVED`
- `ACTIVE`
- `SUPERSEDED`
- `RETIRED`

An approved policy is not necessarily active.

Only an approved policy may be activated.

An active policy cannot be modified. Any change requires a new version.

### 16.2 Project policy assignment

Every project must identify the lifecycle policy version assigned to it.

A newly activated policy may be assigned to new projects.

Existing projects retain their assigned policy version unless an explicit migration is authorized.

### 16.3 Policy migration

Migration to another policy version requires:

- Explicit authorization.
- Compatibility evaluation.
- Assessment of effects on current lifecycle state.
- Assessment of outstanding tasks, approvals, and evidence.
- A traceable migration record.

A migration must not silently reinterpret historical transitions.

### 16.4 Transition traceability

Every lifecycle transition decision must preserve the exact policy version used.

Historical policy versions must remain available for audit and recovery.

Project configuration cannot override mandatory platform restrictions.

## 17. Recovery of Inconsistent Lifecycle State — WP-17

WorkflowService must use a conservative recovery model.

### 17.1 Detection

Inconsistencies may be detected through:

- Persisted lifecycle states violating approved invariants.
- Contradictory authoritative dependency evidence.
- Incomplete operations discovered during recovery.
- Operations whose outcomes cannot be determined.
- Inconsistent persisted lifecycle records.

### 17.2 Recovery classification

| Situation | Required behavior |
|---|---|
| Recoverable inconsistency with sufficient authoritative evidence | Perform controlled, idempotent repair. |
| Unknown operation outcome | Preserve uncertainty and initiate recovery. |
| Inconsistency requiring a business decision | Prevent unsafe progression and request authorized intervention. |

### 17.3 Responsibility boundaries

- WorkflowService recovers its own lifecycle state and operations.
- WorkflowCoordinator coordinates workflow-level reactions.
- Orchestrator retains authorization authority.
- PlatformLifecycleManager coordinates platform-wide recovery.
- Each component remains responsible for its own data and operation recovery.

No central recovery mechanism may directly modify another component's database or duplicate its recovery logic.

### 17.4 Safety restrictions

- A timeout does not prove operation termination.
- Unknown outcomes must not trigger blind retries.
- Historical records must not be overwritten.
- Inconsistency must not automatically produce `ACTIVE`.
- Missing evidence must not imply satisfaction.

### 17.5 Recovery traceability

Each recovery must preserve:

- Original operation identifier.
- Detected inconsistency.
- Observed state.
- Consulted evidence.
- Recovery decision.
- Recovery outcome.
- Related operation references.

## 18. Responsibility Boundaries

The approved decisions preserve the existing component ownership model.

| Component | Responsibility |
|---|---|
| WorkflowService | Authoritative lifecycle state, transition validation, policy evaluation, lifecycle invariants, lifecycle history and controlled correction. |
| WorkflowCoordinator | Logical workflow coordination and reaction to persisted events. |
| Orchestrator | Central operational authority and authorization. |
| ProjectService | Project identity and administrative information. |
| TaskService | Task state and task transition rules. |
| ApprovalService | Approval requests and decisions. |
| ArtifactRepository | Artifact identity, versions, and integrity. |
| ExecutionController | Technical execution lifecycle and termination evidence. |
| ResourceManager | Resource accounting and reservations. |
| WorkspaceManager | Workspace lifecycle and cleanup. |
| PlatformLifecycleManager | Platform startup, recovery coordination, readiness, and shutdown. |

No component may acquire lifecycle authority merely by coordinating an operation or publishing an event.

## 19. Remaining Implementation Clarifications

Approval of WP-01 through WP-17 establishes the business-policy decisions, but some implementation details still require explicit treatment.

These are not reasons to reopen the approved decisions.

They must be resolved while consolidating the interface and implementation contracts.

### 19.1 Simultaneous blocking conditions

The approved transition matrix prohibits direct transitions between `WAITING_APPROVAL` and `BLOCKED`.

The implementation must define how simultaneous approval and non-approval blockers are represented and resolved without violating that matrix.

### 19.2 Evidence consistency mechanism

The implementation must define how evidence verification and lifecycle transition application are protected against concurrent changes across component boundaries.

No global transaction across components is implied.

### 19.3 Policy assignment and migration contracts

The interface must define how a project is assigned a policy version and how an authorized migration is represented, validated, and audited.

### 19.4 Evidence dependency representation

The implementation must define how evidence dependencies are identified and how selective invalidation is determined without transferring artifact or approval ownership to WorkflowService.

### 19.5 Authorization contracts

The interface must define the trusted authorization context and traceability references required by correction, pause, cancellation, and policy migration operations.

These details must preserve the existing Orchestrator authorization boundary.

## 20. Implementation Readiness

WorkflowService implementation may proceed only after the following documentation work is completed:

1. The approved policies are incorporated into the authoritative lifecycle policy specification.
2. The WorkflowService interface is updated to express the approved transition and policy semantics.
3. The test strategy includes the approved transition matrices, invariants, prerequisite rules, evidence freshness, terminal behavior, correction, and recovery cases.
4. Remaining implementation clarifications are resolved or explicitly documented as deferred decisions with bounded scope.
5. WorkflowCoordinator integration contracts are checked for consistency.
6. No duplicated lifecycle authority is introduced.

## 21. Conclusion

WP-01 through WP-17 establish the approved business-policy foundation for WorkflowService.

The resulting lifecycle model separates project phase progression from operational status, preserves artifact and approval version history, requires authoritative evidence, and provides controlled mechanisms for pause, cancellation, correction, and recovery.

These policies are the basis for consolidating the WorkflowService interface and test strategy.

No implementation may weaken these approved rules or introduce competing lifecycle authority in another component.
