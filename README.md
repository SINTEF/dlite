<img src="https://raw.githubusercontent.com/SINTEF/dlite/master/docs/_static/logo.svg" align="right" />

[![PyPi](https://img.shields.io/pypi/v/dlite-python.svg)](https://pypi.org/project/dlite-python/)
[![CI tests](https://github.com/sintef/dlite/workflows/CI%20tests/badge.svg)](https://github.com/SINTEF/dlite/actions)
[![Documentation](https://img.shields.io/badge/documentation-informational?logo=githubpages)](https://sintef.github.io/dlite/index.html)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.7811078-blue.svg)](https://doi.org/10.5281/zenodo.7811078)

<!--
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.7811078.svg)](https://doi.org/10.5281/zenodo.7811078)
-->

> A lightweight data-centric framework for semantic interoperability


DLite
=====
DLite is a lightweight framework for describing scientific and
engineering data with simple, self-describing data models, and for moving
that data between files, databases, programming languages and ontologies
without losing its meaning.

<picture>
  <source media="(prefers-color-scheme: dark)"
          srcset="https://raw.githubusercontent.com/SINTEF/dlite/master/docs/figures/overview-dark.svg">
  <img alt="DLite overview" src="https://raw.githubusercontent.com/SINTEF/dlite/master/docs/figures/overview-light.svg">
</picture>

Main features:

- **Self-describing data models:** A data model, written in YAML or
  JSON, describes the dimensions and properties of your data with type,
  shape, unit and description.
  Data models are themselves instances, so they can be stored and shared
  like any other data.
- **Uniquely identified data:** Every instance has a UUID and refers to
  its data model by URI.
  Named dimensions keep the shapes of multi-dimensional properties
  consistent.
- **One API for many storages:** Load and save instances in JSON, YAML,
  BSON, CSV, HDF5, RDF, PostgreSQL, MongoDB, Redis, MinIO and more.
  Protocol plugins (file, http, sftp, zip) separate *where* data is
  stored from *how* it is serialised.
  See the lists of [storage plugins] and [protocol plugins].
- **Easy to extend:** Write your own storage, protocol or mapping
  plugins in Python.
  They also work from C through embedded Python.
- **Semantic interoperability:** Link data models and their properties
  to ontology concepts.
  Use collections and mappings to convert data between data models.
- **Multi-language:** A C core with Python and Fortran bindings.
  In Python, array properties are NumPy arrays, values can be accessed
  as [Pint] quantities, and pydantic models can be converted to DLite
  data models and instances.
  `dlite-codegen` generates C and Fortran code from your data models.
- **Provenance:** Transactions record how instances evolve over time.


Installation
------------
DLite is available on PyPI and can be installed with pip

```shell
pip install dlite-python[full]
```

The bracket `[full]` is optional, but ensures that you install all optional
dependencies together with DLite.
Without `[full]` you get a minimal DLite installation that only depends on
NumPy.
This would disable most storage plugins, except for the built-in
"json", "bson" and "rdf" (when compiled against Redland librdf).

Binary wheels are provided for Linux, Windows and macOS (Apple Silicon).
See the [installation instructions] for the supported platforms and for
how to build DLite from source.


Example
-------
A data model describes the dimensions and properties of your data.
Save the following data model of a person as `Person.yaml`:

```yaml
uri: http://onto-ns.com/meta/0.1/Person
description: A person.
dimensions:
  nskills: Number of skills.
properties:
  name:
    type: string
    description: Full name.
  age:
    type: float32
    unit: year
    description: Age of person.
  skills:
    type: string
    shape: [nskills]
    description: List of skills.
```

Load the data model, create an instance of it and save the instance to a
JSON file:

```python
import dlite

Person = dlite.Instance.from_location("yaml", "Person.yaml", options="mode=r")
holmes = Person(
    dimensions={"nskills": 4},
    properties={
        "name": "Sherlock Holmes",
        "age": 34,
        "skills": ["observing", "chemistry", "violin", "boxing"],
    },
)
holmes.save("json", "holmes.json", options="mode=w")
```

The [quickstart] continues this example.


Documentation
-------------
The documentation is available at https://sintef.github.io/dlite/.
Good starting points are:

- [What is DLite?]: The ideas behind DLite.
- [Quickstart][quickstart]: Get going in a few minutes.
- [Concepts]: Instances, data models, collections, plugins and mappings.
- [Storage plugins] and [protocol plugins]: Overview of the plugins that
  come with DLite, for the formats, databases and protocols they support.
- [Python API], [C API] and [Fortran API].
- [Development]: Build DLite from source and contribute to it.


License
-------
DLite is licensed under the [MIT license](LICENSE).  However, it
includes a few third party source files with other permissive licenses.
All of these should allow dynamic and static linking against open and
proprietary codes.  A full list of included licenses can be found in
[LICENSES.txt](src/utils/LICENSES.txt).


Acknowledgment
--------------
In addition to internal funding from SINTEF and NTNU this work has
been supported by several projects, including:

  - [AMPERE](https://www.sintef.no/en/projects/2015/ampere-aluminium-alloys-with-mechanical-properties-and-electrical-conductivity-at-elevated-temperatures/) (2015-2020) funded by Forskningsrådet and Norwegian industry partners.
  - FICAL (2015-2020) funded by Forskningsrådet and Norwegian industry partners.
  - [Rational alloy design (ALLDESIGN)](https://www.ntnu.edu/digital-transformation/alldesign) (2018-2022) NTNU internally funded project.
  - [SFI Manufacturing](https://www.sfimanufacturing.no/) (2015-2023) funded by Forskningsrådet and Norwegian industry partners.
  - [SFI PhysMet](https://www.ntnu.edu/physmet) (2020-2028) funded by Forskningsrådet and Norwegian industry partners.
  - [OntoTrans](https://cordis.europa.eu/project/id/862136) (2020-2024) that receives funding from the European Union’s Horizon 2020 Research and Innovation Programme, under Grant Agreement n. 862136.
  - [OpenModel](https://www.open-model.eu/) (2021-2025) that receives funding from the European Union’s Horizon 2020 Research and Innovation Programme, under Grant Agreement n. 953167.
  - [DOME 4.0](https://dome40.eu/) (2021-2025) that receives funding from the European Union’s Horizon 2020 Research and Innovation Programme, under Grant Agreement n. 953163.
  - [VIPCOAT](https://www.vipcoat.eu/) (2021-2025) that receives funding from the European Union’s Horizon 2020 Research and Innovation Programme, under Grant Agreement n. 952903.
  - MEDIATE (2022-2025) that receives funding from the RCN, Norway; FNR, Luxembourg; SMWK Germany via the M-era.net programme, project 9557.
  - [MatCHMaker](https://he-matchmaker.eu/) (2022-2026) that receives funding from the European Union’s Horizon Europe Research and Innovation Programme, under Grant Agreement n. 101091687.
  - [PINK](https://pink-project.eu/) (2024-2027) that receives funding from the European Union's Horizon Europe Research and Innovation Programme, under Grant Agreement n. 101137809.
  - [NEO4MAT](https://www.connect-nm.eu/project-neo4mat/) (2026-2028) is a part of the European partnership [CONNECT-NM](https://www.connect-nm.eu/) that receives funding from the European Union, under Grant Agreement n. 101165375.
  - [MaterialsCommons](https://pink-project.eu/) (2026-2031) that receives funding from the European Union's Horizon Europe Research and Innovation Programme, under Grant Agreement n. 101293545.
  - [CDIF4EOSC](https://cdif4eosc.eu/) (2026-2030) that receives funding from the European Union under Grant Agreement n. 101292473.

---

DLite is developed with the hope that it will be a delight to work with.

[installation instructions]: https://sintef.github.io/dlite/get-started/installation.html
[quickstart]: https://sintef.github.io/dlite/get-started/quickstart.html
[What is DLite?]: https://sintef.github.io/dlite/get-started/what-is-dlite.html
[Concepts]: https://sintef.github.io/dlite/concepts/index.html
[Storage plugins]: https://sintef.github.io/dlite/reference/storage-plugins.html
[protocol plugins]: https://sintef.github.io/dlite/reference/protocol-plugins.html
[Python API]: https://sintef.github.io/dlite/reference/python-api/index.html
[C API]: https://sintef.github.io/dlite/reference/c-api/index.html
[Fortran API]: https://sintef.github.io/dlite/reference/fortran-api.html
[Development]: https://sintef.github.io/dlite/development/index.html
[Pint]: https://pint.readthedocs.io/
