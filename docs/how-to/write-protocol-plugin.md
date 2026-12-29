Write a protocol plugin
=======================
A protocol plugin transfers raw bytes to and from an external resource,
like a local file, a web server or a database.  It doesn't know about
instances: parsing and serialising is done by the
[storage plugin](write-storage-plugin.md) it is combined with.  See
[](../concepts/plugins.md) for how the plugin families fit together and
[](../reference/protocol-plugins.md) for the protocol plugins that come
with DLite.

Protocol plugins are written in Python.


The plugin class
----------------
A protocol plugin is a Python module that defines a subclass of
`dlite.DLiteProtocolBase`.  The class must have the same name as the
module (the file name without `.py`): this is the name of the protocol.

The class may define the following methods.  They are all optional;
implement only what the resource supports.

| Method | Description |
|--------|-------------|
| `open(self, location, options=None)` | Open a connection to `location`, typically a URL or a file path.  `options` is a string of `key=value` pairs separated by `;` or `&`. |
| `close(self)` | Close the connection. |
| `load(self, uuid=None)` | Return the data at `location` as a bytes object.  If `uuid` is given, return the data of that instance only (for resources holding several instances). |
| `save(self, data, uuid=None)` | Write the bytes object `data` to `location`. |
| `delete(self, uuid)` | Delete the instance with the given UUID. |
| `query(self, pattern=None)` | Iterate over the UUIDs of the instances at `location`, optionally only those whose metadata URI matches the glob pattern `pattern`. |

DLite only passes the keyword arguments a method accepts, so a method
may leave out `uuid` or `pattern` if it doesn't support them.

Use `dlite.options.Options` to parse the options with default values,
and raise a DLite exception, like `dlite.DLiteIOError`, on failure.


Example: gzip-compressed files
------------------------------
The plugin below reads and writes gzip-compressed files.  Save it as
`gzipfile.py`:

```python
"""DLite protocol plugin for gzip-compressed files."""
import gzip
from pathlib import Path

import dlite
from dlite.options import Options


class gzipfile(dlite.DLiteProtocolBase):
    """Protocol plugin for reading and writing gzip-compressed files."""

    def open(self, location, options=None):
        """Open the gzip-compressed file `location`.

        Arguments:
            location: Path to the file.
            options: Supported options:

                - `compresslevel`: Compression level, 1-9 (default: 9).
        """
        self.path = Path(location)
        self.options = Options(options, defaults="compresslevel=9")

    def load(self, uuid=None):
        """Return the uncompressed content of the file as bytes."""
        return gzip.decompress(self.path.read_bytes())

    def save(self, data, uuid=None):
        """Compress the bytes object `data` and write it to the file."""
        level = int(self.options.compresslevel)
        self.path.write_bytes(gzip.compress(data, compresslevel=level))
```

Any storage plugin with `from_bytes()` and `to_bytes()` methods, like
`json`, `yaml` or `bson`, can now be combined with it:

```python
>>> import dlite
>>> dlite.python_protocol_plugin_path.append("/path/to/plugins")
>>> inst.save("gzipfile", "json", location="data.json.gz")
>>> new = dlite.Instance.load(
...     protocol="gzipfile", driver="json", location="data.json.gz"
... )

```

The plugin can also be used directly via the `Protocol` class:

```python
>>> from dlite.protocol import Protocol
>>> with Protocol("gzipfile", location="hello.txt.gz") as pr:
...     pr.save(b"hello world")

```


Making the plugin available
---------------------------
DLite looks for protocol plugins in the directories listed in
`dlite.python_protocol_plugin_path`.  Add your plugin directory to it,
either from Python as shown above, or by setting the
`DLITE_PYTHON_PROTOCOL_PLUGIN_DIRS` environment variable (see
[](search-paths.md)).

If a plugin fails to load, DLite issues a warning.  Set the
`DLITE_PYDEBUG` environment variable to see the full traceback.
`Protocol.loaded_plugins()` and `Protocol.failed_plugins()` return the
names of the plugins that were loaded and that failed to load.

The protocol plugins that come with DLite, in
`bindings/python/python-protocol-plugins/` in the [DLite repository],
are good starting points for more advanced plugins.  For example, `file`
also handles directories and `zip` caches downloaded archives.


[DLite repository]: https://github.com/SINTEF/dlite
