"""Console entry points for the command-line tools shipped with the
DLite Python package.

The tools (dlite-codegen, dlite-env and dlite-getuuid) are installed in
`dlite/share/dlite/bin/`.  The functions in this module run the
corresponding tool with the command-line arguments given to the entry
point.  They are referred to by the `[project.scripts]` table in
pyproject.toml.

In a wheel, the tools are shared libraries (see tools/CMakeLists.txt),
whose `main()` function is renamed to `dlite_<tool>_main()`.  They are
called within the running Python interpreter, which provides the Python
symbols that DLite uses.  This allows the same wheel to be used with all
supported Python versions.

If the tools instead are standalone executables (as in a DLite build
tree), the executable is run.
"""

import ctypes
import os
import subprocess
import sys
from pathlib import Path

PKGDIR = Path(__file__).resolve().parent
BINDIR = PKGDIR / "share" / "dlite" / "bin"

# File name suffixes of shared libraries on different platforms
LIBRARY_SUFFIXES = (".so", ".dylib", ".dll")


def _run_library(name: str, library: Path) -> int:
    """Call the main function of tool `name` in shared library `library`
    and return its exit code."""
    # Import dlite first, such that the libraries the tool depends on
    # are loaded and the DLL search path is set up on Windows
    import dlite  # noqa: F401  pylint: disable=import-outside-toplevel

    if os.name == "nt":
        os.add_dll_directory(str(PKGDIR))

    # Use PyDLL, which keeps the GIL while the tool runs, since the
    # tool may call the Python C API
    lib = ctypes.PyDLL(str(library))
    main = getattr(lib, name.replace("-", "_") + "_main")
    main.restype = ctypes.c_int
    main.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_char_p)]

    args = [name, *sys.argv[1:]]
    argv = (ctypes.c_char_p * (len(args) + 1))(
        *[os.fsencode(arg) for arg in args], None
    )

    # Flush Python output before the tool writes to the same streams
    sys.stdout.flush()
    sys.stderr.flush()
    return main(len(args), argv)


def _run_executable(exe: Path) -> int:
    """Run the executable `exe`.  Does not return on POSIX systems."""
    args = [str(exe), *sys.argv[1:]]
    if os.name == "nt":
        # Windows looks for DLLs in PATH. Make sure that the DLite DLLs
        # in the package directory are found.
        env = os.environ.copy()
        env["PATH"] = os.pathsep.join([str(PKGDIR), env.get("PATH", "")])
        return subprocess.call(args, env=env)
    os.execv(exe, args)
    return 1  # never reached


def _run(name: str) -> None:
    """Run the tool `name` in BINDIR and exit with its exit code."""
    for suffix in LIBRARY_SUFFIXES:
        library = BINDIR / (name + suffix)
        if library.exists():
            sys.exit(_run_library(name, library))

    exe = BINDIR / (name + (".exe" if os.name == "nt" else ""))
    if exe.exists():
        sys.exit(_run_executable(exe))

    sys.exit(f"{name}: cannot find the tool in {BINDIR}")


def codegen() -> None:
    """Entry point for dlite-codegen."""
    _run("dlite-codegen")


def env() -> None:
    """Entry point for dlite-env."""
    _run("dlite-env")


def getuuid() -> None:
    """Entry point for dlite-getuuid."""
    _run("dlite-getuuid")
