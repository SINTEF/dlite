#!/usr/bin/env python3
"""Generate CI matrices from .github/platforms.txt.

Usage:

    platforms.py docker              # matrix for docker-publish.yml
    platforms.py wheels [--release]  # matrix for reusable_build_wheels.yml
    platforms.py py-minors           # Python versions for ci_tests.yml
    platforms.py test                # matrix for ci_tests.yml
    platforms.py native              # matrix for ci_tests_native.yml

The matrices are written as compact JSON, suitable for
`fromJson()` in a GitHub workflow.  `py-minors` writes a space-separated
list of minor Python versions.

Only the standard library is used, such that the script can be run with
the system Python on any GitHub runner.
"""

import argparse
import json
import sys
from pathlib import Path

DEFAULT_TABLE = Path(__file__).resolve().parent.parent / "platforms.txt"

COLUMNS = (
    "system",
    "type",
    "arch",
    "os",
    "dist",
    "use",
    "py_ci",
    "py_release",
    "macos",
)
USES = ("wheel", "test", "native")


def read_table(path):
    """Return the rows in the table at `path` as a list of dicts.

    Empty values ("-") are converted to None.
    """
    rows = []
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            values = line.split()
            if len(values) != len(COLUMNS):
                raise SystemExit(
                    f"{path}:{lineno}: expected {len(COLUMNS)} columns "
                    f"({' '.join(c.upper() for c in COLUMNS)}), "
                    f"got {len(values)}"
                )
            row = {
                k: (None if v == "-" else v) for k, v in zip(COLUMNS, values)
            }
            if row["use"] not in USES:
                raise SystemExit(
                    f"{path}:{lineno}: USE must be one of {USES}, "
                    f"got {row['use']!r}"
                )
            for key in "py_ci", "py_release":
                if row[key] and not all(
                    v.isdigit() for v in row[key].split(",")
                ):
                    raise SystemExit(
                        f"{path}:{lineno}: {key.upper()} must be a "
                        f"comma-separated list of integers, got {row[key]!r}"
                    )
            rows.append(row)
    return rows


def docker_matrix(rows):
    """Matrix for docker-publish.yml: one entry per Docker image."""
    return [
        {
            "system": r["system"],
            "type": r["type"] or "",
            "arch": r["arch"],
            "distribution": r["dist"],
            # Only the test images need Python versions (for creating
            # virtual environments)
            "py_minors": (
                r["py_ci"].replace(",", " ")
                if r["use"] == "test" and r["py_ci"]
                else ""
            ),
        }
        for r in rows
        if r["dist"]
    ]


def wheels_matrix(rows, release=False):
    """Matrix for reusable_build_wheels.yml: one entry per wheel."""
    matrix = []
    for r in rows:
        if r["use"] != "wheel":
            continue
        py_minors = r["py_release"] if release else r["py_ci"]
        if not py_minors:
            continue
        entry = {
            "os": r["os"],
            "system_type": [r["system"], r["type"] or ""],
            "arch": r["arch"],
            "py_minors": py_minors,
        }
        if r["macos"]:
            entry["deployment-target"] = r["macos"]
        matrix.append(entry)
    return matrix


def py_minors(rows):
    """Space-separated minor Python versions for the CI tests."""
    minors = []
    for r in rows:
        if r["use"] == "test" and r["py_ci"]:
            for minor in r["py_ci"].split(","):
                if minor not in minors:
                    minors.append(minor)
    return " ".join(minors)


def test_matrix(rows):
    """Matrix for ci_tests.yml with one job per minor Python version."""
    return [{"py-minor": minor} for minor in py_minors(rows).split()]


def native_matrix(rows):
    """Matrix for ci_tests_native.yml: one entry per runner and Python
    version.

    If PY_CI is empty, the Python provided by the system is used (e.g.
    MSYS2) and `python-version` is an empty string.
    """
    matrix = []
    for r in rows:
        if r["use"] != "native":
            continue
        minors = r["py_ci"].split(",") if r["py_ci"] else [None]
        for minor in minors:
            version = f"3.{minor}" if minor else ""
            matrix.append(
                {
                    "name": (
                        f"{r['os']}-py{version}"
                        if version
                        else f"{r['os']}-{r['system']}"
                    ),
                    "os": r["os"],
                    "system": r["system"],
                    "arch": r["arch"],
                    "subsystem": "mingw" if r["system"] == "mingw" else "none",
                    "python-version": version,
                }
            )
    return matrix


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "what",
        choices=["docker", "wheels", "py-minors", "test", "native"],
        help="What to generate.",
    )
    parser.add_argument(
        "--release",
        action="store_true",
        help="Use the Python versions for releases (PY_RELEASE).",
    )
    parser.add_argument(
        "--table",
        default=DEFAULT_TABLE,
        help="Path to the platforms table.  Default: %(default)s",
    )
    args = parser.parse_args(argv)

    rows = read_table(args.table)
    if args.what == "docker":
        result = json.dumps(docker_matrix(rows), separators=(",", ":"))
    elif args.what == "wheels":
        result = json.dumps(
            wheels_matrix(rows, release=args.release), separators=(",", ":")
        )
    elif args.what == "test":
        result = json.dumps(test_matrix(rows), separators=(",", ":"))
    elif args.what == "native":
        result = json.dumps(native_matrix(rows), separators=(",", ":"))
    else:
        result = py_minors(rows)

    if not result or result == "[]":
        raise SystemExit(f"Nothing to generate for {args.what!r}")
    print(result)


if __name__ == "__main__":
    sys.exit(main())
