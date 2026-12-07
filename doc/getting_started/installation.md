Installing DLite
================
DLite is written C, but can be compiled with or without bindings to [Python] and [Fortran] and with or without support for [HDF5] and [librdf] storages.
A set of additional optional storages are available if compiled with Python support.
For a complete list, see [runtime dependencies].


Installing with pip
-------------------
If you are using Python, the easiest way to install DLite is with pip:

```shell
pip install DLite-Python[full]
```

The bracket `[full]` is optional, but ensures that you install DLite
together with all optional dependencies needed for additional features
and storage plugins. (see also [runtime dependencies]).

DLite works with any standards-compliant Python package installer.
For example, with [uv]:

```shell
uv pip install DLite-Python[full]
```


### Extra requirements
The complete list of extra requirements is as follows:

- [mappings]: Extra requirements needed for property mappings.
- [full]: All extra runtime requirements, needed by the various storage plugins or features like property mappings.


### Supported binary releases
DLite uses [cibuildwheel] for providing binary releases for Linux,
Windows and macOS on various platforms.  DLite is compiled against the
[Python stable ABI], so there is a single wheel for each platform that
can be used with all Python versions from 3.11 and newer.
The provided wheels and the Python versions they are tested with are
shown in the following table.

| Platform         | Arch   | Tested Python versions |
|------------------|--------|------------------------|
| [manylinux_2_28] | x86_64 | 3.11 - 3.15            |
| [manylinux_2_28] | i686   | 3.11 - 3.15            |
| [musllinux_1_2]  | x86_64 | 3.11, 3.15             |
| [musllinux_1_2]  | i686   | 3.11                   |
| windows          | x86_64 | 3.11 - 3.15            |
| macos-14         | arm64  | 3.11 - 3.15            |

DLite requires Python 3.11 or newer.

The macOS wheels are built for Apple Silicon (arm64) and require macOS 11.0 or newer.
On other platforms (e.g. Intel Macs or 32-bit Windows), DLite must be [built from source].


Installing from source
----------------------
On platforms without a binary release, pip (or uv) will build DLite
from source.  This requires a C compiler and the [build dependencies].
To build and install the latest development version directly from GitHub:

```shell
pip install "DLite-Python[full] @ git+https://github.com/SINTEF/dlite.git"
```

or from a local clone of the repository:

```shell
pip install .[full]
```

See [build the Python package] for more details.


Development installation
------------------------
If you to contribute or develop DLite, you should [build from source].

The Python requirements for development are defined as [dependency groups]
in `pyproject.toml`.  They can be installed with

```shell
pip install --group dev   # requires pip>=25.1
```

or with uv

```shell
uv pip install --group dev
```

Use the `doc` group to install the additional Python packages needed for
building the documentation.
If you need plain pip requirements files, they can be generated from
`pyproject.toml` with `python tools/generate_requirements.py`, see
[runtime dependencies].


[Python]: https://www.python.org/
[Fortran]: https://en.wikipedia.org/wiki/Fortran
[HDF5]: https://support.hdfgroup.org/HDF5/
[librdf]: https://librdf.org/
[runtime dependencies]: https://sintef.github.io/dlite/getting_started/build/runtime_dependencies.html
[build from source]: https://sintef.github.io/dlite/getting_started/build/build.html
[build dependencies]: https://sintef.github.io/dlite/getting_started/build/build_dependencies.html
[build the Python package]: https://sintef.github.io/dlite/getting_started/build/build.html#building-the-python-package
[dependency groups]: https://packaging.python.org/en/latest/specifications/dependency-groups/
[uv]: https://docs.astral.sh/uv/
[built from source]: https://sintef.github.io/dlite/getting_started/build/build.html
[cibuildwheel]: https://github.com/pypa/cibuildwheel
[manylinux_2_28]: https://github.com/pypa/manylinux?tab=readme-ov-file#manylinux_2_28-almalinux-8-based
[Python stable ABI]: https://docs.python.org/3/c-api/stable.html
[musllinux_1_2]: https://peps.python.org/pep-0656/
