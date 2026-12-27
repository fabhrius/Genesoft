# WorkflowCoordinator — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** WorkflowCoordinator Architecture Design  
**Version:** 0.3  
**Date:** 2026-12-27  
**Status:** Approved  
**Destination:** `docs/03-architecture/workflow-coordinator-design.md`

---

## 1. Purpose

This document defines the architecture and responsibilities of the `WorkflowCoordinator` component.

WorkflowCoordinator coordinates the logical progression of a software development project. It evaluates workflow conditions, determines which workflow steps are eligible to proceed, proposes actions to advance the workflow, records the actual outcomes of those actions, and reevaluates the workflow as new information becomes available.

Its purpose is to ensure that project work progresses in a controlled, consistent, traceable, and recoverable manner.

WorkflowCoordinator is an application-level coordination component within the Orchestrator architecture.

WorkflowCoordinator proposes and records logical workflow actions. It does not authorize or dispatch those actions. The Orchestrator is responsible for independently validating, authorizing, and dispatching each individual action through the appropriate platform component.

WorkflowCoordinator does not replace the Orchestrator or the application services responsible for project, task, approval, and workflow business rules.

## 2. Architectural Principles

WorkflowCoordinator follows these principles:

1. **Logical workflow coordination:** It manages the progression of development work, not the technical execution of processes.
2. **Centralized authority:** Workflow coordination takes place under the authority of the Orchestrator.
3. **Business-rule ownership:** Application services remain authoritative for their respective domain rules and state changes.
4. **Explicit progression:** Workflow advancement is based on verifiable conditions and persisted outcomes, not assumptions made by an agent.
5. **Action proposal:** WorkflowCoordinator proposes logical actions; the Orchestrator independently validates and dispatches each action.
6. **Outcome-based coordination:** WorkflowCoordinator records actual operation outcomes and never presumes that a proposed action succeeded.
7. **Event-driven reaction:** Relevant persisted events may trigger workflow reevaluation through the established orchestration path.
8. **Recoverability:** Workflow coordination must tolerate interruptions and resume from persisted information.
9. **Idempotency:** Reprocessing the same event or coordination request must not create duplicate logical effects.
10. **Traceability:** Workflow decisions and actions must preserve their causal and operational relationships.
11. **Human approval:** Mandatory human approvals cannot be bypassed by workflow logic or agent proposals.
12. **Separation of concerns:** WorkflowCoordinator coordinates workflow progression; it does not absorb business rules, authorization, or operation dispatch.

## 3. Scope and Responsibilities

### 3.1 Responsibilities

WorkflowCoordinator is responsible for:

1. Evaluating the current logical state of a development workflow.
2. Determining which workflow steps are eligible to proceed.
3. Coordinating the logical progression between project lifecycle phases.
4. Evaluating workflow prerequisites and dependencies using authoritative service information.
5. Identifying tasks that may be eligible for activation.
6. Identifying waiting conditions, including mandatory human approvals.
7. Identifying conditions that require artifact revision, task rework, or revalidation within the current lifecycle phase.
8. Reacting to relevant task, project, approval, and execution outcomes.
9. Producing explicit and traceable workflow action proposals.
10. Recording the actual outcomes of actions dispatched by the Orchestrator.
11. Reevaluating workflow conditions after relevant outcomes or events.
12. Detecting workflow conditions that require user intervention.
13. Persisting coordination progress and relevant decisions.
14. Recovering incomplete workflow coordination after platform interruption.
15. Reporting workflow evaluations, proposed actions, and coordination outcomes to the Orchestrator.

### 3.2 Explicit Exclusions

WorkflowCoordinator must not:

- Act as an alternative Orchestrator.
- Grant permissions or authorize operations independently.
- Dispatch proposed actions.
- Call the Orchestrator to request execution of its own proposals.
- Implement project or task business rules.
- Modify project or task entities directly.
- Implement project phase or operational-status transition rules.
- Create or decide human approvals.
- Approve artifacts or proposals.
- Invoke agents directly.
- Communicate directly with LLM providers.
- Execute tools.
- Start Docker containers or operating-system processes.
- Schedule technical executions.
- Manage resource reservations.
- Implement independent task scheduling or execution queues.
- Access databases or repositories directly.
- Decide whether generated code is functionally correct.
- Create or reuse TrustedExecutionContext instances for downstream operations.
- Treat a proposed action as an authorized operation.
- Invent missing workflow information or infer successful outcomes from incomplete evidence.

The Orchestrator retains authority over authorization and dispatch. The responsible application services and infrastructure components retain authority over their respective business and technical responsibilities.

## 4. Relationship with Other Components

### 4.1 Orchestrator

The Orchestrator is the central coordination and authorization authority of the platform.

It invokes WorkflowCoordinator to evaluate workflow conditions and obtain proposed actions.

The Orchestrator:

- Receives user and internal requests.
- Validates request admissibility and authorization.
- Coordinates authorized read-only queries through QueryDispatcher.
- Obtains authoritative information required for workflow evaluation through the controlled query path.
- Invokes WorkflowCoordinator with the information required for evaluation.
- Evaluates the actions proposed by WorkflowCoordinator.
- Independently validates authorization and operational admissibility for each individual action.
- Dispatches authorized commands through CommandDispatcher to the appropriate application or infrastructure component.
- Creates a fresh TrustedExecutionContext for each authorized and operationally admissible operation that requires one, after the applicable authorization and admission checks have succeeded.
- Receives authoritative operation outcomes.
- Provides those outcomes to WorkflowCoordinator for recording and subsequent reevaluation.
- Coordinates agent invocations through AgentManager.
- Evaluates agent proposals.
- Handles user intervention and platform-level decisions.

WorkflowCoordinator does not expose an independent operational path that bypasses the Orchestrator.

The Orchestrator must evaluate every proposed action independently. Authorization of one action does not imply authorization of another action in the same workflow plan.

A workflow action plan is a proposal, not an execution instruction or permission.

WorkflowCoordinator never calls the Orchestrator to dispatch its own proposals. The interaction follows the direction established by the orchestration boundary: the Orchestrator invokes WorkflowCoordinator, and WorkflowCoordinator returns evaluations, proposals, and recorded outcomes.

### 4.2 WorkflowService

WorkflowService is the sole authoritative owner of project lifecycle state and its associated business rules.

Its responsibilities include:

- Owning the authoritative project lifecycle phase.
- Owning the authoritative project operational status.
- Validating project phase transitions.
- Validating project operational-status transitions.
- Checking lifecycle-specific business conditions.
- Applying permitted lifecycle transitions.
- Maintaining lifecycle transition history.
- Enforcing lifecycle invariants.

WorkflowCoordinator evaluates workflow conditions and proposes lifecycle operations when appropriate.

The Orchestrator validates and dispatches each authorized lifecycle operation to WorkflowService.

WorkflowService validates whether the requested business operation is valid and applies it.

WorkflowCoordinator must not duplicate the rules implemented by WorkflowService or maintain an independent representation of authoritative lifecycle state.

### 4.3 ProjectService

ProjectService owns project identity, information, configuration, and project administration operations.

It is responsible for:

- Project creation and retrieval.
- Project identity and descriptive information.
- Project configuration.
- Applying authorized project administration operations.
- Maintaining project-level consistency.

ProjectService does not own or modify the authoritative project lifecycle phase or operational status. Those responsibilities belong exclusively to WorkflowService.

WorkflowCoordinator may use authoritative project information through the appropriate application-service query interfaces.

Any state-changing project operation must be proposed to the Orchestrator and dispatched through the appropriate authorized path.

WorkflowCoordinator must not modify project data directly.

### 4.4 TaskService

TaskService owns task-related business operations.

It is responsible for:

- Task creation and retrieval.
- Task assignment.
- Task dependencies.
- Task priority.
- Task status transitions.
- Task cancellation and reassignment.
- Retry registration and validation.
- Task-related business invariants.

WorkflowCoordinator evaluates when tasks should become eligible for activation and proposes the corresponding logical actions.

The Orchestrator validates and dispatches authorized task operations to TaskService.

TaskService validates and applies the corresponding task operations.

WorkflowCoordinator must not maintain an independent task status or dependency model.

### 4.5 ApprovalService

ApprovalService owns human approval requests and decisions.

It is responsible for:

- Creating approval requests.
- Identifying the exact artifact and version requiring approval.
- Recording approval decisions.
- Maintaining approval history.
- Validating approval-related business conditions.

WorkflowCoordinator evaluates whether an approval requirement is relevant to workflow progression.

When an approval request or another approval-related operation is required, WorkflowCoordinator proposes the corresponding action. The Orchestrator validates and dispatches it through the authorized path.

WorkflowCoordinator may consult authoritative approval information through the appropriate query interfaces.

It must not approve, reject, or modify approval decisions.

An approval applies only to the exact artifact version identified by the approval request.

### 4.6 AgentManager

AgentManager manages the technical lifecycle of agent invocations.

It is responsible for:

- Locating and validating agent implementations.
- Selecting the configured model.
- Building agent context through ContextBuilder.
- Managing LLM interactions.
- Processing tool requests through the authorized path.
- Validating agent results.
- Managing agent invocation limits and lifecycle.

WorkflowCoordinator determines when an agent's work is required and proposes the corresponding invocation action.

The Orchestrator validates and dispatches an authorized invocation through AgentManager.

WorkflowCoordinator does not invoke agents directly.

Agent results are inputs to workflow evaluation. They do not automatically change authoritative project or task states.

### 4.7 ExecutionController

ExecutionController manages the technical execution of processes and isolated environments.

It is responsible for:

- Execution admission.
- Technical scheduling.
- Resource reservations.
- Process lifecycle.
- Time limits.
- Cancellation.
- Technical execution recovery.

WorkflowCoordinator determines which logical work should proceed and may propose actions that require technical execution.

The Orchestrator validates and dispatches the corresponding authorized operations through the appropriate platform path.

ExecutionController determines when and how an accepted technical execution can be performed.

WorkflowCoordinator must not implement an alternative technical scheduler or execution lifecycle.

### 4.8 EventPublisher and Project Event Log

Application services persist their state changes and corresponding events through the applicable persistence mechanism.

EventPublisher publishes pending persisted events.

Relevant events may trigger workflow reevaluation through the established event-consumption and Orchestrator path.

WorkflowCoordinator may receive event-derived coordination triggers, but an event does not authorize an operation or dispatch a workflow action.

EventPublisher does not decide workflow progression.

Events do not directly invoke the Director or grant authority to perform operations.

Event processing must respect the platform's established requirements for idempotency, retries, correlation, and causation.

## 5. Internal Architecture

WorkflowCoordinator acts as a façade coordinating specialized workflow responsibilities.

The initial internal decomposition is:

### 5.1 WorkflowEvaluator

Evaluates the current workflow situation and determines which logical actions may be considered next.

Responsibilities include:

- Evaluating authoritative project information supplied through the Orchestrator-controlled query path.
- Evaluating relevant task information.
- Identifying completed and pending prerequisites.
- Checking phase-specific progression conditions.
- Identifying pending approvals.
- Identifying blocked or unresolved workflow conditions.
- Determining whether workflow progression is possible.
- Producing a structured workflow evaluation result.

WorkflowEvaluator does not apply state transitions, authorize operations, execute actions, or access application services directly.

#### Authoritative Query Boundary

WorkflowCoordinator must not bypass the Orchestrator to retrieve information directly from application services.

The Orchestrator is responsible for obtaining the information required for workflow evaluation through QueryDispatcher and its authorized query handlers.

The resulting authoritative information is supplied to WorkflowCoordinator as evaluation input.

Queries that require authorization or a TrustedExecutionContext must follow the corresponding Orchestrator authorization and operational-admissibility checks before dispatch.

Read-only operations are not automatically exempt from authorization or trusted-context requirements.

In particular, WorkflowService.evaluate_transition is a non-mutating operation that explicitly requires TrustedExecutionContext. It must therefore be invoked through the authorized Orchestrator query path, with a fresh context created after the required checks.

WorkflowCoordinator must not invoke WorkflowService.evaluate_transition directly.

WorkflowEvaluator must base its decisions exclusively on the authoritative information supplied to it.

When required information is missing, inconsistent, stale, or unavailable, the evaluation must report the condition rather than assume that a prerequisite is satisfied.

### 5.2 WorkflowPlanner

Determines the next logical workflow actions based on the evaluation result and the applicable development process.

Responsibilities include:

- Identifying the next eligible workflow step.
- Identifying tasks that may be activated.
- Determining whether a new agent contribution is required.
- Identifying approval dependencies.
- Proposing artifact revisions, task rework, and revalidation within the current lifecycle phase.
- Identifying conditions requiring user intervention.
- Producing an explicit and traceable workflow action plan.

WorkflowPlanner does not execute its plan.

It does not authorize actions or override task dependencies, approval requirements, project lifecycle rules, or platform policies.

The plan is a coordination proposal that must be independently validated by the Orchestrator before its actions are dispatched.

The Director may provide strategic analysis or propose changes to the development plan, but WorkflowPlanner remains responsible for translating accepted workflow conditions into controlled coordination proposals.

### 5.3 WorkflowActionResultRecorder

Records the actual outcomes of workflow actions dispatched by the Orchestrator.

Responsibilities include:

- Receiving authoritative action outcomes provided by the Orchestrator.
- Associating each outcome with its originating coordination record and proposed action.
- Recording confirmed completion, pending, waiting, blocked, failed, or unknown outcomes.
- Preserving operation references and relevant correlation information.
- Recording partial completion and recoverable failures.
- Making recorded outcomes available for subsequent workflow evaluation.

WorkflowActionResultRecorder does not dispatch actions, invoke application services, authorize operations, or create TrustedExecutionContext instances.

It records outcomes reported through the Orchestrator boundary. It must not infer that an action succeeded merely because it was proposed or dispatched.

This is an internal responsibility of WorkflowCoordinator and does not establish a new authorization or execution boundary.

### 5.4 WorkflowEventHandler

Processes relevant persisted events and determines whether workflow reevaluation is required.

Relevant events may include:

- Task created.
- Task activated.
- Task completed.
- Task failed.
- Task cancelled.
- Task retry registered.
- Approval requested.
- Approval granted.
- Approval rejected.
- Approval changes requested.
- Project phase changed.
- Project operational status changed.
- Technical execution completed.
- Technical execution failed.
- Technical execution outcome became uncertain.

The actual event catalogue and event contracts are defined by their respective components.

WorkflowEventHandler must:

- Validate the event structure and origin.
- Identify the affected project and workflow.
- Preserve event correlation and causation information.
- Prevent duplicate processing.
- Determine whether reevaluation is required.
- Report the relevant coordination trigger through the established Orchestrator path.

It must not interpret an event as permission to perform an operation.

It must not independently dispatch actions or create a parallel execution path to application services.

Events are evidence of recorded outcomes, not independent authorization.

### 5.5 WorkflowRecoveryService

Coordinates the identification and analysis of incomplete workflow operations after platform interruption.

Responsibilities include:

- Identifying incomplete workflow coordination records.
- Inspecting their persisted progress.
- Identifying actions that have already completed.
- Identifying actions that remain pending.
- Identifying actions whose outcomes are uncertain.
- Determining whether coordination can safely resume.
- Proposing recovery actions when appropriate.
- Requesting intervention when safe continuation cannot be established.

Recovery must not blindly repeat an operation because its previous response was not received.

Before proposing that an action be repeated, the recovery process must establish its current state through authoritative operation information obtained through the appropriate path.

If an external operation may have completed but its outcome cannot be established, recovery must preserve the uncertainty and request reconciliation or intervention.

Any recovery action that requires an operation against another component must be validated and dispatched by the Orchestrator.

### 5.6 WorkflowCoordinationRepository

Persists the technical progress of workflow coordination.

It supports:

- Creating coordination records.
- Retrieving coordination records.
- Recording workflow evaluation results.
- Recording proposed actions.
- Recording action execution progress.
- Recording completion and failure information.
- Identifying incomplete coordination operations.
- Querying coordination history by project, task, event, or correlation identifier.
- Supporting concurrency control.

The repository does not replace ProjectService, TaskService, WorkflowService, or ApprovalService persistence.

It stores coordination information, not competing copies of authoritative domain state.

The repository is an infrastructure boundary. WorkflowCoordinator must not depend on a specific database implementation.

## 6. Workflow Coordination Model

### 6.1 Workflow Identity

Each project has a logical development workflow associated with its project identity.

WorkflowCoordinator may create multiple coordination records over the lifetime of that workflow.

A coordination record represents a specific attempt to evaluate and advance the workflow.

It is distinct from:

- `project_id`
- `task_id`
- `execution_id`
- `agent_invocation_id`
- Event identifiers

A project may have several coordination operations over time, including operations triggered by user requests, task outcomes, approvals, or recovery.

### 6.2 Coordination Record

A coordination record should preserve, as applicable:

- `coordination_id`
- `project_id`
- `correlation_id`
- `causation_id`
- Trigger type.
- Trigger reference.
- Evaluation result reference or snapshot.
- Proposed actions.
- Action execution progress.
- Creation and update timestamps.
- Completion information.
- Error or intervention information.

The record must provide enough information to determine what WorkflowCoordinator intended to propose and which actions were actually completed.

It must not become a duplicate representation of the project's authoritative phase, status, task states, or approval decisions.

### 6.3 Workflow Phases

The MVP uses the six project lifecycle phases already defined by the platform:

1. `INITIATION`
2. `REQUIREMENTS`
3. `ARCHITECTURE`
4. `IMPLEMENTATION`
5. `VALIDATION`
6. `DELIVERY`

WorkflowCoordinator evaluates progression according to the conditions established for each phase.

The authoritative phase is exclusively the one persisted and managed through WorkflowService.

ProjectService does not own the authoritative phase.

WorkflowCoordinator does not maintain an independent phase value.

When a phase transition is appropriate, WorkflowCoordinator proposes the corresponding action. The Orchestrator validates and dispatches the operation to WorkflowService.

### 6.4 Operational Status

Project operational status is independent of its lifecycle phase.

The MVP defines:

- `ACTIVE`
- `WAITING_APPROVAL`
- `BLOCKED`
- `PAUSED`
- `COMPLETED`
- `CANCELLED`

WorkflowCoordinator must respect the current authoritative operational status.

Examples:

- `ACTIVE`: eligible workflow actions may be proposed.
- `WAITING_APPROVAL`: progression requiring the pending approval must wait.
- `BLOCKED`: affected workflow progression must remain blocked until the condition is resolved.
- `PAUSED`: normal workflow advancement must not continue.
- `COMPLETED`: no new development work may be initiated.
- `CANCELLED`: no new development work may be initiated.

WorkflowService is the exclusive owner of operational-status validation, transitions, and history.

WorkflowCoordinator evaluates the implications of the current status and may propose an appropriate status transition when required.

The Orchestrator validates and dispatches that operation to WorkflowService.

WorkflowCoordinator must not assume that every project in `ACTIVE` can advance. Task dependencies, approvals, resource availability, and other prerequisites still apply.

### 6.5 Workflow Actions

A workflow action represents a proposed logical operation required to advance or maintain the development process.

Examples include:

- Requesting an agent to analyze requirements.
- Coordinating the creation of implementation tasks.
- Activating an eligible task.
- Requesting an architectural review.
- Requesting a human approval.
- Coordinating validation after implementation.
- Requesting artifact revision, task rework, or revalidation within the current lifecycle phase after a rejection or defect.
- Requesting user intervention.

Workflow actions must identify:

- The intended operation.
- The affected project and, where applicable, task.
- The responsible application component.
- The required prerequisites.
- The originating coordination record.
- The expected result.

A workflow action is a proposal. It is not an executable command, authorization, or permission.

The Orchestrator independently evaluates each proposed action, validates its admissibility and authorization, and decides whether it may be dispatched.

When an action requires an agent invocation or technical execution, the Orchestrator dispatches it through the appropriate component.

### 6.6 Workflow Action Outcomes

WorkflowCoordinator must distinguish at least the following conceptual outcomes:

- **COMPLETED:** the requested logical action was confirmed as completed by the responsible component.
- **PENDING:** the action has been accepted but has not yet completed.
- **WAITING:** progression depends on an external condition, such as human approval.
- **BLOCKED:** a required condition prevents continuation.
- **FAILED:** the responsible operation reported a confirmed failure.
- **UNKNOWN:** the outcome cannot currently be established.

These outcomes describe coordination progress. They do not replace the status models of projects, tasks, approvals, or technical executions.

WorkflowCoordinator records outcomes reported through the Orchestrator boundary.

`UNKNOWN` must not be interpreted as success or failure.

A proposal that has not been dispatched must not be recorded as a completed action.

## 7. Workflow Evaluation and Progression

### 7.1 Evaluation Cycle

A typical workflow evaluation and action cycle follows these steps:

1. The Orchestrator receives a coordination trigger.
2. The Orchestrator determines the authoritative information required for workflow evaluation.
3. The Orchestrator obtains that information through QueryDispatcher and the applicable authorized query handlers.
4. Queries requiring authorization or TrustedExecutionContext complete the applicable authorization and operational-admissibility checks before dispatch.
5. The Orchestrator invokes WorkflowCoordinator with the authoritative evaluation input.
6. WorkflowCoordinator verifies that the supplied information is sufficiently consistent for evaluation.
7. WorkflowEvaluator evaluates current workflow conditions.
8. WorkflowPlanner identifies eligible next actions.
9. WorkflowCoordinator persists the evaluation result and proposed actions.
10. WorkflowCoordinator returns its evaluation and action proposals to the Orchestrator.
11. The Orchestrator independently evaluates each proposed action.
12. The Orchestrator validates authorization and operational admissibility for each action.
13. The Orchestrator dispatches accepted commands through CommandDispatcher to the responsible components.
14. The responsible components validate and execute their own business operations.
15. The Orchestrator receives the authoritative operation outcomes.
16. The Orchestrator invokes the appropriate WorkflowCoordinator result-recording operation.
17. WorkflowCoordinator records the actual outcomes.
18. WorkflowCoordinator reevaluates the workflow when the recorded outcomes or other relevant information require it.
19. WorkflowCoordinator returns any new proposals or coordination result to the Orchestrator.

An evaluation does not necessarily result in a new action.

The workflow may legitimately remain waiting, blocked, paused, or completed.

The Orchestrator may reject or defer an individual proposal. Such a decision must not be treated as successful execution. The resulting coordination information must be made available to WorkflowCoordinator so it can record the outcome and reevaluate the workflow.

WorkflowCoordinator does not call the Orchestrator to request dispatch. All proposals and result-recording interactions follow the Orchestrator-to-WorkflowCoordinator direction.

### 7.2 Phase Progression

Phase progression occurs only when the corresponding exit conditions have been satisfied.

Examples include:

| Current phase | Next phase | Main progression condition |
|---|---|---|
| `INITIATION` | `REQUIREMENTS` | Project registration and initial planning are validated. |
| `REQUIREMENTS` | `ARCHITECTURE` | Requirements have received the required human approval. |
| `ARCHITECTURE` | `IMPLEMENTATION` | Architecture has received the required approval. |
| `IMPLEMENTATION` | `VALIDATION` | Implementation is complete and the required review conditions are satisfied. |
| `VALIDATION` | `DELIVERY` | Validation criteria are satisfied. |
| `DELIVERY` | — | Final delivery approval and completion conditions are satisfied. |

These conditions are governed by the lifecycle model and WorkflowService.

WorkflowCoordinator determines when to evaluate them and proposes the corresponding operations.

The Orchestrator validates and dispatches each authorized lifecycle operation to WorkflowService.

WorkflowCoordinator does not independently redefine phase transition rules.

### 7.3 Task Eligibility and Activation

WorkflowCoordinator evaluates whether tasks are logically eligible to proceed.

Relevant conditions may include:

- Required predecessor tasks have completed successfully.
- Required artifacts are available.
- Required approvals are present.
- The project is in an appropriate phase and operational status.
- The task has not been cancelled.
- The task has no unresolved condition preventing activation.

TaskService remains authoritative for task dependencies, status transitions, and business validation.

WorkflowCoordinator may propose task creation or activation when its evaluation identifies the corresponding conditions.

The Orchestrator validates and dispatches each authorized task operation to TaskService.

ExecutionController remains responsible for technical scheduling and execution admission.

A logically eligible task is not necessarily guaranteed to start immediately. Technical resources, concurrency limits, and execution prerequisites may still prevent execution.

### 7.4 Agent Work Coordination

When workflow progression requires an agent contribution:

1. WorkflowCoordinator identifies the required role and work.
2. WorkflowCoordinator proposes the corresponding agent invocation action.
3. The Orchestrator validates the request and its authorization.
4. The Orchestrator dispatches the authorized invocation through AgentManager.
5. AgentManager performs the agent invocation.
6. AgentManager returns the validated AgentResult.
7. The Orchestrator evaluates proposals and coordinates any required application operations.
8. The Orchestrator provides the relevant authoritative outcomes to WorkflowCoordinator.
9. WorkflowCoordinator records the outcomes and reevaluates the workflow.

An agent's successful invocation does not automatically imply that its proposed work has been accepted, approved, or completed.

### 7.5 Waiting for Human Approval

When a mandatory approval is required:

1. WorkflowCoordinator identifies the approval requirement.
2. WorkflowCoordinator proposes the corresponding approval request action when one is needed.
3. The Orchestrator validates and dispatches the authorized operation through ApprovalService.
4. ApprovalService creates the approval request and identifies the exact artifact version.
5. WorkflowCoordinator records the actual outcome reported through the Orchestrator.
6. The appropriate project waiting condition is evaluated.
7. If a status transition is required, WorkflowCoordinator proposes it and the Orchestrator dispatches it through WorkflowService after validation and authorization.
8. The workflow remains pending until a valid decision is recorded.
9. A relevant approval event triggers reevaluation through the established Orchestrator path.
10. WorkflowCoordinator consults authoritative approval information through the appropriate query interface.
11. The next action is proposed according to the recorded decision.

Possible decisions include:

- `APPROVE`
- `REJECT`
- `REQUEST_CHANGES`

A previous approval must not be reused for a different artifact version.

WorkflowCoordinator must not infer approval from user messages, agent recommendations, or the absence of a rejection.

### 7.6 Rework Within the Current Lifecycle Phase

WorkflowCoordinator must support rework when an artifact is rejected, changes are requested, or defects are discovered during review or validation.

Rework does not imply a backward project lifecycle phase transition.

The project lifecycle phase remains unchanged while the affected work is corrected, revised, and revalidated.

Examples include:

- Revising rejected requirements while the project remains in the REQUIREMENTS phase.
- Correcting architectural artifacts while the project remains in the ARCHITECTURE phase.
- Revising implementation work while the project remains in the IMPLEMENTATION phase.
- Correcting defects and repeating validation while the project remains in the VALIDATION phase.

WorkflowCoordinator evaluates the impact of the rejection or defect and proposes the required task, agent, artifact, or approval-related actions.

The Orchestrator independently validates authorization and operational admissibility before dispatching each proposed operation.

WorkflowService remains the sole authority for project lifecycle phase transitions.

Lifecycle phase transitions must follow the approved sequential progression rules. Ordinary backward phase transitions are prohibited.

Rework must preserve:

- Previous phase history.
- Related task and execution history.
- Approval history.
- Artifact versions.
- The reason for the rework.
- The causal relationship with the event or decision that triggered it.

Approvals remain associated with the exact artifact versions originally approved. A revised artifact version must satisfy the applicable approval requirements independently.

WorkflowCoordinator must never represent rework as a backward lifecycle transition.

## 8. Event Processing and Idempotency

### 8.1 Event Sources

WorkflowCoordinator may react to persisted events produced by:

- ProjectService.
- WorkflowService.
- TaskService.
- ApprovalService.
- ExecutionController.
- Other authorized platform components.

Only events relevant to workflow progression should trigger reevaluation.

The event catalogue and event contracts remain owned by the components that produce them.

Events enter workflow coordination through the established event-consumption and Orchestrator path.

### 8.2 Event Processing

For each relevant event, the event-processing path must:

1. Identify the event and its originating component.
2. Validate the event contract and required identifiers.
3. Determine the affected project and workflow.
4. Check whether the event has already been processed by this consumer.
5. Persist or confirm the processing record.
6. Report the relevant coordination trigger through the Orchestrator.
7. Allow the Orchestrator to invoke WorkflowCoordinator for the required evaluation.
8. Record the processing outcome.

Event consumers must be idempotent.

The same event may be delivered more than once. Duplicate delivery must not create duplicate tasks, approvals, agent invocations, or other logical operations.

WorkflowEventHandler does not dispatch the actions proposed after reevaluation.

### 8.3 Ordering and Concurrency

The platform guarantees event ordering only within the applicable aggregate boundaries defined by the event infrastructure.

WorkflowCoordinator must not assume global event ordering across different aggregates.

Before proposing an action based on an event, it must verify the current authoritative state through the appropriate service interfaces.

Concurrent workflow evaluations for the same project must not cause conflicting phase transitions or duplicate activation of the same logical work.

The implementation must use persisted coordination records and appropriate concurrency controls to prevent conflicting operations.

The exact locking and concurrency mechanism will be defined in the technical interface and implementation specifications.

### 8.4 Event Failures

Transient event-processing failures may be retried according to the platform's established retry and backoff policy.

A retry must not bypass idempotency checks.

When an event cannot be processed safely, the failure must be recorded and made visible for diagnosis.

Repeated failure or an unresolved outcome may require intervention.

## 9. Recovery and Failure Handling

### 9.1 Recovery Principles

Workflow recovery must be based on persisted coordination records and authoritative service information.

WorkflowCoordinator must not reconstruct missing state by asking an LLM to guess what happened.

The recovery process must distinguish between:

- Actions that were proposed but never dispatched.
- Actions that were dispatched and remain pending.
- Actions confirmed as completed.
- Actions confirmed as failed.
- Actions whose outcome is unknown.

A proposed action must not be treated as dispatched merely because it was persisted in a coordination record.

### 9.2 Interrupted Coordination

If the platform stops during a workflow operation:

1. WorkflowRecoveryService identifies incomplete coordination records.
2. It retrieves the persisted action progress.
3. It identifies the responsible component for each relevant action.
4. It determines which actions were never dispatched.
5. It identifies actions that may already have completed.
6. It requests or uses authoritative operation information through the appropriate path.
7. It identifies actions that may safely resume.
8. It avoids repeating operations whose outcomes remain uncertain.
9. It records the recovery analysis and proposed next steps.
10. It requests intervention if safe continuation cannot be established.

Any operation required to resume or reconcile work must be validated and dispatched by the Orchestrator.

### 9.3 Uncertain Outcomes

An action may have completed in another component even though the Orchestrator or WorkflowCoordinator did not receive its response.

In that situation, the recovery process must inspect the authoritative operation state before deciding what to do.

It must not automatically repeat operations that may have non-idempotent effects.

If the outcome remains unknown, the coordination record must preserve that uncertainty.

The workflow may remain blocked until reconciliation or explicit intervention resolves the condition.

### 9.4 Failure Isolation

A failure affecting one task or workflow branch should not automatically invalidate unrelated work.

However, a failure affecting a required prerequisite must prevent dependent work from advancing.

WorkflowCoordinator evaluates the impact using the authoritative task and workflow information.

It does not independently change task states or override dependency rules.

### 9.5 Emergency Stop and Pause

WorkflowCoordinator must respect the global Emergency Stop condition and project pause state.

When Emergency Stop is active:

- No new workflow-driven work may be initiated.
- Pending coordination actions must not bypass the stop condition.
- Active technical operations are handled through the established emergency-stop and ExecutionController mechanisms.
- Recovery and resumption require the established safety checks and explicit user confirmation.

When a project is `PAUSED`, normal workflow advancement must remain suspended.

WorkflowCoordinator may still support permitted inspection, status retrieval, and recovery coordination, provided these operations do not violate the active restrictions.

The Orchestrator remains responsible for enforcing the Emergency Stop and other platform-level restrictions when evaluating and dispatching actions.

## 10. Persistence and Consistency

WorkflowCoordinator persists its own coordination progress through WorkflowCoordinationRepository.

It does not maintain authoritative copies of:

- Project phase or operational status.
- Task status or dependencies.
- Approval decisions.
- Execution status.
- Artifact approval state.

Those values remain owned by their respective components.

### 10.1 Multi-step Coordination

A workflow may involve multiple independent application services.

WorkflowCoordinator must not assume that the complete workflow can be executed as one global database transaction.

Each service remains responsible for persisting its own state changes and corresponding events.

WorkflowCoordinator records the progress of the overall coordination operation and resumes it when necessary.

The Orchestrator controls the dispatch of individual actions and provides their actual outcomes for recording.

### 10.2 Partial Completion

A coordination operation may involve several proposed actions, some of which are dispatched and complete while others are rejected, pending, or remain unresolved.

The coordination record must preserve the outcome of each action.

A later failure must not erase or silently reverse previously completed operations.

Compensation, when required, must be an explicit operation validated by the responsible application services and authorized through the Orchestrator.

No automatic global rollback is assumed.

### 10.3 Transactional Outbox and Event Log

The platform's established Event Log and Transactional Outbox approach applies to relevant state changes and event publication.

WorkflowCoordinator must use the established event infrastructure rather than implementing an independent event publication mechanism.

Coordination progress and event-consumer processing records must be persisted sufficiently to support recovery and idempotent processing.

## 11. Security and Authorization

WorkflowCoordinator operates within the authorization boundaries established by the Orchestrator.

It must not:

- Grant permissions.
- Expand agent capabilities.
- Authorize tool requests.
- Dispatch actions independently.
- Create or reuse TrustedExecutionContext instances for downstream operations.
- Bypass human approval.
- Override global platform restrictions.
- Execute operations directly against infrastructure.

Every proposed action that can affect project state or initiate work must be evaluated independently by the Orchestrator.

The Orchestrator is responsible for validating both authorization and operational admissibility before dispatching an operation.

Operational admissibility includes applicable platform lifecycle restrictions, Emergency Stop conditions, and other relevant safety controls.

For each operation that requires a TrustedExecutionContext, the trusted Orchestrator execution boundary creates a fresh context only after the required authorization and operational-admissibility checks have succeeded.

The context must be bound to the specific authorized operation and its project scope.

A context created for one operation must not be reused for another operation.

WorkflowCoordinator does not create, modify, or propagate trusted authorization contexts.

Read-only queries must also follow the Orchestrator-controlled query path. Their read-only nature does not automatically exempt them from authorization or trusted-context requirements.

The approved TrustedExecutionContext contract remains the responsibility of the trusted orchestration boundary and the receiving application services.

Agent proposals are untrusted inputs until evaluated and authorized by the Orchestrator.

An action plan does not constitute permission to execute its actions.

## 12. Observability and Traceability

WorkflowCoordinator must provide enough information to reconstruct the logical progression of a project.

Relevant records should include:

- Coordination identifier.
- Project identifier.
- Trigger type and reference.
- Correlation and causation identifiers.
- Evaluation outcome.
- Proposed actions.
- Action dispatch status, when reported.
- Action execution outcomes.
- Waiting or blocked reasons.
- Recovery decisions.
- Failure information.
- Timestamps.
- References to relevant tasks, approvals, events, and executions.

Logs must be structured and must not expose secrets or unnecessary sensitive information.

WorkflowCoordinator must preserve the platform's correlation identifiers throughout its operations.

The Director's reasoning may be retained according to the platform's agent interaction and audit policies, but it must remain distinct from authoritative workflow decisions.

A proposed action, an authorization decision, a dispatch attempt, and an authoritative operation outcome must remain distinguishable in the coordination history.

## 13. MVP Scope

The initial implementation of WorkflowCoordinator should support:

1. Coordination of the six defined project lifecycle phases.
2. Evaluation of project phase and operational status using WorkflowService as the authoritative source.
3. Coordination proposals for task activation through TaskService.
4. Evaluation of task dependencies through authoritative service information.
5. Coordination proposals for agent work through the Orchestrator and AgentManager.
6. Coordination of human approval waiting and continuation.
7. Coordination proposals for artifact revision, task rework, and revalidation within the current lifecycle phase.
8. Reaction to relevant project, task, approval, and execution events through the established orchestration path.
9. Idempotent event processing.
10. Persistent coordination records.
11. Recording actual action outcomes reported by the Orchestrator.
12. Recovery of incomplete coordination operations.
13. Protection against duplicate logical actions.
14. Emergency Stop and project pause compliance.
15. Structured logs and traceability.

The implementation should remain compatible with the existing SQLite-based persistence and event infrastructure.

## 14. Out of Scope for the MVP

The following capabilities are not required initially:

- Distributed workflow orchestration across multiple platform instances.
- A general-purpose external workflow engine.
- A visual workflow designer.
- Arbitrary user-defined workflow graphs.
- Dynamic workflow plugin loading.
- Complex parallel workflow branches with independent execution engines.
- Automatic business-process optimization.
- LLM-controlled workflow state transitions.
- Automatic approval decisions.
- Global transactional rollback across application services.
- Independent task or technical execution scheduling.

These capabilities may be considered later if justified by concrete platform requirements.

## 15. Architectural Decisions and Constraints

The following decisions define the initial architectural baseline:

1. WorkflowCoordinator belongs to the Orchestrator's internal coordination architecture.
2. The Orchestrator retains central authority over workflow coordination, authorization, and dispatch.
3. WorkflowCoordinator owns logical workflow evaluation, action proposals, outcome recording, and reevaluation.
4. WorkflowCoordinator does not authorize or dispatch its proposed actions.
5. WorkflowService exclusively owns project lifecycle phase, operational status, transition rules, and history.
6. ProjectService owns project identity, information, configuration, and administration, not lifecycle state.
7. TaskService owns task state, dependencies, and task business operations.
8. ApprovalService owns human approval requests and decisions.
9. AgentManager owns the technical lifecycle of agent invocations.
10. ExecutionController owns technical execution lifecycle and scheduling.
11. ResourceManager owns resource budgets and reservations.
12. WorkflowCoordinator does not directly invoke agents, tools, application operations, or infrastructure.
13. The Orchestrator independently evaluates and dispatches each proposed action.
14. A workflow action plan is a proposal, not an authorization or execution instruction.
15. The Orchestrator creates a fresh TrustedExecutionContext only after authorization and operational-admissibility checks have succeeded, for each operation that requires one.
16. WorkflowCoordinator does not create, modify, or reuse TrustedExecutionContext instances.
17. Agent proposals do not modify authoritative workflow state.
18. Workflow progression is based on verified conditions and persisted outcomes.
19. WorkflowCoordinator records actual outcomes and does not presume successful execution.
20. Event processing must be idempotent and recoverable.
21. Uncertain outcomes must not be treated as successful or blindly retried.
22. Coordination records must not duplicate authoritative domain state.
23. Mandatory human approvals and Emergency Stop restrictions cannot be bypassed.
24. WorkflowCoordinator receives authoritative query information through the Orchestrator-controlled QueryDispatcher path and does not access application services directly.
25. The Orchestrator independently authorizes and dispatches every proposed state-changing operation through CommandDispatcher.
26. Read-only operations may still require authorization and TrustedExecutionContext, according to their respective contracts.
27. Project lifecycle phase transitions follow the approved sequential progression rules. Rework and revalidation take place within the current phase; ordinary backward phase transitions are prohibited.

## 16. Dependencies and Future Specifications

The implementation of WorkflowCoordinator depends on the following component contracts:

- Orchestrator interface.
- WorkflowService interface.
- ProjectService interface.
- TaskService interface.
- ApprovalService interface.
- AgentManager interface.
- ExecutionController interface.
- Event consumption and publication contracts.
- WorkflowCoordinationRepository interface.

The following documents define or will further define its implementation:

1. `docs/04-specifications/workflow-coordinator-interface.md`
2. `docs/05-quality/workflow-coordinator-test-strategy.md`

The interface specification will define the public and internal contracts, data structures, operation results, interaction with the Orchestrator, and error handling.

The test strategy will define unit, integration, recovery, idempotency, concurrency, and component-boundary tests.

The WorkflowCoordinator interface must remain consistent with the approved WorkflowService and Orchestrator contracts. It must not introduce parallel lifecycle DTOs, generic execution contexts, or direct-dispatch operations that contradict those contracts.

## 17. Open Implementation Considerations

The following details are intentionally left for the interface and implementation specifications:

- Exact coordination record structure.
- Exact workflow evaluation and action-plan data structures.
- Exact coordination and action status enumerations.
- Event-consumer persistence contract.
- Concurrency-control mechanism for simultaneous evaluations.
- Retry and backoff configuration for event processing.
- Exact recovery inspection and reconciliation operations.
- Concrete mapping between workflow actions and application-service operations.
- Exact evaluation input contracts supplied by the Orchestrator after resolving the required queries through QueryDispatcher.
- Exact mapping between WorkflowCoordinator evaluation requirements and Orchestrator-controlled query operations.

These details must be resolved without changing the architectural ownership and interaction boundaries established in this document.
