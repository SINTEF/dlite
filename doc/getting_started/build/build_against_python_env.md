Build against Python environment
================================
This is the most common case for a development installation on a Linux environment (including Ubuntu from WSL).

[VirtualEnvWrapper] is a set of convenient tools for working with virtual environments in Python.
Install it with

    pip install --user virtualenvwrapper
    export WORKON_HOME=$HOME/.envs  # Put this in your ~/.bash_profile

Using [VirtualEnvWrapper], you can set up a new virtual environment for compile DLite against Python 3.12, with

    mkvirtualenv -p /usr/bin/python3.12 dlite312

The `-p` option to [VirtualEnvWrapper] allows you to select Python interpreter you want to build against.

Install Python dependencies to the new virtual environment

    workon dlite312
    pip install -U pip
    pip install --group dev

Create a new build folder and build DLite against Python 3.12

    workon dlite312
    mkdir build-dlite312
    cd build-dlite312
    cmake -DCMAKE_INSTALL_PREFIX=$VIRTUAL_ENV -DPython3_FIND_VIRTUALENV=ONLY -DPYTHON_VERSION=3.12 ..
    cmake --build .
    cmake --install .

If the `-DPYTHON_VERSION=3.12` option to CMake is not sufficient to get CMake to compile against the correct libraries, you can make a copy of `cmake/build-python3.7.cmake` and configure CMake with

    cmake -C ../cmake/build-python3.7.cmake ..

By default, [virtualenv] does not set `LD_LIBRARY_PATH`.
This will result in errors when running, for example, `dlite-codegen`.
To address this, DLite patches the virtualenv activate script to set `LD_LIBRARY_PATH` when running `cmake --install .` (see [patch activate] for details).

To update `LD_LIBRARY_PATH` in your current shell, please do

    deactivate
    workon dlite312

before running the tests

    ctest


[virtualenv]: https://docs.python.org/3/library/venv.html
[VirtualEnvWrapper]: https://virtualenvwrapper.readthedocs.io/en/latest/
[patch activate]: https://sintef.github.io/dlite/getting_started/build/patch_activate.html
