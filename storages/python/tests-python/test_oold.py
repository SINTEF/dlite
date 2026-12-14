"""Test the OO-LD storage plugin 'oold.py'."""
import json
from pathlib import Path

import numpy as np

import dlite
from dlite.testutils import importcheck, raises

jsonschema = importcheck("jsonschema")
rdflib = importcheck("rdflib")
yaml = importcheck("yaml")


thisdir = Path(__file__).resolve().parent
indir = thisdir / "input" / "oold"
outdir = thisdir / "output"
outdir.mkdir(exist_ok=True)


# A data model using all the basic DLite types
AllTypes = dlite.Instance.from_dict(
    {
        "uri": "http://onto-ns.com/meta/0.1/OoldAllTypes",
        "description": "Data model using all basic DLite types.",
        "dimensions": {"N": "First dimension.", "M": "Second dimension."},
        "properties": {
            "flag": {"type": "bool", "description": "A boolean."},
            "i8": {"type": "int8", "description": "A small integer."},
            "u16": {"type": "uint16"},
            "length": {"type": "float32", "unit": "m"},
            "name": {"type": "string", "description": "A string."},
            "code": {"type": "string5", "description": "Fixed string."},
            "data": {"type": "blob4"},
            "other": {
                "type": "ref",
                "$ref": "http://onto-ns.com/meta/0.1/OoldAllTypes",
            },
            "rel": {"type": "relation"},
            "matrix": {
                "type": "float64",
                "shape": ["N", "M"],
                "unit": "kg",
                "description": "A matrix.",
            },
            "labels": {"type": "string", "shape": ["N"]},
        },
    }
)


# ---------------------------------------------------------------------
# Metadata <-> OO-LD schema
# ---------------------------------------------------------------------
buf = AllTypes.to_bytes("oold")
schema = json.loads(buf)
assert schema["$schema"] == "https://oo-ld.org/latest/meta/oold-meta-schema.json"
assert schema["$id"] == AllTypes.uri
assert schema["x-oold-uuid"] == AllTypes.uuid
assert schema["x-oold-instance-rdf-type"] == [AllTypes.uri]
assert schema["title"] == "OoldAllTypes"
assert schema["type"] == "object"

# Property IRIs and JSON-LD term definitions
ctx = schema["@context"]
assert ctx["id"] == "@id"
assert ctx["flag"] == f"{AllTypes.uri}#flag"
assert ctx["other"] == {"@id": f"{AllTypes.uri}#other", "@type": "@id"}
assert ctx["matrix"]["@container"] == "@list"

# JSON Schema of the properties
props = schema["properties"]
assert props["id"] == {
    "type": "string", "format": "iri", "description": "IRI of the instance."
}
assert props["flag"]["type"] == "boolean"
assert props["i8"]["minimum"] == -128 and props["i8"]["maximum"] == 127
assert props["u16"]["minimum"] == 0 and props["u16"]["maximum"] == 65535
assert props["length"]["type"] == "number"
assert props["length"]["x-dlite-unit"] == "m"
assert props["code"]["maxLength"] == 5
assert props["data"]["contentEncoding"] == "base16"
assert props["other"]["x-oold-range"] == AllTypes.uri
assert props["matrix"]["type"] == "array"
assert props["matrix"]["items"]["type"] == "array"
assert props["matrix"]["items"]["items"]["type"] == "number"
assert props["matrix"]["x-dlite-shape"] == ["N", "M"]
assert schema["x-dlite-dimensions"] == {
    "N": "First dimension.", "M": "Second dimension."
}

# Validate the generated schemas against the OO-LD meta-schema
if jsonschema:
    from referencing import Registry, Resource

    metaschemas = [
        json.loads(p.read_text()) for p in (indir / "meta").glob("*.json")
    ]
    registry = Registry().with_resources(
        (d["$id"], Resource.from_contents(d)) for d in metaschemas
    )
    oold_meta_schema = next(
        d for d in metaschemas if d["$id"] == schema["$schema"]
    )
    validator = jsonschema.Draft202012Validator(
        oold_meta_schema, registry=registry
    )
    validator.validate(schema)
    validator.validate(
        json.loads(dlite.get_instance(dlite.ENTITY_SCHEMA).to_bytes("oold"))
    )
    validator.validate(json.loads((indir / "Person.schema.json").read_text()))

# Round trip.  Use a new URI, since metadata are immutable.
schema2 = dict(schema, **{"$id": "http://onto-ns.com/meta/0.1/OoldAllTypes2"})
AllTypes2 = dlite.Instance.from_bytes("oold", json.dumps(schema2).encode())
assert AllTypes2.is_meta
d1 = AllTypes.asdict(single=True)
d2 = AllTypes2.asdict(single=True)
for d in (d1, d2):
    d.pop("uri")
    d.pop("uuid", None)
d2["properties"]["other"]["ref"] = d1["properties"]["other"]["ref"]
assert d2 == d1


# ---------------------------------------------------------------------
# Data instance <-> OO-LD instance
# ---------------------------------------------------------------------
inst = AllTypes(dimensions={"N": 2, "M": 3}, id="http://example.com/inst1")
inst.flag = True
inst.i8 = -3
inst.u16 = 300
inst.length = 1.5
inst.name = "Ada"
inst.code = "abcde"
inst.data = b"\x01\x02\xfe\xff"
inst.rel = dlite.Relation("a", "b", "c")
inst.matrix = [[1, 2, 3], [4, 5, 6]]
inst.labels = ["x", "y"]

inst2 = AllTypes(dimensions={"N": 0, "M": 4})  # dimensions not inferrable
inst2.other = inst
inst.other = inst2

doc = json.loads(inst.to_bytes("oold"))
assert doc["@context"] == AllTypes.uri
assert doc["$schema"] == AllTypes.uri
assert doc["id"] == "http://example.com/inst1"
assert doc["type"] == AllTypes.uri
assert isinstance(doc["length"], float)
assert doc["flag"] is True
assert doc["data"] == "0102feff"
assert doc["rel"] == ["a", "b", "c"]
assert doc["matrix"] == [[1, 2, 3], [4, 5, 6]]
assert doc["other"] == f"urn:uuid:{inst2.uuid}"
assert "x-dlite-dimensions" not in doc  # dimensions can be inferred

doc2 = json.loads(inst2.to_bytes("oold"))
assert doc2["id"] == f"urn:uuid:{inst2.uuid}"
assert doc2["other"] == "http://example.com/inst1"
assert doc2["x-dlite-dimensions"] == {"N": 0, "M": 4}

# Inline context
doc3 = json.loads(inst.to_bytes("oold", options="inline-context=true"))
assert doc3["@context"] == schema["@context"]

# Validate the OO-LD instance against the OO-LD schema
if jsonschema:
    jsonschema.Draft202012Validator(schema).validate(doc)
    jsonschema.Draft202012Validator(schema).validate(doc2)
    bad = dict(doc, i8=1000)
    with raises(jsonschema.ValidationError):
        jsonschema.Draft202012Validator(schema).validate(bad)

# The OO-LD instance is valid JSON-LD with the DLite property IRIs
if rdflib:
    g = rdflib.Graph()
    g.parse(data=json.dumps(doc3), format="json-ld")
    s = rdflib.URIRef("http://example.com/inst1")
    assert (s, rdflib.RDF.type, rdflib.URIRef(AllTypes.uri)) in g
    assert g.value(s, rdflib.URIRef(f"{AllTypes.uri}#name")).value == "Ada"
    assert g.value(s, rdflib.URIRef(f"{AllTypes.uri}#other")) == rdflib.URIRef(
        f"urn:uuid:{inst2.uuid}"
    )

# Round trip of data instances
del inst, inst2
new = dlite.Instance.from_bytes("oold", json.dumps(doc).encode())
assert new.uri == "http://example.com/inst1"
assert new.flag == True
assert new.i8 == -3
assert new.u16 == 300
assert new.length == 1.5
assert new.name == "Ada"
assert new.code == "abcde"
assert bytes(new.data) == b"\x01\x02\xfe\xff"
assert new.rel.s == "a" and new.rel.p == "b" and new.rel.o == "c"
assert np.all(new.matrix == [[1, 2, 3], [4, 5, 6]])
assert new.labels.tolist() == ["x", "y"]

new2 = dlite.Instance.from_bytes("oold", json.dumps(doc2).encode())
assert new2.dimensions == {"N": 0, "M": 4}
assert new2.other.uri == "http://example.com/inst1"

# YAML output
if yaml:
    buf = new.to_bytes("oold", options="format=yaml")
    assert yaml.safe_load(bytes(buf)) == doc


# ---------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------
path = outdir / "test_oold.json"
with dlite.Storage("oold", path, options="mode=w") as s:
    s.save(AllTypes)
    s.save(new)
    s.save(new2)
docs = json.loads(path.read_text())
assert isinstance(docs, list) and len(docs) == 3
assert docs[0]["$id"] == AllTypes.uri

with dlite.Storage("oold", path, options="mode=r") as s:
    uuids = set(s.get_uuids())
    assert uuids == {AllTypes.uuid, new.uuid, new2.uuid}
    assert set(s.get_uuids(AllTypes.uri)) == {new.uuid, new2.uuid}
    assert set(s.get_uuids(dlite.ENTITY_SCHEMA)) == {AllTypes.uuid}
    loaded = s.load(id="http://example.com/inst1")
    assert loaded.uuid == new.uuid
    loaded2 = s.load(id=new2.uuid)
    assert loaded2.dimensions == {"N": 0, "M": 4}

# A single instance is stored as a single document (not a list)
path1 = outdir / "test_oold_single.json"
new.save("oold", path1, options="mode=w")
assert json.loads(path1.read_text())["id"] == "http://example.com/inst1"
assert dlite.Instance.from_location("oold", path1).uuid == new.uuid

# Delete
with dlite.Storage("oold", path, options="mode=a") as s:
    s.delete(new2.uuid)
assert len(json.loads(path.read_text())) == 2


# ---------------------------------------------------------------------
# OO-LD documents not created by DLite
# ---------------------------------------------------------------------
# Schema with a relative `$id`, resolved against the file location
Person = dlite.Instance.from_location("oold", indir / "Person.schema.json")
assert Person.is_meta
assert Person.uri == (indir / "Person.schema.json").as_uri()
assert Person.description == "A person."
assert Person.getprop("name").type == "string"
assert Person.getprop("age").type == "int64"
assert Person.getprop("skills").shape.tolist() == ["n_skills"]
assert Person.getprop("works_for").type == "string"
assert "id" not in [p.name for p in Person.properties["properties"]]

# Instance referring to the schema with a relative IRI
alice = dlite.Instance.from_location("oold", indir / "alice.json")
assert alice.meta.uri == Person.uri
assert alice.uri == "https://example.com/people/alice"
assert alice.name == "Alice"
assert alice.age == 42
assert alice.skills.tolist() == ["chemistry", "violin"]
assert alice.dimensions == {"n_skills": 2}
assert alice.works_for == "https://example.com/companies/acme"

# Unsupported schemas give a clear error.  The exception type is not
# preserved when passing through the C plugin interface, so check the
# message.
try:
    dlite.Instance.from_bytes(
        "oold",
        json.dumps(
            {
                "$id": "https://example.com/Employee.schema.json",
                "@context": {},
                "allOf": [{"$ref": "Person.schema.json"}],
                "properties": {},
            }
        ).encode(),
    )
except dlite.DLiteError as exc:
    assert "inheritance (`allOf`/`$ref`) is not supported" in str(exc)
else:
    assert False, "expected an exception for unsupported schema"
