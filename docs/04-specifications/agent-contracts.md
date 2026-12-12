# Agent Contracts

**Document ID:** SPEC-001\
**Version:** 0.1\
**Date:** 2026-12-07\
**Status:** Draft for review\
**Location:** `docs/04-specifications/agent-contracts.md`

## 1. Purpose

This document consolidates the conceptual contracts used to exchange
task data, context, execution metadata, tool requests and results,
errors, and agent results within the AI Software Development Team
platform.

It records the structures and invariants agreed during the design
discussions. It is a baseline for implementation, not a commitment to a
particular validation library, serialization format, or persistence
technology beyond decisions already made elsewhere in the architecture.

The contracts are designed to preserve clear separation between:

-   Functional information exchanged between components.
-   Technical execution and correlation metadata.
-   Requests proposed by agents.
-   Authorization and execution decisions controlled by the platform.

## 2. Design principles

1.  **Explicit contracts:** data exchanged between components has
    defined fields and semantics.
2.  **Immutability:** contract instances are immutable after
    construction, unless a specific lifecycle model states otherwise.
3.  **Validation at boundaries:** each component validates the aspects
    for which it is responsible.
4.  **No implicit authority:** a request or proposal from an agent does
    not grant permission to perform an operation.
5.  **Traceability:** operations and results can be related to their
    project, task, invocation, and causal origin where applicable.
6.  **Versioning:** contracts and schemas are versioned; incompatible
    changes require a new version.
7.  **No invented information:** missing or inconsistent information
    must be reported, not fabricated.
8.  **Separation of technical and functional outcomes:** a technically
    successful invocation does not necessarily mean that the requested
    work is functionally correct or approved.

## 3. Responsibility overview

  -----------------------------------------------------------------------
  Component                           Contract responsibilities
  ----------------------------------- -----------------------------------
  `ContextBuilder`                    Builds a coherent, authorized and
                                      immutable `AgentContext` for an
                                      `AgentTask`.

  `AgentManager`                      Validates task/context
                                      compatibility, agent output
                                      schemas, tool-request structure and
                                      proposal/request structure; manages
                                      the agent invocation cycle.

  `Orchestrator`                      Retains operational authority;
                                      authorizes tool use, evaluates
                                      proposals, coordinates workflow and
                                      validates operational consequences.

  `ToolManager`                       Locates and executes authorized
                                      tools; validates tool results
                                      against the applicable output
                                      contract.

  `ExecutionController`               Controls execution resources and
                                      processes, including uncertain
                                      outcomes after timeouts.

  `ProjectService`, `TaskService`,    Apply domain and workflow rules
  `ApprovalService` and other         within their responsibilities.
  application services                

  Artifact and persistence services   Resolve artifact references,
                                      versions, persistence and
                                      project-state consistency.
  -----------------------------------------------------------------------

This table describes responsibility boundaries. It does not imply that
every validation must be implemented in one class; implementation may
delegate to specialized validators.

## 4. AgentTask

### 4.1 Structure

``` python
@dataclass(frozen=True)
class AgentTask:
    task_id: str
    agent_id: str
    description: str
    expected_output: str
    artifact_refs: tuple[str, ...]
    constraints: tuple[str, ...]
    contract_version: str
```

### 4.2 Semantics

`AgentTask` describes the work assigned to an agent. It does not contain
scheduling priority, execution metadata, permissions, or the agent's
runtime context.

### 4.3 Invariants

1.  `task_id`, `agent_id` and `contract_version` are required and must
    not be empty.
2.  `description` must meaningfully describe the requested work.
3.  `expected_output` must define the expected result.
4.  `artifact_refs` and `constraints` may be empty.
5.  `artifact_refs` must not contain duplicate references.
6.  Contract-version compatibility is checked by `AgentManager` before
    dispatch; it is not delegated to the LLM.
7.  Priority and scheduling information belong to task management and
    planning, not to this contract.

## 5. AgentContext

### 5.1 Structure

``` python
@dataclass(frozen=True)
class AgentContext:
    instructions: AgentInstructions
    task_data: TaskContextData
    project_data: ProjectContextData
    references: tuple[ContextReference, ...]
```

`AgentContext` contains the information an agent is allowed and expected
to use for its task. It does not contain `ExecutionContext`.

All four blocks are required. Their collections may be empty when no
relevant information exists. The context must be sufficient and
authorized for the task; it is not required to contain every possible
category of information.

`ContextBuilder` is the sole component responsible for constructing the
context. The agent may consult the context but cannot modify it.

The context must represent a coherent snapshot of project data and
versions. If coherence cannot be guaranteed, `ContextBuilder` must not
silently provide a mixture of inconsistent versions.

### 5.2 AgentInstructions

``` python
@dataclass(frozen=True)
class AgentInstructions:
    role_instructions: str
    task_instructions: str
    output_instructions: str
```

-   `role_instructions`: general role, responsibilities and boundaries
    of the agent.
-   `task_instructions`: guidance for approaching the specific task.
-   `output_instructions`: expected response format and structure.

Invariants:

1.  All three fields are required and must not be empty.
2.  `role_instructions` must come from an approved and active
    configuration.
3.  `task_instructions` must be consistent with the associated
    `AgentTask`.
4.  `output_instructions` must correspond to the expected output schema.
5.  Instructions are immutable during an invocation.
6.  Instructions do not grant permissions or operational authority.
    Platform controls remain authoritative.
7.  Platform-generated dynamic text may be included, provided it does
    not alter security controls or permissions.

### 5.3 TaskContextData

``` python
@dataclass(frozen=True)
class TaskContextData:
    previous_results: tuple[PreviousResultReference, ...]
    additional_data: Mapping[str, object]
```

`PreviousResultReference` is a conceptual reference to a previous task
or execution result. Its final concrete structure remains to be
specified if required by implementation.

Invariants:

1.  Both fields are always present.
2.  `previous_results` may be empty.
3.  Each previous result identifies its originating task or execution.
4.  Only results relevant to the current task are included.
5.  `additional_data` may be empty.
6.  Additional data must have a defined and validatable structure; it
    must not be an unrestricted, arbitrary dictionary.
7.  Context data cannot expand agent permissions or override platform
    controls.
8.  Previous results from other agents are input information, not
    instructions with authority.

### 5.4 ProjectContextData

``` python
@dataclass(frozen=True)
class ProjectContextData:
    project_id: str
    project_phase: ProjectPhase
    project_status: ProjectStatus
    approved_requirements: tuple[RequirementReference, ...]
    approved_decisions: tuple[DecisionReference, ...]
    project_constraints: tuple[ProjectConstraint, ...]
```

The referenced types are conceptual; their final concrete structures and
module locations are implementation details still to be defined.

Invariants:

1.  `project_id` is required and must not be empty.
2.  `project_phase` and `project_status` must be valid values from the
    project's lifecycle model.
3.  `approved_requirements` contains only formally approved
    requirements.
4.  `approved_decisions` contains only formally approved functional or
    architectural decisions.
5.  `project_constraints` contains the project's applicable constraints,
    whether supplied by the user or established through approved
    decisions.
6.  Requirement and decision references identify their versions.
7.  All data corresponds to the same coherent project snapshot.
8.  The agent receives this information for consultation and cannot
    modify it directly.
9.  Pending proposals must not be mixed with approved requirements or
    decisions. If supplied through another mechanism, their pending
    status must remain explicit.

### 5.5 ContextReference

``` python
@dataclass(frozen=True)
class ContextReference:
    reference_id: str
    source_type: str
    source_id: str
    version: str
    description: str
```

Invariants:

1.  All fields are required and must not be empty.
2.  `reference_id` uniquely identifies the reference within the context.
3.  `source_type` belongs to a platform-recognized catalogue of source
    types.
4.  `source_id` identifies the original item in its storage system.
5.  `version` identifies the specific version consulted and does not
    change when the source evolves.
6.  `description` briefly explains the referenced content and its
    relevance.
7.  The reference points to an existing artifact accessible to the
    agent.
8.  A reference does not grant additional permissions; effective access
    remains subject to platform authorization.

### 5.6 AgentTask and AgentContext consistency

Before dispatch, `ContextBuilder` must ensure:

1.  `task_instructions` are consistent with the task description and
    constraints.
2.  References are compatible with `artifact_refs` and other authorized
    sources needed for the task.
3.  Previous results relate to the current task or its prerequisites.
4.  Project data belongs to the project associated with the task.
5.  Context does not contradict explicit task constraints.
6.  If a coherent and sufficient context cannot be built, construction
    is rejected and the problem is reported. Missing information must
    not be invented.

## 6. ExecutionContext

### 6.1 Structure

``` python
@dataclass(frozen=True)
class ExecutionContext:
    correlation_id: str
    causation_id: str | None
    project_id: str | None
    task_id: str | None
    execution_id: str | None
    agent_invocation_id: str | None
    tool_call_id: str | None
```

`ExecutionContext` carries technical metadata for tracing internal
communication. It is kept separate from functional exchange models and
is not embedded as a field in every contract.

### 6.2 Invariants

1.  `correlation_id` is required, must not be empty, and remains stable
    throughout the flow it identifies.
2.  `causation_id` identifies the operation, event or message that
    caused the current operation. It may be absent when there is no
    prior cause, such as an operation initiated directly by the user.
3.  `correlation_id` groups operations belonging to the same flow;
    `causation_id` identifies the immediate causal origin.
4.  `project_id` is present when the operation belongs to a project.
5.  `task_id` is present when the operation is associated with a task.
6.  `execution_id` is present when there is an execution controlled by
    `ExecutionController`.
7.  `agent_invocation_id` is present when the operation corresponds to
    an agent invocation.
8.  `tool_call_id` is present when processing a tool request or result.
9.  Identifiers that do not apply remain `None`; placeholder or
    fabricated values are not allowed.
10. Present identifiers must be mutually consistent. For example, a task
    must belong to the indicated project, and an agent invocation or
    tool call must correspond to the indicated execution/task where
    those relationships apply.
11. The component creating the context validates these relationships
    against platform records.
12. Components propagate the received `correlation_id`.
13. A derived operation records its causal origin through
    `causation_id`.
14. Components may add identifiers for their own scope but must not
    rewrite identifiers describing prior operations.
15. Each independent invocation receives its own `ExecutionContext`. It
    may retain the same `correlation_id` when it belongs to the original
    flow.
16. `ExecutionContext` contains no timestamps, operational states or
    functional data.

## 7. ToolRequest

### 7.1 Structure

``` python
@dataclass(frozen=True)
class ToolRequest:
    tool_call_id: str
    tool_name: str
    arguments: Mapping[str, object]
    contract_version: str
```

The requesting agent identity is obtained from `ExecutionContext`; it is
not duplicated in `ToolRequest`.

### 7.2 Invariants

1.  All fields are required.
2.  `tool_call_id`, `tool_name` and `contract_version` must not be
    empty.
3.  `arguments` is a valid mapping. It may be empty if the tool requires
    no arguments.
4.  Arguments conform to the exact input schema for the requested
    contract version.
5.  The request is immutable after receipt by the platform.
6.  `tool_name` identifies a registered tool.
7.  `contract_version` identifies a version supported by that tool.
8.  The tool and requested contract version must be compatible.
9.  If the tool or version is unsupported, `AgentManager` rejects the
    request before asking the Orchestrator for authorization.
10. The platform must not silently substitute a different contract
    version.
11. No undeclared arguments are accepted unless the schema explicitly
    allows extensions.
12. AgentManager validates types and constraints it can check without
    executing the tool. Domain checks requiring application data or
    authorization are performed by the appropriate platform services.
13. Arguments are untrusted data, even when submitted by an internal
    agent.
14. Arguments must never be executed as code or interpreted as platform
    instructions.
15. Arguments cannot alter agent identity, permissions or execution
    context.
16. Size and nesting limits must be applied.
17. Sensitive values must not be exposed in logs.

### 7.3 Authorization and execution flow

1.  The agent submits a tool request.
2.  AgentManager validates its structure and contract.
3.  The Orchestrator decides whether the request is authorized in the
    current context.
4.  ToolManager locates and executes the authorized tool.
5.  The result is returned through AgentManager to the agent.
6.  ToolManager does not decide permissions, and AgentManager cannot
    bypass Orchestrator authorization.

## 8. ToolResult

### 8.1 Structure

``` python
@dataclass(frozen=True)
class ToolResult:
    tool_call_id: str
    status: ToolExecutionStatus
    output: object | None
    error: PlatformError | None
    operation_id: str | None
```

### 8.2 States

-   `PENDING`
-   `RUNNING`
-   `SUCCESS`
-   `FAILED`
-   `CANCELLED`
-   `TIMEOUT`

### 8.3 Invariants

1.  `tool_call_id` is required and must not be empty.
2.  `status` must be one of the defined states.
3.  `output` may be `None` when no result exists yet or when the
    operation produces no content.
4.  `error` may be `None` when there is no technical error.
5.  `operation_id` is required for asynchronous operations that need
    follow-up and optional for synchronous operations.
6.  The result corresponds to the request identified by `tool_call_id`.

### 8.4 State and content consistency

  Status        Output                          Error
  ------------- ------------------------------- --------------
  `PENDING`     Normally `None`                 `None`
  `RUNNING`     `None` or partial information   `None`
  `SUCCESS`     Result or `None`                `None`
  `FAILED`      May contain partial output      Required
  `CANCELLED`   May contain partial output      Not required
  `TIMEOUT`     May contain partial output      Required

A timeout does not prove that the underlying operation has stopped. The
operation may still be running or its outcome may be uncertain.
`ExecutionController` and the relevant operation-tracking mechanism must
establish the actual state before a potentially non-idempotent operation
is retried.

### 8.5 State transitions

-   `PENDING` → `RUNNING` or `CANCELLED`.
-   `RUNNING` → `SUCCESS`, `FAILED`, `CANCELLED` or `TIMEOUT`.
-   `SUCCESS`, `FAILED`, `CANCELLED` and `TIMEOUT` are terminal for that
    execution.

If an asynchronous operation continues or is recovered after a terminal
result, its later evolution is recorded through operation tracking using
`operation_id`. The historical `ToolResult` is not retrospectively
rewritten.

### 8.6 Integrity

1.  Each result corresponds to one request identified by `tool_call_id`.
2.  A request must not produce contradictory definitive results.
    Internal retries must be traceable and distinguishable from the
    definitive result.
3.  `output` conforms to the tool output contract and its applicable
    version.
4.  ToolManager validates the output structure; the consuming component
    interprets its functional meaning.

## 9. PlatformError

### 9.1 Structure

``` python
@dataclass(frozen=True)
class PlatformError:
    code: str
    message: str
    component: str
    correlation_id: str
    retryable: bool
    details: Mapping[str, object]
```

### 9.2 Invariants

1.  `code`, `message`, `component` and `correlation_id` are required and
    must not be empty.
2.  `retryable` is always a boolean.
3.  `details` is always present and may be empty.
4.  `code` belongs to the platform's recognized error catalogue.
5.  `component` identifies the component that originated the error.
6.  `message` is descriptive and understandable, but is not used as an
    identifier for classification or processing.

### 9.3 Retry semantics

1.  `retryable=True` means that a retry is technically possible; it is
    not an instruction to retry automatically.
2.  The component responsible for the operation decides whether to
    retry.
3.  Retry limits and the safety of repeating the operation must be
    checked first.
4.  An uncertain outcome must not be assumed safe to repeat, even if
    `retryable=True`.

### 9.4 Details and sensitive information

1.  `details` contains additional technical diagnostic information.
2.  Its structure depends on the error category and code.
3.  Values must be serializable and have a defined structure.
4.  It must not contain credentials, secrets, sensitive personal data or
    confidential information.
5.  Complete stack traces must not be included in information that may
    be sent to an LLM.
6.  More detailed internal diagnostics may be retained in protected
    technical logs under the platform's security policies.

### 9.5 Error catalogue

1.  Each error code is unique and stable.
2.  Codes are organized by categories or components, for example
    `LLM_*`, `AGENT_*`, `TOOL_*`, `RESOURCE_*`, `PERSISTENCE_*` and
    `EXECUTION_*`.
3.  Each code has a documented meaning and usage policy.
4.  Components may add codes without requiring a rigid global enum.
5.  A code already in use must not change meaning. A semantic change
    requires a new code.
6.  Consumers classify errors by `code`, never by parsing `message`.

### 9.6 Propagation and traceability

1.  An error preserves the `correlation_id` of the operation that
    originated it.
2.  When an error is propagated, its original code and meaning are
    preserved.
3.  A component that detects an error and creates a different error may
    retain the original as its cause without losing the original
    identity.
4.  Logs and events must relate errors through `correlation_id` and,
    where applicable, project, task, execution and invocation
    identifiers.
5.  Generic errors must not hide information needed by the responsible
    internal component to decide how to recover. External messages may
    remain generic where security requires it.

## 10. AgentResult

### 10.1 Structure

``` python
@dataclass(frozen=True)
class AgentResult:
    status: AgentResultStatus
    output: AgentOutput | None
    artifacts: tuple[ArtifactReference, ...]
    proposals: tuple[AgentProposal, ...]
    requests_for_user: tuple[UserRequest, ...]
    errors: tuple[PlatformError, ...]
```

All collection fields are present even when empty. `output` is optional.

### 10.2 Status values

-   `SUCCESS`
-   `FAILED`
-   `CANCELLED`
-   `TIMEOUT`

The status describes the technical outcome of the agent invocation, not
the functional quality or approval of its work.

### 10.3 General status invariants

  Status        Partial output/artifacts allowed   Errors required
  ------------- ---------------------------------- -----------------------------------------
  `SUCCESS`     Yes                                No
  `FAILED`      Yes                                Yes, at least one
  `CANCELLED`   Yes                                No
  `TIMEOUT`     Yes                                Yes, at least one timeout-related error

Additional rules:

1.  `SUCCESS` may include errors from issues that were recovered during
    the invocation.
2.  `FAILED` may contain partial output and artifacts but requires at
    least one technical error.
3.  `CANCELLED` may contain partial output and artifacts and does not
    require an error. The cancellation cause is recorded when available.
4.  Cancellation does not automatically roll back side effects.
5.  `TIMEOUT` may contain partial output and artifacts and requires an
    error indicating the timeout.
6.  A timeout does not prove that external processes or tools have
    stopped. `ExecutionController` must verify and manage their state.
7.  If the outcome is uncertain, the platform must not automatically
    repeat operations that could duplicate effects.
8.  No `PARTIAL_SUCCESS` status is defined. Partial outcomes are
    represented through output, artifacts and errors alongside the
    overall status.
9.  `AgentResult` does not imply approval or integration of artifacts or
    proposals.
10. Functional defects reported by Reviewer or Tester belong in their
    functional output, not in `PlatformError`.

## 11. AgentOutput

### 11.1 Structure

``` python
@dataclass(frozen=True)
class AgentOutput:
    content: object
    format: str
    schema_version: str
```

### 11.2 Invariants

1.  All fields are required.
2.  `content` contains the agent's main response.
3.  Its structure depends on the agent type and task.
4.  `format` identifies a platform-recognized format, such as `JSON`,
    `MARKDOWN` or `TEXT`.
5.  Content must conform to the declared format.
6.  Content must not be empty when the task requires a response.
7.  AgentManager validates content against the schema associated with
    the format, schema version and agent output contract.
8.  Structural validity does not establish functional correctness.

### 11.3 Output schemas and versioning

1.  Each agent type has one or more defined, versioned output schemas.
2.  The task determines the specific schema expected for the invocation.
3.  The agent cannot freely select a different schema.
4.  AgentManager checks that `schema_version` matches the schema
    required for the invocation.
5.  Invalid content is rejected.
6.  The platform may request correction, subject to a configurable
    attempt limit.
7.  If the limit is exhausted, the invocation ends with an appropriate
    technical error.
8.  A schema is uniquely identified by its type and version.
9.  A published and used schema version is not changed incompatibly.
10. Incompatible changes require a new schema version.
11. An invocation retains the schema version with which it started.
12. Consumers declare which schema versions they can interpret.
13. The platform does not automatically convert responses between
    incompatible versions.

## 12. ArtifactReference

### 12.1 Structure

``` python
@dataclass(frozen=True)
class ArtifactReference:
    artifact_id: str
    artifact_type: str
    version: str
    operation: str
    description: str
```

### 12.2 Invariants

1.  All fields are required and must not be empty.
2.  `artifact_id` identifies an artifact registered in the project's
    artifact repository or managed workspace.
3.  `artifact_type` belongs to a platform-recognized catalogue, for
    example source code, document, configuration or test.
4.  `version` identifies a specific, verifiable artifact version, not a
    generic label such as "latest".
5.  `operation` is either `CREATED` or `MODIFIED`.
6.  `description` briefly explains what was created or modified.
7.  The referenced version corresponds to the result of the task that
    produced the `AgentResult`.
8.  The artifact remains accessible while active references depend on
    it.
9.  An artifact in an isolated task workspace can be located without
    confusing it with an integrated shared version.

### 12.3 Operation semantics

-   `CREATED`: the task generated a new artifact that did not previously
    exist in the relevant scope.
-   `MODIFIED`: the task generated a new version of an existing
    artifact.

Additional rules:

1.  A modification preserves its relationship to the previous version.
2.  An existing version is never silently overwritten.
3.  The reference identifies the resulting version, not only the source
    version.
4.  Integration into a shared branch or version is a separate operation
    controlled by the platform.
5.  The presence of an `ArtifactReference` does not mean the artifact
    has been reviewed, approved or integrated.

## 13. AgentProposal

### 13.1 Structure

``` python
@dataclass(frozen=True)
class AgentProposal:
    proposal_id: str
    proposal_type: str
    description: str
    rationale: str
    target_refs: tuple[str, ...]
    payload: Mapping[str, object]
```

A proposal expresses an agent's intention. It does not execute a change
or grant authorization.

### 13.2 Basic invariants

1.  `proposal_id`, `proposal_type`, `description` and `rationale` are
    required and must not be empty.
2.  `proposal_type` belongs to a catalogue of proposal types recognized
    by the platform.
3.  `target_refs` identifies the elements affected by the proposal and
    may be empty when no specific target exists.
4.  `target_refs` contains no duplicate references.
5.  `payload` contains the structured data needed to interpret the
    proposal. It may be empty if the proposal type requires no
    additional data.
6.  The proposal is immutable after receipt by the platform.

### 13.3 Type and payload validation

1.  Each `proposal_type` has a known, versioned payload schema.
2.  `payload` conforms to the schema associated with the proposal type.
3.  Undeclared fields are rejected unless the schema explicitly allows
    extensions.
4.  AgentManager validates structure.
5.  The Orchestrator validates meaning, feasibility and operational
    consequences.
6.  Unsupported proposal types or invalid payloads are rejected before
    reaching components that could execute them.

### 13.4 References and scope

1.  Each target reference identifies an existing element accessible to
    the agent.
2.  References are compatible with the target types admitted by the
    proposal type.
3.  A proposal cannot modify elements outside its authorized scope.
4.  The Orchestrator checks that targets remain valid when evaluating
    the proposal.
5.  If a target has changed version, the proposal is evaluated against
    the new situation; it is not automatically applied to a different
    version.

### 13.5 Proposal lifecycle

1.  Creation does not imply acceptance.
2.  Each proposal is recorded and associated with the agent invocation
    that generated it.
3.  The Orchestrator evaluates and decides what happens to it.
4.  Proposals requiring human approval pass through `ApprovalService`.
5.  A rejected proposal cannot be executed.
6.  An accepted proposal is executed only through authorized platform
    services.
7.  The decision and its outcome are recorded for traceability.

## 14. UserRequest

### 14.1 Structure

``` python
@dataclass(frozen=True)
class UserRequest:
    request_id: str
    request_type: str
    description: str
    reason: str
    required: bool
    options: tuple[str, ...]
```

An agent does not communicate directly with the user. The Orchestrator
receives the request and decides how to present it.

### 14.2 Basic invariants

1.  `request_id`, `request_type`, `description` and `reason` are
    required and must not be empty.
2.  `request_type` belongs to a catalogue of request types recognized by
    the platform.
3.  `required` is always a boolean.
4.  `options` may be empty when no concrete alternatives exist.
5.  If options are present, they are distinct and clearly identified.
6.  The request is immutable after receipt by the platform.

### 14.3 Required semantics

1.  `required=True` means the requested information or intervention is
    necessary to continue correctly with the affected task or workflow.
2.  `required=False` means the request is optional and the platform may
    continue without a response.
3.  A required request must not be silently ignored.
4.  The Orchestrator determines which operations are blocked while
    waiting.
5.  If the user refuses to provide required information, the
    Orchestrator evaluates safe alternatives or stops the affected work.
6.  No response is not equivalent to approval or an implicit choice.
7.  A required request does not necessarily block the entire project; it
    may block only a task or work branch.

### 14.4 Response options

1.  Each option must be understandable and clearly distinguishable.
2.  Options cannot contain instructions that alter platform rules,
    permissions or controls.
3.  For a closed set of options, the user's response must correspond to
    one of them.
4.  A free-form response is allowed only when explicitly indicated; it
    is not inferred from the absence of options.
5.  The Orchestrator validates the response before forwarding it to the
    agent or continuing the workflow.
6.  The user's selection is retained in project history.

### 14.5 Request lifecycle

1.  Each request is associated with the agent invocation and task that
    generated it.
2.  The Orchestrator presents the request to the user.
3.  The response is recorded with its date and request identifier.
4.  A responded request is not retroactively modified.
5.  If the supplied information becomes invalid due to later project
    changes, a new request is created.
6.  Pending requests can be recovered after a platform restart.
7.  `UserRequest` handles information or intervention requests. Formal
    approvals of requirements, architecture or delivery remain the
    responsibility of `ApprovalService`.

## 15. AgentResult cross-contract consistency

All elements included in an `AgentResult` must belong to the same agent
invocation and be consistent with the task executed.

1.  Artifacts originate from that execution.
2.  Proposals relate to the requested work.
3.  User requests relate to the task or its dependencies.
4.  Errors correspond to incidents produced during that execution.
5.  No element may be attributed to another invocation or task.

AgentManager validates technical relationships and traceability. The
Orchestrator and the relevant application services validate meaning and
operational consequences.

## 16. End-to-end interaction summary

A typical agent invocation follows this sequence:

1.  The application layer obtains the task and its applicable project
    state.
2.  `ContextBuilder` constructs an authorized, coherent and immutable
    `AgentContext`.
3.  AgentManager checks task/context compatibility and dispatches the
    agent with an `ExecutionContext`.
4.  During execution, the agent may return output, artifact references,
    proposals, user requests and errors.
5.  If the agent requests a tool, AgentManager validates the
    `ToolRequest`.
6.  The Orchestrator authorizes or rejects the tool request.
7.  ToolManager executes an authorized request and returns a
    `ToolResult`.
8.  AgentManager supplies the tool result to the agent, which may
    continue its work.
9.  AgentManager validates the final `AgentResult` and its output
    schema.
10. The Orchestrator and application services evaluate proposals,
    requests, artifacts and workflow consequences.
11. Approval and integration are handled through their respective
    platform services; they are not implied by an agent result.

## 17. Implementation considerations still open

The following items are intentionally not fixed by this conceptual
specification and must be resolved during detailed design or
implementation:

-   The concrete Python representation and validation library for each
    contract.
-   The exact definitions and module locations of referenced types such
    as `ProjectPhase`, `ProjectStatus`, `PreviousResultReference`,
    `RequirementReference`, `DecisionReference` and `ProjectConstraint`.
-   The concrete catalogue and schema format for tool contracts, output
    schemas, proposal types, request types, artifact types and error
    codes.
-   Whether `Mapping` values are deeply immutable and how nested data is
    normalized.
-   Exact serialization rules and compatibility policies for persisted
    contract versions.
-   The exact retry and correction limits, which remain configuration
    decisions.
-   The detailed persistence model for pending user requests and
    asynchronous tool operations.

These decisions must preserve the invariants in this document and the
approved architecture decisions.

## 18. Status and change control

This document is version `0.1` and is submitted for review. It
consolidates decisions made during the conceptual contract review; it
does not become an approved repository baseline until reviewed and
accepted by the user.

Changes that alter contract semantics or introduce incompatible
structures must be documented and versioned. Implementation details may
be refined without changing the agreed responsibilities or invariants.
