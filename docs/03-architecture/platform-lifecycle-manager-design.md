# PlatformLifecycleManager — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/platform-lifecycle-manager-design.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the architectural responsibilities, boundaries, internal structure and collaboration model of `PlatformLifecycleManager`.

PlatformLifecycleManager coordinates the technical lifecycle of the AI-Software-Development-Team platform itself.

Its purpose is to ensure that the platform starts, recovers, operates and shuts down in a controlled, observable and recoverable manner.

The platform lifecycle is independent of the lifecycle of individual projects. A project may be active, paused, blocked or completed while the platform itself continues operating.

PlatformLifecycleManager coordinates platform-level lifecycle activities, including:

- Startup and initialization.
- Configuration and dependency validation.
- Recovery after unexpected interruption.
- Readiness evaluation.
- Controlled shutdown.
- Coordination with the platform's global emergency-stop mechanism.
- Reporting of platform lifecycle status.

It does not replace the Orchestrator, ExecutionController, ResourceManager, Event Infrastructure or any other component responsible for its own domain state and recovery procedures.

## 2. Architectural Position

PlatformLifecycleManager is an application-level lifecycle coordination component.

It operates across the platform and coordinates the initialization, recovery and shutdown of its components through explicit interfaces.

It must not become a second Orchestrator or a central implementation of every component's startup and recovery logic.

### 2.1 Core responsibility

PlatformLifecycleManager coordinates the overall platform lifecycle.

Each specialized component remains responsible for its own internal lifecycle and state reconciliation.

For example:

- ResourceManager reconciles resource reservations.
- ExecutionController recovers technical execution state.
- WorkspaceManager reconciles workspace state and isolation.
- SecretManager recovers secret operations and delivery state.
- Event Infrastructure recovers pending publication and consumer processing.
- Configuration Management resolves and validates applicable configuration.
- LLMService manages provider request and provider-instance recovery.

PlatformLifecycleManager coordinates when these activities occur and evaluates whether their results permit the platform to proceed.

### 2.2 Architectural boundaries

PlatformLifecycleManager must not:

- Authorize agent or user operations.
- Execute project workflows.
- Modify project or task lifecycle state.
- Start or stop individual technical executions directly.
- Release resource reservations directly.
- Clean up workspaces directly.
- Reconcile secret deliveries directly.
- Publish or process events through its own independent event infrastructure.
- Access component databases or repositories directly.
- Override component-specific recovery decisions.
- Interpret an unknown operation outcome as successful or failed without evidence.
- Independently activate or deactivate the global Emergency Stop condition.
- Resume project work without the established authorization and confirmation procedures.

These responsibilities remain with their authoritative components.

## 3. Architectural Principles

### 3.1 Platform lifecycle is independent of project lifecycle

Platform startup, shutdown and recovery must not be represented as project lifecycle transitions.

The platform may be operational while individual projects are paused, blocked or waiting for approval.

A platform restart must not implicitly reactivate projects or resume their work.

### 3.2 Explicit lifecycle coordination

Startup, recovery and shutdown must follow explicit, observable procedures.

The platform must not accept new work merely because its process has started or its user interface is available.

Readiness requires successful completion of the applicable initialization and recovery checks.

### 3.3 Component ownership

Every component owns its internal state and recovery rules.

PlatformLifecycleManager coordinates the procedures through component interfaces and evaluates their reported outcomes.

It must not duplicate their business rules or independently reconstruct their persistent state.

### 3.4 Safe recovery

Recovery must preserve uncertainty.

If a component cannot establish whether an operation completed, the platform must retain that uncertainty and apply the corresponding safety restrictions.

Unknown execution outcomes must not be converted into successful completion or treated as proof that resources, workspaces or secret deliveries are safe to release.

### 3.5 No automatic resumption of work

Recovery and readiness do not imply permission to resume previously interrupted work.

The platform may become operational and accept new authorized requests while previously interrupted work remains pending inspection or explicit authorization.

Any resumption must follow the relevant Orchestrator, workflow, approval and execution procedures.

### 3.6 Dependency-aware initialization

Components must be initialized and recovered according to their actual dependencies.

PlatformLifecycleManager must not rely on arbitrary fixed ordering when a dependency relationship can be expressed explicitly.

### 3.7 Idempotency and restart tolerance

Lifecycle procedures must tolerate repeated initialization, interrupted shutdown and repeated recovery attempts.

A repeated lifecycle request must not create duplicate operations or corrupt component state.

### 3.8 Observability

Lifecycle transitions, failures, recovery requirements and readiness decisions must be traceable.

Diagnostics must not expose secrets, credentials, decrypted material or sensitive infrastructure details.

## 4. Scope and Responsibilities

### 4.1 Responsibilities

PlatformLifecycleManager is responsible for:

1. Coordinating platform startup.
2. Initiating component initialization through their defined interfaces.
3. Coordinating configuration validation and dependency checks.
4. Establishing the order in which components become available.
5. Detecting whether interrupted operations require recovery.
6. Coordinating component recovery procedures.
7. Evaluating platform readiness.
8. Maintaining the platform lifecycle status.
9. Coordinating controlled shutdown.
10. Preventing new platform work from being accepted during shutdown.
11. Coordinating lifecycle interactions with the global Emergency Stop mechanism.
12. Reporting lifecycle failures, degraded conditions and unresolved recovery requirements.
13. Supporting safe retry of lifecycle procedures.
14. Preserving lifecycle traceability across platform restarts.

### 4.2 Explicit exclusions

PlatformLifecycleManager does not:

| Responsibility | Authoritative owner |
|---|---|
| User and agent authorization | Orchestrator and its authorization collaborators |
| Global Emergency Stop authority | Orchestrator and EmergencyStopController |
| Project lifecycle | WorkflowService and WorkflowCoordinator |
| Task lifecycle | TaskService |
| Technical execution lifecycle | ExecutionController |
| Resource reservations and accounting | ResourceManager |
| Workspace lifecycle and cleanup | WorkspaceManager |
| Secret storage, delivery and recovery | SecretManager |
| Event persistence and delivery | Event Infrastructure |
| Configuration ownership and validation rules | Configuration Management and specialized validators |
| Provider request lifecycle | LLMService |
| Agent invocation lifecycle | AgentManager |
| Artifact lifecycle | ArtifactRepository |
| Git operations and repository recovery | GitService |

PlatformLifecycleManager coordinates these components without taking ownership of their internal responsibilities.

## 5. Platform Lifecycle Model

PlatformLifecycleManager maintains an explicit representation of the platform's operational lifecycle.

The lifecycle state describes the platform as a whole. It is not a replacement for the state of any individual component.

### 5.1 Platform lifecycle states

The initial lifecycle model defines:

| State | Meaning |
|---|---|
| `STOPPED` | The platform is not running or has completed shutdown. |
| `STARTING` | Initial startup procedures are in progress. |
| `RECOVERING` | The platform is reconciling state left by a previous interruption. |
| `READY` | Required components are available and platform readiness conditions are satisfied. |
| `DEGRADED` | The platform is operational with explicitly restricted capabilities. |
| `STOPPING` | Controlled shutdown is in progress. |
| `FAILED` | Startup, recovery or another critical lifecycle procedure failed and the platform cannot safely become operational. |

These states describe platform lifecycle, not global emergency-stop status.

### 5.2 State transitions

The normal lifecycle is:

`STOPPED → STARTING → RECOVERING → READY`

The platform may enter `DEGRADED` when a non-critical capability is unavailable but the remaining capabilities can operate safely.

A degraded platform may return to `READY` after the relevant condition is resolved and readiness is reevaluated.

Shutdown follows:

`READY / DEGRADED → STOPPING → STOPPED`

A critical initialization or recovery failure may result in:

`STARTING / RECOVERING → FAILED`

A failed platform must not advertise general readiness.

Recovery from `FAILED` requires an explicit lifecycle retry or restart procedure. It must not silently bypass unresolved safety conditions.

### 5.3 Emergency Stop is a separate safety condition

The global Emergency Stop is not another ordinary platform lifecycle state.

It is a separate safety condition controlled by the Orchestrator through `EmergencyStopController`.

This distinction is important:

- `PlatformLifecycleManager` controls startup, recovery and shutdown.
- `EmergencyStopController` controls the global emergency-stop condition.
- PlatformLifecycleManager observes and respects that condition.
- PlatformLifecycleManager may request coordination with the Orchestrator when a lifecycle operation encounters an emergency-stop condition.
- Only the established Orchestrator procedure may authorize recovery from Emergency Stop.

The platform may be technically `READY` while Emergency Stop remains active. In that situation, the platform must continue enforcing the restrictions imposed by the emergency-stop condition.

### 5.4 Degraded operation

`DEGRADED` must not become a generic state that hides unresolved safety problems.

A degraded condition must identify:

- The unavailable or impaired capability.
- The affected components.
- The reason for the restriction.
- The operations that remain permitted.
- The operations that must be rejected or suspended.
- The conditions required to restore normal readiness.

A capability may be unavailable without preventing unrelated safe operations.

However, the platform must not expose a capability when one of its mandatory safety dependencies is unavailable.

## 6. Startup Coordination

### 6.1 Startup objectives

Startup establishes a valid operational baseline before the platform accepts work.

The process must verify:

- Configuration validity.
- Required infrastructure availability.
- Persistent storage availability and integrity.
- Component initialization.
- Security prerequisites.
- Recovery requirements.
- Event processing readiness.
- Resource and execution safety conditions.

### 6.2 Startup stages

The initial startup procedure consists of the following logical stages.

#### Stage 1 — Enter startup

PlatformLifecycleManager:

1. Establishes the `STARTING` state.
2. Prevents acceptance of new platform work.
3. Initializes lifecycle correlation and diagnostic context.
4. Checks whether a previous lifecycle operation ended unexpectedly.
5. Establishes the applicable startup configuration.

A partially initialized platform must not be presented as ready.

#### Stage 2 — Validate configuration

PlatformLifecycleManager coordinates configuration loading and validation.

Configuration Management remains responsible for configuration resolution, precedence and structural validation.

Specialized components remain responsible for semantic validation of their own configuration.

Secret references may be validated through SecretManager, but secret values must not be loaded into ordinary configuration snapshots.

An invalid or incompatible configuration must prevent the affected capability from becoming available.

#### Stage 3 — Verify infrastructure

The platform verifies the availability and integrity of mandatory infrastructure dependencies.

Examples include:

- SQLite persistence.
- Filesystem storage.
- Protected key material required by SecretManager.
- Docker or the configured execution infrastructure.
- Git repository storage.
- Required platform directories and permissions.

Infrastructure checks must be performed through the appropriate infrastructure adapters or component interfaces.

PlatformLifecycleManager must not access component-owned storage directly to perform these checks.

#### Stage 4 — Initialize components

Components are initialized according to their dependency relationships.

Initialization must distinguish between:

- Mandatory components.
- Optional components.
- Components required only for specific capabilities.

A component that is not needed for a particular safe operating mode may remain unavailable, provided the platform explicitly restricts the affected capability.

#### Stage 5 — Recover interrupted state

After the necessary dependencies are available, PlatformLifecycleManager coordinates recovery.

Recovery may include:

- Event publication and consumer processing.
- Technical execution inspection.
- Resource reservation reconciliation.
- Workspace reconciliation.
- Secret delivery recovery.
- Artifact and Git operation recovery.
- Pending asynchronous operation inspection.
- Provider request and agent invocation reconciliation.

Each component performs its own recovery using its authoritative state and infrastructure evidence.

PlatformLifecycleManager waits for the component's reported result and records whether recovery completed, remains pending or requires intervention.

#### Stage 6 — Evaluate readiness

PlatformLifecycleManager evaluates whether the platform can safely accept work.

Readiness must consider:

- Mandatory component availability.
- Unresolved critical recovery operations.
- Resource accounting consistency.
- Execution safety.
- Workspace isolation.
- Secret delivery safety.
- Event infrastructure availability.
- Configuration validity.
- Global Emergency Stop status.
- Other mandatory security and operational conditions.

Only after these checks may the platform enter `READY` or an explicitly permitted `DEGRADED` state.

### 6.3 Startup failure handling

A startup failure must not leave the platform partially available without an explicit operational status.

The platform must:

1. Record the failing stage and component.
2. Preserve diagnostic information without sensitive values.
3. Stop dependent initialization activities where necessary.
4. Avoid accepting work that depends on unavailable components.
5. Preserve unresolved recovery state.
6. Enter `FAILED` or a safe `DEGRADED` state, according to the nature and scope of the failure.

Automatic rollback of already initialized components is not assumed.

Cleanup must follow each component's own lifecycle contract. An uncertain initialization outcome must not be treated as proof that cleanup completed.

## 7. Recovery Coordination

### 7.1 Recovery objectives

Recovery restores a safe and consistent operational baseline after:

- Unexpected process termination.
- Operating-system restart.
- Application crash.
- Interrupted shutdown.
- Interrupted startup.
- Infrastructure failure.
- Persistent operation outcomes becoming uncertain.

Recovery is a coordination procedure, not a general-purpose replay of previously requested work.

### 7.2 Recovery responsibilities

PlatformLifecycleManager:

1. Identifies that recovery is required.
2. Establishes the `RECOVERING` state.
3. Prevents new work from being accepted.
4. Determines which components require recovery.
5. Coordinates recovery according to component dependencies.
6. Collects recovery results.
7. Identifies unresolved or uncertain conditions.
8. Evaluates whether restrictions must remain in place.
9. Determines whether readiness conditions are satisfied.
10. Reports conditions requiring Orchestrator or human intervention.

### 7.3 Component-owned recovery

Recovery must be delegated to the responsible component.

Examples:

| Component | Recovery responsibility |
|---|---|
| Event Infrastructure | Reconcile Outbox publication and consumer processing obligations. |
| ExecutionController | Inspect interrupted technical executions and reconcile execution state. |
| ResourceManager | Reconcile reservations and preserve accounting for uncertain resource consumption. |
| WorkspaceManager | Reconcile workspace and execution associations, preserving uncertain workspaces. |
| SecretManager | Reconcile secret operations and delivery state, preserving uncertain deliveries. |
| ArtifactRepository | Reconcile interrupted artifact operations and persistent artifact state. |
| GitService | Reconcile interrupted Git operations and repository metadata. |
| LLMService | Reconcile provider request state and uncertain outcomes. |
| AgentManager | Reconcile interrupted agent invocations and their associated execution state. |

The table identifies coordination responsibilities; it does not define new public methods or override existing component contracts.

### 7.4 Unknown outcomes

Unknown outcomes require conservative handling.

Examples include:

- A process may still be running after an interruption.
- A container may not have terminated.
- A resource reservation may still represent actual consumption.
- A workspace may still be in use.
- A secret may have been delivered but not safely revoked or cleaned.
- An external provider may have completed a request whose result was not persisted.

PlatformLifecycleManager must not:

- Mark such operations as successful without evidence.
- Assume that cancellation implies termination.
- Release resources based solely on an application restart.
- Delete workspaces with uncertain execution associations.
- Mark secret deliveries as cleaned without trusted evidence.
- Repeat operations that may produce duplicate external effects.

The responsible component must reconcile the outcome through its established recovery procedure.

### 7.5 Recovery requiring intervention

Some conditions cannot be resolved automatically.

Examples include:

- Persistent state inconsistent with infrastructure evidence.
- Execution termination that cannot be established.
- Secret delivery that cannot be safely revoked.
- Resource reservations that cannot be reconciled.
- Storage integrity failures.
- Conflicting repository or artifact state.

In such cases:

1. The responsible component reports the unresolved condition.
2. PlatformLifecycleManager records the recovery requirement.
3. The platform applies the required capability restrictions.
4. The Orchestrator is notified through the established coordination mechanism.
5. Human intervention is requested when the responsible policy requires it.

PlatformLifecycleManager must not invent a resolution or bypass the responsible component's safety rules.

### 7.6 Recovery and work resumption

Recovery completion does not imply that interrupted work should resume.

The following concepts remain distinct:

- Platform recovery completed.
- Component recovery completed.
- Project workflow is eligible to continue.
- A task is eligible for activation.
- A technical execution is authorized to start.

The Orchestrator and the relevant application services retain authority over workflow progression, approvals and execution admission.

## 8. Readiness Management

### 8.1 Readiness definition

Platform readiness means that the platform can safely accept the operations exposed by its current operational mode.

Readiness is not equivalent to process availability.

A running process with unavailable persistence, inconsistent resource accounting or unresolved security conditions is not necessarily ready.

### 8.2 Readiness evaluation

PlatformLifecycleManager evaluates readiness using component-reported status and explicit platform policies.

Readiness conditions should distinguish:

- Mandatory platform capabilities.
- Optional capabilities.
- Capability-specific dependencies.
- Safety-critical dependencies.
- Unresolved recovery requirements.

The platform must not use a single generic health result to represent all these conditions.

### 8.3 Capability restrictions

When the platform is degraded, restrictions must be explicit.

For example:

- If Docker is unavailable, execution capabilities may remain disabled.
- If GitService is unavailable, Git-dependent operations must be rejected.
- If SecretManager cannot establish safe secret delivery, operations requiring secrets must not proceed.
- If Event Infrastructure cannot guarantee required persistence and delivery obligations, affected operations must not be accepted.
- If ResourceManager cannot establish reliable resource accounting, new resource-consuming executions must remain disabled.

These are examples of capability restrictions, not a fixed list of all possible degraded modes.

### 8.4 Readiness reevaluation

Readiness must be reevaluated when a relevant component reports a material lifecycle change.

A transition from `DEGRADED` to `READY` requires the applicable conditions to be verified again.

The disappearance of an error notification alone is not sufficient evidence that the capability is safe.

## 9. Controlled Shutdown

### 9.1 Shutdown objectives

Shutdown must prevent new work from entering the platform and coordinate the safe handling of operations already in progress.

It must preserve enough persistent state for a subsequent startup and recovery.

### 9.2 Shutdown stages

#### Stage 1 — Begin shutdown

PlatformLifecycleManager:

1. Enters `STOPPING`.
2. Stops accepting new platform work.
3. Prevents new lifecycle-managed operations from being admitted.
4. Notifies relevant components that shutdown is beginning.
5. Coordinates with the Orchestrator regarding active work.

#### Stage 2 — Handle active operations

The platform evaluates active operations and their shutdown policies.

Depending on the operation and its safety requirements, the platform may:

- Allow it to finish within an established shutdown policy.
- Request controlled cancellation.
- Preserve it for recovery after restart.
- Require explicit intervention.

A cancellation request is not proof of termination.

ExecutionController remains responsible for technical execution cancellation and termination.

#### Stage 3 — Persist and reconcile state

Before components close their resources, they must persist their relevant operational state.

PlatformLifecycleManager coordinates this process and verifies the reported outcomes.

Uncertain operations must remain identifiable and recoverable.

#### Stage 4 — Close components

Components are closed in an order consistent with their dependencies.

A component must not be closed while another component still requires its services for safe shutdown, unless the corresponding shutdown procedure explicitly permits it.

#### Stage 5 — Complete shutdown

When the shutdown procedure has reached its defined completion conditions, PlatformLifecycleManager records `STOPPED`.

If shutdown is interrupted, the next startup must detect the interruption and perform recovery.

### 9.3 Shutdown timeout

A shutdown timeout does not prove that all operations have stopped.

If the shutdown deadline is reached:

- The platform records the incomplete shutdown.
- Unresolved operations retain their existing uncertainty.
- Components must preserve recovery information where possible.
- The platform must not report a clean shutdown when its completion conditions were not satisfied.

The next startup must perform the required recovery checks.

### 9.4 Unexpected termination

PlatformLifecycleManager cannot guarantee that shutdown procedures will run after process termination, power loss or operating-system failure.

Therefore, recoverability must depend on persisted component state and component-owned recovery procedures, not exclusively on orderly shutdown callbacks.

## 10. Emergency Stop Coordination

### 10.1 Ownership

The global Emergency Stop remains owned by the Orchestrator through its `EmergencyStopController`.

PlatformLifecycleManager does not provide an alternative Emergency Stop implementation.

### 10.2 Coordination responsibilities

PlatformLifecycleManager must respect the global Emergency Stop condition during startup, recovery and normal operation.

It must:

- Avoid enabling work that the emergency-stop condition prohibits.
- Coordinate lifecycle restrictions with the Orchestrator.
- Preserve component recovery state.
- Avoid interpreting a technically completed shutdown as authorization to resume.
- Ensure that startup does not silently clear an existing emergency-stop condition.

### 10.3 Activation

Emergency Stop activation follows the established Orchestrator procedure.

PlatformLifecycleManager may participate in the technical lifecycle coordination required by that procedure, but it does not independently decide whether the emergency stop should be activated.

The Orchestrator remains responsible for coordinating the global stop behavior, including restrictions on new agent invocations, tools and executions.

### 10.4 Recovery and reactivation

After Emergency Stop:

- Platform state and component state must be inspected.
- Interrupted operations must be reconciled.
- Uncertain outcomes must remain protected.
- The Orchestrator evaluates the conditions for recovery.
- Explicit user confirmation is required before the global emergency-stop condition is cleared and authorized work resumes.

PlatformLifecycleManager must never clear Emergency Stop automatically during startup or recovery.

## 11. Internal Architecture

PlatformLifecycleManager is a coordination façade over narrowly defined lifecycle collaborators.

The following internal decomposition is proposed.

### 11.1 PlatformLifecycleCoordinator

Coordinates the overall lifecycle.

Responsibilities:

- Accept lifecycle requests from trusted platform entry points.
- Coordinate startup, recovery and shutdown.
- Maintain the current platform lifecycle state.
- Coordinate lifecycle stage progression.
- Evaluate completion conditions.
- Prevent conflicting lifecycle procedures.

It does not implement component-specific recovery logic.

### 11.2 ComponentLifecycleRegistry

Maintains the declared lifecycle capabilities and dependency relationships of platform components.

Responsibilities:

- Identify registered components.
- Identify mandatory and optional components.
- Maintain declared lifecycle dependencies.
- Determine valid initialization and shutdown ordering.
- Identify capabilities affected by component unavailability.

The registry must not become a dynamic plugin system.

The MVP uses explicit component registrations and dependency declarations.

### 11.3 StartupCoordinator

Coordinates startup stages.

Responsibilities:

- Initiate component initialization.
- Coordinate configuration and infrastructure checks.
- Respect dependency ordering.
- Track initialization outcomes.
- Report startup failures and restrictions.

### 11.4 RecoveryCoordinator

Coordinates platform recovery.

Responsibilities:

- Identify components requiring recovery.
- Coordinate recovery order.
- Track recovery outcomes.
- Preserve unresolved recovery requirements.
- Report conditions requiring intervention.

It does not inspect component databases or reconstruct component state independently.

### 11.5 ShutdownCoordinator

Coordinates controlled shutdown.

Responsibilities:

- Stop new work admission through the established platform control path.
- Coordinate active-operation handling.
- Request component shutdown.
- Respect dependency ordering.
- Track shutdown outcomes.
- Preserve incomplete shutdown information.

### 11.6 ReadinessEvaluator

Evaluates whether the platform can safely enter `READY` or `DEGRADED`.

Responsibilities:

- Evaluate mandatory component availability.
- Evaluate capability-specific dependencies.
- Consider unresolved recovery conditions.
- Consider global safety restrictions.
- Apply explicit readiness policies.
- Produce a structured readiness assessment.

It does not authorize user or agent operations.

### 11.7 LifecycleStateRepository

Persists the platform lifecycle state and relevant lifecycle operation information.

It supports:

- Current lifecycle state.
- Lifecycle operation identity.
- Current stage.
- Start and completion timestamps.
- Component lifecycle outcomes.
- Recovery requirements.
- Failure information.
- Correlation information.

The repository must not duplicate component-owned execution, resource, workspace, secret or event state.

### 11.8 LifecycleDiagnosticService

Provides safe diagnostic information about lifecycle procedures.

It reports:

- Current platform lifecycle state.
- Current or last lifecycle operation.
- Startup and shutdown stage.
- Component availability.
- Recovery progress.
- Degraded capabilities.
- Unresolved recovery requirements.
- Failures and intervention requirements.

It must not expose secret values, credentials, decrypted material, encryption keys or sensitive physical paths.

## 12. Persistence and Idempotency

### 12.1 Lifecycle persistence

PlatformLifecycleManager must persist sufficient information to determine what happened during the previous lifecycle operation.

A lifecycle operation should have:

- A stable operation identifier.
- A lifecycle operation type.
- A platform lifecycle state.
- A current stage.
- A start timestamp.
- A completion timestamp when applicable.
- Component operation references where available.
- A correlation identifier.
- A structured outcome.
- Unresolved recovery requirements.

### 12.2 Idempotent lifecycle requests

Repeated startup, recovery or shutdown requests must not create conflicting lifecycle operations.

The component must distinguish:

- A request already in progress.
- A request that completed.
- A request that failed.
- A request whose outcome is unknown.
- A new lifecycle operation.

An unknown lifecycle operation must be inspected before a potentially conflicting operation is started.

### 12.3 Persistence technology

The MVP uses SQLite for platform lifecycle metadata.

PlatformLifecycleManager must use its own repository abstractions and must not access component-owned tables directly.

Lifecycle metadata must remain separate from:

- Project lifecycle state.
- Execution snapshots.
- Resource reservations.
- Workspace metadata.
- Secret delivery records.
- Event consumer processing records.

### 12.4 Transaction boundaries

PlatformLifecycleManager does not assume a global transaction across component initialization, recovery or shutdown.

Each component persists its own state according to its established transaction and recovery model.

The lifecycle coordinator records the progress and outcomes of the overall operation.

Partial completion is an expected possibility and must be represented explicitly.

## 13. Events and Observability

### 13.1 Event Infrastructure integration

PlatformLifecycleManager uses the shared Event Infrastructure through the established EventPublisher contract.

It must not introduce a separate Event Log, Outbox or event-processing mechanism.

Lifecycle events are informational and traceability-oriented.

They do not authorize operations or replace component state.

### 13.2 Proposed lifecycle events

The following event types are proposed for the platform lifecycle:

- `PLATFORM_STARTUP_STARTED`
- `PLATFORM_STARTUP_COMPLETED`
- `PLATFORM_STARTUP_FAILED`
- `PLATFORM_RECOVERY_STARTED`
- `PLATFORM_RECOVERY_COMPLETED`
- `PLATFORM_RECOVERY_REQUIRED`
- `PLATFORM_READINESS_CHANGED`
- `PLATFORM_DEGRADED`
- `PLATFORM_SHUTDOWN_STARTED`
- `PLATFORM_SHUTDOWN_COMPLETED`
- `PLATFORM_SHUTDOWN_INCOMPLETE`

These names are proposed event contracts. Their exact schemas, versions and payloads must be defined in the appropriate event specification before implementation.

Events must not contain secrets, encryption keys, sensitive physical paths or unrestricted authorization material.

### 13.3 Structured logging

Lifecycle logs should include, where applicable:

- `lifecycle_operation_id`
- `lifecycle_stage`
- `component_id`
- `correlation_id`
- `operation_id`
- `platform_state`
- `outcome`
- `error_category`

Logs must contain sanitized error information.

They must not contain secret values or sensitive infrastructure data.

### 13.4 Metrics

The MVP should expose basic local metrics for:

- Startup duration.
- Recovery duration.
- Shutdown duration.
- Component initialization failures.
- Recovery failures.
- Unresolved recovery requirements.
- Time spent in `DEGRADED`.
- Readiness transitions.
- Incomplete shutdowns.

Prometheus, Grafana and distributed observability infrastructure are not required for the MVP.

## 14. Security and Reliability

PlatformLifecycleManager is part of the platform's operational safety boundary.

The following requirements apply.

### 14.1 Fail safely

If the component cannot establish that a lifecycle condition is safe, it must preserve restrictions rather than assume readiness.

### 14.2 No authority escalation

Lifecycle coordination must not grant additional permissions to agents, services or users.

### 14.3 Restricted lifecycle operations

Only trusted platform entry points may request privileged lifecycle operations.

An agent cannot directly invoke platform startup, shutdown or Emergency Stop recovery.

### 14.4 Sensitive information protection

Lifecycle persistence, events, logs and diagnostics must not contain secret values, encryption keys, decrypted material or unrestricted authorization grants.

### 14.5 Recovery integrity

A recovery procedure must use authoritative component state and trusted infrastructure evidence.

A component's recovery failure must not be hidden by an overall successful lifecycle result.

### 14.6 Concurrency control

Conflicting lifecycle operations must be prevented.

For example, startup and shutdown must not execute concurrently against the same platform instance.

Lifecycle operations must use explicit coordination and persistent identity to avoid duplicate execution after interruption.

### 14.7 Process restart

The platform must be able to reconstruct its lifecycle coordination state after a process restart.

The persisted lifecycle state must not be treated as proof that external processes, containers or secret deliveries have terminated.

## 15. Integration with Other Components

### 15.1 Orchestrator

The Orchestrator retains operational authority.

PlatformLifecycleManager coordinates platform lifecycle and reports readiness, restrictions and recovery requirements.

Emergency Stop activation and recovery remain under the Orchestrator and EmergencyStopController.

### 15.2 Configuration Management

Configuration Management resolves and validates platform configuration.

PlatformLifecycleManager coordinates when configuration must be loaded and ensures that invalid configuration prevents affected capabilities from becoming available.

It does not implement configuration precedence or semantic validation.

### 15.3 Event Infrastructure

Event Infrastructure owns event persistence, publication and consumer processing.

PlatformLifecycleManager coordinates its initialization and recovery and evaluates whether the required event capabilities are available.

### 15.4 ExecutionController

ExecutionController owns technical execution lifecycle and recovery.

PlatformLifecycleManager coordinates its recovery before enabling capabilities that depend on safe execution state.

### 15.5 ResourceManager

ResourceManager owns resource accounting and reservation reconciliation.

PlatformLifecycleManager must not enable new resource-consuming executions while mandatory resource accounting conditions remain unresolved.

### 15.6 WorkspaceManager

WorkspaceManager owns workspace state, isolation and cleanup.

PlatformLifecycleManager coordinates workspace recovery and respects uncertain workspace associations.

### 15.7 SecretManager

SecretManager owns secret storage, delivery and recovery.

PlatformLifecycleManager must not enable secret-dependent operations when SecretManager cannot establish safe delivery conditions.

### 15.8 LLMService and AgentManager

LLMService owns provider request lifecycle and AgentManager owns agent invocation lifecycle.

PlatformLifecycleManager coordinates their initialization and recovery.

It does not retry uncertain provider requests or agent invocations independently.

### 15.9 ArtifactRepository and GitService

ArtifactRepository and GitService own their respective persistence and operation recovery.

PlatformLifecycleManager coordinates their availability and recovery before enabling dependent capabilities.

### 15.10 WorkflowCoordinator

WorkflowCoordinator owns logical workflow progression.

PlatformLifecycleManager must not resume workflows or activate tasks as a side effect of startup or recovery.

## 16. MVP Scope

The MVP includes:

- Explicit platform lifecycle states.
- Controlled startup.
- Configuration and dependency validation.
- Component lifecycle registration.
- Dependency-aware initialization ordering.
- Coordinated recovery.
- Readiness evaluation.
- Explicit degraded operation.
- Controlled shutdown.
- Emergency Stop awareness and coordination with Orchestrator.
- Persistent lifecycle operation metadata.
- Idempotent lifecycle coordination.
- Structured diagnostics and local metrics.
- Integration with the existing Event Infrastructure.

The MVP does not require:

- Distributed platform lifecycle coordination.
- Multi-node orchestration.
- Kubernetes lifecycle management.
- Dynamic plugin discovery.
- Automatic repair of arbitrary infrastructure failures.
- Automatic resumption of interrupted project work.
- A separate event broker.
- Advanced health-monitoring infrastructure.
- Automatic resolution of uncertain external operations.
- A general-purpose backup and disaster-recovery subsystem.

## 17. Open Design Questions

The following questions should be resolved during interface specification and implementation planning.

### 17.1 Component lifecycle contract

What common lifecycle contract should components expose for initialization, readiness, recovery and shutdown?

The contract must support different component requirements without forcing every component into an artificial identical lifecycle.

### 17.2 Dependency declaration

How should component dependencies and capability-specific requirements be represented?

The solution should support explicit ordering and readiness evaluation without introducing a complex dependency-injection or plugin framework.

### 17.3 Recovery result model

What result model should represent completed recovery, pending recovery, unresolved uncertainty, degraded capability and required intervention?

It must preserve the distinction between a failed recovery attempt and an unknown underlying operation outcome.

### 17.4 Degraded operation policy

Where should the policy defining which capabilities remain available in each degraded condition reside?

The design must avoid duplicating authorization and business rules inside PlatformLifecycleManager.

### 17.5 Shutdown policy

How should shutdown deadlines and operation-specific handling policies be configured?

The mechanism must not treat timeout as proof of termination.

### 17.6 Emergency Stop integration

What narrow interface should PlatformLifecycleManager use to observe the global Emergency Stop condition and coordinate lifecycle restrictions with the Orchestrator?

It must not create an alternative activation or recovery path.

### 17.7 Lifecycle persistence and concurrency

What exact persistence model and concurrency-control mechanism should be used to prevent conflicting lifecycle operations across process restarts?

### 17.8 Startup and recovery ordering

Which components are mandatory for platform readiness, and which capabilities can operate in a degraded mode?

The final dependency graph should be derived from the approved component interfaces and integration requirements.

---

## 18. Architectural Decisions Summary

The initial PlatformLifecycleManager design establishes the following decisions:

1. Platform lifecycle is independent of project lifecycle.
2. PlatformLifecycleManager coordinates startup, recovery, readiness and shutdown.
3. Components retain ownership of their internal lifecycle and recovery.
4. The Orchestrator remains the central operational authority.
5. Emergency Stop remains owned by the Orchestrator through EmergencyStopController.
6. Emergency Stop is a separate safety condition, not an ordinary platform lifecycle state.
7. Startup does not imply readiness.
8. Recovery does not imply automatic resumption of work.
9. Unknown outcomes must remain uncertain until reconciled by the responsible component.
10. Resource, workspace and secret safety conditions must be preserved during recovery.
11. Degraded operation must be explicit and capability-specific.
12. Lifecycle coordination must be idempotent and restart-tolerant.
13. Platform lifecycle metadata is persisted independently of component-owned state.
14. The shared Event Infrastructure is used for lifecycle traceability.
15. The MVP uses explicit component registrations and dependency declarations rather than a dynamic plugin system.

This design establishes the architectural baseline for the PlatformLifecycleManager interface specification and test strategy.