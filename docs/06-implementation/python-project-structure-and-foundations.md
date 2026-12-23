# Python Project Structure and Architectural Foundations

**Project:** AI-Software-Development-Team  
**Document:** Python Project Structure and Architectural Foundations  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/06-implementation/python-project-structure-and-foundations.md`

---

## 1. Purpose

This document defines the initial Python project structure and the architectural foundations for implementing AI-Software-Development-Team.

It establishes:

- The source code organization.
- The relationship between architectural layers and Python packages.
- The initial test organization.
- The project configuration baseline.
- The dependency direction between layers.
- The initial implementation scope for WorkflowService.

This document implements WP-01 of the approved WorkflowService Implementation Plan.

It does not redefine the platform architecture or introduce new business behavior.

## 2. Technology Baseline

The initial implementation will use:

- Python 3.11 or later.
- Python type annotations.
- Standard Python packaging through `pyproject.toml`.
- Automated testing with pytest.
- A `src/` source layout.

The minimum Python version follows the existing approved WorkflowService interface specification.

The exact Python interpreter version used by the development environment must be recorded when the project setup is created.

The project must avoid unnecessary external dependencies.

Additional libraries must be introduced only when an implementation requirement justifies them.

## 3. Repository Structure

The initial repository structure will be:

```text
AI-Software-Development-Team/
│
├── docs/
│
├── src/
│   └── ai_software_development_team/
│       ├── __init__.py
│       │
│       ├── domain/
│       │   ├── __init__.py
│       │   └── workflow_service/
│       │       └── __init__.py
│       │
│       ├── application/
│       │   ├── __init__.py
│       │   └── workflow_service/
│       │       ├── __init__.py
│       │       ├── services/
│       │       │   └── __init__.py
│       │       └── ports/
│       │           └── __init__.py
│       │
│       ├── infrastructure/
│       │   ├── __init__.py
│       │   └── workflow_service/
│       │       ├── __init__.py
│       │       ├── persistence/
│       │       │   └── __init__.py
│       │       └── adapters/
│       │           └── __init__.py
│       │
│       ├── presentation/
│       │   └── __init__.py
│       │
│       └── bootstrap/
│           ├── __init__.py
│           └── composition_root.py
│
├── tests/
│   ├── unit/
│   ├── contract/
│   ├── integration/
│   └── system/
│
├── pyproject.toml
├── .gitignore
└── README.md
```

This is the initial structure, not a requirement to create empty packages for every future platform component.

New component packages will be introduced when implementation begins.

## 4. Architectural Layer Responsibilities

### 4.1 Domain

The Domain layer contains business concepts and rules that must remain independent of technical implementation details.

For WorkflowService, it will contain:

- Lifecycle phases.
- Operational statuses.
- Lifecycle invariants.
- Transition rules.
- Domain-level validation.
- Domain exceptions.
- Domain concepts required by the approved contracts.

Domain must not depend on:

- Application.
- Infrastructure.
- Presentation.
- Database libraries.
- External service clients.
- Framework-specific mechanisms.

### 4.2 Application

The Application layer implements use cases and coordinates domain behavior.

For WorkflowService, it will contain:

- Application services.
- Lifecycle initialization and transition use cases.
- Reconciliation use cases.
- Request and result handling.
- Internal ports required by the application.
- Coordination of repositories and Unit of Work.

Application may depend on Domain and on abstractions it requires.

Application must not depend on concrete Infrastructure implementations.

### 4.3 Infrastructure

Infrastructure contains technical implementations of the abstractions required by inner layers.

For WorkflowService, it will eventually contain:

- Repository implementations.
- Persistence adapters.
- Unit of Work implementation.
- Event infrastructure adapters.
- External dependency adapters.

Infrastructure may depend on Application contracts and Domain types.

It must not move business rules out of Domain or Application.

### 4.4 Presentation

Presentation provides entry points through which users or external systems interact with the platform.

It may include:

- Console interaction.
- API endpoints.
- Input and output formatting.
- Presentation-level validation.

Presentation must invoke Application use cases and must not access persistence implementations directly.

### 4.5 Bootstrap and Composition Root

The Composition Root is responsible for constructing the application and connecting abstractions to concrete implementations.

It will eventually configure:

- Application services.
- Repository implementations.
- Unit of Work.
- Event infrastructure.
- External adapters.
- Platform components.

Concrete dependency wiring must be concentrated here rather than distributed throughout the application.

## 5. Dependency Direction

The dependency direction is:

```text
Presentation
     |
     v
Application ------> Domain
     |
     v
  Abstractions
     ^
     |
Infrastructure

Composition Root connects concrete implementations.
```

The diagram represents logical dependency direction.

The following rules apply:

1. Domain has no dependency on other application layers.
2. Application depends on Domain and required abstractions.
3. Infrastructure implements the abstractions required by inner layers.
4. Presentation invokes Application.
5. Presentation does not access Infrastructure directly.
6. Composition Root creates and connects concrete implementations.
7. Dependency injection frameworks are not required for the initial implementation.

Python modules must follow these rules through their imports and object construction.

## 6. WorkflowService Package Organization

WorkflowService is organized by architectural layer.

Its implementation is distributed across:

- `domain/workflow_service`
- `application/workflow_service`
- `infrastructure/workflow_service`

This arrangement preserves both:

- The architectural separation of responsibilities.
- The logical ownership of WorkflowService functionality.

The component must not create a parallel architecture inside its own package.

### 6.1 Application Services

The `services` package contains application use cases.

Each service must have a clear responsibility.

The implementation must not create artificial service classes for every individual method.

### 6.2 Application Ports

The `ports` package contains abstractions required by Application.

Examples include:

- Repository contracts.
- Unit of Work contract.
- Dependency query ports.
- Required external service abstractions.

Port definitions must follow the approved interfaces.

### 6.3 Infrastructure Adapters

The `adapters` package contains concrete integrations with external platform components.

These adapters must use the approved public contracts of their dependencies.

### 6.4 Persistence

The `persistence` package contains WorkflowService-owned persistence implementations.

It must not access another component's database or internal persistence structures.

## 7. Python Packaging and Imports

The project will use the `src/` layout.

The import root will be:

`ai_software_development_team`

Python package and module names must use lowercase `snake_case`.

Classes must use `PascalCase`.

Functions, methods and variables must use `snake_case`.

Constants must use uppercase `SNAKE_CASE`.

The project must use explicit imports and avoid circular dependencies.

The package must be installable in editable mode during development.

## 8. Test Organization

Tests will be organized by validation level.

### 8.1 Unit Tests

Location: `tests/unit/`

Validate isolated domain and application behavior.

They should execute quickly and avoid external infrastructure.

### 8.2 Contract Tests

Location: `tests/contract/`

Validate that implementations comply with their approved interfaces.

They are particularly important for repository contracts and dependency query ports.

### 8.3 Integration Tests

Location: `tests/integration/`

Validate interactions between WorkflowService and its actual technical dependencies.

Examples include persistence, Unit of Work and event infrastructure integration.

### 8.4 System Tests

Location: `tests/system/`

Validate complete workflows through the appropriate application entry points.

Test levels must not be treated as interchangeable.

A passing unit test does not establish that an integration or system test has passed.

## 9. Initial Project Configuration

The project root will contain `pyproject.toml`.

It will define:

- Project name and metadata.
- Minimum supported Python version.
- Package discovery configuration.
- Development test dependencies.
- Test execution configuration.

The initial configuration must remain minimal.

A database driver, ORM, web framework, dependency injection framework or message broker must not be added merely because future components may require it.

Those decisions belong to the corresponding implementation work packages.

## 10. Development Environment

The development environment must support:

- A Python virtual environment.
- Dependency installation.
- Editable installation of the project.
- Automated test execution.
- Consistent interpreter selection in the IDE.
- Version control of project configuration.

The virtual environment itself must not be committed to Git.

Environment-specific files, caches, generated bytecode and local secrets must be excluded through `.gitignore`.

## 11. Initial Implementation Scope

The initial implementation of this document is limited to:

1. Creating the root Python project structure.
2. Creating the `pyproject.toml` baseline.
3. Creating the initial `.gitignore`.
4. Creating the initial README.
5. Creating the WorkflowService package skeleton.
6. Creating the Composition Root placeholder.
7. Configuring pytest.
8. Adding a minimal automated test proving that the project can be imported and tested.
9. Verifying the dependency direction of the initial structure.

No lifecycle business logic or persistence implementation is included in this work package.

Those activities belong to subsequent work packages.

## 12. Acceptance Criteria

WP-01 is complete when:

- The repository contains the agreed Python project structure.
- Python 3.11+ is declared as the minimum supported version.
- The project can be installed in editable mode.
- The package can be imported successfully.
- pytest can discover and execute the initial test suite.
- The initial automated test passes.
- The source layout is consistent with the approved four-layer architecture.
- The Composition Root is clearly identified.
- No concrete infrastructure dependency is introduced unnecessarily.
- `.gitignore` excludes local environments, caches and generated files.
- The README explains how to configure the environment and run tests.
- The resulting project structure is committed to the repository.

## 13. Completion Evidence

The following evidence must be available:

- Repository structure.
- Project configuration.
- Successful editable installation.
- Successful package import.
- Actual pytest execution result.
- Review of dependency direction.
- Confirmation that no unapproved architectural decisions were introduced.

Creating the structure without executing the checks does not satisfy the acceptance criteria.

## 14. Relationship with Other Documents

This document implements WP-01 of:

`docs/06-implementation/workflow-service-implementation-plan.md`

It must be interpreted consistently with:

- The approved platform architecture.
- ADR-002: Layered Architecture and Dependency Inversion.
- WorkflowService Architecture Design.
- WorkflowService Interface Specification.
- Approved WorkflowService amendments and consolidations.

If an implementation requirement reveals a conflict with an approved contract, the established change and approval process must be followed.

---

**End of document**