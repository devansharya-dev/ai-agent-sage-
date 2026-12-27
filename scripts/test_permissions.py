
from sage.tools.registry import ToolRegistry


def read_data():
    return "Data read successfully."


def write_data():
    return "Data written successfully."


registry = ToolRegistry()

registry.register(
    name="read_data",
    description="Read data",
    function=read_data,
    permission="read"
)

registry.register(
    name="write_data",
    description="Write data",
    function=write_data,
    permission="write"
)


print("AVAILABLE TOOLS:")
print(registry.list_tools())

print("\nTEST 1: READ")
print(registry.execute("read_data"))

print("\nTEST 2: WRITE WITHOUT PERMISSION")

try:
    print(registry.execute("write_data"))

except PermissionError as error:
    print(error)

print("\nTEST 3: GRANT WRITE PERMISSION")

registry.grant_permission("write")

print(registry.execute("write_data"))
