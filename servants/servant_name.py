#!/usr/bin/env python3

from __future__ import annotations

import argparse
import sys

from catalog import select_servant_for_session


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shown", action="store_true")
    parser.add_argument("session_id", nargs="?", default="")
    asked = parser.parse_args()
    if not asked.session_id:
        return 1
    print(select_servant_for_session(asked.session_id, asked.shown)["name"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
