import inspect
from typing import get_type_hints

from ai_software_development_team.domain.workflow_service.contracts import (
    PrerequisiteEvaluationResult,
    PrerequisiteEvaluator,
    PrerequisiteQuery,
)


def test_prerequisite_evaluator_defines_evaluate_method() -> None:
    assert callable(PrerequisiteEvaluator.evaluate)


def test_prerequisite_evaluator_method_has_expected_signature() -> None:
    signature = inspect.signature(PrerequisiteEvaluator.evaluate)

    assert list(signature.parameters) == ["self", "query"]


def test_prerequisite_evaluator_method_has_expected_types() -> None:
    type_hints = get_type_hints(PrerequisiteEvaluator.evaluate)

    assert type_hints["query"] is PrerequisiteQuery
    assert type_hints["return"] is PrerequisiteEvaluationResult