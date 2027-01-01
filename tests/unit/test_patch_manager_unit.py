import pytest

from sage.sandbox.patch_manager import PatchManager


@pytest.mark.parametrize(
    "cache_path",
    [".pytest_cache", "tests/.pytest_cache"],
)
def test_compare_projects_ignores_pytest_cache(tmp_path, cache_path):
    original = tmp_path / "original"
    sandbox = tmp_path / "sandbox"

    original.mkdir()
    sandbox.mkdir()

    original_cache = original / cache_path
    sandbox_cache = sandbox / cache_path

    original_cache.mkdir(parents=True)
    sandbox_cache.mkdir(parents=True)

    (original_cache / "cache_file").write_text("original cache")
    (sandbox_cache / "cache_file").write_text("different cache")

    changes = PatchManager().compare_projects(
        str(original),
        str(sandbox),
    )

    assert changes == []


def test_normal_file_changes_are_still_detected(tmp_path):
    original = tmp_path / "original"
    sandbox = tmp_path / "sandbox"

    original.mkdir()
    sandbox.mkdir()

    (original / "app.py").write_text("print('old')")
    (sandbox / "app.py").write_text("print('new')")

    changes = PatchManager().compare_projects(
        str(original),
        str(sandbox),
    )

    assert len(changes) == 1
    assert changes[0]["path"] == "app.py"
    assert changes[0]["status"] == "modified"