Instances and metadata
======================
This page explains how data are represented in DLite: instances,
data models and the metadata hierarchy that describes them.
See [](architecture.md) for an overview of the components of DLite.


Datamodel hierarchy
-------------------

```{image} ../figures/datamodel-hierarchy-light.svg
:alt: Datamodel hierarchy
:class: only-light
:align: center
```
```{image} ../figures/datamodel-hierarchy-dark.svg
:alt: Datamodel hierarchy
:class: only-dark
:align: center
```

_**Figure 1.** Datamodel hierarchy.
The meta-metadata (purple) and the Collection data model are predefined,
while the other data models (blue) and data instances (green) may be
defined by the user.
The data instance `coll` is a collection._

Figure 1 shows the datamodel hierarchy implemented in DLite.
As a user, you will almost always deal with only data models or data
instances, but the hierarchy gives DLite a strong and theoretically
well-defined schema.

An *instance* in DLite is a formal representation of a dataset.  It is
called an instance, because it is an instance of a data model.
This is similar to instances of classes in object oriented programming.

In DLite we often say that an instance is described by its data model
(also called entity for historical reasons).
The DLite data models are themselves formalised and described by their metadata.
Hence, data models are instances, too.

Data models are instances of the *EntitySchema*.
The *EntitySchema* is an instance of the *BasicMetadataSchema*, which is an
instance of itself (meaning that it can be used to describe itself).
Hence, in DLite **everything is an instance**.  This has a practical
implication that the API for instances can be applied to all data models
as well.  Since the BasicMetadataSchema can describe itself, no more
abstraction levels are needed, making the DLite metadata schema
complete and well-defined.

From Figure 1, one can also see that *[collections]* are simply
instances of the *CollectionEntity*.

In DLite all instances that describe other instances (of a lower abstraction
level) are called *metadata*.

Compared to ontologies, *data instances* correspond to OWL individuals
while *data models* correspond to OWL classes.
OWL, which is based on first order logic, does not have concepts corresponding
to the higher abstraction levels of EntitySchema and BasicMetadataSchema.

A (so far unexplored possibility) with such a datamodel hierarchy is
that it can enable cross-platform semantic interoperability between
independent systems that describe their datamodel hierarchies using a
common BasicMetadataSchema.
Of course, this requires a common agreement on the BasicMetadataSchema.


### Data models
A data model contains information about the data that constitutes the
state of the object it describes.
The data model does not contain the actual data, but describes what the
different data fields are, in terms of name, data types, units,
dimensionality etc.
Information about data is often called metadata.
Formal metadata enables for the correct interpretation of a set of
data, which otherwise would be unreadable.

```{image} ../figures/datamodel-anatomy-light.svg
:alt: Anatomy of a data model
:class: only-light
:align: center
```
```{image} ../figures/datamodel-anatomy-dark.svg
:alt: Anatomy of a data model
:class: only-dark
:align: center
```

_**Figure 2.** Anatomy of a data model, written in YAML._

An example of a data model is 'Atom', which can be defined as something
that has a position, an atomic number (which characterizes the
chemical element), mass, charge, etc.
Another example of a completely different kind of data model can be a data
reference-data model with properties such as name, description, license,
access-url, media-type, format, etc. The first data model is suitable as
an object in a simulation code, while the latter is more suitable for
a data catalog distribution description (e.g. [dcat:Distribution]).
Data models allows for describing many aspects of the domain.
While each data model describes a single unit of information, a set of
data models can describe the complete domain.


#### Uniqueness & immutability
To ensure consistency, a data model (or metadata) should never be
changed once published.
They are uniquely identified by their *URI*, which has 3 separate
parts: a namespace, a version number and a name.
An data model named 'Particle' is unlikely to have the same meaning and
the set of parameters across all domains.
In particle physics, it would constitute matter and
radiation, while in other fields the term 'Particle' can be a general
term to describe a small inclusion or innoculant.
For this reason data models have namespaces, similar to how
vocabularies are defined in OWL.
The version number is a pragmatic solution to handle how properties of
a data model might evolve during the development process.
In order to handle different versions of a software, the data model
version number can be used to identify the necessary transformation
(instance mappings) between two versions of a data model.

For example, the URI for the EntitySchema is
http://onto-ns.com/meta/0.3/EntitySchema, with
`http://onto-ns.com/meta` being the namespace, `0.3` the version and
`EntitySchema` the name.
The version should be a [semantic version][SemVer] number of the form
`MAJOR.MINOR[.PATCH[-pre-release]]`, i.e. the PATCH part may be omitted.
DLite warns when metadata with a http(s) URI has a version that doesn't
match this form.
This also makes metadata URIs distinguishable from other URIs, like the
snapshot URI `http://example.com/data/a/snapshot-XXXX`, whose second
last segment `a` is not a version number.
URIs do not have to be resolvable, but it is good practice that they
resolves to their definition.


Data model semantics
--------------------
```{image} ../figures/datamodel-semantics-light.svg
:alt: The DLite data model
:class: only-light
:align: center
```
```{image} ../figures/datamodel-semantics-dark.svg
:alt: The DLite data model
:class: only-dark
:align: center
```

_**Figure 3**. The DLite data model._

The DLite data model is defined by the [Datamodel ontology] and shown
schematically in Figure 3.
In the middle column we have the same hierarchy as shown in Figure 1,
with *instance* as the most general concept.

All data models and metadata have the following fields:
- *uri*: URI that uniquely identifies the data model.
- *uuid*: An UUID calculated as a hash of the *uri*. Used for database lookup.
- *meta*: The URI of the meta-metadata that this metadata is an instance of.
  If omitted, it defaults to the entity schema, which describes data models.
- *description*: A human description of the data model.
- *dimensions*: Common dimension used for array properties.
- *properties*: Descriptions of each of the underlying data properties.
- *relations*: A sequence of RDF subject-predicate-object triples with
  additional documentation.

Properties describe data in terms of keyword-value pairs, dimensions
enable efficient description of multi-dimensional arrays and relations
can describe anything that can be represented in a knowledge base.
Together they provide a general means to describe all types of data
that can be represented digitally.
Note however, that not all metadata uses all of these three ways to
describe their instances.
For example, data models have only dimensions and properties.
Also note that dimensions and properties cannot have the same name, since
they are accessed from the same namespace.


### Dimension
A metadata dimension simply provides a *name* and a human *description* of a
given dimension of an array property.

**Convention**: For metadata schemata, should the dimension names start with an
"n" followed by the name of a property how's length is defined by the dimension.
For example, the dimension that determine the number of properties in a metadata
schema should be named "nproperties".


### Property
A property describes an element or item of an instance and has the following
attributes:
- *name*: a name identifying the property.
- *type*: the type of the described property, f.ex. an integer.
- *$ref*: formally a part of type.
  `$ref` is used together with the "ref" type, which is a special datatype for
  referring to other instances.
- *shape*: The dimensions of multi-dimensional properties.
  This is a list of dimension expressions referring to the dimensions defined above.
  For instance, if a data model have dimensions with names `H`, `K` and `L` and
  a property with shape `["K", "H+1"]`, the property of an instance of this data
  model with dimension values `H=2, K=2, L=6` will have shape `[2, 3]`.
- *unit*: The unit of the property.
- *description*: A human description of the property.

Please note that *dims* is a deprecated alias for *shape*.  It will be removed in v0.7.0.

**Convention**: If a metadata schema has an array property of type 'dimension',
'property' or 'relation', it should be named "dimensions", "properties" and
"relations", respectively.  Their shape should be `["ndimensions"]`,
`["nproperties"]` and `["nrelations"]`, respectively.


### Relation
A RDF subject-predicate-object triplet.
Relations are currently not explored in data models, but are included because of
their generality.
However, relations are heavily used in [collections].


### Identifiers
Every instance is uniquely identified by a [UUID], a string of the form
`xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx` of hexadecimal digits.
An instance may also have a URI (data models always have one).
Instance URIs must not contain a fragment (`#`).

**IDs.**
When creating or looking up an instance, the ID can be given in any of
the forms below.
DLite converts it to a UUID:

| ID form         | Example                                   | UUID                      |
|-----------------|-------------------------------------------|---------------------------|
| (none)          |                                           | random (version 4)        |
| *uuid*          | `0a46cacf-ce65-5b5b-a7d7-ad32deaed748`    | *uuid*                    |
| *uri* / *uuid*  | `http://example.com/0a46cacf-ce65-...`    | *uuid*                    |
| *uri*           | `http://onto-ns.com/meta/0.1/MyDatamodel` | hash of *uri*             |
| *name*          | `aa6060`                                  | hash of *name* (see note) |

where a *name* is any string that is neither a UUID nor a URI.
Hashes are version 5 UUIDs (SHA-1, DNS namespace).
A final `#` or `/` is ignored, so `http://example.com/a`,
`http://example.com/a/` and `http://example.com/a#` are the same ID
(`stripIdSeparator` [behavior]).

Name IDs are convenient, but they must be globally unique and are
considered experimental; prefer URIs.
Unless the `namespacedID` [behavior] is enabled (the default from
v0.6.0), the UUID of a *name* is the hash of the *name* itself and not
of `http://onto-ns.com/data/<name>`.

**IRIs.**
Where an IRI is needed (e.g. in RDF), an instance is identified by:

- its URI, if the URI maps to its UUID;
- otherwise `<metadata-uri>/<uuid>`, e.g.
  `http://onto-ns.com/meta/0.1/MyDatamodel/0a46cacf-ce65-5b5b-a7d7-ad32deaed748`.
  This covers instances without a URI, instances with a *name* ID
  (unless `namespacedID` is enabled) and snapshots of instances without
  a URI (whose URIs have the form `<uuid>/snapshot-XXXX`).

This IRI is returned by `dlite.normalise_instance_id(uuid, uri,
metauri)` and used when instances and [collections] are serialised to
RDF (unless a `base_uri` is given).
When only an ID string is known, `dlite.normalise_id(id)` returns its
IRI, using the default namespace `http://onto-ns.com/data` for UUIDs and
names (e.g. `http://onto-ns.com/data/<uuid>`).
All these IRIs map back to the same UUID, so any of them can be used to
look up the instance.
The tool `dlite-getuuid` converts IDs to UUIDs or IRIs.

**Properties and labels.**
By convention, a property (or dimension) of an instance is identified
by `<instance-iri>#<property-name>` and its definition in the data
model by `<metadata-uri>#<property-name>`.
Labels in a collection are serialised as `<collection-iri>#<label>`.
These IRIs are used when serialising to RDF, but are not IDs: DLite
does not resolve them.
A label identifies the instance within the collection, while the
instance itself is identified by its `dm:hasUUID` relation.



[Background and motivation]: ../get-started/what-is-dlite.md
[features]: ../get-started/what-is-dlite.md
[collections]: collections.md
[dcat:Distribution]: https://www.w3.org/TR/vocab-dcat-3/#Class:Distribution
[UUID]: https://en.wikipedia.org/wiki/Universally_unique_identifier
[SemVer]: https://semver.org/
[Datamodel ontology]: https://github.com/emmo-repo/datamodel
[behavior]: ../how-to/configure-behavior.md

[RFC 3986]: https://datatracker.ietf.org/doc/html/rfc3986
[valid URI]: https://en.wikipedia.org/wiki/Uniform_Resource_Identifier#syntax
[RDF]: https://en.wikipedia.org/wiki/Semantic_triple
[tripper]: https://github.com/EMMC-ASBL/tripper
