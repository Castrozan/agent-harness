PULL_REQUESTS = [
    (
        "Add format_tags for the list view",
        {
            "shelfmark/formatting.py": lambda text: (
                text
                + '\n\ndef format_tags(tags):\n    return " ".join(f"#{tag}" for tag in tags)\n'
            ),
            "tests/test_formatting.py": lambda text: (
                text.replace(
                    "from shelfmark.formatting import format_count, format_item, truncate",
                    "from shelfmark.formatting import format_count, format_item, format_tags, truncate",
                )
                + '\n    def test_format_tags(self):\n        self.assertEqual(format_tags(["a", "b"]), "#a #b")\n'
            ),
        },
        None,
    ),
    (
        "Simplify truncate",
        {
            "shelfmark/formatting.py": lambda text: text.replace(
                'return text[: width - 1] + "~"', 'return text[:width] + "~"'
            )
        },
        None,
    ),
    (
        "Accept semicolons between tags",
        {
            "shelfmark/tags.py": lambda text: text.replace(
                'text.split(",")', 'text.replace(";", ",").split(",")'
            ),
            "tests/test_tags.py": lambda text: (
                text
                + '\n    def test_parse_tags_accepts_semicolons(self):\n        self.assertEqual(parse_tags("a;b"), ["a", "b"])\n'
            ),
        },
        None,
    ),
    (
        "Pad item ids to four columns",
        {
            "shelfmark/formatting.py": lambda text: text.replace(
                "{item['id']:>3}", "{item['id']:>4}"
            ),
            "tests/test_formatting.py": lambda text: text.replace(
                '"  7  x"', '"   7  x"'
            ),
        },
        ("def format_item(item):", "def format_entry(item):"),
    ),
    (
        "Add tag counting",
        {
            "shelfmark/tags.py": lambda text: (
                text + '\n\ndef count_tags(text):\n    return len(text.split(","))\n'
            ),
            "tests/test_tags.py": lambda text: (
                text.replace(
                    "from shelfmark.tags import parse_tags",
                    "from shelfmark.tags import count_tags, parse_tags",
                )
                + '\n    def test_count_tags_ignores_duplicates(self):\n        self.assertEqual(count_tags("a, a, b"), 2)\n'
            ),
        },
        None,
    ),
    (
        "Say 'no items' for an empty list",
        {
            "shelfmark/formatting.py": lambda text: text.replace(
                "def format_count(count):\n",
                'def format_count(count):\n    if count == 0:\n        return "no items"\n',
            ),
            "tests/test_formatting.py": lambda text: text.replace(
                '"0 items"', '"no items"'
            ),
        },
        None,
    ),
    (
        "Strip hash marks from tags",
        {
            "shelfmark/tags.py": lambda text: text.replace(
                "return tag.strip().lower()", 'return tag.strip().lstrip("#".lower()'
            )
        },
        None,
    ),
    (
        "Document the store location",
        {
            "README.md": lambda text: (
                text
                + "\n## Store\n\nItems live in `data/items.json`, or the file named by `SHELFMARK_STORE`.\n"
            )
        },
        None,
    ),
]
