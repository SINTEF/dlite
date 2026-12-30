Architecture
============
DLite is a lightweight data-centric framework for semantic interoperability.

The core of DLite is a framework for formalised representation of data
described by data models (also called metadata or entities).
On top of this, DLite has a plugin system for various representations of
the data in different formats and storages, as well as bindings to popular
languages like Python, mappings to ontological concepts for enhanced
semantics and a set of tools.

The ideas and motivation behind this design are described in
[Background and motivation].
See also the [glossary] for the terms used in DLite.


The main components of DLite are shown in Figure 1, including bindings
to several programming languages, tools, the plugin framework for
storages, and mappings.

```{image} ../figures/architecture-light.svg
:alt: DLite architecture
:class: only-light
:align: center
```
```{image} ../figures/architecture-dark.svg
:alt: DLite architecture
:class: only-dark
:align: center
```

_**Figure 1.** DLite Architecture._

DLite contains a core library, implementing a simple, but powerful
datamodel-based framework for semantic interoperability.
On top of this, it implements a set of bindings, storages, mappings
(using [tripper]) and tools.
The library also comes with a set of interfaces (API) to create
extensions and custom plugins.

DLite currently provides bindings with well-documented APIs to Python,
C and Fortran.
For C and Fortran it provides tools for code generation for easy and
efficient integration into simulation software.
The Python bindings are dynamic in nature and provide a simple way to
interact with semantic data from Python.

It also provides a plugin architecture for storages and mappings and
comes with a set of generic storages.
The plugins can be written either in C or Python and are available in any
of the bindings (including C and Fortran) due to the embedded Python
interpreter.

The main approach to developing software with DLite is to
incrementally describe the domain of the software using data models
(see [](instances-and-metadata.md)).
The data models can represent different elements of the software, and
be used in handling I/O as well as in code generation and
documentation.
Data models can also be used for annotating data and data sets.
This might be useful in cases where for instance the origin of the
data, license and ownership are of importance.

Since any complex software will have many data models and often multiple
instances of the same data model, DLite allows for creating collections of
data models with defined relationships.

An important idea is that software may be written is such way that
business logic is handled by the codebase, while I/O, file-formats,
version handling, data import/export and interoperability can be
handled by reusable components in the DLite-framework, thus reducing
risk and development time.


Components
----------

| Component | Description | Read more |
|-----------|-------------|-----------|
| Core library | Instances, metadata, collections and the type system, written in C | [](instances-and-metadata.md), [C API](../reference/c-api/index.md) |
| Storage plugins | Load and save instances in different formats and databases | [](plugins.md), [](../reference/storage-plugins.md) |
| Protocol plugins | Transfer data to and from external resources, like files, web servers or zip archives | [](../how-to/use-protocols.md), [](../reference/protocol-plugins.md) |
| Mapping plugins | Convert instances of one data model to another | [](mappings.md) |
| Embedded Python | Makes plugins written in Python available from all bindings | [](plugins.md) |
| Python bindings | The `dlite` Python package | [Python API](../reference/python-api/index.md) |
| Fortran bindings | Fortran interface to the core library | [](../how-to/use-fortran.md), [Fortran API](../reference/fortran-api.md) |
| Tools | Command-line tools, like `dlite-codegen` and `dlite-validate` | [](../reference/cli.md) |


[Background and motivation]: ../get-started/what-is-dlite.md#background-and-motivation
[glossary]: glossary.md
[tripper]: https://github.com/EMMC-ASBL/tripper
