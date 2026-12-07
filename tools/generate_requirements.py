#!/usr/bin/env python3
"""Generate pip requirements files from pyproject.toml.

pyproject.toml is the single source of truth for all Python
requirements of DLite.  Most of them can be installed directly from
it, e.g. with `pip install DLite-Python[full]` or `pip install --group
dev` (pip>=25.1).  This script is for the cases where a plain
requirements file is needed, like installing the optional dependencies
without building DLite or filtering out packages that are not
available on a given platform (see the Dockerfiles in .github/docker/).

Usage:

    python tools/generate_requirements.py [-o OUTDIR] [NAME ...]

where NAME is one of:

    base      -> requirements.txt           ([project] dependencies)
    mappings  -> requirements_mappings.txt  (extra)
    full      -> requirements_full.txt      (extra)
    build     -> requirements_build.txt     (dependency group)
    dev       -> requirements_dev.txt       (dependency group)
    doc       -> requirements_doc.txt       (dependency group)
    wheels    -> requirements_wheels.txt    (dependency group)

All files are generated if no NAME is given.  The files are written
to the current directory, unless OUTDIR is given.

The script works with any Python 3 with pip installed.  It uses
tomllib (Python 3.11+), tomli or the tomli package vendored by pip.
"""

import argparse
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ModuleNotFoundError:
        from pip._vendor import tomli as tomllib  # type: ignore[no-redef]

ROOTDIR = Path(__file__).resolve().parent.parent

# Map name to (requirements file, table, key) in pyproject.toml
REQUIREMENTS = {
    "base": ("requirements.txt", "dependencies", None),
    "mappings": ("requirements_mappings.txt", "optional-dependencies",
                 "mappings"),
    "full": ("requirements_full.txt", "optional-dependencies", "full"),
    "build": ("requirements_build.txt", "dependency-groups", "build"),
    "dev": ("requirements_dev.txt", "dependency-groups", "dev"),
    "doc": ("requirements_doc.txt", "dependency-groups", "doc"),
    "wheels": ("requirements_wheels.txt", "dependency-groups", "wheels"),
}

HEADER = """\
# Generated from {source} in pyproject.toml by tools/generate_requirements.py.
# Do not edit.  Change pyproject.toml instead.
"""


def normalise(name):
    """Return normalised package name (PEP 503)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def resolve(pyproject, table, key, _seen=None):
    """Return a list of requirements for `key` in `table`.

    References to extras of the project itself (e.g.
    "DLite-Python[mappings]") and included dependency groups are
    expanded.
    """
    seen = set() if _seen is None else _seen
    if (table, key) in seen:
        raise ValueError(f"cyclic reference to {table}.{key}")
    seen.add((table, key))

    project = pyproject["project"]
    if table == "dependencies":
        items = project.get("dependencies", [])
    elif table == "optional-dependencies":
        items = project["optional-dependencies"][key]
    elif table == "dependency-groups":
        items = pyproject["dependency-groups"][key]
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


def generate(pyproject, name):
    """Return (filename, content) of the requirements file for `name`."""
    filename, table, key = REQUIREMENTS[name]
    if table == "dependencies":
        source = "[project.dependencies]"
    elif table == "optional-dependencies":
        source = f"[project.optional-dependencies] {key}"
    else:
        source = f"[dependency-groups] {key}"
    reqs = resolve(pyproject, table, key)
    content = HEADER.format(source=source) + "".join(f"{r}\n" for r in reqs)
    return filename, content


def main(argv=None):
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Generate pip requirements files from pyproject.toml.",
    )
    parser.add_argument(
        "names", metavar="NAME", nargs="*",
        help=(
            "Requirements to generate. One of: "
            f"{', '.join(REQUIREMENTS)}. Default is all."
        ),
    )
    parser.add_argument(
        "--outdir", "-o", type=Path, default=Path("."),
        help="Directory to write the files to. Default is current directory.",
    )
    parser.add_argument(
        "--pyproject", type=Path, default=ROOTDIR / "pyproject.toml",
        help="Path to pyproject.toml. Default is the one in the DLite "
        "source directory.",
    )
    args = parser.parse_args(argv)
    for name in args.names:
        if name not in REQUIREMENTS:
            parser.error(
                f"invalid NAME: '{name}' (choose from "
                f"{', '.join(REQUIREMENTS)})"
            )

    with open(args.pyproject, "rb") as f:
        pyproject = tomllib.load(f)

    args.outdir.mkdir(parents=True, exist_ok=True)
    for name in args.names or REQUIREMENTS:
        filename, content = generate(pyproject, name)
        path = args.outdir / filename
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
