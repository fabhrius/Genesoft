# AI-Software-Development-Team

A multi-agent platform designed to transform software development requests into complete software products.

## Project Overview

AI-Software-Development-Team coordinates specialized AI agents throughout the software development lifecycle.

The platform follows a centralized orchestration model, explicit responsibilities, controlled tool execution, and a layered architecture.

## Architecture

The platform follows four architectural layers:

- **Domain:** Business concepts, rules, and domain behavior.
- **Application:** Use cases and application coordination.
- **Infrastructure:** Technical implementations and external integrations.
- **Presentation:** User interaction and input/output.

The Composition Root connects abstractions with their concrete implementations.

## Technology

- Python 3.11 or later.
- pytest for automated testing.
- Ruff for static analysis.

## Development Setup

### 1. Create a virtual environment

```powershell
python -m venv .venv
```

### 2. Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install the project and development dependencies

```powershell
python -m pip install -e ".[dev]"
```

### 4. Run automated tests

```powershell
python -m pytest -v
```

### 5. Run static analysis

```powershell
python -m ruff check src tests
```

## Project Structure

- `docs/`: Project documentation and specifications.
- `src/`: Application source code.
- `tests/`: Automated tests.

## Development Status

The project is in its initial implementation stage.

The first implementation target is WorkflowService, following its approved architecture, interface specifications, implementation plan, and test strategy.

## Documentation

The `docs/` directory contains the project's requirements, architecture decisions, specifications, quality strategies, and implementation plans.
