from sage.llm.ollama_client import OllamaClient

llm = OllamaClient()

response = llm.generate(
    "Explain Python decorators in three sentences."
)

print("\nSAGE RESPONSE:\n")
print(response)