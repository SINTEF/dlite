Collections
===========
A collection is a data instance containing a set of (references to) instances and relationships between them and can contain (references to) other collections as well.
It allows providing context to the instances and represent the knowledge of a domain and may e.g. describe where data can be found.

DLite collections are implemented as a list of RDF relations using the vocabulary defined in the [datamodel ontology], which can be seen from the YAML representation of the collection entity:
```yaml
    uri: http://onto-ns.com/meta/0.1/Collection
    description: Metadata description a collection.
    dimensions:
      nrelations: Number of relations.
    properties:
      relations:
        type: relation
        shape: [nrelations]
        description: Array of relations (s-p-o triples with an optional datatype).
```

When instances are added to a collection, they are given a label local
to the collection.

```{image} ../figures/collections-light.svg
:alt: A collection
:class: only-light
:align: center
```
```{image} ../figures/collections-dark.svg
:alt: A collection
:class: only-dark
:align: center
```

_**Figure.** A collection with two labels, `sample` and `result`.
Each label refers to an instance via its UUID (`dm:hasUUID`).
Relations can link labels to each other (`prov:wasDerivedFrom`) and to
ontology concepts (`rdf:type`).
The labels also conform to the data model of their instances
(`dcterms:conformsTo`, not shown)._

See [](../how-to/work-with-collections.md) for how to work with
collections in Python.


Semantics of a collection
-------------------------
The relations of a collection are stored as subject-predicate-object
triples with an optional datatype.
Predicates and IRI objects are written as CURIEs (like `dm:hasUUID`)
or full IRIs.
The datatype is `None` for IRI objects.
For literal objects, it is an XSD datatype (like `xsd:string`) or a
language tag (like `@en`).

When an instance is added to a collection, the following relations are
added to describe it:

| subject | predicate            | object                   | datatype        |
|---------|----------------------|--------------------------|-----------------|
| label   | `rdf:type`           | `dm:Instance`            |                 |
| label   | `dm:hasUUID`         | UUID of the instance     | `xsd:string`    |
| label   | `dcterms:conformsTo` | URI of its metadata      |                 |
| label   | `prov:wasRevisionOf` | URI of its parent        |                 |
| label   | `dm:hasHash`         | hex-encoded SHA3-256 hash | `xsd:hexBinary` |

The `prov:wasRevisionOf` relation is only added if the instance has a
transaction parent (see [transactions]).
Its object is the IRI of the parent, see [IRIs of instances].
That is the URI of the parent or, if the parent has no URI,
`<metadata-uri>/<UUID>`, where `<metadata-uri>` is the URI of the
metadata of the parent and `<UUID>` is the UUID of the parent.
The `dm:hasHash` relation is only added for frozen (immutable) instances.
If it is missing, it is added when the collection is saved.
When a collection is loaded, the stored hashes are verified and a
warning is issued if they don't match.

A subject in a collection is a label if and only if it has the relation
`rdf:type dm:Instance`.
Labels are plain names that are local to the collection.
You can add other relations as well, for example relations between
labels or relations with IRI subjects.

The prefixes used for the predefined relations are:

| prefix    | namespace                                  |
|-----------|--------------------------------------------|
| `dm`      | https://w3id.org/emmo/domain/datamodel#    |
| `rdf`     | http://www.w3.org/1999/02/22-rdf-syntax-ns# |
| `rdfs`    | http://www.w3.org/2000/01/rdf-schema#      |
| `xsd`     | http://www.w3.org/2001/XMLSchema#          |
| `dcterms` | http://purl.org/dc/terms/                  |
| `prov`    | http://www.w3.org/ns/prov#                 |
| `spdx`    | http://spdx.org/rdf/terms#                 |
| `dcat`    | http://www.w3.org/ns/dcat#                 |

### Serialisation to RDF
The `dlite.rdf` module can serialise a collection to RDF and load it
back with `to_rdf()`/`to_graph()` and `from_rdf()`/`from_graph()`.
In RDF:

- The collection is a `dm:Collection` with a `dm:hasUUID` relation.
- The collection IRI is defined as for any instance (see [IRIs of instances]).
  That is its URI or, if the collection has no URI,
  `<metadata-uri>/<UUID>`, where `<metadata-uri>` is the URI of the
  collection entity (`http://onto-ns.com/meta/0.1/Collection`).
- Each label is turned into the IRI `<collection-iri>#<label>`.
  It has an `rdfs:label` annotation with the label and is linked to the
  collection with `dcterms:hasPart`.
- CURIEs are expanded with the prefixes above and the namespaces bound
  in the graph.
- `dm:hasHash` is expanded to an `spdx:checksum` with the algorithm
  `spdx:checksumAlgorithm_sha3_256`.

A subject or IRI object that is neither a label nor an IRI/CURIE, is
serialised as `<collection-iri>#<name>` with a deprecation warning.
This will raise an error from DLite v0.7.0.

### Backward compatibility
Before DLite v0.5.53, collections used the relations `_is-a Instance`,
`_has-uuid`, `_has-meta` and `_has-hash`.
These are converted to the new relations when a collection is loaded,
and a deprecation warning is issued.
Old `_has-hash` relations are dropped, since they were calculated with
the original Keccak padding.
Save the collection again to store it with the new relations.
Support for the old relations will be removed in v0.7.0.


Example
-------

```python
    >>> import dlite

    # Create some instances
    # Since the content of the instances are unimportant, we simply create a
    # Blob metadata (comes with DLite) and create some instances of it.
    >>> Blob = dlite.get_instance('http://onto-ns.com/meta/0.1/Blob')
    >>> blob1 = Blob(dimensions={"n": 2}, id="ex:blob1")
    >>> blob2 = Blob(dimensions={"n": 1}, id="ex:blob2")
    >>> blob3 = Blob(dimensions={"n": 5}, id="ex:blob3")

    # Create a collection
    >>> coll = dlite.Collection(id="ex:coll")

    # Add instances to the collection giving them a local label.
    >>> coll.add(label="blob1", inst=blob1)
    >>> coll.add(label="blob2", inst=blob2)
    >>> coll.add(label="blob3", inst=blob3)

    # Add relations between the instances
    # Here we express that `blob2` and `blob3` are parts of `blob1` as well
    # as that `blob3` is a proper part of `blob2` (note that collections does
    # no perform any reasoning, so it not able to infer that `blob3` must
    # also be a proper part of `blob1`).
    >>> coll.add_relation("blob1", "emmo:hasPart", "blob2")
    >>> coll.add_relation("blob1", "emmo:hasPart", "blob3")
    >>> coll.add_relation("blob2", "emmo:hasProperPart", "blob3")

    # Print the content of the collection
    >>> print(coll)
    {
      "622d1aa3-4233-56bf-bab9-9b9d8c2aeab0":  {
        "uri": "ex:coll",
        "meta": "http://onto-ns.com/meta/0.1/Collection",
        "dimensions": {
          "nrelations": 12
        },
        "properties": {
          "relations": [
            ["blob1", "rdf:type", "dm:Instance"],
            ["blob1", "dm:hasUUID", "a8645591-cc43-563f-8005-8ec63852ab6f", "xsd:string"],
            ["blob1", "dcterms:conformsTo", "http://onto-ns.com/meta/0.1/Blob"],
            ["blob2", "rdf:type", "dm:Instance"],
            ["blob2", "dm:hasUUID", "3fa5a23e-e744-5dd6-94b5-28de06017bef", "xsd:string"],
            ["blob2", "dcterms:conformsTo", "http://onto-ns.com/meta/0.1/Blob"],
            ["blob3", "rdf:type", "dm:Instance"],
            ["blob3", "dm:hasUUID", "f6cc739b-db7a-5fa1-808e-a6788033077d", "xsd:string"],
            ["blob3", "dcterms:conformsTo", "http://onto-ns.com/meta/0.1/Blob"],
            ["blob1", "emmo:hasPart", "blob2"],
            ["blob1", "emmo:hasPart", "blob3"],
            ["blob2", "emmo:hasProperPart", "blob3"]
          ]
        }
      }
    }

```

[datamodel ontology]: https://github.com/emmo-repo/datamodel/
[transactions]: transactions.md
[IRIs of instances]: instances-and-metadata.md#identifiers
