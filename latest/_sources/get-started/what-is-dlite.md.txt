# What is DLite?

DLite is a lightweight framework for describing scientific and
engineering data with simple, self-describing data models.  It moves that
data between files, databases, programming languages and ontologies
without losing its meaning.

```{image} ../figures/overview-light.svg
:alt: DLite overview
:class: only-light
:align: center
```
```{image} ../figures/overview-dark.svg
:alt: DLite overview
:class: only-dark
:align: center
```


## The basic idea

All data in DLite is represented by an [instance].  An instance is
identified by a [UUID] and has a set of named dimensions and properties.

Every instance is described by a [data model] (also called *metadata* or
*entity*).  The data model gives each dimension a name and a description,
and each property a name, type, shape, unit and description.  The shape
of a property refers to the named dimensions.  When you create an
instance, you give values to its dimensions, which sets the shapes of
all its properties consistently.

Data models are themselves instances, described by a metadata schema.
The hierarchy ends with the *basic metadata schema*, which describes
itself.  Hence, in DLite *everything is an instance*, and data models can
be stored, shared, versioned and looked up just like any other data.
See [](../concepts/instances-and-metadata.md) for details.

Data models and their properties can be linked to concepts in
ontologies.  A [collection] holds a set of instances and the relations
between them, and [mappings] use these relations to convert data between
data models.


## Background and motivation

DLite grew out of many years of experience with developing scientific
software.  In such projects, a large part of the effort typically goes
into work that has little to do with the scientific domain itself:
designing code structures, handling I/O, keeping track of program state
in memory, writing import and export filters for different data sources,
and maintaining support for legacy formats as the internal data
structures evolve.

DLite addresses this by building on a few core ideas:

- **Describe the data, not the code.**
  The domain of a software is described incrementally with simple,
  formalised [data models][data model].
  The same data models can be used for I/O, code generation,
  documentation and annotation of data.

- **Data models are data.**
  Data models are themselves instances, described by meta-metadata, all
  the way up to a self-describing basic metadata schema.

- **Separate business logic from I/O.**
  The software works on instances of its data models, while reading and
  writing to different file formats and databases is handled by
  reusable [storage plugins].
  Supporting a new format means writing a new plugin, not changing the
  software.

- **Reusable components.**
  Plugins, mappings and generated code written for one application can
  be reused by others that share the same data models.

- **Semantic interoperability.**
  By linking data models to concepts in ontologies, data from different
  sources can be related and transparently converted between data
  models using [mappings].
  This makes it possible for independently developed software to
  exchange data without agreeing on a common format in advance.

- **Provenance.**
  [Transactions] make it possible to track how instances evolve over
  time, similar to how git tracks changes to source code.

DLite started as a small and simple C library implementing the metadata
model presented by Thomas Hagelien.  It has with time developed into a
robust framework with Python and Fortran bindings, and a plugin system
for storages, protocols and mappings.


## Main features

- **Self-describing data models:** A data model, written in YAML or
  JSON, describes the dimensions and properties of your data with type,
  shape, unit and description.
  DLite has a simple [type system] that supports multi-dimensional
  arrays of all types.
- **Uniquely identified data:** Every instance has a UUID and refers to
  its data model by URI.
  Named dimensions keep the shapes of multi-dimensional properties
  consistent.
- **One API for many storages:** Load and save instances in JSON, YAML,
  BSON, CSV, Excel, HDF5, RDF, PostgreSQL, MongoDB, Redis, MinIO and more.
  [Protocol plugins] (file, http, sftp, zip) separate *where* data is
  stored from *how* it is serialised.
  See the lists of [storage plugins][storage plugin list] and
  [protocol plugins][protocol plugin list] that come with DLite.
- **Easy to extend:** Write your own storage, protocol or mapping
  plugins in Python.
  They also work from C and Fortran through the embedded Python
  interpreter.
- **Semantic interoperability:** Link data models and their properties
  to ontology concepts.
  Use [collections][collection] and [mappings] to convert data between
  data models.
- **Multi-language:** A C core with [Python][Python API] and
  [Fortran][Fortran bindings] bindings.
  In Python, array properties are NumPy arrays, values can be accessed
  as [Pint] quantities, and pydantic models can be converted to DLite
  data models and instances.
  [Code generation] creates C and Fortran code from your data models.
- **Provenance:** [Transactions] record how instances evolve over time.
- **Lightweight:** Instances and metadata are reference counted, and
  data models are looked up automatically from [search paths].


## License

DLite is licensed under the [MIT license](../license.md).


[instance]: ../concepts/instances-and-metadata.md
[UUID]: https://en.wikipedia.org/wiki/Universally_unique_identifier
[data model]: ../how-to/define-a-datamodel.md
[collection]: ../concepts/collections.md
[mappings]: ../concepts/mappings.md
[storage plugins]: ../concepts/plugins.md
[Transactions]: ../concepts/transactions.md
[type system]: ../concepts/type-system.md
[Protocol plugins]: ../how-to/use-protocols.md
[storage plugin list]: ../reference/storage-plugins.md
[protocol plugin list]: ../reference/protocol-plugins.md
[Python API]: ../reference/python-api/index.md
[Fortran bindings]: ../how-to/use-fortran.md
[Pint]: https://pint.readthedocs.io/
[Code generation]: ../how-to/generate-code.md
[search paths]: ../how-to/search-paths.md
