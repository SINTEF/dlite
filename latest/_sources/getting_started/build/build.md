Build from source
=================
Please install the [build dependencies] you want to compile DLite against before compiling from source.

The source code can be cloned from GitHub

    git clone https://github.com/SINTEF/DLite.git


Please see the separate instructions if you want to [build with Visual Studio].


Supported platforms
-------------------
DLite is regularly built and tested on the following platforms:

| Platform | Compiler / toolchain      | Python | Fortran | Notes                         |
|----------|---------------------------|--------|---------|-------------------------------|
| Linux    | GCC                       | yes    | yes     | Main development platform     |
| macOS    | Apple Clang (+ gfortran)  | yes    | yes     | Tested on Apple Silicon       |
| Windows  | Visual Studio 2022 (MSVC) | yes    | no      | 64-bit only                   |
| Windows  | MinGW (MSYS2 UCRT64)      | yes    | no      | No binary wheels are provided |

### Notes for macOS
- Install the build dependencies with [Homebrew], as described in [build dependencies].
- DLite libraries and plugins are built with relative rpaths (`@loader_path`), so there is no need to set `DYLD_LIBRARY_PATH` when running DLite from the build or install directory.
- If CMake picks the wrong Python interpreter (e.g. the system Python instead of the one in your virtual environment), point it to the right one with
  `-DPython3_FIND_STRATEGY=LOCATION -DPython3_ROOT_DIR=$(python3 -c 'import sys; print(sys.exec_prefix)')`.

### Notes for MinGW
Use the MSYS2 UCRT64 environment and configure with the `-G "MinGW Makefiles"` generator.
Fortran bindings are not supported with MinGW.


Configuration
-------------
DLite uses [CMake] as build system and supports many platforms.
Create a build directory and configure CMake

    mkdir build
    cd build
    cmake [CONFIG_OPTIONS] ..

where `[CONFIG_OPTIONS]` are CMake configuration options.
Configuring CMake is normally done with the `-D` CMake option to specify [configuration variables].

For example, to build against Python 3.12 with HDF5 support, configure with

    cmake -DWITH_PYTHON=YES -DPYTHON_VERSION=3.12 -DWITH_HDF5=YES ..

Please refer to the [CMake documentation] for more options.


### Configure for Python environment
See [build against Python environment] for how to configure against a Python virtualenv.


Build & install
---------------
After configuring cmake, DLite can be built and installed with:

    cmake --build .
    cmake --install .


Building the Python package
---------------------------
The Python package (DLite-Python) is configured in `pyproject.toml` in the
root of the source directory and built with [scikit-build-core], which runs
CMake behind the scenes.
Hence, you don't need to configure CMake yourself.  If no CMake 3.18 or newer
is found, scikit-build-core installs CMake from PyPI in the isolated build
environment.  Any standards-compliant
Python build frontend can be used.  From the root of the source directory:

    pip install .                # build and install into the current environment
    pip wheel --no-deps -w dist .  # build a wheel
    python -m build              # build a source distribution and a wheel

or with [uv]:

    uv pip install .
    uv build

CMake options can be passed with the `-C` (`--config-settings`) option.
For example, to build with HDF5 support:

    pip install . -Ccmake.define.WITH_HDF5=YES

or with the `SKBUILD_CMAKE_DEFINE` environment variable (semicolon-separated).

By default, the CMake build directory is kept in `build-python/<wheel tag>/`,
which makes rebuilds faster.  See the [scikit-build-core configuration]
for more options.

Editable installs (`pip install -e .`) are supported, but since the Python
package is assembled by CMake, changes to the sources only take effect
after rerunning the install command (which rebuilds incrementally).
For day-to-day development of DLite itself, building with CMake and
running `ctest` as described above is usually more convenient.

### Python requirements
All Python requirements are defined in `pyproject.toml`:

- The runtime dependencies and the extras (`[mappings]` and `[full]`) under `[project]`.
- The development requirements as [dependency groups] (`build`, `dev`, `doc` and `wheels`).

Install the development requirements with `pip install --group dev`
(pip>=25.1) or `uv pip install --group dev`.
CMake is not included in the dependency groups.  Install it with the
system package manager, as described in [build dependencies].
If you need plain pip requirements files, e.g. for installing the optional
dependencies of a DLite built with CMake, generate them with

    python tools/generate_requirements.py

See [runtime dependencies] for details.


Testing
-------
To test DLite, install the [test dependencies] and run:

    ctest

If you have [valgrind] installed, you can run the tests with memory checking turned on:

    cmake --build . --target memcheck

For more info about checking and debugging memory issues, see [Memory debugging].


Build documentation
-------------------
In order to reduce build dependencies for the causal user, DLite does not build documentation by default.
Provide the `-DWITH_DOC=YES` option to `cmake` to build the documentation.

DLite uses [Sphinx] to generate documentation from Python source code.
Ensure the correct virtual environment is set up and install the requirements

    pip install --group doc

If you have [Doxygen] installed, the HTML documentation of the C API should be generated as a part of the build process.
It can be browsed by opening the following file in your browser:

    <build>/doc/html/index.html

where `<build>` is your build folder.

To only build the documentation, you can do:

    cd build
    cmake --build . --target doc

If you have LaTeX and `make` installed, you can also the latex documentation with

    cd build
    cmake --build . --target latex

which will produce the file

    <build>/doc/latex/refman.pdf


Quick start with Visual Studio Code and Docker
----------------------------------------------
Using [Visual Studio Code] (VS Code) it is possible to do development on the system defined in [Dockerfile](https://github.com/SINTEF/dlite/blob/master/Dockerfile).

1. Download and install [Visual Studio Code].
2. Install the extension **Remote Development**.
3. [Clone DLite](#build-from-source)
4. Open the DLite folder with VS Code.
5. Start VS Code, run the _Remote-Containers: Open Folder in Container..._ command from the Command Palette (F1) or quick actions Status bar item.
   This will build the container and restart VS Code in it.
   This may take some time the first time as the Docker image must be built.
   See [Quick start: Open an existing folder in a container][vs-container] for more information and instructions.
6. In the container terminal, perform the first build and tests with

   ```shell
   mkdir /workspace/build
   cd /workspace/build
   cmake ../DLite
   cmake --build .
   ctest
   ```


[git]: https://git-scm.com/
[CMake]: https://cmake.org/
[CMake variables]: https://cmake.org/cmake/help/latest/manual/cmake-variables.7.html
[CMake documentation]: https://cmake.org/cmake/help/latest/manual/cmake.1.html
[CTest]: https://cmake.org/cmake/help/latest/manual/ctest.1.html
[HDF5]: https://support.hdfgroup.org/HDF5/
[librdf]: https://librdf.org/
[Fortran]: https://en.wikipedia.org/wiki/Fortran
[Python]: https://www.python.org/
[NumPy]: https://pypi.org/project/numpy/
[SWIG]: https://www.swig.org/
[cppcheck]: http://cppcheck.sourceforge.net/
[Doxygen]: http://www.doxygen.org/
[Sphinx]: https://www.sphinx-doc.org/
[valgrind]: http://valgrind.org/
[Visual Studio Code]: https://code.visualstudio.com/
[vs-container]: https://code.visualstudio.com/docs/remote/containers#_quick-start-open-an-existing-folder-in-a-container
[VirtualEnvWrapper]: https://virtualenvwrapper.readthedocs.io/en/latest/
[tripper]: https://pypi.org/project/tripper/
[PyYAML]: https://pypi.org/project/PyYAML/
[psycopg2]: https://pypi.org/project/psycopg2/
[pymongo]: https://github.com/mongodb/mongo-python-driver
[mongomock]: https://github.com/mongomock/mongomock
[pandas]: https://pandas.pydata.org/
[build dependencies]: https://sintef.github.io/dlite/getting_started/build/build_dependencies.html
[test dependencies]: https://sintef.github.io/dlite/getting_started/build/build_dependencies.html#testing-optional
[runtime dependencies]: https://sintef.github.io/dlite/getting_started/build/runtime_dependencies.html
[configuration variables]: https://sintef.github.io/dlite/getting_started/build/cmake_variables.html
[build against Python environment]: https://sintef.github.io/dlite/getting_started/build/build_against_python_env.html
[build with Visual Studio]: https://sintef.github.io/dlite/getting_started/build/build_with_vs.html
[Memory debugging]: https://sintef.github.io/dlite/contributors_guide/tips_and_tricks.html#memory-debugging
[scikit-build-core]: https://scikit-build-core.readthedocs.io/
[scikit-build-core configuration]: https://scikit-build-core.readthedocs.io/en/latest/configuration/index.html
[uv]: https://docs.astral.sh/uv/
[dependency groups]: https://packaging.python.org/en/latest/specifications/dependency-groups/
[Homebrew]: https://brew.sh/
