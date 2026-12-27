
from sage.tools.code_search import CodeSearchTool


search = CodeSearchTool(r"D:\ai-agent")

print("\n--- TEXT SEARCH ---")

results = search.search_text("Orchestrator")

for result in results[:10]:
    print(result)

print("\n--- SYMBOL SEARCH ---")

results = search.search_symbol("start_task")

for result in results:
    print(result)
