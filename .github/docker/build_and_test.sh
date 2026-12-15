#!/bin/bash
# Help script for test_docker.sh

# Exit on errors and treat unbound variables as errors
set -eu

# Python minor versions to test.  Defaults to the newest Python for which
# the docker image has a virtual environment (/tmp/cp3<minor>-venv), so
# that this script doesn't need updating when the image's Python versions
# change.  Set PY_MINORS (e.g. "11 15") to test other or several versions.
if [ -z "${PY_MINORS:-}" ]; then
    PY_MINORS=$(ls -d /tmp/cp3*-venv 2>/dev/null \
                    | sed -nE 's|^/tmp/cp3([0-9]+)-venv$|\1|p' | sort -n | tail -1)
    if [ -z "$PY_MINORS" ]; then
        echo "No /tmp/cp3*-venv virtual environment found" >&2
        exit 1
    fi
fi


# Directory to write JUnit XML test reports to (one per test run), e.g.
# for summarising them with .github/scripts/junit_summary.py.  No reports
# are written if JUNIT_DIR is empty.
JUNIT_DIR=${JUNIT_DIR:-}
if [ -n "$JUNIT_DIR" ]; then
    mkdir -p "$JUNIT_DIR"
fi

# Set to 1 if any test run fails.  All test runs are done before
# exiting, such that all failures are reported.
failed=0

# Usage: run_ctest NAME [CTEST_ARGS...]
#
# Run ctest in parallel and print the output of failed tests.  NAME
# identifies the test run in the JUnit report.  Note that ctest only
# uses the last -E option, so combine several exclude patterns with "|".
run_ctest() {
    local name=$1
    shift
    local junit=()
    if [ -n "$JUNIT_DIR" ]; then
        junit=(--output-junit "$JUNIT_DIR/$name.xml")
    fi
    ctest -j --output-on-failure "${junit[@]}" "$@" || failed=1
}


# Oldest Python version with a virtual environment in the image.  The
# wheel is compiled against the Python limited API (abi3), so it is only
# built and tested with this version (see below).
oldest_minor=$(ls -d /tmp/cp3*-venv 2>/dev/null \
                   | sed -nE 's|^/tmp/cp3([0-9]+)-venv$|\1|p' | sort -n | head -1)


ntested=0
for minor in $PY_MINORS; do
    echo "======================================================="
    echo "===  Test for Python 3.$minor"
    echo "======================================================="

    python=python3.$minor
    tmpdir=/tmp/cp3${minor}
    venvdir=$tmpdir-venv
    builddir=$tmpdir-build

    # Skip Python versions without a virtual environment in the image.
    # The virtual environments are created in Dockerfile-ubuntu, so adding
    # a Python version requires that the image is rebuilt first.
    if [ ! -d $venvdir ]; then
        echo "WARNING: No virtual environment $venvdir in the image." >&2
        echo "WARNING: Skip testing with Python 3.$minor." >&2
        echo "::warning::Skip testing with Python 3.$minor, since the image has no $venvdir"
        continue
    fi
    ntested=$((ntested + 1))

    # Activate virtual environment
    source $venvdir/bin/activate

    # Build, install and test DLite
    mkdir -p $builddir
    cd $builddir

    echo
    echo "=== Python 3.$minor: configure ==="
    cmake -DCMAKE_INSTALL_PREFIX=$tmpdir /io

    echo
    echo "=== Python 3.$minor: build ==="
    cmake --build . -j
    cmake --install .

    echo
    echo "=== Python 3.$minor: Run all tests ==="
    run_ctest py3$minor-default

    echo
    echo "=== Python 3.$minor: Test with all behavior changes disabled ==="
    export DLITE_BEHAVIOR=OFF
    run_ctest py3$minor-behavior-off -E 'static-code-analysis'

    echo
    echo "=== Python 3.$minor: Test with all behavior changes enabled ==="
    export DLITE_BEHAVIOR=ON
    run_ctest py3$minor-behavior-on -E 'static-code-analysis|test_dataset2_load-py'
    unset DLITE_BEHAVIOR

    # The abi3 wheel built with the oldest Python version is the one that
    # is distributed, and it is tested with all other Python versions in
    # the image below.  Building the wheel with newer Python versions adds
    # little, so skip it for them.
    if [ "$minor" != "$oldest_minor" ]; then
        echo
        echo "=== Python 3.$minor: Skip building the wheel" \
             "(only built with Python 3.$oldest_minor) ==="
        deactivate
        continue
    fi

    echo
    echo "=== Python 3.$minor: Build, install and test Python wheel ==="
    # Build the wheel with the scikit-build-core backend (pyproject.toml)
    # and install it into a fresh virtual environment, such that the
    # installed package is tested independently of the build tree.
    wheelvenv=$tmpdir-wheel-venv
    $python -m pip wheel --no-deps -w $tmpdir/wheelhouse \
        -Cbuild-dir=$tmpdir/wheel-build /io
    $python -m venv --clear $wheelvenv
    $wheelvenv/bin/python -m pip install $tmpdir/wheelhouse/*.whl
    (cd /tmp && $wheelvenv/bin/python /io/bindings/python/tests/test_python_bindings.py)
    $wheelvenv/bin/dlite-getuuid
    deactivate

    # DLite is compiled against the Python limited API, so the wheel
    # (tagged cp311-abi3) should also work with all newer Python
    # versions in the image.
    # Note that /tmp/cp3*-venv also matches the wheel venvs created here.
    for other in $(ls -d /tmp/cp3*-venv | sed -nE 's|^/tmp/cp3([0-9]+)-venv$|\1|p'); do
        [ "$other" = "$minor" ] && continue
        # Skip Python versions older than requires-python in pyproject.toml
        [ "$other" -lt 11 ] && continue
        echo
        echo "=== Python 3.$minor: Test wheel with Python 3.$other ==="
        othervenv=/tmp/cp3${other}-wheel-venv
        python3.$other -m venv --clear $othervenv
        $othervenv/bin/python -m pip install $tmpdir/wheelhouse/*.whl
        (cd /tmp && $othervenv/bin/python /io/bindings/python/tests/test_python_bindings.py)
        $othervenv/bin/dlite-getuuid
    done

done

if [ $ntested -eq 0 ]; then
    echo "No virtual environment found for any of PY_MINORS=\"$PY_MINORS\"" >&2
    exit 1
fi

if [ $failed -ne 0 ]; then
    echo "Some tests failed.  See the test output above." >&2
    exit 1
fi
