
from sage.core.approval import ApprovalManager


approval = ApprovalManager()

result = approval.request_approval(
    tool_name="write_file",
    arguments={
        "file_path": "auth.py",
        "content": "Updated authentication logic"
    }
)

print("\nFINAL APPROVAL:", result)
