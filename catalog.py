"""Migrate string values in a JSON locale catalog."""
import argparse
import json
from pathlib import Path
from typing import Literal

from akademtranslit import convert

Script = Literal["latin_1995", "latin_2026", "cyrillic"]
Source = Literal["auto", "latin_1995", "latin_2026", "cyrillic"]
SOURCES = ("auto", "latin_1995", "latin_2026", "cyrillic")
TARGETS = SOURCES[1:]


def pointer(path: str, segment: str) -> str:
    return f"{path}/{segment.replace('~', '~0').replace('/', '~1')}"


def migrate_catalog(data, source: Source, target: Script, exclude=()):
    """Return a new JSON value and the JSON Pointers of changed strings."""
    if not isinstance(data, (dict, list)):
        raise ValueError("Catalog must contain a JSON object or array")
    if any(path != "" and not path.startswith("/") for path in exclude):
        raise ValueError("Exclusions must be JSON Pointers starting with /")

    skipped = set(exclude)
    changed = []
    characters = 0
    visited = 0

    def visit(value, path: str, depth: int):
        nonlocal characters, visited
        visited += 1
        if depth > 40 or visited > 20_000:
            raise ValueError("Catalog exceeds 40 nesting levels or 20,000 entries")
        if path in skipped:
            return value
        if isinstance(value, dict):
            return {key: visit(item, pointer(path, key), depth + 1) for key, item in value.items()}
        if isinstance(value, list):
            return [visit(item, pointer(path, str(index)), depth + 1) for index, item in enumerate(value)]
        if not isinstance(value, str) or not value.strip():
            return value

        characters += len(value)
        if len(value) > 10_000 or characters > 250_000:
            raise ValueError("Catalog exceeds 10,000 characters per string or 250,000 total")
        result = value if source == target else convert(value, source=source, target=target)
        if result != value:
            changed.append(path)
        return result

    return visit(data, "", 0), changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source", choices=SOURCES, default="auto")
    parser.add_argument("--target", choices=TARGETS, default="latin_2026")
    parser.add_argument("--exclude", action="append", default=[], metavar="JSON_POINTER")
    args = parser.parse_args()

    try:
        with args.input.open("rb") as stream:
            raw = stream.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Input JSON must not exceed 2 MB")
        data = json.loads(raw.decode("utf-8-sig"))
        result, changed = migrate_catalog(data, args.source, args.target, args.exclude)
        output = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(output)
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f"Catalog migration failed: {error}\n")

    print(f"Changed strings: {len(changed)}")
    for path in changed:
        print(path)


if __name__ == "__main__":
    main()
