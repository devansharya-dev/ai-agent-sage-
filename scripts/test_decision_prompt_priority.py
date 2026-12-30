
import json

from sage.core.decision_engine import DecisionEngine
from sage.core.state import AgentState


class MockLLM:
    def __init__(self, responses):
        self.responses = responses
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)

        if not self.responses:
            raise RuntimeError("No mock response available.")

        return self.responses.pop(0)


def create_tools():
    return [
        {
            "name": "create_file",
            "description": "Create a new file.",
            "parameters": [
                {"name": "relative_path", "required": True},
                {"name": "content", "required": True},
            ],
        },
        {
            "name": "update_file",
            "description": "Update an existing file.",
            "parameters": [
                {"name": "relative_path", "required": True},
                {"name": "content", "required": True},
            ],
        },
        {
            "name": "list_files",
            "description": "List directory contents.",
            "parameters": [
                {"name": "relative_path", "required": True},
            ],
        },
        {
            "name": "search_symbol",
            "description": "Find a code symbol.",
            "parameters": [
                {"name": "symbol_name", "required": True},
            ],
        },
    ]


def test_file_creation_does_not_receive_symbol_strategy():

    llm = MockLLM([])
    engine = DecisionEngine(llm)

    state = AgentState(
        task_id="test-file-creation",
        objective="Create a new file at data/example.txt.",
    )

    strategy = engine._build_tool_strategy(
        state,
        create_tools(),
    )

    assert "file-creation task" in strategy
    assert "create_file" in strategy
    assert "search_symbol" not in strategy


def test_prompt_does_not_hardcode_symbol_tool_example():

    llm = MockLLM([])
    engine = DecisionEngine(llm)

    state = AgentState(
        task_id="test-prompt",
        objective="Create a new file at data/example.txt.",
    )

    strategy = engine._build_tool_strategy(
        state,
        create_tools(),
    )

    prompt = engine._build_prompt(
        state=state,
        available_tools=create_tools(),
        prompt_context={},
        tool_strategy=strategy,
        blocked_actions=[],
        decision_feedback=None,
    )

    assert '"tool": "search_symbol"' not in prompt
    assert "EXACT_REGISTERED_TOOL_NAME" in prompt
    assert state.objective in prompt


def test_symbol_tasks_keep_specialized_strategy():

    llm = MockLLM([])
    engine = DecisionEngine(llm)

    state = AgentState(
        task_id="test-symbol",
        objective="Find where the Orchestrator class is defined.",
    )

    strategy = engine._build_tool_strategy(
        state,
        create_tools(),
    )

    assert "symbol location task" in strategy
    assert "search_symbol" in strategy


def test_original_objective_survives_decision_retry():

    objective = "Create a new file at data/example.txt."

    llm = MockLLM([
        json.dumps({
            "action": "USE_TOOL",
            "tool": "search_symbol",
            "arguments": {"symbol_name": "Orchestrator"},
            "description": "Search for a symbol",
            "reason": "Invalid tool choice for this task",
        }),
        json.dumps({
            "action": "USE_TOOL",
            "tool": "create_file",
            "arguments": {
                "relative_path": "data/example.txt",
                "content": "SAGE test",
            },
            "description": "Create requested file",
            "reason": "This directly completes the objective.",
        }),
    ])

    engine = DecisionEngine(llm)

    state = AgentState(
        task_id="test-retry",
        objective=objective,
    )

    decision = engine.decide(
        state,
        create_tools(),
    )

    assert decision["tool"] == "create_file"
    assert len(llm.prompts) == 2

    assert objective in llm.prompts[0]
    assert objective in llm.prompts[1]

    assert "DECISION RECOVERY" in llm.prompts[1]


if __name__ == "__main__":
    import pytest
    raise SystemExit(
        pytest.main([__file__, "-v"])
    )
