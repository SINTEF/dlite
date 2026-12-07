"""Test the table storage plugin."""

import math
import shutil
from pathlib import Path

import numpy as np

import dlite
from dlite.testutils import importcheck, importskip, raises

importskip("tablestack")
openpyxl = importcheck("openpyxl")


thisdir = Path(__file__).absolute().parent
indir = thisdir / "input"
outdir = thisdir / "output"


# Load a single CSV file with inferred metadata
inst = dlite.Instance.from_location("table", indir / "table.csv", "mode=r")
assert inst.uri == "table"
assert inst.dimensions == {"nrows": 3}
meta = inst.meta
assert meta.uri.startswith("http://onto-ns.com/meta/1.0/generated_from_csv_")
props = {p.name: p for p in meta.properties["properties"]}
assert list(props) == ["name", "age", "height", "member", "comment"]
assert props["name"].type == "string"
assert props["age"].type == "float64"  # int with missing value
assert props["age"].unit == "year"
assert props["height"].type == "float64"
assert props["height"].unit == "m"
assert props["member"].type == "bool"
assert props["comment"].type == "string"
assert inst.name.tolist() == ["Alice", "Bob", "Carl"]
assert inst.age[:2].tolist() == [42, 33]
assert math.isnan(inst.age[2])
assert np.allclose(inst.height, [1.68, 1.85, 1.72])
assert inst.member.tolist() == [True, False, True]
assert inst.comment.tolist() == ["first", "", "with, comma"]

# Load with explicit id
inst2 = dlite.Instance.from_location(
    "table", indir / "table.csv", "mode=r;id=people"
)
assert inst2.uri == "people"
assert inst2.meta.uri == meta.uri

# Load with explicit metadata.  Columns are mapped by name, so the
# order of the properties doesn't need to match the columns.
Person = dlite.Instance.create_metadata(
    "http://onto-ns.com/meta/0.1/TablePerson",
    [dlite.Dimension("nrows", "Number of persons.")],
    [
        dlite.Property("height", type="float64", shape=["nrows"], unit="m"),
        dlite.Property("name", type="string", shape=["nrows"]),
    ],
    "A person.",
)
# Note that loading "table" again would return the already loaded
# instance with id "table", so we give the new instance another id.
person = dlite.Instance.from_location(
    "table", indir / "table.csv", f"mode=r;meta={Person.uri};id=person"
)
assert person.meta.uri == Person.uri
assert person.name.tolist() == ["Alice", "Bob", "Carl"]

# Missing column for explicit metadata
Bad = dlite.Instance.create_metadata(
    "http://onto-ns.com/meta/0.1/TableBad",
    [dlite.Dimension("nrows", "Number of rows.")],
    [dlite.Property("weight", type="float64", shape=["nrows"])],
    "Bad metadata.",
)
with raises(dlite.DLiteError):
    dlite.Instance.from_location(
        "table", indir / "table.csv", f"mode=r;meta={Bad.uri}"
    )

# Iterate over the storage
with dlite.Storage("table", indir / "table.csv", "mode=r") as s:
    assert s.get_uuids() == [dlite.get_uuid("table")]
    assert len(list(s.instances())) == 1
    assert len(list(s.instances(meta.uri))) == 1
    assert len(list(s.instances("http://onto-ns.com/meta/0.1/*"))) == 0


# Write a single table to CSV and read it back
inst.save("table", outdir / "table.csv", "mode=w")
with open(outdir / "table.csv", encoding="utf-8") as f:
    header = f.readline().strip()
assert header == "name,age [year],height [m],member,comment"
inst3 = dlite.Instance.from_location(
    "table", outdir / "table.csv", "mode=r;id=table3"
)
assert inst3.name.tolist() == inst.name.tolist()
assert inst3.age[:2].tolist() == [42, 33]
assert math.isnan(inst3.age[2])
assert inst3.member.tolist() == [True, False, True]
assert inst3.comment.tolist() == ["first", "", "with, comma"]


# Create another table
Point = dlite.Instance.create_metadata(
    "http://onto-ns.com/meta/0.1/TablePoint",
    [dlite.Dimension("n", "Number of points.")],
    [
        dlite.Property("x", type="int32", shape=["n"], unit="mm"),
        dlite.Property("y", type="float64", shape=["n"], unit="mm"),
    ],
    "A set of points.",
)
points = Point(dimensions={"n": 2}, id="points")
points.x = [1, 2]
points.y = [0.5, 1.5]

Tables = dlite.get_instance("http://onto-ns.com/meta/0.1/Tables")


def check_tables(location, ordered=True):
    """Check that `location` contains the tables "table" and "points".

    If `ordered` is true, also check that the tables are in this order.
    CSV files in a directory are read in alphabetical order.
    """
    names = ["table", "points"]
    with dlite.Storage("table", location, "mode=r") as s:
        uuids = s.get_uuids()
        if ordered:
            assert uuids == [dlite.get_uuid(name) for name in names]
        else:
            assert set(uuids) == {dlite.get_uuid(name) for name in names}
        t = s.load("table")
        assert t.name.tolist() == ["Alice", "Bob", "Carl"]
        p = s.load("points")
        assert p.x.tolist() == [1, 2]
        assert p.y.tolist() == [0.5, 1.5]

    # Load all tables as a Tables instance
    tbls = dlite.Instance.from_location(
        "table", location, "mode=r;tables=true"
    )
    assert tbls.meta.uri == Tables.uri
    assert tbls.dimensions == {"ntables": 2}
    uris = [t.uri for t in tbls.tables]
    assert uris == names if ordered else set(uris) == set(names)

    # Select a table
    t = dlite.Instance.from_location(
        "table", location, "mode=r;table=points"
    )
    assert t.x.tolist() == [1, 2]


# Write multiple tables to CSV, which creates a directory
csvdir = outdir / "tables"
if csvdir.exists():
    shutil.rmtree(csvdir)
with dlite.Storage("table", outdir / "tables.csv", "mode=w") as s:
    s.save(inst)
    s.save(points)
assert (csvdir / "table.csv").exists()
assert (csvdir / "points.csv").exists()
check_tables(outdir / "tables.csv", ordered=False)

# Save a Tables instance
tables = Tables(dimensions={"ntables": 2})
tables.tables = [inst, points]
tables.save("table", outdir / "tables.md", "mode=w")
assert "| Alice" in (outdir / "tables.md").read_text(encoding="utf-8")

# Append to existing storage.  Note that the name of a table in a single
# CSV file is the file stem.
appenddir = outdir / "append"
if appenddir.exists():
    shutil.rmtree(appenddir)
inst.save("table", appenddir / "table.csv", "mode=w")
points.save("table", appenddir / "table.csv", "mode=a")
assert not (appenddir / "table.csv").exists()
assert (appenddir / "table" / "points.csv").exists()
check_tables(appenddir / "table.csv", ordered=False)


# Excel
if openpyxl:
    tables.save("table", outdir / "tables.xlsx", "mode=w")
    check_tables(outdir / "tables.xlsx")

    # Delete a table
    with dlite.Storage("table", outdir / "tables.xlsx", "mode=a") as s:
        s.delete("table")
    with dlite.Storage("table", outdir / "tables.xlsx", "mode=r") as s:
        assert s.get_uuids() == [dlite.get_uuid("points")]


# Instances that are not tables cannot be saved
NotTable = dlite.Instance.create_metadata(
    "http://onto-ns.com/meta/0.1/NotTable",
    [dlite.Dimension("n", "Size."), dlite.Dimension("m", "Other size.")],
    [
        dlite.Property("a", type="int32", shape=["n"]),
        dlite.Property("b", type="int32", shape=["m"]),
    ],
    "Not a table.",
)
nt = NotTable(dimensions={"n": 2, "m": 3})
with raises(dlite.DLiteError):
    nt.save("table", outdir / "nottable.csv", "mode=w")
with raises(dlite.DLiteError):
    Point.save("table", outdir / "nottable.csv", "mode=w")
