#!/bin/sh
# Build a local wheelhouse with NumPy for all Python versions in a
# manylinux or musllinux image.
#
# Usage: build_wheelhouse.sh PYPROJECT WHEELHOUSE
#
# cibuildwheel installs the build requirements in an isolated environment
# and tests the wheels in a fresh virtual environment.  Packages installed
# in the image are therefore not used.  However, pip will find wheels in
# the wheelhouse if the image sets
#
#     ENV PIP_FIND_LINKS=WHEELHOUSE PIP_PREFER_BINARY=1
#
# This is important on platforms where NumPy has no binary wheels on PyPI
# (e.g. i686), since NumPy would otherwise be compiled from source for
# every wheel built and tested.
#
# The NumPy requirement is taken from [build-system] in PYPROJECT, which
# also satisfies the runtime requirement of DLite.
set -eu

pyproject=$1
wheelhouse=$2
mkdir -p "$wheelhouse"

for py in /opt/python/cp3*; do
    # Skip free-threaded Python builds (e.g. cp313-cp313t)
    case "$py" in *t) continue;; esac

    python=$py/bin/python

    # Skip Python versions older than requires-python
    req=$($python - "$pyproject" <<'EOF' || true
import sys
if sys.version_info < (3, 11):
    sys.exit(1)
import re, tomllib
with open(sys.argv[1], "rb") as f:
    data = tomllib.load(f)
print(next(r for r in data["build-system"]["requires"]
           if re.match(r"numpy\b", r)))
EOF
)
    [ -n "$req" ] || continue

    echo
    echo "---------- $py: $req ------------"
    $python -m pip wheel --prefer-binary --no-deps -w "$wheelhouse" "$req"
done

ls -l "$wheelhouse"
