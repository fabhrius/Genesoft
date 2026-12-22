# WorkflowService — Lifecycle Policies and Business Rules

**Project:** AI-Software-Development-Team  
**Document type:** Architecture / Business Policies  
**Version:** 0.1  
**Date:** 2026-12-22  
**Status:** Approved  
**Destination:** `docs/03-architecture/workflow-service-lifecycle-policies.md`

---

## 1. Purpose

This document establishes the business-policy decisions required before implementing WorkflowService.

WorkflowService is the authoritative owner of project lifecycle state.

Its responsibilities include:

- Defining valid project lifecycle phases.
- Defining valid project operational statuses.
- Validating lifecycle transitions.
- Enforcing approved lifecycle invariants.
- Evaluating phase-specific prerequisites.
- Establishing initial lifecycle values.
- Maintaining lifecycle consistency and history.

The purpose of this document is to make these policies explicit, reviewable, and independently approvable.

It does not introduce implementation details that belong to the interface specification or test strategy.

No lifecycle business rule becomes authoritative merely because it appears as an example or proposal in this document.

---

## 2. Related Documents

This document must be interpreted together with:

- `docs/03-architecture/workflow-service-design.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-service-interface.md`
- `docs/04-specifications/workflow-service-interface-amendment.md`
- `docs/05-quality/workflow-service-test-strategy.md`
- `docs/03-architecture/project-lifecycle.md`
- `docs/03-architecture/task-service-design.md`
- `docs/03-architecture/approval-service-design.md`
- `docs/03-architecture/artifact-repository-design.md`

The consolidated WorkflowService interface specification is the authoritative source for service contracts.

This document defines the business policies consumed by those contracts.

Where a policy decision remains pending, the interface must not be interpreted as implicitly establishing that decision.

---

## 3. Policy Design Principles

The lifecycle policies must respect the following principles.

### 3.1 Independent Lifecycle Dimensions

Project phase and project operational status represent different aspects of lifecycle state.

**Phase** identifies the current development stage.

**Operational status** identifies the project's current operational condition.

A phase transition must not implicitly change operational status unless an explicitly approved cross-dimensional rule requires it.

An operational-status transition must not implicitly change phase unless an explicitly approved rule requires it.

### 3.2 Explicit Transitions

Every permitted transition must be explicitly defined.

A transition not present in the approved policy must be rejected.

The service must not infer permission from:

- Numerical or conceptual ordering of phases.
- Similarity between phase names.
- Previous successful transitions.
- Agent recommendations.
- WorkflowCoordinator assumptions.

### 3.3 Explicit Prerequisites

A phase transition may require evidence that specific tasks, artifacts, approvals, or validations have been completed.

The authoritative source of each prerequisite must be identified.

WorkflowService must not independently recreate the business rules owned by TaskService, ApprovalService, or ArtifactRepository.

### 3.4 No Implicit Completion

Project completion must be an explicit lifecycle operation.

The completion of an individual task, approval, artifact, or execution does not automatically complete the project.

### 3.5 Auditable Decisions

Lifecycle changes must preserve:

- Previous lifecycle state.
- Requested lifecycle state.
- Decision outcome.
- Applicable policy version.
- Operation identity.
- Relevant evidence references.
- Timestamp and correlation information.

The existing immutable lifecycle-history contract remains applicable.

### 3.6 Policy Versioning

Every effective lifecycle policy must have an identifiable version.

A lifecycle transition must be evaluated against a well-defined policy version.

A policy change must not silently alter the interpretation of an already-running operation.

---

## 4. Lifecycle Dimensions

### 4.1 ProjectPhase

The established phase enumeration is:

| Phase | Meaning |
|---|---|
| `INITIATION` | Project initialization and initial definition. |
| `REQUIREMENTS` | Requirements discovery, clarification, and approval. |
| `ARCHITECTURE` | Architecture and technical design. |
| `IMPLEMENTATION` | Software construction and integration. |
| `VALIDATION` | Verification and validation of the resulting software. |
| `DELIVERY` | Final delivery and closure activities. |

The enumeration is established by the existing platform lifecycle documentation.

However, its exact transition rules remain subject to approval.

### 4.2 ProjectOperationalStatus

The established operational statuses are:

| Status | Meaning |
|---|---|
| `ACTIVE` | The project is operationally active. |
| `WAITING_APPROVAL` | Progress is waiting for an approval decision. |
| `BLOCKED` | Progress is prevented by an active blocker. |
| `PAUSED` | Project activity has been intentionally suspended. |
| `COMPLETED` | Project lifecycle has been successfully completed. |
| `CANCELLED` | Project lifecycle has been cancelled. |

The exact semantics of each status, including its transition conditions and terminal behavior, must be approved.

---

## 5. Initial Lifecycle State

### 5.1 Initialization Requirements

WorkflowService creates the initial lifecycle state through its approved initialization policy.

The caller must not select arbitrary initial phase or operational status values.

Initialization must:

1. Confirm that the project exists.
2. Confirm that lifecycle state has not already been initialized.
3. Resolve the initial values through the applicable initialization policy.
4. Validate the initial phase/status combination.
5. Persist lifecycle state at version 1.
6. Create the corresponding immutable history record.
7. Record the applicable policy version.

### 5.2 Proposed Initial Values

The following is a proposal for review, not an approved business rule:

| Dimension | Proposed initial value |
|---|---|
| Project phase | `INITIATION` |
| Operational status | `ACTIVE` |

Rationale:

- A newly created project begins in its first development stage.
- It is available for initial project activities unless a separate operational condition prevents progress.

### 5.3 Open Decision

The initial combination must be explicitly approved.

The project-creation and lifecycle-initialization coordination flow must also define how the platform handles a project that exists but whose lifecycle has not yet been initialized.

No alternative initial state may be inferred from project metadata.

---

## 6. Phase Transition Policy

### 6.1 General Rules

A phase transition changes the project's development stage.

A transition must be validated against:

- Current phase.
- Requested target phase.
- Current operational status.
- Expected lifecycle version.
- Applicable phase-transition policy.
- Required prerequisite evidence.
- Cross-dimensional invariants.

A valid phase transition does not automatically change operational status.

### 6.2 Proposed Sequential Progression

The following is a proposed default progression:

```text
INITIATION
    |
    v
REQUIREMENTS
    |
    v
ARCHITECTURE
    |
    v
IMPLEMENTATION
    |
    v
VALIDATION
    |
    v
DELIVERY
```

The proposal assumes that ordinary forward progression follows the displayed sequence.

It does not establish that every transition is unconditional.

### 6.3 Open Transition Decisions

The following questions require approval:

1. Are all forward transitions strictly sequential?
2. Can a project move backward to a previous phase?
3. Can a phase be skipped?
4. Can a project re-enter a previously completed phase?
5. Can a phase transition be requested while the project is `WAITING_APPROVAL`?
6. Can a phase transition be requested while the project is `BLOCKED`?
7. Can a phase transition be requested while the project is `PAUSED`?
8. Can phase progression occur while the project is in `COMPLETED` or `CANCELLED`?
9. Are administrative corrections permitted when lifecycle state is inconsistent?

Until approved, none of these behaviors should be assumed.

### 6.4 Phase Transition Matrix

The approved matrix must explicitly enumerate permitted transitions.

Proposed structure:

| Current phase | Target phase | Policy |
|---|---|---|
| INITIATION | REQUIREMENTS | Pending |
| REQUIREMENTS | ARCHITECTURE | Pending |
| ARCHITECTURE | IMPLEMENTATION | Pending |
| IMPLEMENTATION | VALIDATION | Pending |
| VALIDATION | DELIVERY | Pending |

Backward, skipped, repeated, or corrective transitions must be represented explicitly if approved.

An omitted transition is rejected.

---

## 7. Operational-Status Transition Policy

### 7.1 General Rules

Operational status represents the current operational condition of the project.

A status transition must be validated independently of the phase-transition matrix.

The policy must define:

- Which statuses can be entered from each current status.
- Which conditions are required to enter a status.
- Which conditions are required to leave a status.
- Whether a status is terminal.
- Whether an administrative intervention is required.

### 7.2 Status Semantics Requiring Approval

The following proposed interpretations require explicit confirmation.

**ACTIVE**

The project can proceed according to its current phase and applicable workflow rules.

**WAITING_APPROVAL**

At least one required approval is pending.

The exact relationship between multiple pending approvals and project status remains to be defined.

**BLOCKED**

An identified blocker currently prevents progress.

The policy must establish what evidence is required to enter this status and how the blocker is resolved.

**PAUSED**

Project activity has been intentionally suspended.

The policy must define who may pause or resume a project and what happens to already-running executions.

**COMPLETED**

The project has satisfied its approved completion conditions.

The status is proposed to be terminal.

**CANCELLED**

The project has been explicitly cancelled.

The status is proposed to be terminal.

### 7.3 Proposed Status Transition Candidates

The following table identifies possible transitions for discussion.

It is not an approved transition matrix.

| Current status | Candidate target statuses |
|---|---|
| ACTIVE | WAITING_APPROVAL, BLOCKED, PAUSED, COMPLETED, CANCELLED |
| WAITING_APPROVAL | ACTIVE, BLOCKED, PAUSED, CANCELLED |
| BLOCKED | ACTIVE, PAUSED, CANCELLED |
| PAUSED | ACTIVE, CANCELLED |
| COMPLETED | None |
| CANCELLED | None |

The table intentionally does not establish whether every candidate is valid.

Each candidate must be evaluated against the business meaning of the transition.

For example, moving from `WAITING_APPROVAL` to `ACTIVE` must not occur merely because an approval request was created or inspected. The required approval outcome must be established through ApprovalService.

### 7.4 Terminal Statuses

`COMPLETED` and `CANCELLED` are proposed terminal statuses.

The following questions remain open:

- Are terminal statuses absolutely irreversible?
- Is a controlled administrative correction ever permitted?
- If correction is permitted, does it require a separate operation type and elevated authorization?
- How must the original terminal decision remain visible in lifecycle history?

Ordinary status transitions must not silently reopen a terminal project.

---

## 8. Cross-Dimensional Invariants

Phase and operational status are independent dimensions, but not every combination necessarily represents a valid project lifecycle state.

### 8.1 Purpose

Cross-dimensional invariants prevent lifecycle combinations that contradict approved business rules.

They must be evaluated whenever:

- A phase transition is requested.
- An operational-status transition is requested.
- A lifecycle is initialized.
- A lifecycle is recovered.
- A controlled correction is considered.

### 8.2 Candidate Invariants

The following are proposed for approval.

**Invariant A — Terminal completion**

A project in `COMPLETED` must not have an unfinished phase progression requirement.

Whether `COMPLETED` requires phase `DELIVERY` is pending approval.

**Invariant B — Cancellation**

A project in `CANCELLED` must not continue ordinary workflow progression.

**Invariant C — Blocked progress**

A project in `BLOCKED` must have an identifiable active blocker.

The authoritative blocker source and evidence requirements must be defined.

**Invariant D — Waiting approval**

A project in `WAITING_APPROVAL` must have at least one approval condition that genuinely prevents the next required workflow action.

The approval request must be obtained from ApprovalService.

**Invariant E — Paused project**

A project in `PAUSED` must not initiate new ordinary workflow progression.

The treatment of already-running executions requires an explicit policy and coordination with ExecutionController.

### 8.3 Invariant Matrix

The approved policy must define the permitted combinations.

Proposed structure:

| Phase | ACTIVE | WAITING_APPROVAL | BLOCKED | PAUSED | COMPLETED | CANCELLED |
|---|---|---|---|---|---|---|
| INITIATION | Pending | Pending | Pending | Pending | Pending | Pending |
| REQUIREMENTS | Pending | Pending | Pending | Pending | Pending | Pending |
| ARCHITECTURE | Pending | Pending | Pending | Pending | Pending | Pending |
| IMPLEMENTATION | Pending | Pending | Pending | Pending | Pending | Pending |
| VALIDATION | Pending | Pending | Pending | Pending | Pending | Pending |
| DELIVERY | Pending | Pending | Pending | Pending | Pending | Pending |

A combination not explicitly approved must not be assumed valid.

The matrix must distinguish:

- Valid and ordinarily reachable combinations.
- Valid but exceptional combinations.
- Invalid combinations.

---

## 9. Phase-Specific Prerequisite Policy

### 9.1 General Requirements

Each phase transition must identify its required prerequisites.

A prerequisite must specify:

- Prerequisite identifier.
- Description.
- Authoritative source.
- Required outcome.
- Relevant project/task/artifact/approval identity.
- Version or freshness requirement.
- Failure behavior.
- Whether the prerequisite is mandatory or conditional.

WorkflowService consumes evidence through narrow read-only query ports.

It does not own the underlying task, artifact, approval, or execution state.

### 9.2 Proposed Prerequisite Categories

The following categories are candidates for phase-transition validation.

| Category | Potential evidence source |
|---|---|
| Project definition | ProjectService |
| Requirements artifacts | ArtifactRepository |
| Required tasks | TaskService |
| Architecture artifacts | ArtifactRepository |
| Required approvals | ApprovalService |
| Implementation completion | TaskService and ArtifactRepository |
| Validation results | TaskService and ArtifactRepository |
| Delivery artifacts | ArtifactRepository |
| Final approval | ApprovalService |

The exact requirements and authoritative evidence for each transition remain pending.

### 9.3 Candidate Transition Prerequisites

**INITIATION → REQUIREMENTS**

Potential requirements:

- Project identity is valid.
- Initial project information is available.
- Required initiation tasks are completed.

**REQUIREMENTS → ARCHITECTURE**

Potential requirements:

- Required requirements artifacts exist.
- Required requirements tasks are completed.
- Required requirements approvals are approved.

**ARCHITECTURE → IMPLEMENTATION**

Potential requirements:

- Architecture artifacts are available.
- Required architecture tasks are completed.
- Required architecture approvals are approved.

**IMPLEMENTATION → VALIDATION**

Potential requirements:

- Required implementation tasks are completed.
- Required implementation artifacts are available.
- Required integration conditions are satisfied.

**VALIDATION → DELIVERY**

Potential requirements:

- Required validation tasks are completed.
- Required validation evidence is available.
- Required defects or blockers have been resolved.
- Required delivery approvals are approved.

These are examples for policy review, not final acceptance criteria.

### 9.4 Evidence Authority

WorkflowService must not treat an agent's statement as authoritative prerequisite evidence.

Evidence must originate from the corresponding authoritative service.

Examples:

- Task completion must be established through TaskService.
- Approval decisions must be established through ApprovalService.
- Artifact existence and version must be established through ArtifactRepository.
- Execution termination must be established through ExecutionController.

### 9.5 Evidence Freshness

The policy must establish whether prerequisite evidence is:

- Valid indefinitely once established.
- Valid only while the referenced artifact version remains unchanged.
- Valid only while a related task or approval remains in an applicable state.
- Required to be re-evaluated immediately before transition.

A previously valid approval must not automatically authorize a different artifact version.

The exact freshness rules remain pending.

---

## 10. Status-Specific Evidence and Conditions

### 10.1 WAITING_APPROVAL

The policy must identify:

- Which approval types block progression.
- Whether one or multiple approvals may be pending.
- Whether all required approvals must be approved before resuming.
- How rejection or changes requested affects operational status.
- Whether a new approval request changes project status automatically.

ApprovalService remains the authoritative owner of approval requests and decisions.

### 10.2 BLOCKED

The policy must identify:

- What qualifies as a project-level blocker.
- Whether blockers may originate from tasks, dependencies, resources, approvals, or external conditions.
- How active blockers are identified.
- Which evidence establishes blocker resolution.
- Whether multiple simultaneous blockers are supported.

Task-level `BLOCKED` status must not automatically imply project-level `BLOCKED`.

WorkflowCoordinator may identify and coordinate the need for a project status transition, but WorkflowService validates and applies it.

### 10.3 PAUSED

The policy must identify:

- Who may request a pause.
- Whether pause requires explicit human approval.
- Whether a reason is mandatory.
- Whether new tasks may be activated.
- Whether running executions continue, are cancelled, or are allowed to finish.
- What recovery checks are required before resuming.

WorkflowService does not directly control technical execution.

ExecutionController remains responsible for execution lifecycle and termination evidence.

### 10.4 COMPLETED

The policy must identify:

- Required final phase.
- Required artifacts.
- Required task outcomes.
- Required approvals.
- Required validation evidence.
- Required delivery conditions.
- Whether any post-completion administrative action is permitted.

Project completion must not be inferred solely from the completion of the final task.

### 10.5 CANCELLED

The policy must identify:

- Who may request cancellation.
- Whether human approval is required.
- Whether a cancellation reason is mandatory.
- What happens to pending tasks.
- What happens to pending approvals.
- What happens to running executions.
- What happens to workspaces and generated artifacts.
- Whether any financial, external, or irreversible operation requires separate handling.

WorkflowService records the lifecycle decision.

Other components retain responsibility for their own cancellation and cleanup procedures.

---

## 11. Controlled Lifecycle Corrections

Ordinary lifecycle transitions and administrative corrections are different operations.

A correction may be necessary when persisted lifecycle state is inconsistent or when an authorized administrative intervention must repair an erroneous state.

The policy must define:

- Who can request a correction.
- Required authorization level.
- Whether human approval is mandatory.
- Permitted correction scope.
- Required reason and supporting evidence.
- Whether a correction may alter terminal state.
- How the original state and correction remain auditable.
- How concurrent lifecycle operations are prevented during correction.

No ordinary transition method may silently perform an administrative correction.

The correction mechanism remains an open design decision.

---

## 12. Policy Versioning and Activation

Lifecycle policies must be versioned.

A policy version must identify:

- Initial lifecycle values.
- Phase-transition rules.
- Operational-status transition rules.
- Cross-dimensional invariants.
- Phase-specific prerequisites.
- Evidence freshness requirements.
- Terminal-state semantics.
- Correction policy.

A policy version must be immutable after activation.

Changes require a new version and the applicable platform approval process.

An operation must retain the policy version used to evaluate it.

Policy activation must not retroactively rewrite lifecycle history.

The precise policy activation and migration mechanism remains subject to the platform configuration-management and approval policies.

---

## 13. Recovery and Inconsistent State

Recovery must not invent a valid lifecycle state when persisted information is incomplete or contradictory.

The policy must define how the platform handles:

- Missing lifecycle records.
- Missing or inconsistent history.
- Unknown lifecycle-operation outcomes.
- Invalid phase/status combinations.
- Unknown or obsolete policy versions.
- Prerequisite evidence that can no longer be verified.
- Concurrent or interrupted lifecycle operations.

The following principles apply:

1. Preserve the last known authoritative state.
2. Preserve uncertainty explicitly.
3. Do not fabricate missing history.
4. Do not infer authorization from historical data.
5. Do not silently apply a newer policy to reinterpret an older operation.
6. Require an explicitly authorized correction where repair is necessary.

WorkflowService remains the owner of lifecycle recovery decisions.

PlatformLifecycleManager coordinates platform startup and recovery but does not duplicate WorkflowService business rules.

---

## 14. Responsibility Boundaries

| Component | Responsibility |
|---|---|
| WorkflowService | Owns lifecycle state and lifecycle business rules. |
| WorkflowCoordinator | Coordinates logical workflow progression and requests lifecycle changes. |
| Orchestrator | Authorizes and controls operations. |
| ProjectService | Owns project identity and administrative information. |
| TaskService | Owns task state and task transition rules. |
| ApprovalService | Owns approval requests and decisions. |
| ArtifactRepository | Owns artifact identity, versions, and persistence. |
| ExecutionController | Owns technical execution lifecycle and termination evidence. |
| Event infrastructure | Persists and distributes events according to established delivery semantics. |
| Configuration Management | Manages approved configuration and policy activation. |
| PlatformLifecycleManager | Coordinates platform startup, readiness, recovery, and shutdown. |

No component may assume ownership of another component's business state.

---

## 15. Required Policy Decisions

Before implementation, the following decisions must be approved.

| ID | Decision | Status |
|---|---|---|
| WP-01 | Initial phase and operational status | Proposed |
| WP-02 | Forward phase transition matrix | Proposed |
| WP-03 | Backward and repeated phase transitions | Open |
| WP-04 | Skipped phase transitions | Open |
| WP-05 | Operational-status transition matrix | Proposed |
| WP-06 | Terminal status semantics | Proposed |
| WP-07 | Cross-dimensional invariants | Proposed |
| WP-08 | Phase-specific prerequisites | Proposed |
| WP-09 | Prerequisite evidence freshness | Open |
| WP-10 | WAITING_APPROVAL semantics | Open |
| WP-11 | BLOCKED semantics | Open |
| WP-12 | PAUSED semantics and execution coordination | Open |
| WP-13 | COMPLETED conditions | Open |
| WP-14 | CANCELLED conditions and side effects | Open |
| WP-15 | Controlled lifecycle correction | Open |
| WP-16 | Policy version activation and retention | Open |
| WP-17 | Recovery of inconsistent lifecycle state | Open |

Each decision must have an explicit approval record.

A proposed rule must not be treated as approved merely because the document itself is approved as a working specification.

---

## 16. Implementation Readiness Criteria

WorkflowService business-policy implementation may begin when:

1. Initial lifecycle values are approved.
2. Phase-transition matrix is approved.
3. Operational-status transition matrix is approved.
4. Terminal-state behavior is approved.
5. Cross-dimensional invariants are approved.
6. Phase-specific prerequisites are approved.
7. Evidence authority and freshness are defined.
8. Status-specific conditions are approved.
9. Correction and recovery requirements are sufficiently defined.
10. Policy versioning and activation rules are established.
11. The interface specification reflects the approved policies.
12. The test strategy covers the approved rules.

Implementation may proceed incrementally only where the relevant policy decisions are already explicit and approved.

Unresolved policies must remain outside the implemented behavior rather than being filled in by assumptions.

---

## 17. Conclusion

This document establishes a controlled process for defining WorkflowService lifecycle business policies.

It separates established lifecycle dimensions from proposed behavior and unresolved decisions.

Its purpose is to prevent lifecycle semantics from emerging accidentally through implementation or being duplicated across WorkflowService, WorkflowCoordinator, TaskService, ApprovalService, and the Orchestrator.

The approved policies will become the basis for:

- WorkflowService implementation.
- Interface contract finalization.
- Lifecycle transition tests.
- WorkflowCoordinator integration.
- Recovery and consistency validation.

No proposed lifecycle rule in this document is authoritative until explicitly approved.