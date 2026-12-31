
import pytest

from sage.evaluation.quality_checker import QualityChecker


@pytest.fixture
def checker():
    return QualityChecker()


def test_valid_python_file(checker, tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text(
        "def add(a, b):\n    return a + b\n",
        encoding="utf-8",
    )

    result = checker.inspect_file(str(file_path))

    assert result["success"] is True
    assert result["issues"] == []


def test_detects_syntax_error(checker, tmp_path):
    file_path = tmp_path / "broken.py"
    file_path.write_text(
        "def add(a, b)\n    return a + b\n",
        encoding="utf-8",
    )

    result = checker.inspect_file(str(file_path))

    assert result["success"] is False
    assert any(
        issue["category"] == "syntax_error"
        for issue in result["issues"]
    )


def test_detects_bare_except(checker, tmp_path):
    file_path = tmp_path / "bare_except.py"
    file_path.write_text(
        "try:\n    pass\nexcept:\n    pass\n",
        encoding="utf-8",
    )

    result = checker.inspect_file(str(file_path))

    assert any(
        issue["category"] == "bare_except"
        for issue in result["issues"]
    )


@pytest.mark.parametrize("function_name", ["eval", "exec"])
def test_detects_dynamic_execution(
    checker,
    tmp_path,
    function_name,
):
    file_path = tmp_path / "dynamic.py"
    file_path.write_text(
        f"{function_name}('print(1)')\n",
        encoding="utf-8",
    )

    result = checker.inspect_file(str(file_path))

    assert any(
        issue["category"] == "dynamic_execution"
        for issue in result["issues"]
    )


def test_detects_todo_and_fixme(checker, tmp_path):
    file_path = tmp_path / "comments.py"
    file_path.write_text(
        "# TODO: finish this function\n"
        "# FIXME: handle the edge case\n",
        encoding="utf-8",
    )

    result = checker.inspect_file(str(file_path))

    categories = {
        issue["category"]
        for issue in result["issues"]
    }

    assert "todo" in categories
    assert "fixme" in categories


def test_rejects_non_python_file(checker, tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text("hello", encoding="utf-8")

    with pytest.raises(ValueError):
        checker.inspect_file(str(file_path))


def test_rejects_file_outside_project(checker, tmp_path):
    root = tmp_path / "project"
    root.mkdir()

    outside_file = tmp_path / "outside.py"
    outside_file.write_text("print('outside')", encoding="utf-8")

    with pytest.raises(PermissionError):
        checker.inspect_file(
            str(outside_file),
            project_root=str(root),
        )


def test_inspects_project(checker, tmp_path):
    source_dir = tmp_path / "src"
    source_dir.mkdir()

    (source_dir / "valid.py").write_text(
        "x = 10\n",
        encoding="utf-8",
    )

    (source_dir / "broken.py").write_text(
        "def broken(\n",
        encoding="utf-8",
    )

    result = checker.inspect_project(str(tmp_path))

    assert result["summary"]["files_checked"] == 2
    assert result["summary"]["files_failed"] == 1
    assert result["summary"]["errors"] == 1
    assert result["success"] is False


def test_ignores_excluded_directories(checker, tmp_path):
    excluded = tmp_path / "__pycache__"
    excluded.mkdir()

    (excluded / "ignored.py").write_text(
        "def broken(\n",
        encoding="utf-8",
    )

    result = checker.inspect_project(str(tmp_path))

    assert result["summary"]["files_checked"] == 0
    assert result["success"] is True


def test_rejects_invalid_max_file_size():
    with pytest.raises(ValueError):
        QualityChecker(max_file_size=0)
