Docker images used in CI
========================

The GitHub workflows use two kinds of Docker images, which are set up
in different ways:

| Image                                | Dockerfile template                   | Used by                                                        | Python packages in the image                                                |
|:-------------------------------------|:--------------------------------------|:---------------------------------------------------------------|:----------------------------------------------------------------------------|
| `ubuntu_x86_64`                      | `.github/docker/Dockerfile-ubuntu`    | CI tests (`ci_tests.yml`)                                      | One virtual environment per Python version, with all requirements installed |
| `manylinux_x86_64`, `manylinux_i686` | `.github/docker/Dockerfile-almalinux` | Wheel building with cibuildwheel (`reusable_build_wheels.yml`) | None, only a wheelhouse with NumPy wheels                                   |
| `musllinux_x86_64`, `musllinux_i686` | `.github/docker/Dockerfile-alpine`    | Wheel building with cibuildwheel (`reusable_build_wheels.yml`) | None, only a wheelhouse with NumPy wheels                                   |

The images are published as `ghcr.io/sintef/dlite/<image>:latest`.


The platforms table
-------------------

The images, the wheels, the native builds and the Python versions that
are built and tested in CI are given in a single table,
`.github/platforms.txt`:

```
# SYSTEM   TYPE   ARCH    OS             DIST       USE    PY_CI  PY_RELEASE      MACOS
manylinux  _2_28  x86_64  ubuntu-24.04   almalinux  wheel  11,15  11,12,13,14,15  -
...
ubuntu     -      x86_64  ubuntu-latest  ubuntu     test   11,15  -               -
```

The columns are described in the header of the file.  The workflows
read the table with `.github/scripts/platforms.py`, which generates:

| Command                       | Used by                     | Generates                                                         |
|:------------------------------|:----------------------------|:------------------------------------------------------------------|
| `platforms.py docker`         | `docker-publish.yml`        | One Docker image per row with a `DIST`                            |
| `platforms.py wheels`         | `reusable_build_wheels.yml` | One wheel per row with `USE=wheel`, tested with `PY_CI`           |
| `platforms.py wheels --release` | `reusable_build_wheels.yml` (from `cd_release.yml`) | As above, but tested with `PY_RELEASE` |
| `platforms.py py-minors`      | `ci_tests.yml`              | The `PY_CI` versions of the row with `USE=test`                   |
| `platforms.py native`         | `ci_tests_native.yml`       | One job per row with `USE=native` and Python version in `PY_CI`. These jobs build and test DLite with CMake directly on the runner, without Docker |

Run the script locally to see what the workflows will get, e.g.
`python .github/scripts/platforms.py wheels --release`.


How the images are built
------------------------

The images are built and published by the `docker-publish.yml`
workflow.  It runs:

- on pushes to master that change `.github/docker/`,
  `.github/platforms.txt`, `.github/scripts/platforms.py`,
  `pyproject.toml`, `tools/generate_requirements.py` or
  `docker-publish.yml`,
- on new release tags,
- weekly, to pick up updated base images and packages,
- when triggered manually.

The Dockerfiles in `.github/docker/` are templates.  The workflow
creates the actual Dockerfiles by replacing `{{ SYSTEM }}`, `{{ TYPE }}`,
`{{ ARCH }}` and `{{ PY_MINORS }}` with the values in the platforms
table.  `{{ TYPE }}` selects the manylinux/musllinux base image, e.g.
`quay.io/pypa/manylinux_2_28_x86_64`.

```{note}
The workflows always use the `latest` images, which are built from
master.  Changes to the images in a pull request are therefore only
used by CI after the pull request is merged and `docker-publish.yml`
has finished.
```


The CI test image (ubuntu)
--------------------------

The CI tests build DLite with CMake and run the full test suite, which
requires all optional Python packages.  Installing them in every CI run
would be slow, so they are installed in the image.

`Dockerfile-ubuntu` installs the Python versions given by `PY_CI` for
the `USE=test` row in the platforms table.  For each version, it
creates a virtual environment `/tmp/cp3<minor>-venv` with all
requirements installed (generated from `pyproject.toml` by
`tools/generate_requirements.py`).

`ci_tests.yml` runs one job for each Python version in `PY_CI` for the
`USE=test` row in the platforms table.  Each job starts the test
services (see `test-services/compose.yaml`) and runs
`.github/docker/build_and_test.sh` in the image, with the environment
variable `PY_MINORS` set to the minor Python version of the job.  The
script is taken from the checked-out repository, not from the image, so
changes to it are tested directly in the pull request.  For each Python
version in `PY_MINORS`, the script:

1. activates the virtual environment `/tmp/cp3<minor>-venv`,
2. builds and installs DLite with CMake and runs the tests with
   `ctest`, also with all behaviour changes disabled and enabled,
3. if it is the oldest Python version in the image, builds a wheel,
   installs it in a fresh virtual environment and tests it,
4. tests the same wheel with the other Python versions in the image.
   Since DLite is compiled against the [Python limited API], the wheel
   should work with all of them.

All three test runs are done even if one of them fails.  The output of
failed tests is printed in the log.  If the environment variable
`JUNIT_DIR` is set, a JUnit XML report is written to that directory for
each test run.  `ci_tests.yml` summarises them with
`.github/scripts/junit_summary.py` on the summary page of the workflow
run, with error annotations for the failed tests.  It also sets
`DLITE_REQUIRE_SERVICES=1`, such that tests using the test services fail
instead of being skipped if a service is not available.

If a Python version in `PY_MINORS` has no virtual environment in the
image, it is skipped with a warning.  The script fails if all versions
are skipped.

To add a Python version to the CI tests:

1. Add it to `PY_CI` for the `USE=test` row in `.github/platforms.txt`
   and merge to master.
2. `docker-publish.yml` then rebuilds the image with a virtual
   environment for the new version.  Until the new image is published,
   the CI tests skip the new version with a warning.


The wheel images (manylinux and musllinux)
------------------------------------------

The wheels are built with [cibuildwheel] in images based on the
official [manylinux] images.  These already contain all supported
Python versions in `/opt/python/`.

cibuildwheel installs the build requirements in an isolated build
environment, and tests each wheel in a fresh virtual environment.
Python packages installed in the image are therefore not used, so the
images only install the system libraries that DLite is built against
(e.g. Redland and libcurl).  Changing the Python versions to build or
test the wheels with (`PY_CI` and `PY_RELEASE` in the platforms table)
doesn't require new images.

The only Python packages that cibuildwheel needs are NumPy (for
building) and DLite's runtime requirements (for testing), which is
also NumPy.  NumPy has no binary wheels on PyPI for some platforms
(i686), so it would be compiled from source in every build and test
environment.  To avoid this, `.github/docker/build_wheelhouse.sh` builds
NumPy wheels for all Python versions in the image into `/wheelhouse`.
The images set

    PIP_FIND_LINKS=/wheelhouse
    PIP_PREFER_BINARY=1

cibuildwheel passes the environment of the container to the build and
test steps, so pip installs NumPy from the wheelhouse.  If more packages
are needed for building or testing the wheels, add them to the
wheelhouse instead of installing them in the image.


Running the images locally
--------------------------

To run the CI tests locally in the ubuntu image, start the test
services and run `build_and_test.sh` from the root of the DLite source
directory:

```shell
docker compose -f test-services/compose.yaml up -d --wait
docker run --rm --volume $PWD:/io --network=host \
    --env PY_MINORS="11 15" \
    ghcr.io/sintef/dlite/ubuntu_x86_64:latest \
    bash /io/.github/docker/build_and_test.sh
docker compose -f test-services/compose.yaml down
```

For an interactive shell in the image, run

```shell
docker run --rm -it --volume $PWD:/io --network=host \
    ghcr.io/sintef/dlite/ubuntu_x86_64:latest bash
```

and activate a virtual environment with
`source /tmp/cp311-venv/bin/activate`.

See [Debugging tests failing inside docker on GitHub] for how to run
cibuildwheel locally with the wheel images.

To build an image locally, create the Dockerfile from its template and
build it from the root of the DLite source directory, e.g.:

```shell
sed -e 's|{{ SYSTEM }}|ubuntu|' -e 's|{{ TYPE }}||' -e 's|{{ ARCH }}|x86_64|' \
    -e 's|{{ PY_MINORS }}|11 15|' \
    .github/docker/Dockerfile-ubuntu > /tmp/Dockerfile-ubuntu_x86_64
docker build -t dlite-ubuntu -f /tmp/Dockerfile-ubuntu_x86_64 .
```


[Python limited API]: python_limited_api.md
[cibuildwheel]: https://cibuildwheel.pypa.io/
[manylinux]: https://github.com/pypa/manylinux
[Debugging tests failing inside docker on GitHub]: tips_and_tricks.md#debugging-tests-failing-inside-docker-on-github
