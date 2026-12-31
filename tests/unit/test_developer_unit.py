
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
        "summary": "Created calculator module",
        "reasoning": "A separate module keeps calculation logic reusable.",
        "changes": [
            {
                "path": "src/calculator.py",
                "action": "create",
                "content": (
                    "def add(a, b):\n"
                    "    return a + b\n"
                ),
                "reason": "Provides calculator functionality.",
            }
        ],
        "tests": [
            {
                "description": "Test addition",
                "expected_result": "add(2, 3) returns 5",
            }
        ],
        "warnings": [],
    }


def test_generates_valid_implementation_proposal():
    llm = FakeLLM(json.dumps(make_proposal()))
    developer = DeveloperAgent(llm)

    result = developer.generate_implementation(
        objective="Create a calculator module"
    )

    assert result["status"] == "success"
    assert result["changes"][0]["path"] == "src/calculator.py"
    assert result["changes"][0]["action"] == "create"
    assert "Create a calculator module" in llm.last_prompt


def test_handles_clarification_response():
    proposal = {
        "status": "needs_clarification",
        "summary": "More information is required.",
        "reasoning": "The requested behaviour is ambiguous.",
        "changes": [],
        "tests": [],
        "warnings": ["Specify the required calculator operations."],
    }

    developer = DeveloperAgent(FakeLLM(json.dumps(proposal)))

    result = developer.generate_implementation(
        objective="Create a calculator"
    )

    assert result["status"] == "needs_clarification"
    assert result["changes"] == []


def test_rejects_invalid_json():
    developer = DeveloperAgent(FakeLLM("not valid json"))

    with pytest.raises(ValueError, match="invalid JSON"):
        developer.generate_implementation("Create a calculator")


def test_rejects_unknown_proposal_status():
    proposal = make_proposal()
    proposal["status"] = "completed"

    developer = DeveloperAgent(FakeLLM(json.dumps(proposal)))

    with pytest.raises(ValueError, match="Invalid proposal status"):
        developer.generate_implementation("Create a calculator")


@pytest.mark.parametrize(
    "unsafe_path",
    [
        "../outside.py",
        "src/../../outside.py",
        r"..\outside.py",
        r"C:\Windows\system32\test.py",
        "/etc/passwd",
    ],
)
def test_rejects_unsafe_file_paths(unsafe_path):
    proposal = make_proposal()
    proposal["changes"][0]["path"] = unsafe_path

    developer = DeveloperAgent(FakeLLM(json.dumps(proposal)))

    with pytest.raises(ValueError, match="Unsafe project-relative path"):
        developer.generate_implementation("Create a calculator")


def test_rejects_unsupported_file_action():
    proposal = make_proposal()
    proposal["changes"][0]["action"] = "delete"

    developer = DeveloperAgent(FakeLLM(json.dumps(proposal)))

    with pytest.raises(ValueError, match="Unsupported file action"):
        developer.generate_implementation("Create a calculator")


def test_rejects_missing_change_fields():
    proposal = make_proposal()
    del proposal["changes"][0]["content"]

    developer = DeveloperAgent(FakeLLM(json.dumps(proposal)))

    with pytest.raises(ValueError, match="missing required fields"):
        developer.generate_implementation("Create a calculator")


def test_rejects_duplicate_file_paths():
    proposal = make_proposal()
    duplicate = dict(proposal["changes"][0])
    proposal["changes"].append(duplicate)

    developer = DeveloperAgent(FakeLLM(json.dumps(proposal)))

    with pytest.raises(ValueError, match="Duplicate file paths"):
        developer.generate_implementation("Create a calculator")


def test_rejects_non_string_file_content():
    proposal = make_proposal()
    proposal["changes"][0]["content"] = 123

    developer = DeveloperAgent(FakeLLM(json.dumps(proposal)))

    with pytest.raises(ValueError, match="File content must be a string"):
        developer.generate_implementation("Create a calculator")


def test_rejects_empty_objective():
    developer = DeveloperAgent(FakeLLM("{}"))

    with pytest.raises(ValueError, match="objective cannot be empty"):
        developer.generate_implementation("   ")


def test_accepts_markdown_fenced_json():
    response = "```json\n" + json.dumps(make_proposal()) + "\n```"

    developer = DeveloperAgent(FakeLLM(response))

    result = developer.generate_implementation(
        "Create a calculator"
    )

    assert result["status"] == "success"


def test_rejects_invalid_llm_client():
    with pytest.raises(TypeError, match="valid OllamaClient"):
        DeveloperAgent(None)


def test_reviews_code():
    review = {
        "status": "success",
        "file_path": "src/calculator.py",
        "issues": [],
        "summary": "No issues found.",
    }

    llm = FakeLLM(json.dumps(review))
    developer = DeveloperAgent(llm)

    result = developer.review_code(
        objective="Review calculator implementation",
        code="def add(a, b):\n    return a + b\n",
        file_path="src/calculator.py",
    )

    assert result["status"] == "success"
    assert result["issues"] == []
    assert result["file_path"] == "src/calculator.py"


def test_review_rejects_unsafe_path():
    developer = DeveloperAgent(
        FakeLLM("{}")
    )

    with pytest.raises(ValueError):
        developer.review_code(
            objective="Review code",
            code="print('hello')",
            file_path="../outside.py",
        )
