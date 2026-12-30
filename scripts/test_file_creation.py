
from sage.tools.filesystem import FilesystemTool


def test_create_and_read_file(tmp_path):

    # Prepare the parent directory before creating the file.
    (tmp_path / "data").mkdir()

    filesystem = FilesystemTool(str(tmp_path))

    result = filesystem.create_file(
        relative_path="data/test_sage.txt",
        content="Hello! SAGE created this file successfully."
    )

    assert result is not None

    content = filesystem.read_file("data/test_sage.txt")

    assert content == "Hello! SAGE created this file successfully."


def test_prevent_duplicate_file_creation(tmp_path):

    (tmp_path / "data").mkdir()

    filesystem = FilesystemTool(str(tmp_path))

    filesystem.create_file(
        relative_path="data/test_sage.txt",
        content="Original content"
    )

    try:
        filesystem.create_file(
            relative_path="data/test_sage.txt",
            content="New content"
        )
    except FileExistsError:
        pass
    else:
        raise AssertionError("Expected FileExistsError.")

    assert filesystem.read_file(
        "data/test_sage.txt"
    ) == "Original content"
