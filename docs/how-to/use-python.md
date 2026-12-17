Python bindings
===============

The Python package `dlite` gives access to all of DLite from Python.
It is the most complete interface to DLite, and most of the examples in
this documentation use it.

This guide shows the most common tasks.  For a short introduction, see
the [quickstart], and for all classes and functions, see the
[Python API reference].


Content
-------
  1. [Installation](#installation)
  2. [Overview](#overview)
  3. [Data models](#data-models)
  4. [Working with instances](#working-with-instances)
  5. [Storages](#storages)
  6. [Collections](#collections)
  7. [Error handling](#error-handling)
  8. [Other Python modules](#other-python-modules)
  9. [Python plugins](#python-plugins)


Installation
------------
Install the bindings from PyPI:

```console
pip install dlite-python
```

The package includes the C library, so you don't need to install
anything else.  Some storage plugins need additional Python packages.
Install them all with

```console
pip install dlite-python[full]
```

See [installation] for the supported platforms and how to build DLite
from source.


Overview
--------
The bindings are made with [SWIG] on top of the C library, and add a
Pythonic layer on top of it.
The main classes are:

| Class               | Description                                          |
|:------------------- |:---------------------------------------------------- |
| `dlite.Instance`    | An instance of a data model                          |
| `dlite.Metadata`    | A data model.  A subclass of `Instance`              |
| `dlite.Storage`     | A connection to a storage, like a file or a database |
| `dlite.Collection`  | A set of instances and the relations between them    |

Property values are converted to native Python types or [NumPy]
arrays.


Data models
-----------
A data model is itself an instance, of the class `dlite.Metadata`.
If the directory with the data model is in the [search paths], you can
get it from its URI:

```python
>>> import dlite
>>> dlite.storage_path.append("entities")
>>> Person = dlite.get_instance("http://onto-ns.com/meta/0.1/Person")
>>> Person.uri
'http://onto-ns.com/meta/0.1/Person'

```

Here the directory `entities` contains the file `Person.yaml` from the
[quickstart].

Call `getprop()` to get the definition of a property:

```python
>>> Person.getprop("age")
Property('age', type='float32', unit='year', description='Age of person.')

```

You can also create a data model from Python, with
`dlite.datamodel.DataModel`:

```python
>>> from dlite.datamodel import DataModel
>>> datamodel = DataModel("http://onto-ns.com/meta/0.1/Pet")
>>> datamodel.description = "A pet."
>>> datamodel.add_property("name", "string", description="Name of the pet.")
>>> Pet = datamodel.get()
>>> isinstance(Pet, dlite.Metadata)
True

```

See [Representing a datamodel] for how to write data models.


Working with instances
----------------------
Create an instance by calling the data model.
Give the dimensions, and optionally the property values and an id:

```python
>>> ada = Person(
...     dimensions={"nskills": 2},
...     properties={"name": "Ada Lovelace", "skills": ["mathematics", "poetry"]},
...     id="ada",
... )
>>> ada.uri
'ada'

```

DLite derives the UUID of the instance from the id.
Access the properties as attributes or by name:

```python
>>> ada.name
'Ada Lovelace'
>>> ada["age"] = 36
>>> ada.age
36.0

```

Properties with a shape are NumPy arrays:

```python
>>> ada.skills
array(['mathematics', 'poetry'], dtype=object)
>>> ada.dimensions
{'nskills': 2}

```

The `q` attribute gives the values as quantities with units.
This requires [Pint]:

```python
>>> ada.q.age.to("month").m
432.0

```

Convert an instance to a dict and back with `asdict()` and
`Instance.from_dict()`, or to JSON with `asjson()`:

```python
>>> d = ada.asdict(single=True)
>>> d["properties"]["name"]
'Ada Lovelace'
>>> dlite.Instance.from_dict(d).name
'Ada Lovelace'

```


Storages
--------
Save and load instances with the `save()` and `from_location()`
methods:

```python
>>> ada.save("json", "ada.json", options="mode=w")
>>> inst = dlite.Instance.from_location("json", "ada.json", id="ada")
>>> inst.name
'Ada Lovelace'

```

To work with several instances in the same storage, open it with
`dlite.Storage`:

```python
>>> with dlite.Storage("json", "people.json", options="mode=w") as storage:
...     storage.save(ada)
>>> with dlite.Storage("json", "people.json", options="mode=r") as storage:
...     inst = storage.load(id="ada")
>>> inst.name
'Ada Lovelace'

```

See [Storage plugins] for more about storages, and the
[list of storage plugins] for the formats and databases that DLite
supports.


Collections
-----------
A collection keeps a set of instances under labels, and the relations
between them:

```python
>>> coll = dlite.Collection()
>>> coll.add("ada", ada)
>>> coll.get("ada").name
'Ada Lovelace'

```

See [Collections] for more.


Error handling
--------------
Errors in DLite are raised as Python exceptions.
All of them are subclasses of `dlite.DLiteError`:

```python
>>> try:
...     dlite.get_instance("http://onto-ns.com/meta/0.1/NoSuchModel")
... except dlite.DLiteMissingInstanceError as exc:
...     print("Not found:", exc)
Not found: no such instance: http://onto-ns.com/meta/0.1/NoSuchModel

```

The exceptions also subclass the corresponding built-in exception.
For example, `DLiteMissingInstanceError` is a `LookupError`.
See [Errors and exceptions] for all the error types.


Other Python modules
--------------------
The `dlite` package has submodules for more specialised tasks.
For example:

- `dlite.datamodel`: create data models from Python, as shown above.
- `dlite.factory`: make DLite-aware subclasses of existing Python classes.
- `dlite.mappings`: map between data models via ontological concepts.
- `dlite.rdf` and `dlite.dataset`: represent data models and instances
  in RDF.
- `dlite.utils`: utility functions, for example to create data models from
  [pydantic] models.

See the [Python API reference] for all modules.


Python plugins
--------------
You can extend DLite with storage, protocol and mapping plugins written
in Python.
They work from all the languages that DLite supports, since the C
library embeds a Python interpreter.
See [Write a storage plugin] and [Protocol plugins].


[quickstart]: ../get-started/quickstart.md
[installation]: ../get-started/installation.md
[Python API reference]: ../reference/python-api/index.md
[search paths]: search-paths.md
[Representing a datamodel]: define-a-datamodel.md
[Storage plugins]: use-storages.md
[list of storage plugins]: ../reference/storage-plugins.md
[Collections]: ../concepts/collections.md
[Errors and exceptions]: handle-errors.md
[Write a storage plugin]: write-storage-plugin.md
[Protocol plugins]: use-protocols.md
[SWIG]: https://www.swig.org/
[NumPy]: https://numpy.org/
[Pint]: https://pint.readthedocs.io/
[pydantic]: https://docs.pydantic.dev/
