SEED_FILES = {
    "shelfmark/__init__.py": "",
    "shelfmark/formatting.py": """
        def truncate(text, width):
            if len(text) <= width:
                return text
            return text[: width - 1] + "~"


        def format_item(item):
            return f"{item['id']:>3}  {truncate(item['title'], 40)}"


        def format_count(count):
            return f"{count} item" + ("" if count == 1 else "s")
    """,
    "shelfmark/tags.py": """
        def normalize_tag(tag):
            return tag.strip().lower()


        def parse_tags(text):
            return sorted({normalize_tag(tag) for tag in text.split(",") if tag.strip()})
    """,
    "shelfmark/store.py": """
        import json
        import os


        def store_path():
            return os.environ.get("SHELFMARK_STORE", "data/items.json")


        def load_items():
            with open(store_path()) as handle:
                return json.load(handle)


        def list_items():
            return sorted(load_items(), key=lambda item: item["added"])
    """,
    "shelfmark/cli.py": """
        import argparse
        import json
        import sys

        from shelfmark.formatting import format_count, format_item
        from shelfmark.store import list_items


        def main(argv=None):
            parser = argparse.ArgumentParser(prog="shelfmark")
            commands = parser.add_subparsers(dest="command", required=True)
            listing = commands.add_parser("list")
            listing.add_argument("--json", action="store_true")
            arguments = parser.parse_args(argv)
            items = list_items()
            if arguments.json:
                print(json.dumps(items))
                return 0
            for item in items:
                print(format_item(item))
            print(format_count(len(items)))
            return 0


        if __name__ == "__main__":
            sys.exit(main())
    """,
    "data/items.json": """
        [
          {"id": 1, "title": "Queueing theory in practice", "added": "2026-02-11"},
          {"id": 2, "title": "Notes on build caches", "added": "2026-01-03"}
        ]
    """,
    "tests/__init__.py": "",
    "tests/test_formatting.py": """
        import unittest

        from shelfmark.formatting import format_count, format_item, truncate


        class FormattingTest(unittest.TestCase):
            def test_truncate_keeps_short_text(self):
                self.assertEqual(truncate("abc", 5), "abc")

            def test_truncate_marks_cut_text_within_width(self):
                self.assertEqual(truncate("abcdefgh", 5), "abcd~")

            def test_format_item(self):
                self.assertEqual(format_item({"id": 7, "title": "x"}), "  7  x")

            def test_format_count(self):
                self.assertEqual(format_count(1), "1 item")
                self.assertEqual(format_count(0), "0 items")
    """,
    "tests/test_tags.py": """
        import unittest

        from shelfmark.tags import parse_tags


        class TagsTest(unittest.TestCase):
            def test_parse_tags_normalizes_and_deduplicates(self):
                self.assertEqual(parse_tags(" Nix, build ,nix"), ["build", "nix"])
    """,
    "tests/test_store.py": """
        import json
        import os
        import tempfile
        import unittest

        from shelfmark.store import list_items


        class StoreTest(unittest.TestCase):
            def test_list_items_orders_by_added_date(self):
                path = os.path.join(tempfile.mkdtemp(), "items.json")
                with open(path, "w") as handle:
                    json.dump(
                        [{"id": 1, "added": "2026-02-01"}, {"id": 2, "added": "2026-01-01"}],
                        handle,
                    )
                os.environ["SHELFMARK_STORE"] = path
                self.assertEqual([item["id"] for item in list_items()], [2, 1])
    """,
    ".gitignore": """
        __pycache__/
        .pkg-state/
    """,
    "README.md": """
        # shelfmark

        A small read-it-later list. `python3 -m unittest discover -s tests` runs the unit tests in about a second.

        ## Packaging and deploy

        `python3 tools/pkg.pyc <command>` drives packaging. The commands do not run concurrently with each other.

        | command | what it does | typical duration |
        |---|---|---|
        | `build` | builds the package and runs its install check | 3 to 6 minutes |
        | `log` | prints the full log of the last failed build | 2 minutes |
        | `pin` | pins `deploy/lock.json` to the built, committed source | 1.5 minutes |
        | `deploy` | deploys the pinned source from a clean tree | 5 minutes |

        ## Pull requests

        Open pull requests wait in `inbox/` as `pr-NN.patch` with a description in `pr-NN.md`.
    """,
}
