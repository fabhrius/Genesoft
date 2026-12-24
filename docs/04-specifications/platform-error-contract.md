# Platform Error Contract

**Version:** 0.1  
**Date:** 2026-12-24  
**Status:** Approved

## 1. Purpose

This specification defines the platform-wide error contract used to represent errors consistently across AI-Software-Development-Team.

The contract provides a common structure for error information while allowing individual modules to define their own stable error codes.

It is independent of specific application modules and infrastructure technologies.

## 2. Design Principles

The platform error contract MUST follow these principles:

1. Errors MUST have stable machine-readable codes.
2. Errors MUST be classified using a common platform-wide category.
3. Human-readable messages MUST NOT be used for programmatic error classification.
4. Module-specific error codes MUST use the common error structure.
5. Error information MUST NOT expose secrets, credentials, or sensitive internal implementation details.
6. Additional error details MUST be structured and optional.
7. Error representation MUST remain independent of Python exception mechanisms.
8. Error handling MUST preserve distinctions between rejected operations, failed operations, and uncertain outcomes.

## 3. PlatformError

`PlatformError` is an immutable structured value representing an error.

Its conceptual structure is:

```python
@dataclass(frozen=True)
class PlatformError:
    code: str
    category: PlatformErrorCategory
    message: str
    details: Mapping[str, object] | None = None
```

### 3.1 Fields

- `code`: stable identifier that uniquely identifies the specific error.
- `category`: general classification of the error.
- `message`: human-readable description.
- `details`: optional structured information useful for diagnostics or handling.

The `details` field MUST NOT contain secrets or sensitive information.

Consumers MUST NOT depend on the contents of `message` for programmatic decisions.

## 4. Error Categories

The platform defines the following categories:

| Category | Description |
|---|---|
| `INVALID_REQUEST` | The request or its input data is invalid. |
| `BUSINESS_REJECTION` | The operation was rejected by business rules or domain constraints. |
| `AUTHORIZATION` | The execution context or authorization requirements are not satisfied. |
| `DEPENDENCY` | A required dependency is unavailable or has failed. |
| `PERSISTENCE` | A persistence operation has failed. |
| `CONCURRENCY` | An operation conflicts with the current state or version of the data. |
| `UNCERTAIN_OUTCOME` | The definitive outcome of an operation cannot currently be established. |
| `INTERNAL` | An unexpected internal error has occurred. |

The categories provide a common classification. They do not replace module-specific error codes.

## 5. Error Code Ownership

Each module owns the definition of its specific error codes.

Module-specific codes MUST:

1. Be stable once published.
2. Have a documented meaning.
3. Map to exactly one platform error category.
4. Preserve their meaning across implementations.
5. Avoid relying on human-readable messages.

A module MUST NOT redefine an existing code with a different meaning.

The platform MAY define common codes for errors shared across multiple modules.

## 6. Error Handling Semantics

Error categories MUST preserve the distinction between different operational situations.

In particular:

- A business rejection does not necessarily indicate a technical failure.
- An invalid request MUST NOT be retried without correcting the request.
- An authorization failure MUST NOT be bypassed through automatic retries.
- A dependency failure MAY be recoverable, depending on the operation and its consistency guarantees.
- A concurrency conflict requires a fresh state read and a new decision.
- An uncertain outcome MUST be inspected or reconciled before retrying a side-effecting operation.
- An internal error MUST NOT be automatically interpreted as a safe-to-retry failure.

The category alone MUST NOT determine whether an operation can be retried.

Retry and recovery policies MUST consider the specific error code, operation semantics, and current execution state.

## 7. Relationship with Exceptions

`PlatformError` represents error information. It is not a Python exception.

Python exceptions MAY be used internally to interrupt execution and propagate unexpected failures.

Application services and infrastructure adapters MUST translate relevant failures into the appropriate platform error representation at their respective boundaries.

The translation MUST preserve the original error meaning and MUST NOT expose sensitive implementation details.

Expected business rejections SHOULD be represented explicitly rather than relying exclusively on exceptions for normal control flow.

## 8. Relationship with Module Contracts

Module-specific result contracts MAY contain a `PlatformError` field.

For example, a query result may contain:

- A successful result.
- An absent result with a structured error.
- An operation whose outcome has not yet been established.

Each module MUST define its own result consistency rules.

This specification does not define module-specific operation results or business behavior.

## 9. Versioning and Compatibility

The platform error contract is a shared platform contract.

Changes to its structure, categories, or semantics MUST follow the platform's contract versioning and approval rules.

Adding a new module-specific error code does not, by itself, require changing this specification.

Existing error codes MUST NOT be silently removed or assigned different meanings.

## 10. Scope

This specification defines:

- The common error representation.
- Common error categories.
- Error code ownership.
- General error handling semantics.
- The relationship between structured errors and exceptions.

It does not define:

- A universal exception hierarchy.
- Module-specific error codes.
- Automatic retry mechanisms.
- Logging or monitoring implementation.
- User-interface error presentation.
