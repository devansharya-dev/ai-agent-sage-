
import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src")
)

from sage.core.decision_engine import DecisionEngine
from sage.core.state import AgentState


class MockLLM:

    def __init__(self, responses):
        self.responses = responses
        self.call_count = 0
        self.received_prompts = []

    def generate(self, prompt):

        self.received_prompts.append(prompt)

        if self.call_count >= len(self.responses):
            raise RuntimeError("MockLLM ran out of responses.")

        response = self.responses[self.call_count]
        self.call_count += 1

        return response


AVAILABLE_TOOLS = [
    {
        "name": "search_symbol",
        "description": "Find Python class or function definitions.",
        "parameters": [
            {
                "name": "symbol_name",
                "required": True,
            }
        ],
    }
]


def create_state():
    return AgentState(
        task_id="recovery-test-001",
        objective="Find the Orchestrator class definition.",
    )


def test_invalid_tool_recovery():

    print("\n===== TEST 1: INVALID TOOL RECOVERY =====")

    llm = MockLLM([
        """
        {
            "action": "USE_TOOL",
            "tool": "find_symbol",
            "arguments": {
                "symbol_name": "Orchestrator"
            }
        }
        """,
        """
        {
            "action": "USE_TOOL",
            "tool": "search_symbol",
            "arguments": {
                "symbol_name": "Orchestrator"
            },
            "description": "Find Orchestrator"
        }
        """
    ])

    engine = DecisionEngine(llm)
    state = create_state()

    decision = engine.decide(state, AVAILABLE_TOOLS)

    assert decision["action"] == "USE_TOOL"
    assert decision["tool"] == "search_symbol"
    assert llm.call_count == 2

    assert "Unknown tool" in llm.received_prompts[1]

    print("PASS: Invalid tool was rejected.")
    print("PASS: LLM generated a corrected tool decision.")
    print("PASS: Retry prompt contained the validation error.")


def test_missing_argument_recovery():

    print("\n===== TEST 2: MISSING ARGUMENT RECOVERY =====")

    llm = MockLLM([
        """
        {
            "action": "USE_TOOL",
            "tool": "search_symbol",
            "arguments": {},
            "description": "Find a symbol"
        }
        """,
        """
        {
            "action": "USE_TOOL",
            "tool": "search_symbol",
            "arguments": {
                "symbol_name": "Orchestrator"
            },
            "description": "Find Orchestrator"
        }
        """
    ])

    engine = DecisionEngine(llm)
    state = create_state()

    decision = engine.decide(state, AVAILABLE_TOOLS)

    assert decision["action"] == "USE_TOOL"
    assert decision["arguments"]["symbol_name"] == "Orchestrator"
    assert llm.call_count == 2

    assert "Missing required arguments" in llm.received_prompts[1]

    print("PASS: Missing argument was rejected.")
    print("PASS: LLM supplied the required argument.")
    print("PASS: Retry prompt contained the validation error.")


def test_valid_finish():

    print("\n===== TEST 3: VALID FINISH =====")

    llm = MockLLM([
        """
        {
            "action": "FINISH",
            "result": "The requested task is complete.",
            "reason": "All required information was found."
        }
        """
    ])

    engine = DecisionEngine(llm)
    state = create_state()

    decision = engine.decide(state, AVAILABLE_TOOLS)

    assert decision["action"] == "FINISH"
    assert decision["result"] == "The requested task is complete."
    assert llm.call_count == 1

    print("PASS: Valid FINISH decision accepted.")
    print("PASS: No unnecessary retry occurred.")


def main():

    tests = [
        test_invalid_tool_recovery,
        test_missing_argument_recovery,
        test_valid_finish,
    ]

    passed = 0

    for test in tests:
        try:
            test()
            passed += 1

        except Exception as error:
            print(f"\nFAIL: {test.__name__}")
            print(f"Reason: {error}")
            raise

    print("\n===================================")
    print(f"RESULT: {passed}/{len(tests)} TESTS PASSED")
    print("DECISION ENGINE RECOVERY TESTS PASSED")
    print("===================================")


if __name__ == "__main__":
    main()
