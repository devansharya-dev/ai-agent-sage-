
import json

import pytest

from sage.agents.developer import DeveloperAgent


class FakeLLM:
    def __init__(self, response):
        self.response = response
        self.last_prompt = None

    def generate(self, prompt):
        self.last_prompt = prompt
        return self.response


def make_proposal():
    return {
        "status": "success",
        "summary": "Fixed calculator implementation",
        "reasoning": "Corrected division logic.",
        "changes": [
            {
                "path": "calculator.py",
                "action": "update",
                "content": (
                    "def divide(a, b):\n"
                    "    if b == 0:\n"
                    "        raise ZeroDivisionError\n"
                    "    return a / b\n"
                ),
                "reason": "Fix division by zero handling.",
            }
        ],
        "tests": [],
        "warnings": [],
    }


def make_feedback():
    return {
        "tests": {
            "success": False,
            "summary": {
                "total": 3,
                "passed": 2,
                "failed": 1,
                "errors": 0,
            },
            "stdout": "1 failed: test_divide_by_zero",
        },
        "quality": {
            "success": True,
            "summary": {
                "errors": 0,
                "warnings": 0,
            },
        },
    }


def test_generates_improved_implementation():
    proposal = make_proposal()
    feedback = make_feedback()

    llm = FakeLLM(json.dumps(proposal))
    developer = DeveloperAgent(llm)

    result = developer.improve_implementation(
        objective="Implement a safe calculator",
        previous_proposal={
            "summary": "Initial calculator implementation",
            "changes": [],
        },
        test_results=feedback["tests"],
        quality_results=feedback["quality"],
    )

    assert result["status"] == "success"
    assert result["changes"][0]["path"] == "calculator.py"
    assert "Implement a safe calculator" in llm.last_prompt
    assert "test_divide_by_zero" in llm.last_prompt
    assert "Initial calculator implementation" in llm.last_prompt


def test_improvement_prompt_includes_quality_feedback():
    llm = FakeLLM(json.dumps(make_proposal()))
    developer = DeveloperAgent(llm)

    developer.improve_implementation(
        objective="Fix calculator",
        previous_proposal={"summary": "Previous version"},
        test_results={"failed": 1},
        quality_results={"warnings": 2},
    )

    assert "warnings" in llm.last_prompt
    assert "Previous version" in llm.last_prompt


def test_improvement_rejects_invalid_test_results():
    developer = DeveloperAgent(FakeLLM(json.dumps(make_proposal())))

    with pytest.raises(TypeError, match="Test results"):
        developer.improve_implementation(
            objective="Fix calculator",
            previous_proposal={},
            test_results="invalid",
            quality_results={},
        )


def test_improvement_rejects_invalid_quality_results():
    developer = DeveloperAgent(FakeLLM(json.dumps(make_proposal())))

    with pytest.raises(TypeError, match="Quality results"):
        developer.improve_implementation(
            objective="Fix calculator",
            previous_proposal={},
            test_results={},
            quality_results="invalid",
        )


def test_improvement_rejects_unsafe_paths():
    proposal = make_proposal()
    proposal["changes"][0]["path"] = "../outside.py"

    developer = DeveloperAgent(FakeLLM(json.dumps(proposal)))

    with pytest.raises(ValueError, match="Unsafe project-relative path"):
        developer.improve_implementation(
            objective="Fix calculator",
            previous_proposal={},
            test_results={},
            quality_results={},
        )


def test_improvement_handles_clarification():
    proposal = {
        "status": "needs_clarification",
        "summary": "Insufficient information",
        "reasoning": "Cannot determine expected behaviour.",
        "changes": [],
        "tests": [],
        "warnings": ["More information required."],
    }

    developer = DeveloperAgent(FakeLLM(json.dumps(proposal)))

    result = developer.improve_implementation(
        objective="Fix calculator",
        previous_proposal={},
        test_results={"failed": 1},
        quality_results={},
    )

    assert result["status"] == "needs_clarification"
    assert result["changes"] == []
