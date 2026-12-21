#!/usr/bin/env python
# -*- coding: utf-8 -*-
from pathlib import Path

import dlite
from dlite.testutils import raises


thisdir = Path(__file__).resolve().parent
outdir = thisdir / "output"
indir = thisdir / "input"
entitydir = thisdir / "entities"


# Create collection
coll = dlite.Collection("mycoll")

# Add relations
coll.add_relation("cat", "is-a", "animal")
coll.add_relation("dog", "is-a", "animal")
rel = coll.get_first_relation("dog")
assert rel.s == "dog"
rel = coll.get_first_relation(p="is-a")
assert rel.s == "cat"
assert coll.nrelations == 2
rel = coll.get_first_relation(s="no-such-subject")
assert rel is None

# Create instances
url = f"json://{entitydir}/MyEntity.json?mode=r"
e = dlite.Instance.from_url(url)
inst1 = dlite.Instance.from_metaid(e.uri, [3, 2])
inst2 = dlite.Instance.from_metaid(e.uri, (3, 4), "myinst")

# Add instances
coll.add("inst1", inst1)
coll.add("inst2", inst2)
assert len(coll) == 2
assert coll.has("inst1")
assert not coll.has("inst3")
assert coll.has_id(inst2.uuid)
assert coll.has_id(inst2.uri)
assert not coll.has_id("non-existing-id")

# Save
with dlite.Storage("json", outdir / "coll0.json", "mode=w") as s:
    coll.save(s)
coll.save("json", outdir / "coll1.json", "mode=w")
coll.save(f"json://{outdir}/coll2.json?mode=w")
coll.save(f"json://{outdir}/coll3.json?mode=w", include_instances=False)
data = []
for i in range(3):
    with open(outdir / f"coll{i}.json") as f:
        data.append(f.read())
assert data[1] == data[0]
assert data[2] == data[0]

# Load
with dlite.Storage("json", outdir / "coll0.json", "mode=r") as s:
    coll0 = dlite.Collection.load(s, id="mycoll")
coll1 = dlite.Collection.load(
    "json", outdir / "coll1.json", "mode=r", id=coll.uuid
)
coll2 = dlite.Collection.load(f"json://{outdir}/coll2.json?mode=r#mycoll")
assert coll0 == coll
assert coll1 == coll
assert coll2 == coll

# Check refcount
assert coll._refcount == 4
del coll0
assert coll._refcount == 3

# Remove relation
assert coll.nrelations == 8
coll.remove_relations("cat")
assert coll.nrelations == 7
rel = coll.get_first_relation("dog")
assert rel.s == "dog"

# Remove instance
assert len(coll) == 2
coll.remove("inst2")
assert len(coll) == 1
inst1b = coll.get("inst1")
assert inst1b == inst1
assert inst1b != inst2

# Cannot add an instance with an existing label
with raises(dlite.DLiteValueError):
    coll.add("inst1", inst2)

coll.add("inst1", inst2, force=True)  # forced replacement
assert coll.get("inst1") == inst2
coll.add("inst1", inst1, force=True)  # revert
assert coll.get("inst1") == inst1

# Test convinience functions
i1 = coll.get_id(inst1.uuid)
assert i1 == inst1

assert coll.has("inst1") is True
assert coll.has("inst2") is False
assert coll.has("animal") is False

rel = coll.get_first_relation()
assert rel.s == "dog"
assert rel.p == "is-a"
assert rel.o == "animal"
rel = coll.get_first_relation(p="dcterms:conformsTo")
assert rel.s == "inst1"
assert rel.p == "dcterms:conformsTo"
assert rel.o == "http://onto-ns.com/meta/0.1/MyEntity"

(i1,) = coll.get_instances()
assert i1 == inst1


# We have no collections in the collection
assert not list(coll.get_instances(metaid=dlite.COLLECTION_ENTITY))

(i1,) = coll.get_instances(metaid="http://onto-ns.com/meta/0.1/MyEntity")
assert i1 == inst1

(label1,) = coll.get_labels()
assert label1 == "inst1"

rels = list(coll.get_relations())
assert len(rels) == 4
rels = list(coll.get_relations(p="rdf:type"))
assert len(rels) == 1
rels = list(coll.get_relations(p="_xxx"))
assert len(rels) == 0

assert list(coll.get_subjects()) == ["dog", "inst1", "inst1", "inst1"]
assert list(coll.get_predicates()) == [
    "is-a",
    "rdf:type",
    "dm:hasUUID",
    "dcterms:conformsTo",
]
assert list(coll.get_objects()) == [
    "animal",
    "dm:Instance",
    inst1.uuid,
    inst1.meta.uri,
]


# Test that coll.copy() is a collection
newcoll = coll.copy()
assert isinstance(newcoll, dlite.Collection)

# Test Collection.get() returns the right Instance subclass
coll.add("newcoll", newcoll)
coll.add("meta", newcoll.meta)
assert isinstance(coll["inst1"], dlite.Instance)
assert isinstance(coll["newcoll"], dlite.Collection)
assert isinstance(coll["meta"], dlite.Metadata)


# Test Collection.value()
assert coll.value(s="dog", p="is-a") == "animal"
assert coll.value(p="rdf:type", o="dm:Instance", any=1) == "inst1"
assert coll.value(p="is-a", o="x", default="y", any=1) == "y"
assert coll.value(s="meta", p="dm:hasUUID", d="xsd:string") == (
    "96f31fc3-3838-5cb8-8d90-eddee6ff59ca"
)

with raises(dlite.DLiteTypeError):
    coll.value(s="dog", p="is-a", o="animal")

with raises(dlite.DLiteTypeError):
    coll.value()

with raises(dlite.DLiteLookupError):
    coll.value(s="dog", p="x")

with raises(dlite.DLiteLookupError):
    coll.value(p="rdf:type", o="dm:Instance")

with raises(dlite.DLiteLookupError):
    coll.value(s="meta", p="dm:hasUUID", d="xsd:int")


# String representation
s = str(coll)
print(s)


# Test relations for transaction parents and hashes (issue #1365)
coll2 = dlite.Collection()
mutable = dlite.Instance.from_metaid(e.uri, [1, 1])
coll2.add("mutable", mutable)
assert coll2.get_first_relation(s="mutable", p="dm:hasHash") is None
assert coll2.get_first_relation(s="mutable", p="prov:wasRevisionOf") is None

frozen = dlite.Instance.from_metaid(e.uri, [1, 1])
frozen.snapshot()
frozen.freeze()
coll2.add("frozen", frozen)
rel = coll2.get_first_relation(s="frozen", p="prov:wasRevisionOf")
# The parent IRI always corresponds to the parent UUID.  Its form
# depends on the namespacedID behavior, since that gives the snapshot
# (parent) an URI in the default namespace.
assert dlite.get_uuid(rel.o) == frozen._get_parent_uuid()
if not dlite.Behavior.namespacedID:
    assert rel.o == f"{frozen.meta.uri}/{frozen._get_parent_uuid()}"
assert rel.d is None

# Hashes are only stored for standard SHA3-256 hashes (sha3Hash behavior)
sha3 = dlite.Behavior.sha3Hash
rel = coll2.get_first_relation(s="frozen", p="dm:hasHash")
if sha3:
    assert rel.o == frozen.get_hash()
    assert rel.d == "xsd:hexBinary"
else:
    assert rel is None

# A collection hash doesn't depend on whether the instance hashes are stored
coll3 = dlite.Collection()
coll3.add("frozen", frozen)
hash3 = coll3.get_hash()
coll3.remove_relations(p="dm:hasHash")
assert coll3.get_first_relation(p="dm:hasHash") is None
assert coll3.get_hash() == hash3

# Saving adds missing hashes of frozen instances
coll3.save(f"json://{outdir}/coll_frozen.json?mode=w")
rel = coll3.get_first_relation(s="frozen", p="dm:hasHash")
if sha3:
    assert rel.o == frozen.get_hash()
else:
    assert rel is None
assert coll3.get_hash() == hash3

# ...and they are verified (with a warning on mismatch) when loaded
coll3b = dlite.Collection.from_location(
    "json", outdir / "coll_frozen.json", id=coll3.uuid
)
assert coll3b.get_hash() == hash3

coll2.remove("frozen")
assert coll2.get_first_relation(s="frozen") is None


# Test loading a collection stored with the old relations.
# The old relations are converted to the new ones and the old (Keccak)
# hash is dropped.
# Create the instance with the UUID stored in legacy_coll.json.  It is
# the UUID of "legacy-inst" without the namespacedID behavior.
legacy_inst = dlite.Instance.from_metaid(
    e.uri, [1, 1], id="f08d6d54-69c6-5495-b860-e64d9fd68cf8"
)
legacy = dlite.Collection.from_location(
    "json", indir / "legacy_coll.json",
    id="c5a9c3b6-6a0e-4cbe-9a63-0b8a7bfe5d1a",
)
assert set(legacy.get_relations(rettype="T")) == {
    ("inst", "rdf:type", "dm:Instance", None),
    ("inst", "dm:hasUUID", legacy_inst.uuid, "xsd:string"),
    ("inst", "dcterms:conformsTo", legacy_inst.meta.uri, None),
    ("inst", "has-descr", "test instance", None),
}
assert list(legacy.get_labels()) == ["inst"]
assert legacy["inst"] == legacy_inst
