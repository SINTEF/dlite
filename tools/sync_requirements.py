#!/usr/bin/env python3
"""Generate the requirements_*.txt files from pyproject.toml.

pyproject.toml is the single source of truth for all Python
requirements of DLite.  The requirements files are generated from it,
since they are used by CI workflows, Dockerfiles and users installing
dependencies with `pip install -r`.

Usage:

    python tools/sync_requirements.py          # regenerate the files
    python tools/sync_requirements.py --check  # check that they are in sync

Requires Python 3.11 or newer (or the `tomli` package).
"""

import argparse
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    import tomli as tomllib  # type: ignore[no-redef]

ROOTDIR = Path(__file__).resolve().parent.parent

# Map requirements file to (table, name) in pyproject.toml
FILES = {
    "requirements.txt": ("dependencies", None),
    "requirements_mappings.txt": ("optional-dependencies", "mappings"),
    "requirements_full.txt": ("optional-dependencies", "full"),
    "requirements_dev.txt": ("dependency-groups", "dev"),
    "requirements_doc.txt": ("dependency-groups", "doc"),
    "requirements_wheels.txt": ("dependency-groups", "wheels"),
}

HEADER = """\
# This file is generated from pyproject.toml by tools/sync_requirements.py.
# Do not edit it by hand.  Edit pyproject.toml and rerun the script instead.
#
# {source}
"""


def normalise(name):
    """Return normalised package name (PEP 503)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def resolve(pyproject, table, name, _seen=None):
    """Return a list of requirements for `name` in `table`.

    References to extras of the project itself (e.g.
    "DLite-Python[mappings]") and included dependency groups are
    expanded.
    """
    seen = set() if _seen is None else _seen
    if (table, name) in seen:
        raise ValueError(f"cyclic reference to {table}.{name}")
    seen.add((table, name))

    project = pyproject["project"]
    if table == "dependencies":
        items = project.get("dependencies", [])
    elif table == "optional-dependencies":
        items = project["optional-dependencies"][name]
    elif table == "dependency-groups":
        items = pyproject["dependency-groups"][name]
    else:
        raise ValueError(f"unknown table: {table}")

    selfname = normalise(project["name"])
    reqs = []
    for item in items:
        if isinstance(item, dict):
            reqs.extend(
                resolve(pyproject, "dependency-groups",
                        item["include-group"], seen)
            )
            continue
        m = re.match(r"\s*([A-Za-z0-9._-]+)\s*\[([^\]]*)\]\s*$", item)
        if m and normalise(m.group(1)) == selfname:
            for extra in m.group(2).split(","):
                reqs.extend(
                    resolve(pyproject, "optional-dependencies",
                            extra.strip(), seen)
                )
            continue
        reqs.append(item)

    # Remove duplicates, but keep the order
    return list(dict.fromkeys(reqs))


def generate(pyproject):
    """Return a dict mapping requirements file names to their content."""
    contents = {}
    for filename, (table, name) in FILES.items():
        source = f"[project.{table}]" if table == "dependencies" else (
            f"[project.{table}] {name}" if table == "optional-dependencies"
            else f"[{table}] {name}"
        )
        reqs = resolve(pyproject, table, name)
        contents[filename] = (
            HEADER.format(source=f"Generated from: {source}")
            + "".join(f"{req}\n" for req in reqs)
        )
    return contents


def main(argv=None):
    """Main function."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--check", action="store_true",
        help="Only check that the requirements files are up to date.",
    )
    args = parser.parse_args(argv)

    with open(ROOTDIR / "pyproject.toml", "rb") as f:
        pyproject = tomllib.load(f)

    outdated = []
    for filename, content in generate(pyproject).items():
        path = ROOTDIR / filename
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        outdated.append(filename)
        if not args.check:
            path.write_text(content, encoding="utf-8", newline="\n")
            print(f"Updated {filename}")

    if args.check and outdated:
        print(
            "The following requirements files are not in sync with "
            f"pyproject.toml: {', '.join(outdated)}\n"
            "Run `python tools/sync_requirements.py` to update them.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
