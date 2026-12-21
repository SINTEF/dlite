from pathlib import Path

try:
    import rdflib
except ImportError:
    import sys

    sys.exit(44)

import dlite
from dlite.rdf import to_rdf, from_rdf


thisdir = Path(__file__).resolve().parent
indir = thisdir / "input"

id = "http://onto-ns.com/data#my_test_instance"
inst = from_rdf(indir / "rdf.ttl", id=id)

# Serialise `inst` to string `s`
s = to_rdf(
    inst,
    base_uri="http://onto-ns.com/data#",
    base_prefix="onto",
    include_meta=True,
)

# Check that content matches original serialisation
#with open(indir / "rdf.ttl", "r") as f:
#    orig = f.read()
#assert s == orig

# rdf.ttl uses a deprecated datamodel namespace.  Check that the
# re-serialisation uses the current namespace and can be parsed again.
from dlite.rdf import DM, OLD_DM_NAMESPACES

assert str(DM) in s
assert not any(ns in s for ns in OLD_DM_NAMESPACES)
assert from_rdf(data=s, format="turtle", id=id) == inst


# Test serialising collections (issue #1365)
# ------------------------------------------
import warnings

from rdflib import Graph, Literal, URIRef
from dlite.rdf import DCTERMS, RDFS, SPDX

Blob = dlite.get_instance("http://onto-ns.com/meta/0.1/Blob")
blob1 = Blob(dims={"n": 2}, id="http://example.com/blob1")
blob2 = Blob(dims={"n": 3})
blob2.snapshot()
blob2.freeze()

coll = dlite.Collection("http://example.com/coll")
coll.add("blob1", blob1)
coll.add("blob2", blob2)
coll.add_relation("blob1", "dcterms:relation", "blob2")
coll.add_relation("blob1", "rdfs:comment", "a comment", "@en")
coll.add_relation("blob1", "dm:hasValue", "3", "xsd:integer")
coll.add_relation("http://example.com/a", "rdfs:seeAlso", "ex:b")

ttl = to_rdf(coll)
g = Graph()
g.parse(data=ttl, format="turtle")
C = "http://example.com/coll"
assert (URIRef(C), DCTERMS.hasPart, URIRef(f"{C}#blob1")) in g
assert (URIRef(f"{C}#blob1"), RDFS.label, Literal("blob1")) in g
assert (
    URIRef(f"{C}#blob1"), DCTERMS.relation, URIRef(f"{C}#blob2")
) in g
checksum = g.value(URIRef(f"{C}#blob2"), SPDX.checksum)
if dlite.Behavior.sha3Hash:
    assert g.value(checksum, SPDX.algorithm) == (
        SPDX.checksumAlgorithm_sha3_256
    )
    assert str(g.value(checksum, SPDX.checksumValue)) == blob2.get_hash()
else:
    # Hashes are only stored for standard SHA3-256 hashes
    assert checksum is None

# Round trip
relations = set(coll.get_relations(rettype="T"))
uuid = coll.uuid
hash = coll.get_hash()
del coll
coll2 = from_rdf(data=ttl, format="turtle")
assert isinstance(coll2, dlite.Collection)
assert coll2.uuid == uuid
assert coll2.uri == C
assert set(coll2.get_relations(rettype="T")) == relations
assert coll2.get_hash() == hash

# Subjects that are neither labels nor IRIs/CURIEs are deprecated
coll3 = dlite.Collection()
coll3.add_relation("cat", "rdf:type", "ex:Animal")
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    ttl3 = to_rdf(coll3)
assert any(issubclass(x.category, DeprecationWarning) for x in w)
assert f"<{dlite.COLLECTION_ENTITY}/{coll3.uuid}#cat>" in ttl3

# A collection without URI keeps having no URI after a round trip
uuid3 = coll3.uuid
del coll3
coll3 = from_rdf(data=ttl3, format="turtle")
assert coll3.uuid == uuid3
assert coll3.uri is None
assert coll3.get_first_relation(s="cat").o == "ex:Animal"
