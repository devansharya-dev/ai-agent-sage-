
import json

from sage.core.planner import Planner


class MockLLM:

    def __init__(self, response):
        self.response = response
        self.received_prompt = None

    def generate(self, prompt):
        self.received_prompt = prompt
        return self.response


def test_planner_creates_valid_plan():

    available_tools = [
        {
            "name": "list_files",
            "description": "List project files",
            "parameters": [
                {
                    "name": "relative_path"
                }
            ]
        },
        {
            "name": "read_file",
            "description": "Read a project file",
            "parameters": [
                {
                    "name": "relative_path"
                }
            ]
        }
    ]

    mock_response = json.dumps({
        "steps": [
            {
                "step_id": 1,
                "description": "List project files",
                "tool": "list_files",
                "arguments": {
                    "relative_path": "."
                }
            },
            {
                "step_id": 2,
                "description": "Read README file",
                "tool": "read_file",
                "arguments": {
                    "relative_path": "README.md"
                }
            }
        ]
    })

    llm = MockLLM(mock_response)

    planner = Planner(llm)

    plan = planner.create_plan(
        objective="Understand a Python project",
        available_tools=available_tools
    )

    assert len(plan) == 2
    assert plan[0]["tool"] == "list_files"
    assert plan[1]["tool"] == "read_file"

    assert "Understand a Python project" in llm.received_prompt


def test_planner_rejects_unknown_tool():

    available_tools = [
        {
            "name": "list_files",
            "description": "List project files",
            "parameters": [
                {"name": "relative_path"}
            ]
        }
    ]

    llm = MockLLM(json.dumps({
        "steps": [
            {
                "step_id": 1,
                "description": "Search project",
                "tool": "unknown_tool",
                "arguments": {}
            }
        ]
    }))

    planner = Planner(llm)

    try:
        planner.create_plan(
            objective="Understand project",
            available_tools=available_tools
        )
    except ValueError as error:
        assert "Unknown tool" in str(error)
    else:
        raise AssertionError("Expected unknown tool rejection.")


def test_planner_rejects_invalid_arguments():

    available_tools = [
        {
            "name": "read_file",
            "description": "Read a file",
            "parameters": [
                {"name": "relative_path"}
            ]
        }
    ]

    llm = MockLLM(json.dumps({
        "steps": [
            {
                "step_id": 1,
                "description": "Read file",
                "tool": "read_file",
                "arguments": {
                    "wrong_parameter": "README.md"
                }
            }
        ]
    }))

    planner = Planner(llm)

    try:
        planner.create_plan(
            objective="Read README",
            available_tools=available_tools
        )
    except ValueError as error:
        assert "Invalid parameters" in str(error)
    else:
        raise AssertionError("Expected invalid parameter rejection.")
