Work with collections
=====================
A collection groups instances under labels and stores relations between
them.  This guide shows the common tasks in Python.  See
[](../concepts/collections.md) for what a collection is and for the
relations DLite adds.


Create a collection and add instances
-------------------------------------
Give the collection a URI if you want to refer to it later, for example
when loading it from a storage with more than one instance:

```python
>>> import dlite
>>> Blob = dlite.get_instance("http://onto-ns.com/meta/0.1/Blob")
>>> sample = Blob(dimensions={"n": 3})
>>> result = Blob(dimensions={"n": 2})

>>> coll = dlite.Collection(id="http://example.com/experiments/exp1")
>>> coll.add("sample", sample)
>>> coll.add("result", result)

```

The labels are local to the collection.  Adding an instance adds the
relations `rdf:type dm:Instance`, `dm:hasUUID` and `dcterms:conformsTo`
for its label.  A frozen instance also gets a `dm:hasHash` relation,
and an instance with a transaction parent gets `prov:wasRevisionOf`.


Get instances
-------------
A collection behaves like a dictionary that maps labels to instances:

```python
>>> len(coll)
2
>>> "sample" in coll
True
>>> sorted(coll.get_labels())
['result', 'sample']
>>> coll.get("sample") == sample
True
>>> coll["result"] == result
True

```

`get_instances()` iterates over the instances, optionally only those of
a given data model:

```python
>>> for inst in coll.get_instances(metaid=Blob):
...     print(inst.dimensions)
{'n': 3}
{'n': 2}

```


Add and query relations
-----------------------
Add your own relations with `add_relation(s, p, o, d=None)`.
Predicates and IRI objects can be CURIEs with the prefixes listed in
[](../concepts/collections.md#semantics-of-a-collection) or full IRIs.
Give the datatype `d` for literal objects:

```python
>>> coll.add_relation("result", "prov:wasDerivedFrom", "sample")
>>> coll.add_relation(
...     "sample", "rdfs:comment", "Measured in the lab", "xsd:string"
... )

```

Query the relations with `None` as a wildcard:

```python
>>> coll.value("result", "prov:wasDerivedFrom")
'sample'
>>> list(coll.get_subjects(p="prov:wasDerivedFrom"))
['result']
>>> coll.get_first_relation(s="sample", p="rdfs:comment")
Relation(s='sample', p='rdfs:comment', o='Measured in the lab', d='xsd:string')

```

`get_relations(s, p, o, d)` iterates over all matching relations as
`(s, p, o)` tuples.


Remove instances and relations
------------------------------
`remove(label)` removes an instance and the relations DLite added for
its label.  Relations you added yourself are kept, so remove them with
`remove_relations()`:

```python
>>> coll.remove("result")
>>> coll.remove_relations(s="result")
>>> coll.remove_relations(s="sample", p="rdfs:comment")
>>> sorted(coll.get_labels())
['sample']

```


Save and load
-------------
By default, `save()` stores the collection together with the instances
it refers to.  Missing hashes of frozen instances are added on save:

```python
>>> coll.save("json", "exp1.json", "mode=w")

```

When loading from a storage with more than one instance, give the ID of
the collection.  The instances are loaded when you access them:

```python
>>> coll2 = dlite.Collection.load(
...     "json", "exp1.json", id="http://example.com/experiments/exp1"
... )
>>> coll2.get("sample").dimensions
{'n': 3}

```

Stored hashes are verified on load, and a warning is issued if an
instance has changed.


Serialise to RDF
----------------
`dlite.rdf` serialises a collection to RDF.  Labels become IRIs of the
form `<collection-iri>#<label>`:

```python
>>> from dlite.rdf import to_rdf
>>> print(to_rdf(coll2, format="turtle"))  # doctest: +SKIP
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix dm: <https://w3id.org/emmo/domain/datamodel#> .
...
<http://example.com/experiments/exp1> a dm:Collection ;
    dcterms:hasPart <http://example.com/experiments/exp1#sample> ;
    dm:hasUUID "11fdd1bf-dc3c-57fe-83fa-f5ef18553e63" .

<http://example.com/experiments/exp1#sample> a dm:Instance ;
    rdfs:label "sample" ;
    dcterms:conformsTo <http://onto-ns.com/meta/0.1/Blob> ;
    dm:hasUUID "..."^^xsd:string .

```

Use `dlite.rdf.from_rdf()` to load it back.  See
[](../concepts/collections.md#serialisation-to-rdf) for the details.
