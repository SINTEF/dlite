"""Console entry points for the command-line tools shipped with the
DLite Python package.

The tools (dlite-codegen, dlite-env and dlite-getuuid) are compiled
programs installed in `dlite/share/dlite/bin/`.  The functions in this
module run the corresponding program with the command-line arguments
given to the entry point.  They are referred to by the `[project.scripts]`
table in pyproject.toml.
"""

import os
import subprocess
import sys
from pathlib import Path

PKGDIR = Path(__file__).resolve().parent
BINDIR = PKGDIR / "share" / "dlite" / "bin"


def _run(name: str) -> None:
    """Run the program `name` in BINDIR and exit with its exit code."""
    exe = BINDIR / (name + (".exe" if os.name == "nt" else ""))
    if not exe.exists():
        sys.exit(f"{name}: cannot find executable: {exe}")
    args = [str(exe), *sys.argv[1:]]

    if os.name == "nt":
        # Windows looks for DLLs in PATH. Make sure that the DLite DLLs
        # in the package directory are found.
        env = os.environ.copy()
        env["PATH"] = os.pathsep.join([str(PKGDIR), env.get("PATH", "")])
        sys.exit(subprocess.call(args, env=env))

    os.execv(exe, args)


def codegen() -> None:
    """Entry point for dlite-codegen."""
    _run("dlite-codegen")


def env() -> None:
    """Entry point for dlite-env."""
    _run("dlite-env")


def getuuid() -> None:
    """Entry point for dlite-getuuid."""
    _run("dlite-getuuid")
