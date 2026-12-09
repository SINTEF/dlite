<img src="https://raw.githubusercontent.com/SINTEF/dlite/master/doc/_static/logo.svg" align="right" />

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

![DLite overview](https://raw.githubusercontent.com/SINTEF/dlite/master/doc/_static/overview.svg)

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


Documentation
-------------
The official documentation for DLite can be found on https://sintef.github.io/dlite/.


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
For alternative installation methods, see the [installation instructions].

Binary wheels are provided for Linux, Windows and macOS (Apple Silicon).
On other platforms, DLite can be [built from source](https://sintef.github.io/dlite/getting_started/build/build.html).


Usage
-----
All data in DLite is represented by an instance, which is described by
a simple data model (aka Metadata).  An Instance is identified by a
unique UUID and has a set of named dimensions and properties.  The
dimensions are used to describe the shape of multi-dimensional
properties.

DLite Metadata are identified by a URI and have an (optional) human
readable description.  Each dimension is given a name and description
(optional) and each property is given a name, type, shape (optional),
unit (optional) and description (optional).  The shape of a property
refers to the named dimensions.  For example, a Metadata for a person
serialised in YAML may look like:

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

Assume that you have a file `Person.yaml` with this content.
In Python, you can load this Metadata with

```python
import dlite
Person = dlite.Instance.from_location("yaml", "Person.yaml", options="mode=r")
```

where the first argument is the "driver", i.e. the name of the storage
plugin to use for loading the Metadata.  The `options` argument is
optional.  By providing `"mode=r"` you specify that the storage is
opened in read-only mode.

You can verify that Person is a Metadata

```python
>>> isinstance(Person, dlite.Metadata)
True
```

We can create an instance of `Person` with

```python
holmes = Person(
    dimensions={"nskills": 4},
    properties={
      "name": "Sherlock Holmes",
      "skills": ["observing", "chemistry", "violin", "boxing"],
    }
)
```

The `dimensions` argument must be supplied when a Metadata is
instantiated.  It ensures that the shapes of all properties are
initialised consistently.  The `properties` argument is optional.
By specifying it, we initialise the properties to the provided values
(otherwise, they will be initialised to zero).

In this case we didn't initialise the age
```python
>>> holmes.age
0.0
>>> holmes.age = 34  # Assign the age
```

If you have [Pint] installed, you can also specify or access the age
as a quantity with unit
```python
>>> holmes.q.age = "34year"
>>> holmes.q.age
<Quantity(34, 'year')>
>>> holmes.q.age.to("century").m
0.34
```

We can view (a JSON representation of) the instance with

```python
>>> print(holmes)
{
  "8cbd4c09-734d-4532-b35a-1e0dd5c3e8b5":  {
    "meta": "http://onto-ns.com/meta/0.1/Person",
    "dimensions": {
      "nskills": 4
    },
    "properties": {
      "name": "Sherlock Holmes",
      "age": 34,
      "skills": ["observing", "chemistry", "violin", "boxing"]
    }
  }
}
```

The instance can also be stored using the `save()` method

```python
holmes.save("yaml", "holmes.yaml", "mode=w")
```

which will produce a YAML file with the following content

```yaml
8cbd4c09-734d-4532-b35a-1e0dd5c3e8b5:
  uuid: 8cbd4c09-734d-4532-b35a-1e0dd5c3e8b5
  meta: http://onto-ns.com/meta/0.1/Person
  dimensions:
    nskills: 4
  properties:
    name: Sherlock Holmes
    age: 34
    skills:
    - observing
    - chemistry
    - violin
    - boxing
```

This was just a brief example.
There is much more to DLite as will be revealed in the [documentation].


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

[installation instructions]: https://sintef.github.io/dlite/getting_started/installation.html
[documentation]: https://sintef.github.io/dlite/index.html
[UUID]: https://en.wikipedia.org/wiki/Universally_unique_identifier
[Pint]: https://pint.readthedocs.io/
