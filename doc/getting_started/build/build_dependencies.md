Installing build dependencies
=============================
The examples below show how to install the dependencies on Ubuntu (with `apt`) and on macOS (with [Homebrew]).
For Windows, see [build with Visual Studio].

For a basic build, at least the following is required:
- C compiler and standard C development libraries (Ubuntu: `sudo apt install build-essential`, macOS: `xcode-select --install`)
- [CMake] 3.18 or newer (Ubuntu: `sudo apt install cmake`, macOS: `brew install cmake`, Windows: included in Visual Studio or MSYS2 `pacboy -S cmake:p`)
- [git] (Ubuntu: `sudo apt install git`, macOS: included in the Xcode Command Line Tools)

For configuring [CMake], the `ccmake` tool is handy.  Install it with `sudo apt install cmake-curses-gui` on Ubuntu (on macOS it is included in the `cmake` formula).  Run it as `ccmake .` from the build directory.

```{note}
Install CMake with the system package manager and not with pip.
The `cmake` package on PyPI installs Python wrapper scripts (`cmake`, `ctest`, `ccmake`, ...) into the virtual environment.
These shadow the system CMake when the environment is active and may stop working, e.g. after the Python of the environment has been upgraded.
If you have installed it, remove it with `pip uninstall cmake`.

This does not apply when building the Python package with pip (see [build from source]).
If no suitable CMake is found, [scikit-build-core] temporarily installs CMake from PyPI in the isolated build environment.
```


Python bindings (optional)
--------------------------
For Python bindings, you need Python 3.11 or newer with development libraries, [SWIG] (4.2 or newer) and [NumPy] installed.
On Ubuntu 24.04 (which comes with Python 3.12), they can be installed with

    sudo apt install python3-dev python3-venv swig
    pip install numpy  # you might want to do this from a virtual environemnt

On macOS, use a Python from e.g. [python.org](https://www.python.org/downloads/macos/) or Homebrew and install SWIG with

    brew install swig
    pip install numpy  # you might want to do this from a virtual environemnt


Fortran bindings (optional)
---------------------------
For Fortran bindings, you need a Fortran 2018 compiler: gfortran 13 or
newer, or Intel ifx 2023 or newer.
On Ubuntu 24.04 and newer, gfortran can be installed with

    sudo apt install gfortran

On older Ubuntu versions, install a newer version explicitly, for example
`sudo apt install gfortran-13`, and select it with
`-DCMAKE_Fortran_COMPILER=gfortran-13`.

On macOS, gfortran is included in the `gcc` formula

    brew install gcc

Fortran bindings are currently not supported on Windows.


Redland librdf support (optional)
---------------------------------
Redland [librdf] is a set of C libraries providing support for RDF.
It is currently used by the rdf storage plugin.

    sudo apt install librdf-dev    # Ubuntu
    brew install redland           # macOS


HDF5 support (optional)
-----------------------
[HDF5] development development libraries are used by the hdf5 storage plugin.
On Ubuntu, they can be installed with

    sudo apt install libhdf5-dev

On macOS, they can be installed with

    brew install hdf5


Testing (optional)
------------------
DLite uses [cppcheck] for static code analysis and [valgrind] for memory checking.
On Ubuntu they can be installed with

    sudo apt install cppcheck valgrind

On macOS, cppcheck can be installed with `brew install cppcheck`.
Valgrind is not available for Apple Silicon. Use the address sanitizer (`-fsanitize=address`) of Apple Clang instead.


Debugging (optional)
--------------------
Use [gdb] for debugging errors in the C code.  On Ubuntu it can be installed with

    sudo apt install gdb

On macOS, use [lldb], which is included in the Xcode Command Line Tools.

See the [GDB Tutorial] for more information on how to use GDB.  Some DLite-specific tips can also be found in [Memory debugging].


Building documentation (optional)
---------------------------------
DLite uses [Sphinx] and [Doxygen] to generate documentation.
On Ubuntu they can be installed with

    sudo apt install doxygen
    pip install --group doc

On macOS, use `brew install doxygen` instead of `apt`.


[git]: https://git-scm.com/
[CMake]: https://cmake.org/
[scikit-build-core]: https://scikit-build-core.readthedocs.io/
[build from source]: https://sintef.github.io/dlite/getting_started/build/build.html
[NumPy]: https://pypi.org/project/numpy/
[SWIG]: https://www.swig.org/
[HDF5]: https://support.hdfgroup.org/HDF5/
[librdf]: https://librdf.org/
[cppcheck]: http://cppcheck.sourceforge.net/
[Doxygen]: http://www.doxygen.org/
[Sphinx]: https://www.sphinx-doc.org/
[valgrind]: http://valgrind.org/
[gdb]: https://sourceware.org/gdb/
[GDB Tutorial]: https://www.gdbtutorial.com/
[lldb]: https://lldb.llvm.org/
[Homebrew]: https://brew.sh/
[build with Visual Studio]: https://sintef.github.io/dlite/getting_started/build/build_with_vs.html
[Memory debugging]: https://sintef.github.io/dlite/contributors_guide/tips_and_tricks.html#memory-debugging
