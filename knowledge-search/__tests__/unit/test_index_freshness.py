import os

from index_freshness import fingerprint


def collections(root):
    return {"notes": {"path": str(root), "ignoredRelativePaths": ["HEARTBEAT.md"]}}


def test_the_fingerprint_follows_indexed_markdown_and_nothing_else(tmp_path):
    (tmp_path / "nested").mkdir()
    (tmp_path / ".hidden").mkdir()
    (tmp_path / "node_modules").mkdir()
    note = tmp_path / "nested" / "note.md"
    note.write_text("first")
    os.utime(note, ns=(1, 1))
    indexed = fingerprint(collections(tmp_path))

    (tmp_path / "HEARTBEAT.md").write_text("work state")
    (tmp_path / ".hidden" / "note.md").write_text("hidden")
    (tmp_path / "node_modules" / "note.md").write_text("vendored")
    (tmp_path / "nested" / "script.py").write_text("code")
    (tmp_path / "link.md").symlink_to(note)
    assert fingerprint(collections(tmp_path)) == indexed

    note.write_text("other")
    os.utime(note, ns=(2, 2))
    edited = fingerprint(collections(tmp_path))
    note.rename(tmp_path / "nested" / "renamed.md")
    renamed = fingerprint(collections(tmp_path))
    (tmp_path / "added.md").write_text("new")
    added = fingerprint(collections(tmp_path))
    (tmp_path / "added.md").unlink()
    removed = fingerprint(collections(tmp_path))

    assert len({indexed, edited, renamed, added}) == 4
    assert removed == renamed
