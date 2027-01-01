import pytest

from sage.sandbox.manager import SandboxManager


@pytest.fixture
def project(tmp_path):
    source = tmp_path / "project"
    source.mkdir()
    return source


@pytest.fixture
def manager(tmp_path):
    return SandboxManager(str(tmp_path / "sandboxes"))


def test_excludes_pytest_cache(project, manager):
    cache = project / ".pytest_cache"
    cache.mkdir()
    (cache / "README.md").write_text("generated cache")

    workspace = manager.create_workspace(str(project), "test-cache")

    assert not (workspace / ".pytest_cache").exists()


def test_excludes_nested_pytest_cache(project, manager):
    nested = project / "tests" / ".pytest_cache"
    nested.mkdir(parents=True)
    (nested / "cache_file").write_text("generated cache")

    workspace = manager.create_workspace(str(project), "nested-cache")

    assert not (workspace / "tests" / ".pytest_cache").exists()


def test_copies_normal_project_files(project, manager):
    source_file = project / "main.py"
    source_file.write_text("print('hello')")

    workspace = manager.create_workspace(str(project), "normal-files")

    copied_file = workspace / "main.py"

    assert copied_file.exists()
    assert copied_file.read_text() == "print('hello')"


def test_excludes_sensitive_environment_files(project, manager):
    (project / ".env").write_text("SECRET=value")
    (project / ".env.local").write_text("SECRET=value")
    (project / ".env.example").write_text("EXAMPLE=value")

    workspace = manager.create_workspace(str(project), "env-files")

    assert not (workspace / ".env").exists()
    assert not (workspace / ".env.local").exists()
    assert (workspace / ".env.example").exists()


def test_rejects_sandbox_inside_source(project, tmp_path):
    sandbox_root = project / "sandboxes"
    manager = SandboxManager(str(sandbox_root))

    with pytest.raises(ValueError, match="cannot be inside"):
        manager.create_workspace(str(project))


def test_rejects_duplicate_workspace(project, manager):
    manager.create_workspace(str(project), "duplicate")

    with pytest.raises(FileExistsError):
        manager.create_workspace(str(project), "duplicate")


def test_cleanup_workspace(manager, project):
    workspace = manager.create_workspace(str(project), "cleanup")

    result = manager.cleanup_workspace(str(workspace))

    assert result == "Workspace deleted successfully."
    assert not workspace.exists()


def test_cannot_cleanup_sandbox_root(manager):
    with pytest.raises(PermissionError, match="sandbox root"):
        manager.cleanup_workspace(str(manager.sandbox_root))