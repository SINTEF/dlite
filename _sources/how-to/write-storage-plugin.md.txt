Write a storage plugin
======================
A storage plugin makes it possible to load and save instances in a new
format or database.  See [](../concepts/plugins.md) for how storage
plugins fit into the DLite plugin system.

Storage plugins can be written in either C or Python.

In Python the storage plugin should be a Python module defining a subclass of `dlite.DLiteStorageBase` defining one or more of the following methods:
- **open()**: Open and initiate the storage.  Required if any of load(), save(), delete(), query(), flush(), close() are defined.
- **load()**: Load an instance from the storage and return it.
- **save()**: Save an instance to the storage.
- **delete()**: Delete and an instance from the storage.
- **query()**: Query the storage for instance UUIDs.
- **flush()**: Flushed cached data to the storage.
- **close()**: Close the storage.
- **from_bytes()**: Class method that loads an instance from a buffer.
- **to_bytes()**: Class method that saves an instance to a buffer.

A plugin can be defined with only the `from_bytes` and `to_bytes` methods. This has the advantage that only serialisation/deserialisation of the data and datamodels is considered in the actual plugin. In such cases Instances must
be instantiated with the dlite.Instance.load method, and the [protocol plugin] must be given.

All methods are optional. You only have to implement the methods providing the functionality you need.
See the [template](#template) below for how to write a Python storage plugin.
A complete example can be found in the [Python storage plugin example].

In order for DLite to find the storage plugin, it should be in the search path defined by the `DLITE_PYTHON_STORAGE_PLUGIN_DIRS` environment variable or from Python, in `dlite.python_storage_plugin_path`.


:::{note}
**Prior to DLite v0.5.23 all storage plugins were executed in the same scope.**
This could lead to confusing and hard-to-find bugs due to interference between your plugins.
:::

However, since DLite v0.5.23, plugins are evaluated in separate scopes (which are available in `dlite._plugindict`).


Distributing storage plugins
----------------------------
If you created a python package with new storage plugins, you can make them
available for users of your package by creating entry points with the paths to the storage plugins.

Add the following section to your `pyproject.toml`:

```toml
[project.entry-points.dlite]
python_storage_plugins = "path/to/python_storage_plugins/directory"

```

See [Search paths] for more information about entry points.



(template)=
Template
--------
The template below documents all the methods that a Python storage
plugin may define.  Copy it and remove the methods that you don't need.

```{literalinclude} storage_plugin.py
:language: python
```


[protocol plugin]: use-protocols.md
[Python storage plugin example]: https://github.com/SINTEF/dlite/tree/master/examples/storage_plugin
[Search paths]: search-paths.md
