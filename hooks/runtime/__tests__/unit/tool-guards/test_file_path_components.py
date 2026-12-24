import pytest
from file_path_components import path_components


@pytest.mark.parametrize(
    ("path", "components"),
    [
        ("/a/b/c.md", ["a", "b", "c.md"]),
        ("a/b/c.md", ["a", "b", "c.md"]),
        ("//a//b//", ["a", "b"]),
        ("", []),
        ("CLAUDE.md", ["CLAUDE.md"]),
    ],
)
def test_a_path_splits_into_its_non_empty_components(path, components):
    assert path_components(path) == components
