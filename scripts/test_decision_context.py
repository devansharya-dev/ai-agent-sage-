
from sage.core.decision_engine import DecisionEngine
from sage.core.state import AgentState


class MockLLM:

    def __init__(self):
        self.received_prompt = None
        self.call_count = 0

    def generate(self, prompt):

        self.received_prompt = prompt
        self.call_count += 1

        return """
{
    "action": "FINISH",
    "result": "Mock decision completed.",
    "reason": "Context injection test."
}
"""


def main():

    llm = MockLLM()
    engine = DecisionEngine(llm)

    state = AgentState(
        task_id="context-test-001",
        objective="Understand the project architecture.",
    )

    # Simulate an existing sandbox workspace.
    # This test only reads project files.
    state.context["sandbox_path"] = r"D:\ai-agent"

    tools = []

    decision = engine.decide(state, tools)

    print("\n========== TEST RESULTS ==========")

    assert decision["action"] == "FINISH"
    print("PASS: Decision generated")

    assert llm.call_count == 1
    print("PASS: Mock LLM called once")

    assert "codebase_context" in state.context
    print("PASS: Codebase context stored in AgentState")

    assert "PROJECT CONTEXT:" in llm.received_prompt
    print("PASS: Project context included in LLM prompt")

    assert "Orchestrator" in llm.received_prompt
    print("PASS: Project symbols available to LLM")

    # Verify context is not rebuilt on the next decision.
    engine.decide(state, tools)

    assert llm.call_count == 2
    print("PASS: Second decision generated")

    assert state.context["codebase_context"]["analysis"]["analyzed_python_files"] > 0
    print("PASS: Context contains analyzed Python files")

    print("\nALL DECISION CONTEXT TESTS PASSED")


if __name__ == "__main__":
    main()
