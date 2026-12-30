
import shutil
import tempfile
from pathlib import Path

from sage.sandbox.patch_manager import PatchManager


class MockApprovalManager:

    def __init__(self, approve=True):
        self.approve = approve
        self.requests = []

    def request_approval(self, tool_name, arguments):
        self.requests.append(arguments)

        print(
            f"Approval requested: "
            f"{arguments['status']} {arguments['path']}"
        )

        return self.approve


def create_fixture(root: Path):

    original = root / "original"
    sandbox = root / "sandbox"

    original.mkdir()

    (original / "modified.txt").write_text(
        "Original content\n",
        encoding="utf-8"
    )

    (original / "deleted.txt").write_text(
        "This file will be deleted\n",
        encoding="utf-8"
    )

    shutil.copytree(original, sandbox)

    (sandbox / "modified.txt").write_text(
        "Updated content\n",
        encoding="utf-8"
    )

    (sandbox / "deleted.txt").unlink()

    (sandbox / "added.txt").write_text(
        "New file from sandbox\n",
        encoding="utf-8"
    )

    return original, sandbox


def test_apply_all_changes():

    with tempfile.TemporaryDirectory() as temp:

        original, sandbox = create_fixture(Path(temp))

        manager = PatchManager()
        approval = MockApprovalManager(approve=True)

        changes = manager.compare_projects(
            str(original),
            str(sandbox)
        )

        result = manager.apply_changes(
            str(original),
            str(sandbox),
            changes,
            approval
        )

        assert result["success"] is True

        assert (original / "added.txt").read_text(
            encoding="utf-8"
        ) == "New file from sandbox\n"

        assert (original / "modified.txt").read_text(
            encoding="utf-8"
        ) == "Updated content\n"

        assert not (original / "deleted.txt").exists()

        assert len(result["applied"]) == 3

        backup = Path(result["backup_directory"])

        assert (backup / "modified.txt").exists()
        assert (backup / "deleted.txt").exists()


def test_rejected_changes():

    with tempfile.TemporaryDirectory() as temp:

        original, sandbox = create_fixture(Path(temp))

        manager = PatchManager()
        approval = MockApprovalManager(approve=False)

        changes = manager.compare_projects(
            str(original),
            str(sandbox)
        )

        result = manager.apply_changes(
            str(original),
            str(sandbox),
            changes,
            approval
        )

        assert result["success"] is True
        assert result["applied"] == []
        assert len(result["rejected"]) == 3

        assert (original / "modified.txt").read_text(
            encoding="utf-8"
        ) == "Original content\n"

        assert (original / "deleted.txt").exists()
        assert not (original / "added.txt").exists()


def test_conflict_detection():

    with tempfile.TemporaryDirectory() as temp:

        original, sandbox = create_fixture(Path(temp))

        manager = PatchManager()
        approval = MockApprovalManager(approve=True)

        changes = manager.compare_projects(
            str(original),
            str(sandbox)
        )

        (original / "modified.txt").write_text(
            "Changed by another process\n",
            encoding="utf-8"
        )

        try:
            manager.apply_changes(
                str(original),
                str(sandbox),
                changes,
                approval
            )

        except RuntimeError as error:
            assert "changed after comparison" in str(error).lower()

        else:
            raise AssertionError("Conflict was not detected.")

        assert (original / "modified.txt").read_text(
            encoding="utf-8"
        ) == "Changed by another process\n"


def test_rollback():

    with tempfile.TemporaryDirectory() as temp:

        original, sandbox = create_fixture(Path(temp))

        manager = PatchManager()
        approval = MockApprovalManager(approve=True)

        changes = manager.compare_projects(
            str(original),
            str(sandbox)
        )

        # Inject failure on the second atomic write.
        real_atomic_write = manager._atomic_write
        write_count = 0

        def failing_atomic_write(target, content):
            nonlocal write_count

            write_count += 1

            if write_count == 2:
                raise OSError("Simulated write failure")

            return real_atomic_write(target, content)

        manager._atomic_write = failing_atomic_write

        try:
            manager.apply_changes(
                str(original),
                str(sandbox),
                changes,
                approval
            )

        except RuntimeError as error:
            assert "Patch application failed" in str(error)

        else:
            raise AssertionError("Expected patch failure.")

        # Verify rollback.
        assert not (original / "added.txt").exists()

        assert (original / "deleted.txt").read_text(
            encoding="utf-8"
        ) == "This file will be deleted\n"

        assert (original / "modified.txt").read_text(
            encoding="utf-8"
        ) == "Original content\n"
