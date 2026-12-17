Mapping plugins
===============

Mapping plugins convert instances of one or more data models into an
instance of another data model.  This page describes the interface of
mapping plugins written in Python and C, and how DLite finds, selects and
runs them.  See [](../how-to/use-mappings.md) for how to use and write
mapping plugins, and [](../concepts/mappings.md) for how they relate to
property mappings.

DLite doesn't ship with any mapping plugins, since mappings are specific
to the data models they convert between.


Python plugins
--------------
A Python mapping plugin is a subclass of `dlite.DLiteMappingBase`,
defined in a module in the Python mapping plugin search path.  A module
may define several plugins.

### Class attributes

| Attribute    | Type        | Required | Description |
|:------------ |:----------- |:-------- |:----------- |
| `name`       | str         | yes      | Name of the plugin.  Must be unique among the loaded plugins. |
| `input_uris` | list of str | yes      | URIs of the data models of the input instances. |
| `output_uri` | str         | yes      | URI of the data model of the output instance. |
| `cost`       | int         | yes [^cost] | Cost of the mapping, zero or more.  See [](#selection-of-mappings). |

[^cost]: The plugin loader falls back to a cost of 25 if `cost` is not
    defined, but due to a bug the plugin then fails to load.  Always
    define `cost`.

### Methods

```{py:method} map(self, instances)
:no-index:

Returns a new instance of `output_uri`, created from `instances`.

`instances` is a list of input instances, in the same order as
`input_uris`.

DLite calls `map()` on the class, not on an instance of it.  `self` is
therefore the plugin class, and `__init__()` is never called.  Use class
attributes like `self.output_uri`, but don't store state on `self`.

Raise an exception if the mapping fails.
```

### Loading

DLite imports every `*.py` file in the directories of the search path,
and registers all subclasses of `dlite.DLiteMappingBase` that they
define.  This happens the first time a mapping is needed, and again
when the set of files in the search path changes.

Each module is run in its own scope.  Refer to the base class as
`dlite.DLiteMappingBase`.


C plugins
---------
A C mapping plugin is a shared library (`.so` on Linux and macOS,
`.dll` on Windows) in the mapping plugin search path.  DLite loads all
shared libraries in the search path.

### Entry point

The library must export the function

```c
const DLiteMappingPlugin *get_dlite_mapping_api(void *state, int *iter);
```

- `state`: the global state of the DLite library that loads the plugin.
  Pass it to `dlite_globals_set()` before calling any other DLite
  function.
- `iter`: makes it possible to provide several mappings from one
  library.  It is zero at the first call.  If the library has more
  mappings, increase `*iter` by one and return the next mapping at the
  next call.

The function returns a pointer to a `DLiteMappingPlugin` struct, or
NULL on error.  The struct must stay valid while the plugin is loaded,
so it is normally declared `static`.

### The `DLiteMappingPlugin` struct

| Field        | Type            | Description |
|:------------ |:--------------- |:----------- |
| `name`       | `char *`        | Name of the plugin.  Must be unique among the loaded plugins. |
| `freeapi`    | function        | Optional.  Frees the struct when the plugin is unloaded.  Leave it NULL for a static struct. |
| `output_uri` | `const char *`  | URI of the data model of the output instance. |
| `ninput`     | `int`           | Number of input instances. |
| `input_uris` | `const char **` | URIs of the data models of the input instances.  Length: `ninput`. |
| `mapper`     | `Mapper`        | The mapping function. |
| `cost`       | `int`           | Cost of the mapping, zero or more.  See [](#selection-of-mappings). |
| `data`       | `void *`        | Optional data for the mapping function. |

### The mapping function

```c
typedef DLiteInstance *(*Mapper)(const DLiteMappingPlugin *api,
                                 const DLiteInstance **instances, int n);
```

Returns a new instance of `api->output_uri` created from the `n` input
instances in `instances`, or NULL on error.  The input instances are in
the same order as `api->input_uris`.

See [dlite-mapping-plugins.h] for the plugin API.


Search paths
------------

| Plugins | Environment variable               | Python                           | Default                              |
|:------- |:---------------------------------- |:-------------------------------- |:------------------------------------ |
| Python  | `DLITE_PYTHON_MAPPING_PLUGIN_DIRS` | `dlite.python_mapping_plugin_path` | `share/dlite/python-mapping-plugins` |
| C       | `DLITE_MAPPING_PLUGIN_DIRS`        | `dlite.mapping_plugin_path`      | `share/dlite/mapping-plugins`        |

The default directories are relative to the DLite installation.  Python
packages can also add directories via the `dlite.paths` entry point
group.  See [](../how-to/search-paths.md).


Selection of mappings
---------------------
When asked for an instance of `output_uri` from a set of input
instances, DLite does the following:

1. If one of the input instances is an instance of `output_uri`, it is
   returned.  This costs nothing.
2. Otherwise, DLite considers all plugins whose `output_uri` matches.
   If a plugin needs an input that is not among the input instances,
   DLite looks for a mapping that produces it, in the same way.  This
   lets DLite combine several plugins.
3. The total cost of a combination is the sum of the costs of the
   plugins in it.  DLite selects the combination with the lowest total
   cost.  If several have the same cost, the first one found is used.
4. DLite runs the plugins in the selected combination and returns the
   result.  Intermediate instances are freed.

Cycles are ignored.  If no combination can produce `output_uri`, the
mapping fails.

Use 25 as the cost of an ordinary mapping.  Use a lower cost for
mappings that are cheap or exact, and a higher cost for mappings that
are expensive or lose information.


Functions
---------

| Python                                | C                                  | Description |
|:------------------------------------- |:---------------------------------- |:----------- |
| `dlite.mapping(output_uri, instances)` | `dlite_mapping()`                 | Maps `instances` to a new instance of `output_uri`. |
| `Collection.get(label, metaid)`       | `dlite_collection_get_new()`       | Gets the instance with the given label from a collection, mapped to `metaid`. |
| `dlite.mapping_plugin_unload(name=None)` | `dlite_mapping_plugin_unload()` | Unloads the plugin with the given name, or all plugins if `name` is None. |
| `dlite.python_mapping_unload()`       | `dlite_python_mapping_unload()`    | Unloads all Python mapping plugins. |

See the [Python API](python-api/dlite.md) and the C API for [mappings]
and [mapping plugins].


[dlite-mapping-plugins.h]: c-api/dlite-mapping-plugins.md
[mappings]: c-api/dlite-mapping.md
[mapping plugins]: c-api/dlite-mapping-plugins.md
