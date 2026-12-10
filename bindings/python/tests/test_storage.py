"""Test storages."""
import json
import math
import warnings
from pathlib import Path

import numpy as np

import dlite
from dlite.testutils import importcheck, raises
from dlite.protocol import Protocol, archive_extract

yaml = importcheck("yaml")
requests = importcheck("requests")


thisdir = Path(__file__).absolute().parent
outdir = thisdir / "output"
indir = thisdir / "input"
entitydir = thisdir / "entities"
plugindir = thisdir / "plugins"
dlite.storage_path.append(entitydir / "*.json")
dlite.python_storage_plugin_path.append(plugindir)

url = f"json://{entitydir}/MyEntity.json"


# Load metadata (i.e. an instance of meta-metadata) from url
s = dlite.Storage(url)
myentity = dlite.Instance.from_storage(
    s, "http://onto-ns.com/meta/0.1/MyEntity"
)
del s

with dlite.Storage(url) as s2:
    myentity2 = dlite.Instance.from_storage(
        s2, "http://onto-ns.com/meta/0.1/MyEntity"
    )


# Create an instance
inst = myentity(dimensions=[2, 3], id="http://data.org/my-data")
inst["a-bool-array"] = True, False
inst["a-relation"] = "subj", "pred", "obj"
inst["a-relation-array"] = [
    ("s1", "p1", "o1"),
    ("s2", "p2", "o2"),
]
assert np.all(inst["a-bool-array"] == [True, False])
assert inst["a-relation"] == dlite.Relation("subj", "pred", "obj")
assert np.all(inst["a-relation-array"] == [
    dlite.Relation("s1", "p1", "o1"),
    dlite.Relation("s2", "p2", "o2"),
])

# Test Storage.save()
with dlite.Storage("json", outdir / "test_storage_tmp.json", "mode=w") as s:
    s.save(inst)

# Test Storage.save() with options given as dict
with dlite.Storage("json", outdir / "test_storage_tmp2.json", {"mode": "w"}) as s:
    s.save(inst)

# Test query


# Test from_bytes()
mturk_bytes = '''{"9b256962-8c81-45f0-949c-c9d10b44050b": {
  "meta": "http://onto-ns.com/meta/0.1/Person",
  "dimensions": {"N": 2},
  "properties": {
    "name": "Mechanical Turk",
    "age": 83,
    "skills": ["chess", "cheating"]
  }
}}'''.encode()
mturk = dlite.Instance.from_bytes("json", mturk_bytes)
assert mturk.name == "Mechanical Turk"

# ...also test with options even though they will have not effect
mturk2 = dlite.Instance.from_bytes("json", mturk_bytes, options="mode=r")
assert mturk2.name == "Mechanical Turk"




# Test to_bytes()
assert inst.to_bytes("json").decode() == str(inst)
assert inst.to_bytes("json", options="").decode() == str(inst)
s0 = inst.to_bytes("json", options="").decode()
assert s0.startswith("{\n  \"0cd33859-")
s1 = inst.to_bytes("json", options="indent=2").decode()
assert s1.startswith("  {\n    \"0cd33859-")
s2 = inst.to_bytes("json", options="single=true").decode()
assert s2.startswith("{\n  \"uri\":")
s3 = inst.to_bytes("json", options="uri-key=true").decode()
assert s3.startswith("{\n  \"http://data.org/my-data\":")
s4 = inst.to_bytes("json", options="single=true;with-uuid=true").decode()
assert s4.startswith("{\n  \"uri\": \"http://data.org/my-data\",\n  \"uuid\":")

# Test to_bytes() with options given as dict
s5 = inst.to_bytes("json", {"single": "true"}).decode()
assert s5 == s2

# Test non-finite floats.  They should be serialised as "NaN",
# "Infinity" and "-Infinity", which are understood by Python's json
# module (as opposed to "nan" and "inf" produced by C's printf).
inst["a-float"] = float("nan")
inst["a-float64-array"][0] = float("inf")
inst["a-float64-array"][1] = float("-inf")
s6 = inst.to_bytes("json", options="single=true").decode()
assert '"a-float": NaN' in s6
assert '"a-float64-array": [Infinity, -Infinity' in s6
d = json.loads(s6)  # must be parseable with the json module
assert math.isnan(d["properties"]["a-float"])
assert math.isinf(d["properties"]["a-float64-array"][0])
assert math.isinf(d["properties"]["a-float64-array"][1])

# Test compact-rel option (`compact` is a deprecated alias for it)
s7 = inst.to_bytes("json", options="single=true;compact-rel=true").decode()
s8 = inst.to_bytes("json", options="single=true;compact=true").decode()
assert s7 == s8
assert s8 != s6  # the compact-rel option should make a difference

# Test the `listformat` option.  Metadata dimensions and properties
# should be written as lists, always using the "shape" key.
def check_listformat(d):
    """Check that metadata dict `d` is in list format."""
    assert isinstance(d["dimensions"], list)
    assert isinstance(d["properties"], list)
    for prop in d["properties"]:
        assert "name" in prop
        assert "dims" not in prop
    assert any("shape" in prop for prop in d["properties"])


def check_dictformat(d):
    """Check that metadata dict `d` is in dict format."""
    assert isinstance(d["dimensions"], dict)
    assert isinstance(d["properties"], dict)


check_dictformat(json.loads(myentity.to_bytes("json")))
check_listformat(json.loads(myentity.to_bytes("json", "listformat=true")))
check_dictformat(myentity.asdict())
check_listformat(myentity.asdict(listformat=True))
check_dictformat(json.loads(myentity.asjson()))
check_listformat(json.loads(myentity.asjson(listformat=True)))

# Deprecated aliases for `listformat`
with dlite.HideDLiteWarnings():
    assert myentity.to_bytes("json", "arrays=true") == myentity.to_bytes(
        "json", "listformat=true"
    )
with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    assert myentity.asdict(soft7=False) == myentity.asdict(listformat=True)
    assert myentity.asjson(with_arrays=True) == myentity.asjson(
        listformat=True
    )
    assert myentity.asjson(soft7=False) == myentity.asjson(listformat=True)

if yaml:
    import yaml as pyyaml

    check_dictformat(pyyaml.safe_load(bytes(myentity.to_bytes("yaml"))))
    check_listformat(
        pyyaml.safe_load(bytes(myentity.to_bytes("yaml", "listformat=true")))
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        assert myentity.to_bytes("yaml", "soft7=false") == myentity.to_bytes(
            "yaml", "listformat=true"
        )

# FIXME: Add test for the `no-parent` option.


# Test json
print("--- testing json")
myentity.save(f"json://{outdir}/test_storage_myentity.json?mode=w")
inst.save(f"json://{outdir}/test_storage_inst.json?mode=w")
rel1 = inst["a-relation"].aspreferred()
del inst
inst = dlite.Instance.from_url(
    f"json://{outdir}/test_storage_inst.json#http://data.org/my-data"
)
rel2 = inst["a-relation"].aspreferred()
assert rel1 == rel2


# Test yaml
if yaml:
    print('--- testing yaml')
    inst.save(f"yaml://{outdir}/test_storage_inst.yaml?mode=w")
    del inst
    inst = dlite.Instance.from_url(
        f"yaml://{outdir}/test_storage_inst.yaml#http://data.org/my-data"
    )

    # test help()
    expected = """\
DLite storage plugin for YAML.

Opens `location`.

Arguments:
    location: Path to YAML file.
    options: Supported options:
    - `mode`: Mode for opening.  Valid values are:
        - `a`: Open for writing, add to existing `location` (default).
        - `r`: Open existing `location` for reading.
        - `w`: Open for writing. If `location` exists, it is truncated.
    - `listformat`: Whether to save metadata in list format
        instead of dict format (default: false).
    - `single`: Whether to save in single-instance form.
    - `with-uuid`: Whether to include UUID when saving.
    - `with-meta`: Whether to always include "meta" (even for
        metadata).
    - `with_parent`: Whether to include parent info for transactions.
    - `uri-key`: Whether the URI is the preferred keys in
        multi-instance format.

    The option names `with_uuid`, `with_meta` and `urikey` are
    deprecated aliases for `with-uuid`, `with-meta` and `uri-key`,
    respectively.  The option `soft7` is a deprecated (negated) alias
    for `listformat`.
"""
    s = dlite.Storage(
        "yaml", outdir / "test_storage_inst.yaml", options="mode=a"
    )
    assert s.help().strip() == expected.strip()

    # Test delete()
    assert len(s.get_uuids()) == 1
    s.delete(inst.uri)
    assert len(s.get_uuids()) == 0

    # Test to_bytes()/from_bytes()
    data = inst.to_bytes("yaml")
    data2 = data.replace(b"my-data", b"my-data2").replace(
        dlite.get_uuid("http://data.org/my-data").encode(),
        dlite.get_uuid("http://data.org/my-data2").encode()
    )
    assert data2.startswith(b"uri: http://data.org/my-data2")

    inst2 = dlite.Instance.from_bytes("yaml", data2)
    assert inst2.uuid != inst.uuid
    assert inst2.get_hash() == inst.get_hash()

    # Test to_bytes() with options
    data3 = inst.to_bytes("yaml", options="single=false")
    assert data3.startswith(b"0cd33859-7d57-5774-8502-bd95ba61aecf")

    s.flush()  # avoid calling flush() when the interpreter is teared down


# Test rdf
try:
    print("--- testing rdf")
    inst.save(
        f"rdf:{outdir}/db.xml?mode=w;"
        "store=file;"
        f"filename={outdir}/test_storage_inst.ttl;"
        "format=turtle"
    )
except (dlite.DLiteUnsupportedError, dlite.DLiteStorageOpenError):
    print("    skipping rdf test")
else:
    # del inst
    # FIXME: read from inst.ttl not db.xml
    inst3 = dlite.Instance.from_url(
        "rdf://{outdir}/db.xml#http://data.org/my-data"
    )

    with raises(dlite.DLiteIOError):
        inst.save(
            f"rdf://{outdir}/db.xml?mode=w;"
            "store=file;"
            f"filename={outdir}/non-existing/test_storage_inst.ttl;"
            "format=turtle"
        )


# Tests for issue #587
if yaml:
    bytearr = inst.to_bytes("yaml")
    #print(bytes(bytearr).decode())

with raises(dlite.DLiteError):
    inst.to_bytes("hdf5")


s = dlite.Storage("json", f"{indir}/persons.json", "mode=r")


assert len(list(s.instances())) == 5
assert len(list(s.instances("xxx"))) == 0
assert len(list(s.instances("http://onto-ns.com/meta/0.1/Person"))) == 3
assert len(list(s.instances("http://onto-ns.com/meta/0.1/SimplePerson"))) == 2
for inst in s.instances("http://onto-ns.com/meta/0.1/SimplePerson"):
    assert inst.meta.uri == "http://onto-ns.com/meta/0.1/SimplePerson"

# The iterator returned by instances() must be its own iterator.  The
# iterator keeps a reference to the storage, so if iter() returns a
# new object, the original iterator may be freed while in use.
it = s.instances()
assert iter(it) is it
del it

iter = s.instances()
#insts = list(iter)
inst = iter.next()

iter2 = s.instances()
for i in range(6):
    print(iter2.next())


# Test URL versions of dlite.Instance.save()
Blob = dlite.get_instance("http://onto-ns.com/meta/0.1/Blob")
blob = Blob([3], id="myblob")
blob.content = b'abc'
blob.save(f"file+json://{outdir}/blob1.json?mode=w")
blob.save(f"file://{outdir}/blob2.txt?driver=json;mode=w")
blob.save(f"file://{outdir}/blob3.json?mode=w")
blob.save(f"json://{outdir}/blob4.json?mode=w")
t1 = (outdir/"blob1.json").read_text()
t2 = (outdir/"blob2.txt").read_text()
t3 = (outdir/"blob3.json").read_text()
t4 = (outdir/"blob4.json").read_text()
assert t2 == t1
assert t3 == t1
assert (
    t4.replace(" ", "").replace("\n", "") ==
    t1.replace(" ", "").replace("\n", "")
)


# Test plugin that only defines to_bytes() and from_bytes()
txt = dlite.Storage.plugin_help("bufftest")
assert txt == "Test plugin that represents instances as byte-encoded json."
buf = inst.to_bytes("bufftest")
assert buf == str(inst).encode()


# Test loading instance by id
with dlite.Storage("json", indir / "persons.json"):
    ada = s.load("Ada")
