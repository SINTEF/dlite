"""Example: Represent DLite datamodels and instances as EMMO datasets.

This example shows how to use the `dlite.dataset` module to

1. document a DLite datamodel semantically with mappings to EMMO and
   store it as an EMMO dataset in a triplestore,
2. load data from a file and store the instances in the triplestore,
3. add instance-specific relations,
4. serialise the triplestore to a turtle file, and
5. load the datamodel, mappings and instances back from the turtle file.

See README.md for a description.

Note: Importing `dlite.dataset` downloads EMMO, so this example requires
network access.
"""

import gc
from pathlib import Path

import dlite
from dlite.testutils import importskip

importskip("tripper")
importskip("rdflib")

from tripper import DCTERMS, MAP, OWL, RDF, SKOS, Triplestore  # noqa: E402
from tripper.utils import en  # noqa: E402

from dlite.dataset import (  # noqa: E402
    EMMO,
    EMMO_VERSIONIRI,
    TS_EMMO,
    add_data,
    add_dataset,
    get_data,
    get_dataset,
)

thisdir = Path(__file__).resolve().parent
outdir = thisdir / "output"
outdir.mkdir(exist_ok=True)

# Make the FluidData datamodel available to DLite
dlite.storage_path.append(thisdir / "datamodels" / "*.json")
Fluid = dlite.get_instance("http://onto-ns.org/meta/dlite/0.1/FluidData")


# 1. Document the datamodel and store it as an EMMO dataset
# =========================================================
ts = Triplestore(backend="rdflib")

# Namespace for our application ontology and namespace for referring
# to the datamodel and its properties
EX = ts.bind("ex", "https://w3id.org/emmo/application/ex/0.1/")
FLUID = ts.bind("fluid", "http://onto-ns.org/meta/dlite/0.1/FluidData#")

# Mappings that semantically document the datamodel.
#
#   - `map:mapsTo` says that a property (or dimension) *is* an instance
#     of the given ontological concept.  It is stored as
#     `rdfs:subClassOf` (or `rdf:type` for dimensions).
#   - Other relations, like `emmo:isDescriptionFor`, are stored as-is
#     (as OWL restrictions).
#
# Note that we do not need to map the property types (like string or
# float64).  They are already given by the datamodel and are added
# automatically (e.g. `LJPotential` becomes a subclass of emmo:StringData).
mappings = [
    (FLUID,                  EMMO.isDescriptionFor, EMMO.Fluid),
    (FLUID.LJPotential,      EMMO.isDescriptionFor, EMMO.MolecularEntity),
    (FLUID.TemperatureField, MAP.mapsTo,            EMMO.ThermodynamicTemperature),
    (FLUID.ntimes,           MAP.mapsTo,            EMMO.Time),
    (FLUID.npositions,       MAP.mapsTo,            EMMO.PositionVector),
]

# Store the datamodel together with its mappings.  This must be done
# before storing any instances of it, since `add_data()` would
# otherwise store the datamodel without the mappings.
dataset_iri = add_dataset(ts, Fluid, iri=EX.FluidData, mappings=mappings)
print(f"Stored datamodel as dataset: {dataset_iri}")


# 2. Load data from file and store the instances
# ==============================================
# The data is read with the DLite json storage plugin.  Any DLite
# storage plugin (csv, yaml, postgresql, ...) can be used here.
datafile = thisdir / "data" / "fluids.json"
water = dlite.Instance.from_location("json", datafile, id="water-measurement")
acetone = dlite.Instance.from_location(
    "json", datafile, id="acetone-measurement"
)

# Each instance is stored as an individual of the dataset class, with
# its data as a JSON literal.  The same function is used for adding any
# number of new instances of a datamodel that is already in the
# triplestore.
water_iri = add_data(ts, water)
acetone_iri = add_data(ts, acetone)
print(f"Stored instance: {water_iri}")
print(f"Stored instance: {acetone_iri}")


# 3. Add instance-specific relations
# ==================================
# The mappings in step 1 describe the datamodel (the class level) and
# are therefore shared by all its instances.  Relations that are specific
# to a single instance are added as ordinary triples on the IRI returned
# by `add_data()`.  Here we state which substance each measurement is about.
ts.add_triples([
    (EX.water, RDF.type, EMMO.Fluid),
    (EX.water, DCTERMS.title, en("Water")),
    (EX.acetone, RDF.type, EMMO.Fluid),
    (EX.acetone, DCTERMS.title, en("Acetone")),
    (water_iri, EMMO.isDescriptionFor, EX.water),
    (acetone_iri, EMMO.isDescriptionFor, EX.acetone),
])


# 4. Save the triplestore to a turtle file
# ========================================
# Declare our namespace as an application ontology importing EMMO
ts.add_triples([
    (str(EX).rstrip("/#"), RDF.type, OWL.Ontology),
    (str(EX).rstrip("/#"), DCTERMS.title,
     en("Example application ontology with a fluid dataset.")),
    (str(EX).rstrip("/#"), OWL.imports, EMMO_VERSIONIRI),
])
ttlfile = outdir / "fluid_dataset.ttl"
ts.serialize(ttlfile)
print(f"Saved triplestore to {ttlfile}")

# Keep the hashes for checking the round trip below and release the
# instances, such that they are really loaded from the triplestore
water_hash = water.get_hash()
acetone_hash = acetone.get_hash()
water_uuid = water.uuid
del water, acetone
gc.collect()
assert not dlite.has_instance(water_uuid, check_storages=False)


# 5. Load the datamodel, mappings and instances from the turtle file
# ==================================================================
ts2 = Triplestore(backend="rdflib")
ts2.parse(ttlfile)

Fluid2, mappings2 = get_dataset(ts2, iri=EX.FluidData)
assert Fluid2.get_hash() == Fluid.get_hash()
print(f"Loaded datamodel: {Fluid2.uri}")


def label(iri):
    """Return a readable label for `iri` (EMMO IRIs are numerical)."""
    if str(iri).startswith(str(MAP)):
        return f"map:{str(iri)[len(str(MAP)):]}"
    lbl = TS_EMMO.value(iri, SKOS.prefLabel, default=None)
    return f"emmo:{lbl}" if lbl else str(iri).rsplit("/", 1)[-1]


print("Loaded mappings:")
for s, p, o in sorted(mappings2):
    print(f"  {label(s):28s} {label(p):22s} {label(o)}")

water2, _ = get_data(ts2, iri=water_iri)
acetone2, _ = get_data(ts2, iri=acetone_iri)
assert water2.get_hash() == water_hash
assert acetone2.get_hash() == acetone_hash
print(f"Loaded instance {water2.uri}: LJPotential={water2.LJPotential}")
print(f"Loaded instance {acetone2.uri}: LJPotential={acetone2.LJPotential}")

# The instance-specific relations are ordinary triples in the triplestore
assert ts2.value(water_iri, EMMO.isDescriptionFor) == EX.water
