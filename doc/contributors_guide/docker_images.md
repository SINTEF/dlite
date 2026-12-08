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


How the images are built
------------------------

The images are built and published by the `docker-publish.yml`
workflow.  It runs:

- on pushes to master that change `.github/docker/`, `pyproject.toml`,
  `tools/generate_requirements.py` or `docker-publish.yml`,
- on new release tags,
- weekly, to pick up updated base images and packages,
- when triggered manually.

The Dockerfiles in `.github/docker/` are templates.  The workflow
creates the actual Dockerfiles by replacing `{{ SYSTEM }}`, `{{ ARCH }}`
and `{{ PY_MINORS }}` with the values in its matrix.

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

`Dockerfile-ubuntu` installs the Python versions given by `py_minors`
for the ubuntu image in `docker-publish.yml`.  For each version, it
creates a virtual environment `/tmp/cp3<minor>-venv` with all
requirements installed (generated from `pyproject.toml` by
`tools/generate_requirements.py`).

`ci_tests.yml` starts the test services (see `test-services/compose.yaml`)
and runs `.github/docker/build_and_test.sh` in the image.  The script is
taken from the checked-out repository, not from the image, so changes to
it are tested directly in the pull request.  For each Python version in
the `PY_MINORS` environment variable (set in `ci_tests.yml`), the script:

1. activates the virtual environment `/tmp/cp3<minor>-venv`,
2. builds and installs DLite with CMake and runs the tests with
   `ctest`, also with all behaviour changes disabled and enabled,
3. builds a wheel, installs it in a fresh virtual environment and tests
   it,
4. tests the same wheel with the other Python versions in the image.
   Since DLite is compiled against the [Python limited API], the wheel
   should work with all of them.

If a Python version in `PY_MINORS` has no virtual environment in the
image, it is skipped with a warning.  The script fails if all versions
are skipped.

To add a Python version to the CI tests:

1. Add it to `py_minors` for the ubuntu image in `docker-publish.yml`
   and merge to master.
2. Wait for `docker-publish.yml` to publish the new image.
3. Add it to `PY_MINORS` in `ci_tests.yml`.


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
test the wheels with (the `py_minors` matrix entries in
`ci_build_wheels.yml` and `cd_release.yml`) doesn't require new images.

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
sed -e 's|{{ SYSTEM }}|ubuntu|' -e 's|{{ ARCH }}|x86_64|' \
    -e 's|{{ PY_MINORS }}|11 15|' \
    .github/docker/Dockerfile-ubuntu > /tmp/Dockerfile-ubuntu_x86_64
docker build -t dlite-ubuntu -f /tmp/Dockerfile-ubuntu_x86_64 .
```

```{note}
The `.github/docker/run` script, `.github/docker/IMAGES.txt` and
`.github/docker/Dockerfile-centos` are outdated and not used by any
workflow.
```


[Python limited API]: python_limited_api.md
[cibuildwheel]: https://cibuildwheel.pypa.io/
[manylinux]: https://github.com/pypa/manylinux
[Debugging tests failing inside docker on GitHub]: tips_and_tricks.md#debugging-tests-failing-inside-docker-on-github
