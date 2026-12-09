# Background and motivation

DLite grew out of many years of experience with developing scientific
software.
In such projects, a large part of the effort typically goes into work
that has little to do with the scientific domain itself: designing code
structures, handling I/O, keeping track of program state in memory,
writing import and export filters for different data sources, and
maintaining support for legacy formats as the internal data structures
evolve.

DLite addresses this by building on a few core ideas:

- **Describe the data, not the code.**
  The domain of a software is described incrementally with simple,
  formalised [data models].
  A data model specifies the dimensions and properties of the data,
  including their types, shapes and units.
  The same data models can be used for I/O, code generation,
  documentation and annotation of data.

- **Data models are data.**
  Data models are themselves instances, described by meta-metadata, all
  the way up to a self-describing basic metadata schema (see
  [concepts]).
  Hence, data models can be stored, shared, versioned and looked up just
  like any other data.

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

DLite started as a small and simple C library implementing these ideas.
It has with time developed into a robust framework with Python and
Fortran bindings, a plugin system for storages, protocols and mappings,
and a large set of [features].


[data models]: datamodels.md
[concepts]: concepts.md
[storage plugins]: storage_plugins.md
[mappings]: mappings.md
[Transactions]: transactions.md
[features]: features.md
