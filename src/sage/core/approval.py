
class ApprovalManager:

    def request_approval(
        self,
        tool_name: str,
        arguments: dict
    ) -> bool:

        print("\n========== APPROVAL REQUIRED ==========")

        print(f"Tool: {tool_name}")
        print(f"Arguments: {arguments}")

        while True:

            choice = input(
                "\nDo you approve this operation? (y/n): "
            ).strip().lower()

            if choice == "y":
                print("Operation approved.")
                return True

            elif choice == "n":
                print("Operation rejected.")
                return False

            else:
                print("Invalid choice. Enter y or n.")
