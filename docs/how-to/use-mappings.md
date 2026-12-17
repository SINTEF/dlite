Mapping plugins
===============

Content
-------
  1. [Introduction](#introduction)
  2. [Using mapping plugins](#using-mapping-plugins)
  3. [Writing a mapping plugin in Python](#writing-a-mapping-plugin-in-python)
  4. [Writing a mapping plugin in C](#writing-a-mapping-plugin-in-c)
  5. [Troubleshooting](#troubleshooting)


Introduction
------------
A mapping plugin converts instances of one or more data models into an
instance of another data model.  DLite calls the plugins for you when
you ask for an instance of a data model that you don't have.  If no
single plugin does the conversion, DLite combines several of them.

Mapping plugins implement the *instance mappings* described in
[](../concepts/mappings.md).  To map individual properties via an
ontology instead, see the property mappings on the same page.

The [plugin reference](../reference/mapping-plugins.md) describes the
plugin interface and how DLite selects mappings in detail.

The examples on this page use the `Person` data model from the
[quickstart], and the two data models `SimplePerson` and `Name`:

```yaml
uri: http://onto-ns.com/meta/0.1/SimplePerson
description: A person, without skills.
properties:
  name:
    type: string
    description: Full name.
  age:
    type: float32
    unit: year
    description: Age of person.
```

```yaml
uri: http://onto-ns.com/meta/0.1/Name
description: Just a name.
properties:
  name:
    type: string
    description: Full name.
```


Using mapping plugins
---------------------
First, make the data models and the mapping plugins available, by
adding their directories to the [search paths]:

```python
>>> import dlite
>>> dlite.storage_path.append("entities/*.yaml")
>>> dlite.python_mapping_plugin_path.append("mappings")

```

Here `entities` holds the data models above, and `mappings` holds the
plugin `person_mappings.py` from the [next section](#writing-a-mapping-plugin-in-python).

Create a `Person`, and map it to a `SimplePerson` with `dlite.mapping()`.
It takes the URI of the output data model and a list of input instances:

```python
>>> Person = dlite.get_instance("http://onto-ns.com/meta/0.1/Person")
>>> ada = Person(
...     dimensions={"nskills": 1},
...     properties={"name": "Ada Lovelace", "age": 36, "skills": ["mathematics"]},
... )
>>> simple = dlite.mapping("http://onto-ns.com/meta/0.1/SimplePerson", [ada])
>>> simple.meta.uri
'http://onto-ns.com/meta/0.1/SimplePerson'
>>> simple.name
'Ada Lovelace'

```

There is no plugin that maps a `Person` directly to a `Name`.  But DLite
finds that it can map `Person` to `SimplePerson`, and then
`SimplePerson` to `Name`:

```python
>>> name = dlite.mapping("http://onto-ns.com/meta/0.1/Name", [ada])
>>> name.name
'Ada Lovelace'

```

If there are several ways to do a mapping, DLite selects the one with
the lowest total *cost*.  Each plugin has a cost.  Returning an input
instance that already has the requested data model costs nothing.

You can also get mapped instances from a [collection], by giving the
URI of the data model as the second argument to `get()`:

```python
>>> coll = dlite.Collection()
>>> coll.add("ada", ada)
>>> coll.get("ada", "http://onto-ns.com/meta/0.1/SimplePerson").age
36.0

```

If no plugins can do the mapping, `dlite.mapping()` raises a
`dlite.DLiteError`.

In C, call `dlite_mapping()` or `dlite_collection_get_new()`.  See the C
API for [mappings] and [collections].


Writing a mapping plugin in Python
----------------------------------
A Python mapping plugin is a module with one or more subclasses of
`dlite.DLiteMappingBase`.  Each subclass is a plugin, and has these
class attributes:

| Attribute    | Type            | Description                                       |
|:------------ |:--------------- |:------------------------------------------------- |
| `name`       | str             | Name of the plugin.  Must be unique               |
| `input_uris` | list of str     | URIs of the data models of the input instances    |
| `output_uri` | str             | URI of the data model of the output instance      |
| `cost`       | int             | Cost of the mapping.  Use 25 if you have no reason to prefer or avoid it |

It also has a `map()` method, which gets a list of the input instances,
in the same order as `input_uris`, and returns a new instance of
`output_uri`.

The plugins used in the previous section are in the file
`mappings/person_mappings.py`:

```python
import dlite


class Person2SimplePerson(dlite.DLiteMappingBase):
    """Maps a Person to a SimplePerson by dropping the skills."""

    name = "Person2SimplePerson"
    input_uris = ["http://onto-ns.com/meta/0.1/Person"]
    output_uri = "http://onto-ns.com/meta/0.1/SimplePerson"
    cost = 25

    def map(self, instances):
        person = instances[0]
        simple = dlite.Instance.from_metaid(self.output_uri, [])
        simple.name = person.name
        simple.age = person.age
        return simple


class SimplePerson2Name(dlite.DLiteMappingBase):
    """Maps a SimplePerson to a Name."""

    name = "SimplePerson2Name"
    input_uris = ["http://onto-ns.com/meta/0.1/SimplePerson"]
    output_uri = "http://onto-ns.com/meta/0.1/Name"
    cost = 25

    def map(self, instances):
        name = dlite.Instance.from_metaid(self.output_uri, [])
        name.name = instances[0].name
        return name
```

`Instance.from_metaid()` creates an instance of the output data model.
Its second argument is the dimensions, which is empty here since the
output data models have no dimensions.

:::{attention}
Refer to the base class by its qualified name, `dlite.DLiteMappingBase`.
DLite loads each plugin in its own scope, so names imported with
`from dlite import ...` in another module are not available.
:::

DLite looks for Python mapping plugins in the directories in
`dlite.python_mapping_plugin_path`.  You can also set them with the
environment variable `DLITE_PYTHON_MAPPING_PLUGIN_DIRS`, or install
them with a Python package via an entry point.  See [search paths].

DLite loads the plugins the first time a mapping is needed.  If you
change a plugin, unload it to make DLite load it again:

```python
dlite.mapping_plugin_unload("Person2SimplePerson")  # unload one plugin
dlite.mapping_plugin_unload()                       # unload all plugins
```

A larger example is [examples/dehydrogenation], where `Molecule`
instances from a simple workflow are mapped to `Substance` instances to
compute reaction energies.


Writing a mapping plugin in C
-----------------------------
A C mapping plugin is a shared library that defines the function
`get_dlite_mapping_api()`.  It returns a `DLiteMappingPlugin` struct
with the same information as the class attributes above, and a pointer
to the mapping function:

```c
#include "dlite.h"
#include "dlite-macros.h"
#include "dlite-mapping-plugins.h"

static DLiteInstance *mapper(const DLiteMappingPlugin *api,
                             const DLiteInstance **instances, int n)
{
  const DLiteInstance *person = instances[0];
  DLiteInstance *simple;
  UNUSED(api);
  UNUSED(n);

  if (!(simple = dlite_instance_create_from_id(
          "http://onto-ns.com/meta/0.1/SimplePerson", NULL, NULL)))
    return NULL;
  dlite_instance_set_property(
    simple, "name", dlite_instance_get_property(person, "name"));
  dlite_instance_set_property(
    simple, "age", dlite_instance_get_property(person, "age"));
  return simple;
}

DSL_EXPORT const DLiteMappingPlugin *
get_dlite_mapping_api(void *state, int *iter)
{
  static DLiteMappingPlugin api;
  static const char *input_uris[] = {
    "http://onto-ns.com/meta/0.1/Person"
  };
  UNUSED(iter);

  dlite_globals_set(state);

  api.name = "Person2SimplePerson";
  api.output_uri = "http://onto-ns.com/meta/0.1/SimplePerson";
  api.ninput = 1;
  api.input_uris = input_uris;
  api.mapper = mapper;
  api.cost = 25;
  return &api;
}
```

The mapping function returns a new instance, or NULL on error.
`dlite_globals_set(state)` lets the plugin share the global state of
the DLite library that loads it.  A plugin library can provide several
mappings, by increasing `*iter` for each call until the last one.

DLite looks for C mapping plugins in the directories in the environment
variable `DLITE_MAPPING_PLUGIN_DIRS`.
See [dlite-mapping-plugins.h] for the full plugin API, and
[mapA.c] for the plugin used in the tests.


Troubleshooting
---------------
The error messages from failing Python mapping plugins are not very
informative.  If a mapping fails, check that

- the data models of the input and output instances can be found in the
  storage search path;
- the plugin directory is in the mapping plugin search path;
- each plugin class has all of the attributes `name`, `input_uris`,
  `output_uri` and `cost`;
- the `map()` method works.  You can test it directly, for example with
  `Person2SimplePerson().map([ada])`.

Setting the environment variable `DLITE_PYDEBUG` shows the Python
tracebacks from the plugins.


[quickstart]: ../get-started/quickstart.md
[search paths]: search-paths.md
[collection]: ../concepts/collections.md
[mappings]: ../reference/c-api/dlite-mapping.md
[collections]: ../reference/c-api/dlite-collection.md
[dlite-mapping-plugins.h]: ../reference/c-api/dlite-mapping-plugins.md
[mapA.c]: https://github.com/SINTEF/dlite/blob/master/src/tests/mappings/mapA.c
[examples/dehydrogenation]: https://github.com/SINTEF/dlite/tree/master/examples/dehydrogenation
