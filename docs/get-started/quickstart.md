# Quickstart

This page shows the basic use of DLite from Python in a few minutes: you
define a data model, create an instance of it, and save and load the
instance.  It assumes that you have [installed](installation.md) DLite.


## Define a data model

All data in DLite is represented by {term}`instances <instance>`, which
are described by {term}`data models <data model>`.  A data model is
identified by a URI.  It has named dimensions and properties.  Each
property has a type and, optionally, a shape, unit and description.  The
shape of a property refers to the dimensions.

Save the following data model of a person to a file `Person.yaml`:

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

Load it with the `yaml` {term}`storage plugin`:

```python
>>> import dlite
>>> Person = dlite.Instance.from_location("yaml", "Person.yaml", options="mode=r")
>>> isinstance(Person, dlite.Metadata)
True

```

The first argument is the name of the storage plugin.  The option
`mode=r` opens the file in read-only mode.

You don't have to load the data model explicitly.  If the directory with
`Person.yaml` is in the [search path](../how-to/search-paths.md), DLite
finds the data model from its URI.


## Create an instance

Create an instance of `Person`.  The dimensions must be given, since
they determine the shapes of the properties:

```python
>>> holmes = Person(
...     dimensions={"nskills": 4},
...     properties={
...         "name": "Sherlock Holmes",
...         "skills": ["observing", "chemistry", "violin", "boxing"],
...     },
... )

```

The properties that you don't give are initialised to zero:

```python
>>> holmes.age
0.0
>>> holmes.age = 34

```

With [Pint] installed, you can also access the values as quantities with
units:

```python
>>> holmes.q.age.to("century").m
0.34

```

Each instance has a {term}`UUID`, and knows its data model:

```python
>>> holmes.meta.uri
'http://onto-ns.com/meta/0.1/Person'

```


## Save and load the instance

Save the instance with any storage plugin, for example as JSON:

```python
>>> holmes.save("json", "holmes.json", options="mode=w")

```

and load it again by its UUID:

```python
>>> inst = dlite.Instance.from_location("json", "holmes.json", id=holmes.uuid)
>>> inst.name
'Sherlock Holmes'

```

See the [list of storage plugins](../reference/storage-plugins.md) for
the other formats and databases that DLite supports.


## Next steps

- [](tutorial-datamodel.md): Learn more about how to write data models.
- [](../concepts/instances-and-metadata.md): Understand how DLite
  represents data.
- [](../how-to/use-storages.md): Learn more about storages.
- [](../how-to/use-python.md): More about using DLite from Python.
- [Python API](../reference/python-api/index.md): The full Python API.


[Pint]: https://pint.readthedocs.io/
