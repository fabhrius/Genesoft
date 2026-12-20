# WorkflowCoordinator — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** WorkflowCoordinator Architecture Design  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial design proposal  
**Destination:** `docs/03-architecture/workflow-coordinator-design.md`

---

## 1. Purpose

This document defines the architecture and responsibilities of the `WorkflowCoordinator` component.

WorkflowCoordinator coordinates the logical progression of a software development project. It determines which workflow steps are eligible to proceed, coordinates the activation of work, reacts to relevant outcomes and events, and manages workflow continuation, waiting, returns, and recovery.

Its purpose is to ensure that project work progresses in a controlled, consistent, traceable, and recoverable manner.

WorkflowCoordinator is an application-level coordination component within the Orchestrator architecture.

It does not replace the Orchestrator or the application services responsible for project, task, approval, and workflow business rules.

## 2. Architectural Principles

WorkflowCoordinator follows these principles:

1. **Logical workflow coordination:** It manages the progression of development work, not the technical execution of processes.
2. **Centralized authority:** Workflow coordination takes place under the authority of the Orchestrator.
3. **Business-rule ownership:** Application services remain authoritative for their respective domain rules and state changes.
4. **Explicit progression:** Workflow advancement is based on verifiable conditions and persisted outcomes, not assumptions made by an agent.
5. **Event-driven reaction:** Relevant persisted events may trigger workflow reevaluation and continuation.
6. **Recoverability:** Workflow coordination must tolerate interruptions and resume from persisted information.
7. **Idempotency:** Reprocessing the same event or coordination request must not create duplicate logical effects.
8. **Traceability:** Workflow decisions and actions must preserve their causal and operational relationships.
9. **Human approval:** Mandatory human approvals cannot be bypassed by workflow logic or agent proposals.
10. **Separation of concerns:** WorkflowCoordinator coordinates services; it does not absorb their business rules.

## 3. Scope and Responsibilities

### 3.1 Responsibilities

WorkflowCoordinator is responsible for:

1. Evaluating the current logical state of a development workflow.
2. Determining which workflow steps are eligible to proceed.
3. Coordinating the progression between project lifecycle phases.
4. Coordinating task activation through the appropriate application services.
5. Evaluating workflow prerequisites and dependencies using authoritative service information.
6. Coordinating waiting conditions, including mandatory human approvals.
7. Coordinating returns to previous phases or steps when required.
8. Reacting to relevant task, project, approval, and execution outcomes.
9. Coordinating workflow continuation after successful or unsuccessful work.
10. Coordinating the re-entry of eligible retried tasks into the workflow.
11. Detecting workflow conditions that require user intervention.
12. Persisting coordination progress and relevant decisions.
13. Recovering incomplete workflow coordination after platform interruption.
14. Reporting workflow outcomes and exceptional conditions to the Orchestrator.

### 3.2 Explicit Exclusions

WorkflowCoordinator must not:

- Act as an alternative Orchestrator.
- Grant permissions or authorize operations independently.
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
- Invent missing workflow information or infer successful outcomes from incomplete evidence.

The responsible application services and infrastructure components retain authority over their respective responsibilities.

## 4. Relationship with Other Components

### 4.1 Orchestrator

The Orchestrator is the central coordination authority of the platform.

It coordinates WorkflowCoordinator operations and ensures that workflow progression remains subject to authorization, platform policies, project state, approvals, and emergency-stop restrictions.

The Orchestrator:

- Receives user and internal requests.
- Validates request admissibility and authorization.
- Coordinates WorkflowCoordinator.
- Coordinates agent invocations through AgentManager.
- Evaluates agent proposals.
- Coordinates application services.
- Handles user intervention and platform-level decisions.

WorkflowCoordinator does not expose an independent operational path that bypasses the Orchestrator.

It may be invoked by the Orchestrator in response to user requests, internal operations, or relevant persisted events.

### 4.2 WorkflowService

WorkflowService owns the business rules and operations associated with the project workflow.

Its responsibilities include:

- Validating project phase transitions.
- Validating project operational-status transitions.
- Checking phase-specific business conditions.
- Applying permitted lifecycle transitions.
- Maintaining workflow-related domain information.
- Enforcing lifecycle invariants.

WorkflowCoordinator determines when a workflow transition or action should be considered.

WorkflowService validates whether the corresponding business operation is valid and applies it.

WorkflowCoordinator must not duplicate the rules implemented by WorkflowService.

### 4.3 ProjectService

ProjectService owns project-related business operations.

It is responsible for:

- Project creation and retrieval.
- Project information and configuration.
- Project phase and operational-status information.
- Applying authorized project operations.
- Maintaining project-level consistency.

WorkflowCoordinator consults ProjectService for authoritative project information and requests applicable project operations through its interface.

It must not modify project data directly.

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

WorkflowCoordinator coordinates when tasks should become eligible for activation.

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

WorkflowCoordinator consults ApprovalService to determine whether an approval requirement has been satisfied.

When approval is pending, WorkflowCoordinator coordinates the appropriate waiting condition.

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

WorkflowCoordinator determines when an agent's work is required and coordinates its invocation through the Orchestrator.

It does not invoke agents directly.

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

WorkflowCoordinator determines which logical work should proceed.

ExecutionController determines when and how an accepted technical execution can be performed.

WorkflowCoordinator must not implement an alternative technical scheduler or execution lifecycle.

### 4.8 EventPublisher and Project Event Log

Application services persist their state changes and corresponding events through the applicable persistence mechanism.

EventPublisher publishes pending persisted events.

WorkflowCoordinator may consume relevant events to reevaluate workflow conditions and coordinate subsequent actions.

EventPublisher does not decide workflow progression.

Events do not directly invoke the Director or grant authority to perform operations.

Event processing must respect the platform's established requirements for idempotency, retries, correlation, and causation.

## 5. Internal Architecture

WorkflowCoordinator acts as a façade coordinating specialized workflow responsibilities.

The initial internal decomposition is:

### 5.1 WorkflowEvaluator

Evaluates the current workflow situation and determines which logical actions may be considered next.

Responsibilities include:

- Retrieving authoritative project information.
- Retrieving relevant task information.
- Identifying completed and pending prerequisites.
- Checking phase-specific progression conditions.
- Identifying pending approvals.
- Identifying blocked or unresolved workflow conditions.
- Determining whether workflow progression is possible.
- Producing a structured workflow evaluation result.

WorkflowEvaluator does not apply state transitions or execute operations.

Its evaluation must be based on authoritative information obtained through the appropriate application-service interfaces.

When required information is missing, inconsistent, or unavailable, the evaluation must report the condition rather than assume that the prerequisite is satisfied.

### 5.2 WorkflowPlanner

Determines the next logical workflow actions based on the evaluation result and the applicable development process.

Responsibilities include:

- Identifying the next eligible workflow step.
- Identifying tasks that may be activated.
- Determining whether a new agent contribution is required.
- Identifying approval dependencies.
- Coordinating returns to previous steps.
- Identifying conditions requiring user intervention.
- Producing an explicit and traceable workflow action plan.

WorkflowPlanner does not execute its plan.

It does not override task dependencies, approval requirements, project lifecycle rules, or platform policies.

The plan is a coordination proposal that must be validated before its actions are applied.

The Director may provide strategic analysis or propose changes to the development plan, but WorkflowPlanner remains responsible for translating accepted workflow conditions into controlled coordination actions.

### 5.3 WorkflowActionCoordinator

Coordinates the execution of approved logical workflow actions through the responsible platform components.

Responsibilities include:

- Requesting task creation or activation through TaskService.
- Requesting project lifecycle transitions through WorkflowService.
- Coordinating approval-related actions through ApprovalService.
- Requesting agent invocations through the Orchestrator.
- Coordinating technical work through ExecutionController when appropriate.
- Collecting operation outcomes.
- Recording coordination progress.
- Handling partial completion and recoverable failures.

WorkflowActionCoordinator must not execute business operations directly or bypass the responsible services.

Each action must have an identifiable result so that interrupted coordination can determine which operations have already completed.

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
- Delegate workflow evaluation to WorkflowCoordinator.

It must not interpret an event as permission to perform an operation.

Events are evidence of recorded outcomes, not independent authorization.

### 5.5 WorkflowRecoveryService

Coordinates recovery of incomplete workflow operations after platform interruption.

Responsibilities include:

- Identifying incomplete workflow coordination records.
- Inspecting their persisted progress.
- Identifying actions that have already completed.
- Identifying actions that remain pending.
- Checking the authoritative state of affected services.
- Determining whether coordination can safely resume.
- Detecting uncertain or inconsistent outcomes.
- Requesting intervention when safe continuation cannot be established.

Recovery must not blindly repeat an operation because its previous response was not received.

Before resuming an action, the component must establish its current state through the responsible service or operation record.

If an external operation may have completed but its outcome cannot be established, recovery must preserve the uncertainty and request reconciliation or intervention.

### 5.6 WorkflowCoordinationRepository

Persists the technical progress of workflow coordination.

It supports:

- Creating coordination records.
- Retrieving coordination records.
- Recording workflow evaluation results.
- Recording planned actions.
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
- Planned actions.
- Action execution progress.
- Creation and update timestamps.
- Completion information.
- Error or intervention information.

The record must provide enough information to determine what WorkflowCoordinator intended to do and which actions were actually completed.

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

The authoritative phase remains the one persisted and managed through ProjectService and WorkflowService.

WorkflowCoordinator does not maintain an independent phase value.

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

- `ACTIVE`: eligible workflow actions may be coordinated.
- `WAITING_APPROVAL`: progression requiring the pending approval must wait.
- `BLOCKED`: affected workflow progression must remain blocked until the condition is resolved.
- `PAUSED`: normal workflow advancement must not continue.
- `COMPLETED`: no new development work may be initiated.
- `CANCELLED`: no new development work may be initiated.

WorkflowService remains responsible for validating and applying status transitions.

WorkflowCoordinator must not assume that every project in `ACTIVE` can advance. Task dependencies, approvals, resource availability, and other prerequisites still apply.

### 6.5 Workflow Actions

A workflow action represents a logical operation required to advance or maintain the development process.

Examples include:

- Requesting an agent to analyze requirements.
- Coordinating the creation of implementation tasks.
- Activating an eligible task.
- Requesting an architectural review.
- Waiting for a human approval.
- Coordinating validation after implementation.
- Returning work to an earlier phase after a rejection or defect.
- Requesting user intervention.

Workflow actions must identify:

- The intended operation.
- The affected project and, where applicable, task.
- The responsible application component.
- The required prerequisites.
- The originating coordination record.
- The expected result.

A workflow action is not itself a technical execution request.

When an action requires an agent invocation or technical execution, WorkflowCoordinator delegates through the appropriate component.

### 6.6 Workflow Action Outcomes

WorkflowCoordinator must distinguish at least the following conceptual outcomes:

- **COMPLETED:** the requested logical action was confirmed as completed.
- **PENDING:** the action has been accepted but has not yet completed.
- **WAITING:** progression depends on an external condition, such as human approval.
- **BLOCKED:** a required condition prevents continuation.
- **FAILED:** the responsible operation reported a confirmed failure.
- **UNKNOWN:** the outcome cannot currently be established.

These outcomes describe coordination progress. They do not replace the status models of projects, tasks, approvals, or technical executions.

`UNKNOWN` must not be interpreted as success or failure.

## 7. Workflow Evaluation and Progression

### 7.1 Evaluation Cycle

A typical workflow evaluation follows these steps:

1. Receive a coordination trigger from the Orchestrator or an authorized internal event.
2. Validate the trigger and its execution context.
3. Retrieve authoritative project information.
4. Retrieve relevant task, dependency, approval, and execution information.
5. Verify that the information is sufficiently consistent for evaluation.
6. Evaluate current workflow conditions.
7. Identify eligible next actions.
8. Produce a structured evaluation result and action plan.
9. Validate the proposed actions against current platform conditions.
10. Persist the coordination record.
11. Delegate approved actions to the responsible components.
12. Collect and record their outcomes.
13. Determine whether another evaluation is required.
14. Report the coordination result to the Orchestrator.

An evaluation does not necessarily result in a new action.

The workflow may legitimately remain waiting, blocked, paused, or completed.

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

These conditions are governed by the lifecycle model and the responsible application services.

WorkflowCoordinator determines when to evaluate them and coordinates the corresponding operations.

It does not independently redefine phase transition rules.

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

ExecutionController remains responsible for technical scheduling and execution admission.

A logically eligible task is not necessarily guaranteed to start immediately. Technical resources, concurrency limits, and execution prerequisites may still prevent execution.

### 7.4 Agent Work Coordination

When workflow progression requires an agent contribution:

1. WorkflowCoordinator identifies the required role and work.
2. The Orchestrator validates the request and coordinates the invocation through AgentManager.
3. AgentManager performs the agent invocation.
4. AgentManager returns the validated AgentResult.
5. The Orchestrator evaluates proposals and coordinates any required application operations.
6. WorkflowCoordinator reevaluates the workflow using the resulting authoritative information.

An agent's successful invocation does not automatically imply that its proposed work has been accepted, approved, or completed.

### 7.5 Waiting for Human Approval

When a mandatory approval is required:

1. The responsible component creates the approval request through ApprovalService.
2. The approval identifies the exact artifact version.
3. WorkflowCoordinator recognizes that progression depends on the approval.
4. The appropriate project waiting condition is coordinated through WorkflowService.
5. The workflow remains pending until a valid decision is recorded.
6. A relevant approval event triggers reevaluation.
7. WorkflowCoordinator consults ApprovalService to establish the authoritative decision.
8. The next action is coordinated according to the recorded decision.

Possible decisions include:

- `APPROVE`
- `REJECT`
- `REQUEST_CHANGES`

A previous approval must not be reused for a different artifact version.

WorkflowCoordinator must not infer approval from user messages, agent recommendations, or the absence of a rejection.

### 7.6 Returns to Previous Phases

The workflow may need to return to an earlier phase because of:

- Rejected artifacts.
- Requested changes.
- Defects discovered during review or validation.
- Inconsistent requirements.
- Architectural changes.
- Other explicitly recognized workflow conditions.

WorkflowCoordinator evaluates the impact and coordinates the required return through WorkflowService and the relevant application services.

The return must preserve:

- Previous phase history.
- Related task history.
- Approval history.
- Artifact versions.
- The reason for the return.
- The causal relationship with the event or decision that triggered it.

A return to a previous phase does not erase previously completed work or historical approvals.

Approvals remain associated with the exact versions originally approved.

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

### 8.2 Event Processing

For each relevant event, WorkflowCoordinator must:

1. Identify the event and its originating component.
2. Validate the event contract and required identifiers.
3. Determine the affected project and workflow.
4. Check whether the event has already been processed by this consumer.
5. Persist or confirm the processing record.
6. Trigger the required workflow evaluation.
7. Record the processing outcome.

Event consumers must be idempotent.

The same event may be delivered more than once. Duplicate delivery must not create duplicate tasks, approvals, agent invocations, or other logical operations.

### 8.3 Ordering and Concurrency

The platform guarantees event ordering only within the applicable aggregate boundaries defined by the event infrastructure.

WorkflowCoordinator must not assume global event ordering across different aggregates.

Before applying an action based on an event, it must verify the current authoritative state through the responsible service.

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

- Actions that were never started.
- Actions that were accepted but remain pending.
- Actions confirmed as completed.
- Actions confirmed as failed.
- Actions whose outcome is unknown.

### 9.2 Interrupted Coordination

If the platform stops during a workflow operation:

1. WorkflowRecoveryService identifies incomplete coordination records.
2. It retrieves the persisted action progress.
3. It consults the responsible service for each relevant operation.
4. It determines which actions are already completed.
5. It identifies actions that may safely resume.
6. It avoids repeating operations whose outcomes remain uncertain.
7. It records the recovery decision.
8. It requests intervention if safe continuation cannot be established.

### 9.3 Uncertain Outcomes

An action may have completed in another component even though WorkflowCoordinator did not receive its response.

In that situation, the coordinator must inspect the authoritative operation state before deciding what to do.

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

### 10.2 Partial Completion

A coordination operation may involve several actions, some of which complete while others fail or remain pending.

The coordination record must preserve the outcome of each action.

A later failure must not erase or silently reverse previously completed operations.

Compensation, when required, must be an explicit operation validated by the responsible application services.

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
- Bypass human approval.
- Override global platform restrictions.
- Execute operations directly against infrastructure.

Every action that can affect project state or initiate work must be coordinated through the appropriate authorized path.

WorkflowCoordinator must validate that its coordination request is associated with a valid project and execution context.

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
- Planned actions.
- Action execution outcomes.
- Waiting or blocked reasons.
- Recovery decisions.
- Failure information.
- Timestamps.
- References to relevant tasks, approvals, events, and executions.

Logs must be structured and must not expose secrets or unnecessary sensitive information.

WorkflowCoordinator must preserve the platform's correlation identifiers throughout its operations.

The Director's reasoning may be retained according to the platform's agent interaction and audit policies, but it must remain distinct from authoritative workflow decisions.

## 13. MVP Scope

The initial implementation of WorkflowCoordinator should support:

1. Coordination of the six defined project lifecycle phases.
2. Evaluation of project phase and operational status.
3. Coordination of task activation through TaskService.
4. Evaluation of task dependencies through authoritative service information.
5. Coordination of agent work through the Orchestrator and AgentManager.
6. Coordination of human approval waiting and continuation.
7. Coordination of returns to previous phases.
8. Reaction to relevant project, task, approval, and execution events.
9. Idempotent event processing.
10. Persistent coordination records.
11. Recovery of incomplete coordination operations.
12. Protection against duplicate logical actions.
13. Emergency Stop and project pause compliance.
14. Structured logs and traceability.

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
2. The Orchestrator retains central authority over workflow coordination.
3. WorkflowCoordinator owns logical workflow coordination, not business rules.
4. WorkflowService owns project lifecycle transition rules.
5. ProjectService owns project business operations.
6. TaskService owns task state, dependencies, and task business operations.
7. ApprovalService owns human approval requests and decisions.
8. AgentManager owns the technical lifecycle of agent invocations.
9. ExecutionController owns technical execution lifecycle and scheduling.
10. ResourceManager owns resource budgets and reservations.
11. WorkflowCoordinator does not directly invoke agents, tools, or infrastructure.
12. Agent proposals do not modify authoritative workflow state.
13. Workflow progression is based on verified conditions and persisted outcomes.
14. Event processing must be idempotent and recoverable.
15. Uncertain outcomes must not be treated as successful or blindly retried.
16. Coordination records must not duplicate authoritative domain state.
17. Mandatory human approvals and Emergency Stop restrictions cannot be bypassed.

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

The following documents should be prepared after this architecture design has been reviewed and approved:

1. `docs/04-specifications/workflow-coordinator-interface.md`
2. `docs/05-quality/workflow-coordinator-test-strategy.md`

The interface specification will define the public and internal contracts, data structures, operation results, and error handling.

The test strategy will define unit, integration, recovery, idempotency, concurrency, and component-boundary tests.

## 17. Open Implementation Considerations

The following details are intentionally left for the interface and implementation specifications:

- Exact coordination record structure.
- Exact workflow evaluation and action-plan data structures.
- Exact coordination and action status enumerations.
- Event-consumer persistence contract.
- Concurrency-control mechanism for simultaneous evaluations.
- Retry and backoff configuration for event processing.
- Exact recovery inspection and reconciliation operations.
- Concrete mapping between workflow actions and application-service