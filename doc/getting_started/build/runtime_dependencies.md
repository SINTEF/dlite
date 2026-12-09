Installing runtime dependencies
===============================
If DLite has been compiled with Python, Fortran, librdf or HDF5 support, you will need the corresponding runtime libraries.
These are normally installed together with the corresponding development libraries.
But if you are distributing DLite, the corresponding runtime libraries will have to be installed separately.
On Ubuntu, they can be installed with

    sudo apt install python3 gfortran librdf libhdf5

On macOS, they can be installed with [Homebrew]

    brew install python gcc redland hdf5

When DLite is compiled with Python bindings, additional runtime features may be enabled by installing one of more of the following optional Python packages
- [tripper], used for property mappings
- [pint], used for units conversion in property mappings
- [pydantic], used for testing support for pydantic models
- [typing_extensions], needed by pydantic v2
- [rdflib], used by `pyrdf` storage plugin. 
- [PyYAML], used by `yaml` storage plugin
- [psycopg2], used by `postgresql` storage plugin
    Note that in some cases a GSSAPI error is raised when using psycopg2
    by pip installing psycopg2-binary.
    This is solved by installing from source as described in their documentation.
- [pandas], used by the `csv` storage plugin
- [requests], used by `http` storage plugin
- [jinja2], used by `template` storage plugin
- [pymongo], used by the `mongodb` storage plugin
- [redis], used by the `redis` storage plugin
- [minio], used by the `minio` storage plugin

All Python requirements are defined in `pyproject.toml` in the root of the
source directory.
If you install DLite with pip, the optional dependencies are installed
with the `[full]` extra (or `[mappings]` for just property mappings):

    pip install DLite-Python[full]

If you have built DLite from source with CMake, you only want to install
the dependencies.  Generate pip requirements files from `pyproject.toml`
and install from them:

    python tools/generate_requirements.py
    pip install -r requirements_full.txt

This writes `requirements.txt`, `requirements_mappings.txt`,
`requirements_full.txt`, `requirements_build.txt`, `requirements_dev.txt`,
`requirements_doc.txt` and `requirements_wheels.txt` to the current
directory.  Use `--outdir` to write them elsewhere.
With [uv], the extras can be installed directly from `pyproject.toml`:

    uv pip install -r pyproject.toml --extra full

The requirements for development and for building the documentation are
defined as [dependency groups] and can be installed directly with pip>=25.1:

    pip install --group dev
    pip install --group doc



[uv]: https://docs.astral.sh/uv/
[dependency groups]: https://packaging.python.org/en/latest/specifications/dependency-groups/
[Homebrew]: https://brew.sh/
[tripper]: https://pypi.org/project/tripper/
[pint]: https://pint.readthedocs.io/en/stable/
[pydantic]: https://docs.pydantic.dev/
[typing_extensions]: https://github.com/python/typing_extensions
[rdflib]: https://rdflib.readthedocs.io/
[PyYAML]: https://pypi.org/project/PyYAML/
[psycopg2]: https://pypi.org/project/psycopg2/
[pandas]: https://pandas.pydata.org/
[pymongo]: https://github.com/mongodb/mongo-python-driver
[mongomock]: https://github.com/mongomock/mongomock
[openpyxl]: https://openpyxl.readthedocs.io/
[requests]: https://requests.readthedocs.io/
[jinja2]: https://jinja.palletsprojects.com/
