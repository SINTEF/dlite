Plugin reference
================

This page lists all plugins that ship with DLite, together with their
options and dependencies.  See [storage plugins] for how to use storage
plugins, [protocol plugins] for protocols and [mappings] for mapping
plugins.

Content
-------
  1. [Storage plugins (drivers)](#storage-plugins-drivers)
  2. [Protocol plugins](#protocol-plugins)
  3. [Availability of plugins](#availability-of-plugins)


Storage plugins (drivers)
------------------------

| Driver      | Language | Kind                | Requires            | Key options |
|-------------|----------|---------------------|---------------------|-------------|
| [json](#json)       | C    | generic | —            | `mode`, `single`, `uri-key`, `with-uuid`, `with-meta`, `listformat` |
| [hdf5](#hdf5)       | C    | generic | HDF5 (source build) | `mode` |
| [rdf](#rdf)         | C    | generic | Redland librdf (source build) | `mode`, `format` |
| [yaml](#yaml)       | Python | generic | PyYAML | `mode`, `listformat`, `single`, `with-uuid`, `with-meta`, `with_parent`, `uri-key` |
| [table](#table)     | Python | generic (tables) | tablestack, openpyxl (Excel) | `mode`, `format`, `meta`, `infer`, `id`, `table`, `tables`, … |
| [csv](#csv) (deprecated) | Python | generic | pandas | `mode`, `meta`, `infer`, `format`, `pandas_opts`, `path`, `id` |
| [bson](#bson)       | Python | generic | pymongo | `mode`, `listformat` |
| [pyrdf](#pyrdf)     | Python | generic | rdflib | `mode`, `format` |
| [oold](#oold)       | Python | generic | PyYAML (only for YAML) | `mode`, `format`, `inline-context`, `base-iri`, `indent` |
| [postgresql](#postgresql) | Python | generic | psycopg | `database`, `user`, `password`, `mode` |
| [mongodb](#mongodb) | Python | generic | pymongo | `mode`, `database`, `collection`, + `pymongo.MongoClient` options |
| [redis](#redis)     | Python | generic | redis | `port`, `username`, `password`, `ssl`, `db`, `expire`, … |
| [minio](#minio)     | Python | generic | minio | `bucket_name`, `access_key`, `secret_key`, `secure`, `region`, … |
| [http](#http)       | Python | generic | requests | `single` |
| [image](#image)     | Python | specific (`Image` entity) | scikit-image | — |
| [blob](#blob)       | Python | specific (`Blob` entity) | — | — |
| [template](#template) | Python | specific (template files) | jinja2 (optional) | `template`, `engine` |

All file-based plugins support the `mode` option with the values:
- `a`: Append to existing file or create new file (default).
- `r`: Open existing file for read-only.
- `w`: Truncate existing file or create new file.

### json

Serialises instances to/from JSON.  This is the built-in format used
when printing instances and by several of the `dlite.Instance`
convenience methods (`from_json()`, `asjson()`).

| Option | Description |
|--------|-------------|
| `mode` | `a`/`r`/`w` (see above). |
| `single` | Whether to write single-entity format.  The default (`auto`) infers it.  Use `single=no` to store multiple instances in one file. |
| `uri-key` | Whether to use the URI as JSON key (default: false). |
| `with-uuid` | Whether to include the UUID in output. |
| `with-meta` | Always include meta in output. |
| `listformat` | Whether to save data models in [list format](datamodels.md#dict-and-list-formats) instead of dict format (default).  `arrays` is a deprecated alias. |

Example — storing multiple instances in one file:

```python
>>> with dlite.Storage("json", "data.json", options="mode=w;single=no") as s:
...     s.save(inst1)
...     s.save(inst2)
```

### hdf5

Serialises instances to/from HDF5 files.  Only available in DLite
installations built from source with HDF5 enabled.

Each instance is stored in a group named after its UUID, with the
subgroups `meta`, `dimensions` and `properties`.  Saving an instance
replaces any existing instance with the same UUID.
Supported property types are blob, bool, int, uint, float and string
(fixed-length and pointer), with any number of dimensions.
Instances with other property types, like ref, dimension, property and
relation, cannot be stored.  Hence, metadata cannot be stored in HDF5.

| Option | Description |
|--------|-------------|
| `mode` | `append` (default, open or create), `r` (read-only), `rw` (read and write an existing file) or `w` (truncate or create). |

### rdf

Serialises instances to/from RDF, backed by the Redland librdf library.
Only available in DLite installations built from source against librdf.
For the RDF format when installing DLite from PyPI, use the Python-based
[pyrdf](#pyrdf) driver instead.

### yaml

Serialises instances to/from YAML.

| Option | Description |
|--------|-------------|
| `mode` | `a`/`r`/`w` (see above). |
| `listformat` | Whether to save data models in [list format](datamodels.md#dict-and-list-formats) instead of dict format (default).  `soft7` is a deprecated alias with the opposite meaning. |
| `single` | Whether to save in single-instance form. |
| `with-uuid` | Whether to include UUID when saving. |
| `with-meta` | Whether to always include "meta" (even for metadata). |
| `with_parent` | Whether to include parent info for transactions. |
| `uri-key` | Whether the URI is the preferred key in multi-instance format. |

The option names `with_uuid`, `with_meta` and `urikey` are deprecated
aliases for `with-uuid`, `with-meta` and `uri-key`, respectively
(see issue [#886]).

### table

Reads/writes tables, like CSV and Excel files, using
[tablestack](https://github.com/MaterialsCommons/tablestack).  Each table
(a CSV file or a sheet in an Excel workbook) is represented by an
instance with one dimension, `nrows`, and one property per column.  The
id of the instance is the name of the table, i.e. the file stem for CSV
files and the sheet name for Excel files.

Supported formats are CSV (read/write), Excel `.xlsx`/`.xlsm` (read/write,
requires openpyxl), JSON (write only) and Markdown (write only).  Since a
CSV file holds a single table, writing multiple tables to `data.csv`
creates a directory `data/` with one CSV file per table.

When loading, the metadata is inferred from the table, unless given with
the `meta` option.  Units are read from column headers like
`length [m]` or `length (m)`.  The type of a column is inferred from its
values: integers become `int64`, numbers become `float64`, booleans become
`bool` and everything else becomes `string`.  Missing values in numeric
columns are represented by NaN (so an integer column with missing values
becomes `float64`), and by empty strings in string columns.

A list of tables is represented by an instance of
`http://onto-ns.com/meta/0.1/Tables`, which has a single property,
`tables`, with references to the table instances.  It is returned by
`load()` with the `tables=true` option, and saving it writes all its
tables.

Only instances whose properties all have the same one-dimensional shape
can be saved.

| Option | Description |
|--------|-------------|
| `mode` | `a` (default), `r` or `w` (see above). |
| `format` | Explicit format, e.g. `csv` or `xlsx`.  The default is inferred from the file extension. |
| `meta` | URI of metadata describing the loaded tables.  Columns are mapped to properties by name.  If the metadata cannot be found and `infer` is true, inferred metadata is created with this URI. |
| `infer` | Whether to infer metadata if it cannot be found (default: true). |
| `id` | Explicit id of the returned instance when loading without an id. |
| `table` | Name of the table (e.g. Excel sheet) to load if no id is given.  Defaults to the first table. |
| `tables` | Whether loading without an id returns a `Tables` instance referring to all tables (default: false). |
| `infer_types` | Whether to infer the types of the cells.  Otherwise all values are read as strings (default: true). |
| `delimiter` | CSV delimiter.  The default is to detect it. |
| `encoding` | Encoding of CSV files (default: `utf-8`). |
| `cellrange` | Only read the cells within this range of an Excel sheet, e.g. `B2:D10`.  The first row is used as headers. |

Examples:

```python
>>> inst = dlite.Instance.from_location("table", "data.csv", options="mode=r")
>>> tables = dlite.Instance.from_location(
...     "table", "workbook.xlsx", options="mode=r;tables=true"
... )
>>> with dlite.Storage("table", "workbook.xlsx", "mode=r") as s:
...     sheet = s.load("Sheet1")
>>> tables.save("table", "workbook.xlsx", options="mode=w")
```

Note that instances are cached by id, so loading a table with the same
name as an already loaded instance (e.g. `Sheet1` from another workbook)
returns the already loaded instance.  Use the `id` option to give the
loaded table another id.

### csv

:::{deprecated} 0.5.52
Use the [table](#table) plugin instead.  The csv plugin will be removed in
v0.7.0.
:::

Reads/writes CSV (and other tabular formats supported by pandas, like
Excel when `openpyxl` is installed).  When loading, the metadata can be
inferred from the data source or provided explicitly.

| Option | Description |
|--------|-------------|
| `mode` | `r` (default) or `w`. |
| `meta` | URI to metadata describing the table to read.  Required if `infer` is false. |
| `infer` | Whether to infer metadata from the data source (default: true). |
| `path` | Additional search directories for `meta`. |
| `format` | Any format supported by pandas.  The default is inferred from the file extension. |
| `pandas_opts` | Comma-separated string of `key=value` options sent to pandas `read_<format>`/`to_<format>`.  String values should be quoted. |
| `id` | Explicit id of the returned instance when reading. |

Example — reading a CSV file with inferred metadata:

```python
>>> inst = dlite.Instance.from_location("csv", "data.csv", options="mode=r")
```

### bson

Serialises instances to/from BSON.  The BSON data is translated to JSON.

| Option | Description |
|--------|-------------|
| `mode` | `a`/`r`/`w` (see above). |
| `listformat` | Whether to save data models in [list format](datamodels.md#dict-and-list-formats) instead of dict format (default).  `soft7` is a deprecated alias with the opposite meaning. |

### pyrdf

Serialises instances to/from RDF, backed by the pure-Python [rdflib]
library.

| Option | Description |
|--------|-------------|
| `mode` | `a`/`r`/`w` (see above). |
| `format` | File format, e.g. `turtle`, `xml`, `n3`, `nt`, `json-ld`, `nquads`.  See the [rdflib documentation] for the complete list. |

### oold

Serialises data models and instances to/from [OO-LD] (Object-Oriented
Linked Data).  OO-LD combines [JSON Schema] and [JSON-LD]: an OO-LD
schema is a JSON Schema document with a JSON-LD `@context` that maps its
properties to IRIs, and an OO-LD instance is a JSON-LD document that
refers to its schema.  The plugin maps:

- DLite data models (metadata) to/from OO-LD schemas;
- DLite data instances to/from OO-LD instances.

A file may contain a single OO-LD document, a list of documents or a
JSON-LD `@graph`.  Data models and their instances can be stored in the
same file.  When an instance is loaded, its data model is loaded from
the same file if it is not already known to DLite.

| Option | Description |
|--------|-------------|
| `mode` | `a`/`r`/`w` (see above). |
| `format` | `json` or `yaml`.  The default is inferred from the file extension (`json` if unknown). |
| `inline-context` | Whether to embed the JSON-LD context in instances instead of referring to the schema IRI (default: false).  Use it if the instances are to be read by a JSON-LD processor that cannot fetch the schema. |
| `base-iri` | Base IRI used to resolve relative schema IRIs, like `"$id": "Person.schema.json"`.  The default is the directory of the file. |
| `indent` | Indentation of JSON output (default: 2). |

The `from_bytes()`/`to_bytes()` methods accept the `format`, `base-iri`,
`inline-context` and `indent` options.

Example — export a data model and an instance as OO-LD:

```python
>>> Person = dlite.get_instance("http://onto-ns.com/meta/ex/0.1/Person")
>>> print(Person.to_bytes("oold").decode())  # doctest: +SKIP
{
  "$schema": "https://oo-ld.org/latest/meta/oold-meta-schema.json",
  "$id": "http://onto-ns.com/meta/ex/0.1/Person",
  "x-oold-uuid": "90b9e51b-94cc-5584-acf5-75a60f253972",
  "x-oold-instance-rdf-type": ["http://onto-ns.com/meta/ex/0.1/Person"],
  "@context": {
    "@version": 1.1,
    "id": "@id",
    "type": "@type",
    "name": "http://onto-ns.com/meta/ex/0.1/Person#name",
    "age": "http://onto-ns.com/meta/ex/0.1/Person#age"
  },
  "title": "Person",
  "description": "A person.",
  "type": "object",
  "properties": {
    "id": {"type": "string", "format": "iri", "description": "IRI of the instance."},
    "name": {"type": "string", "x-dlite-type": "string"},
    "age": {"type": "number", "x-dlite-type": "float64", "x-dlite-unit": "year"}
  },
  "x-dlite-dimensions": {}
}

>>> with dlite.Storage("oold", "people.json", "mode=w") as s:
...     s.save(Person)
...     s.save(alice)
```

The schema is valid against the OO-LD meta-schema and the instances
validate against the schema.  The DLite mapping is:

| DLite | OO-LD schema |
|-------|--------------|
| data model URI | `$id`, `x-oold-instance-rdf-type` and the base of the property IRIs (`<uri>#<name>`) |
| data model UUID | `x-oold-uuid` |
| version | `x-oold-version` (only if it is a SemVer version, like `1.2.0`) |
| `bool`, `intN`/`uintN`, `floatN` | `boolean`, `integer` (with `minimum`/`maximum`), `number` |
| `string`, `stringN` | `string` (with `maxLength`) |
| `blobN` | `string` with `contentEncoding: base16` |
| `ref` | `string` with `format: iri-reference`, `x-oold-range` and `"@type": "@id"` in the context |
| `relation` | array of 3 or 4 strings |
| shape | nested `array`; the context term has `"@container": "@list"` |

An instance's `id` is its URI, or `urn:uuid:<uuid>` if it has no URI,
and its `type` is the data model URI.

OO-LD has no notion of dimensions, units or fixed-size types.  They are
stored with the extension keywords `x-dlite-dimensions`, `x-dlite-shape`,
`x-dlite-unit` and `x-dlite-type`, so that data models survive a round
trip.  OO-LD schemas without these keywords can also be loaded.  DLite
types are then inferred from the JSON Schema (`integer` → `int64`,
`number` → `float64`, `boolean` → `bool`, `string` → `string`), and each
array property gets its own dimension(s) named `n_<name>`.

Limitations:

- Schemas that use inheritance (`allOf`/`$ref`) or nested objects
  cannot be loaded as DLite data models.
- References to other schemas (`x-oold-range`) in foreign schemas are
  loaded as strings.

### postgresql

Stores instances in a PostgreSQL database.

| Option | Description |
|--------|-------------|
| `database` | Name of database to connect to (default: `dlite`). |
| `user` | User name. |
| `password` | Password. |
| `mode` | `a`/`append` (default) or `r`. |

### mongodb

Stores instances in a MongoDB database.  The `location` is a MongoDB
connection string.

| Option | Description |
|--------|-------------|
| `mode` | `r` or `w`. |
| `database` | Name of database to use (default: `test`). |
| `collection` | Name of collection to use (default: `test_coll`). |

Additional options are passed to the constructor of `pymongo.MongoClient`.

### redis

Stores instances in a Redis database.

| Option | Description |
|--------|-------------|
| `port` | Port to connect to (default: 6379). |
| `username` | Redis user name. |
| `password` | Redis password. |
| `socket_keepalive` | Enable socket keepalive (default: true). |
| `socket_timeout` | Timeout in seconds. |
| `ssl` | Whether to SSL-encrypt the connection. |
| `ssl_certfile` | Path to SSL certificate file (`.crt`). |
| `ssl_keyfile` | Path to SSL private key file (`.key`). |
| `ssl_ca_certs` | Path to SSL certificate container (`.pem`). |
| `db` | Database number (default: 0). |
| `expire` | Number of seconds before new keys expire. |

### minio

Stores instances in a MinIO (S3-compatible) object store.  The `location`
is the hostname of the S3 service.

| Option | Description |
|--------|-------------|
| `bucket_name` | Name of bucket (default: `dlite`). |
| `access_key` | Access key (aka user ID) of your account. |
| `secret_key` | Secret key (aka password) of your account. |
| `session_token` | Session token of your account. |
| `secure` | Whether to use a secure (TLS) connection. |
| `region` | Region name of buckets. |
| `timeout` | Connection timeout in seconds. |

### http

Loads instances from a web address using [requests].  This is a
convenience driver; for full flexibility combine the `http` protocol
with any driver (see [protocol plugins]).

| Option | Description |
|--------|-------------|
| `single` | Whether the input is assumed to be in single-entity form.  The default (`auto`) infers it. |

### image

Specific plugin that loads/saves instances of the entity
`http://onto-ns.com/meta/0.1/Image`.  No options.  Requires
[scikit-image].

### blob

Specific plugin that loads/saves instances of the entity
`http://onto-ns.com/meta/0.1/Blob`.  No options.

### template

Specific plugin that renders an instance to a file using a template.
Useful for generating reports, input files, etc.  Requires a template
engine: the `format` method of the Python standard library (default) or
[jinja2].

| Option | Description |
|--------|-------------|
| `template` | Path to the template file. |
| `engine` | `format` (default) or `jinja`. |


Protocol plugins
----------------

Protocol plugins transfer raw bytes to/from external resources.  They
are combined with storage plugins via `dlite.Instance.load()` and
`dlite.Instance.save()` or used directly via the `Protocol` class
(imported from the `dlite.protocol` module).  See [protocol plugins]
for details and examples.

| Protocol | Description | Requires | Key options |
|----------|-------------|----------|-------------|
| [file](#file-protocol) | Read/write local files (and directories) | — | `mode`, `url` |
| [http](#http-protocol) | Download/upload via HTTP(S) | requests | passed to `requests.request` |
| [sftp](#sftp-protocol) | Transfer via SFTP | paramiko | `username`, `password`, `port`, `key_type`, … |
| [zip](#zip-protocol) | Read/write files inside zip archives (with local cache for URLs) | — | `timeout`, `nocache` |

### file protocol

Opens a local file or directory.

| Option | Description |
|--------|-------------|
| `mode` | Combination of `r` (read), `w` (write) or `a` (append).  Defaults to `r` if `location` exists and `w` otherwise. |
| `url` | Whether `location` is an URL.  By default this is inferred from whether it starts with a scheme. |

### http protocol

Downloads/loads data via HTTP(S).  All options are passed as keyword
arguments to [requests].  A timeout of 1 second is added by default.

### sftp protocol

Transfers data via SFTP.  The location may be just a host name or fully
qualified as `username:password@host:port`.

| Option | Description |
|--------|-------------|
| `username` | User name. |
| `password` | Password. |
| `hostname` | Host name. |
| `port` | Port number (default: 22). |
| `key_type` | Key type for key-based authorisation. |

### zip protocol

Reads/writes files inside zip archives.  If `location` is an URL, a
local cache is created and reused.

| Option | Description |
|--------|-------------|
| `timeout` | Number of seconds before timing out when downloading an URL. |
| `nocache` | If true and the location is an URL, download the zip file again even if a cache exists. |


Availability of plugins
-----------------------
Which plugins are available depends on how DLite was installed:

- Installing DLite with `pip install dlite-python` gives a minimal
  installation, where the only built-in storage plugins are `json`
  (and `bson`/`rdf` when compiled against the corresponding libraries).
- Installing the optional requirements with
  `pip install dlite-python[full]` enables the full set of Python plugins
  listed above: `yaml`, `table`, `csv`, `postgresql`, `mongodb`, `redis`, `minio`,
  `http`, `image`, `pyrdf`, `template`, `blob`, …
- The C plugins `hdf5` and `rdf` are only available in installations
  built from source with HDF5/librdf enabled.

:::{note}
The `single`/`with-uuid`-style options of file-based drivers influence
the layout of the produced files.  When in doubt, refer to the driver's
docstring, which is the authoritative documentation:

```python
>>> import dlite
>>> help(dlite.Storage("json", "data.json", "mode=r"))
```
:::


[storage plugins]: https://sintef.github.io/dlite/user_guide/storage_plugins.html
[protocol plugins]: https://sintef.github.io/dlite/user_guide/protocol_plugins.html
[mappings]: https://sintef.github.io/dlite/user_guide/mappings.html
[requests]: https://requests.readthedocs.io/
[rdflib documentation]: https://rdflib.readthedocs.io/en/stable/intro_to_parsing.html
[rdflib]: https://rdflib.readthedocs.io/
[scikit-image]: https://scikit-image.org/
[jinja2]: https://jinja.palletsprojects.com/
[#886]: https://github.com/SINTEF/dlite/issues/886
[OO-LD]: https://github.com/OO-LD
[JSON Schema]: https://json-schema.org/
