# Glossary

The terms below have a special meaning in DLite.  Other pages link to
them with the `` {term}`...` `` role, for example `` {term}`data model` ``.

```{glossary}
basic metadata schema
  The top-level {term}`meta-metadata`.  It describes itself, so no
  further levels of metadata are needed.  Its URI is
  `http://onto-ns.com/meta/0.1/BasicMetadataSchema`.
  See [](instances-and-metadata.md).

behavior
  A setting that selects between the old and the new behavior of a
  feature whose behavior is about to change.  See
  [](../how-to/configure-behavior.md).

code generation
  Generation of source code, like C structs or Fortran modules, from
  {term}`data models <data model>` with the `dlite-codegen` tool.  See
  [](../how-to/generate-code.md).

collection
  A specialised {term}`instance` that contains references to a set of
  instances and {term}`relations <relation>` between them.  Within a
  collection, the instances are identified by {term}`labels <label>`.
  See [](collections.md).

data instance
  An {term}`instance` whose properties contain the actual data.  It is
  the lowest level in the metadata hierarchy, and cannot describe other
  instances.

data model
  {term}`Metadata` that describes a {term}`data instance`, in terms of
  its {term}`dimensions <dimension>` and {term}`properties <property>`.
  It is also called *entity*.  See [](instances-and-metadata.md) and
  [](../how-to/define-a-datamodel.md).

dimension
  A named length used for the {term}`shapes <shape>` of the array
  properties of a {term}`data model`.  Its value is set when an instance
  is created.

driver
  Another name for a {term}`storage plugin`.

embedded Python
  The Python interpreter that the DLite library embeds.  It makes
  plugins written in Python available from C and Fortran.

entity
  In principle a synonym for {term}`instance`.  For historical reasons,
  DLite uses it for the standard {term}`metadata` described by the
  {term}`entity schema`, that is, for {term}`data models <data model>`.

entity schema
  The {term}`meta-metadata` that describes {term}`data models
  <data model>`.  Its URI is `http://onto-ns.com/meta/0.3/EntitySchema`.

ID
  A string that identifies an {term}`instance`.  It may be a
  {term}`UUID`, a {term}`URI`, a URI followed by a UUID, or a name.
  Any ID can be converted to a {term}`IRI` and to a UUID.  See
  [Identifiers](instances-and-metadata.md#identifiers).

instance
  The basic data object in DLite.  All instances are described by their
  {term}`metadata`, which are instances themselves.  Instances are
  identified by a {term}`UUID`.

instance mapping
  A {term}`mapping` that converts a whole instance of one
  {term}`data model` to an instance of another data model.  Instance
  mappings are implemented by {term}`mapping plugins <mapping plugin>`.
  See [](mappings.md).

IRI
  Internationalized Resource Identifier, a generalisation of a
  {term}`URI` used in RDF and {term}`triplestores <triplestore>`.  Any
  {term}`ID` can be converted to an IRI.  See
  [Identifiers](instances-and-metadata.md#identifiers).

label
  A name that identifies an {term}`instance` within a
  {term}`collection`.

mapping
  A conversion of the data in one or more input instances to an output
  instance.  Mappings are an important mechanism for interoperability.
  DLite has {term}`instance mappings <instance mapping>` and
  {term}`property mappings <property mapping>`.  See [](mappings.md).

mapping plugin
  A plugin that implements an {term}`instance mapping`.  See
  [](plugins.md).

metadata
  A special kind of {term}`instance` that describes other instances.
  Metadata are immutable and have a unique {term}`URI` in addition to
  their {term}`UUID`.

meta-metadata
  {term}`Metadata` that describes metadata, like the
  {term}`entity schema` and the {term}`basic metadata schema`.

property
  A named data item of an {term}`instance`.  A {term}`data model`
  describes each property with a name, type, {term}`shape`, unit and
  description.

property mapping
  A {term}`mapping` that relates the properties of a
  {term}`data model` to concepts in an ontology.  DLite uses property
  mappings to create new instances from existing data.  See
  [](mappings.md).

protocol plugin
  A plugin that transfers raw data to and from a location, for example
  a local file, a web server or a zip archive.  See
  [](../how-to/use-protocols.md) and
  [](../reference/protocol-plugins.md).

relation
  A subject-predicate-object triple, like in RDF, with an optional
  datatype for literal objects.  Relations are immutable.

search path
  A list of directories, files, URLs or glob patterns where DLite looks
  for {term}`data models <data model>`, plugins and templates.  See
  [](../how-to/search-paths.md).

shape
  The {term}`dimensions <dimension>` of an array property, given as a
  list of expressions of the dimension names.

snapshot
  An immutable copy of an {term}`instance` at a given time.  See
  {term}`transaction`.

storage
  A handle to a storage backend, like a file or a database, which is
  opened with a {term}`storage plugin`.

storage plugin
  A plugin that serialises instances to, and parses instances from, a
  given format, like JSON, YAML or a database.  Also called
  {term}`driver`.  See [](plugins.md) and
  [](../reference/storage-plugins.md).

transaction
  An {term}`instance` that refers to an immutable (frozen) parent
  instance.  Transactions keep track of how instances evolve, similar to
  commits in git.  See [](transactions.md).

triplestore
  A database for {term}`relations <relation>` (RDF triples).

type system
  The data types that DLite supports for properties, like integers,
  floats, strings and references to other instances.  See
  [](type-system.md).

URI
  A [uniform resource identifier][URI].  DLite uses URIs as human
  readable identifiers for instances.  They are required for
  {term}`metadata`, and optional for {term}`data instances
  <data instance>`.  The URI of metadata has the form
  `namespace/version/name`.

URL
  A [uniform resource locator][URL], which refers to a resource, like a
  file, a database entry or a web page.  In DLite, a URL may refer to a
  {term}`storage` or to an instance in a storage, using the syntax
  `driver://location?options#fragment`, where `options` and `fragment`
  are optional.  If given, `fragment` is the UUID or URI of an instance.

UUID
  A [universally unique identifier][UUID], which DLite uses to uniquely
  identify instances.  DLite uses the 36-character string representation
  of UUIDs.  For instances with a {term}`URI`, the UUID is calculated
  from the URI.  Otherwise, it is random.
```

[URI]: https://en.wikipedia.org/wiki/Uniform_Resource_Identifier
[URL]: https://en.wikipedia.org/wiki/URL
[UUID]: https://en.wikipedia.org/wiki/Universally_unique_identifier
