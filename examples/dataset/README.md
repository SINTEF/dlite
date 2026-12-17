Representing DLite datamodels as EMMO datasets
==============================================
This example shows how to use the `dlite.dataset` module to serialise
DLite datamodels and instances to an RDF representation based on
[EMMO], and to load them back again.  This makes it possible to store
datamodels, their semantic documentation (mappings) and the data
itself in a knowledge base, and to query them together with the
ontology.

Run the example with

    python main.py

It requires [tripper] and [rdflib] (`pip install DLite-Python[mappings]`)
and network access, since `dlite.dataset` downloads EMMO when it is
imported.


Representation
--------------
A DLite datamodel is represented as a subclass of `emmo:Dataset`, and each
of its properties as a subclass of `emmo:Datum`, as illustrated in the
figure below for the [`FluidData`] datamodel used in this example.

![EMMO-based representation of a datamodel.](https://raw.githubusercontent.com/SINTEF/dlite/master/docs/_static/dataset-v2.svg)

```yaml
uri: http://onto-ns.org/meta/dlite/0.1/FluidData
meta: http://onto-ns.com/meta/0.3/EntitySchema
description: A dataset describing a fluid.
dimensions:
  ntimes: The number of times the measurements are performed.
  npositions: The number of positions the measurements are performed.
properties:
  LJPotential:
    type: string
    description: Reference to Lennart-Jones potential.
  TemperatureField:
    type: float64
    shape: [ntimes, npositions]
    unit: "°C"
    description: Array of measured temperatures.
```

Everything that is stated in the datamodel is represented automatically:

| Datamodel             | EMMO representation                                         |
|-----------------------|-------------------------------------------------------------|
| datamodel             | subclass of `emmo:Dataset`                                  |
| property              | subclass of `emmo:Datum`, related with `emmo:hasDatum`      |
| property type         | subclass of e.g. `emmo:StringData` or `emmo:DoubleData`     |
| shape and dimensions  | subclass of `emmo:Array` with an ordered list of dimensions |
| unit                  | restriction on `emmo:hasMeasurementUnit`                    |
| description           | `emmo:elucidation`                                          |
| instance              | individual of the dataset class, with its data as JSON      |


Semantic documentation with mappings
------------------------------------
What the datamodel *means* is added with mappings, which are triples
relating the datamodel, its properties or dimensions to ontological
concepts:

```python
mappings = [
    (FLUID,                  EMMO.isDescriptionFor, EMMO.Fluid),
    (FLUID.LJPotential,      EMMO.isDescriptionFor, EMMO.MolecularEntity),
    (FLUID.TemperatureField, MAP.mapsTo,            EMMO.ThermodynamicTemperature),
    (FLUID.ntimes,           MAP.mapsTo,            EMMO.Time),
    (FLUID.npositions,       MAP.mapsTo,            EMMO.PositionVector),
]
```

- `map:mapsTo` states that the property (or dimension) *is* an instance of
  the ontological concept.  It is stored as `rdfs:subClassOf` (`rdf:type`
  for dimensions).
- Other relations, like `emmo:isDescriptionFor`, are stored as OWL
  restrictions.  They describe all instances of the datamodel.


The `dlite.dataset` API
-----------------------
| Function        | Description                                                 |
|-----------------|-------------------------------------------------------------|
| `add_dataset()` | Store a datamodel and its mappings in a triplestore.        |
| `add_data()`    | Store an instance in a triplestore.                         |
| `get_dataset()` | Load a datamodel and its mappings from a triplestore.       |
| `get_data()`    | Load an instance from a triplestore.                        |

The example [main.py](main.py) goes through the following steps:

1. Document the `FluidData` datamodel with mappings and store it with
   `add_dataset()`.
2. Load two instances from [data/fluids.json](data/fluids.json) with the
   DLite json storage plugin and store them with `add_data()`.
3. Add instance-specific relations (which substance each measurement is
   about).
4. Serialise the triplestore to `output/fluid_dataset.ttl`.
5. Load the datamodel, mappings and instances back from the turtle file with
   `get_dataset()` and `get_data()`, and check that they are identical to
   the originals.


Frequently asked questions
--------------------------

### Why are the functions called `add_dataset()` and `add_data()`?
The names follow the EMMO terminology, where a *dataset* is the
representation of a datamodel and *data* is an instance of it.  In
DLite terms, `add_dataset()` stores a datamodel and `add_data()` stores
an instance.  `add_data()` also accepts a datamodel, in which case it
is equivalent to `add_dataset()`.

### Do I need to map the types of the properties?
No.  The type, shape and unit of a property are already given by the
datamodel and are added automatically.  For example, `LJPotential` is
stored as a subclass of `emmo:StringData`, since it is a string in the
datamodel.  Use mappings only for what the datamodel cannot express,
i.e. what the properties mean.  Note that `emmo:String` (a symbolic
entity) and `emmo:StringData` (a data type) are different concepts in
EMMO, so a mapping like `(FLUID.LJPotential, MAP.mapsTo, EMMO.String)`
is not needed and is probably not what you intend.

### Where are the `EMMO` and `MAP` namespaces defined?
`MAP` is predefined in [tripper].  `EMMO` is imported from
`dlite.dataset`.  It downloads EMMO when the module is imported and
resolves labels to EMMO's numerical IRIs, such that you can write
`EMMO.Atom` instead of
`EMMO.EMMO_eb77076b_a104_42ac_a065_798b2d2809ad`.  An unknown label
raises an error, which catches typos early.

```python
>>> from dlite.dataset import EMMO
>>> EMMO.Atom
'https://w3id.org/emmo#EMMO_eb77076b_a104_42ac_a065_798b2d2809ad'

```

Concepts that are not in EMMO (e.g. specific substances like water)
belong in your own application ontology, like the `ex:` namespace in
the example.

### How do I add more data for a datamodel that is already stored?
Use `add_data()` for each new instance.  The datamodel and its
mappings are stored only once.  Call `add_dataset()` with the mappings
*before* adding any instances: if the datamodel is not already in the
triplestore, `add_data()` stores it automatically, but without mappings.

### How do I describe a single instance differently from the others?
The mappings describe the datamodel, i.e. all of its instances.  To add
relations that only apply to a single instance, add ordinary triples
on the IRI returned by `add_data()`:

```python
water_iri = add_data(ts, water)
ts.add_triples([
    (EX.water, RDF.type, EMMO.Fluid),
    (water_iri, EMMO.isDescriptionFor, EX.water),
])
```

Such triples are not returned by `get_data()`, but can be queried
from the triplestore like any other triple, e.g. with
`ts.value(water_iri, EMMO.isDescriptionFor)`.  Note that the `mappings`
argument of `add_data()` is only used when it is given a datamodel.

### Can the data come from a file instead of being hard-coded?
Yes.  The instances can be created in any way DLite supports.  The
example loads them with the json storage plugin, but any storage
plugin, like `csv`, `yaml` or `postgresql`, can be used, as well as
property mappings from other datamodels.

### Why is `get_data()` so fast for instances I have just stored?
`get_data()` returns an instance directly from DLite's in-memory
instance store if it is already loaded.  The example therefore releases
the instances before loading them back, to show that they are really
reconstructed from the triplestore.


See also
--------
- The tests [test_dataset1_save.py] and [test_dataset2_load.py].
- [PR #796], which introduced the `dlite.dataset` module.


[EMMO]: https://github.com/emmo-repo/EMMO
[tripper]: https://github.com/EMMC-ASBL/tripper
[rdflib]: https://rdflib.readthedocs.io/
[`FluidData`]: datamodels/FluidData.json
[test_dataset1_save.py]: https://github.com/SINTEF/dlite/blob/master/bindings/python/tests/test_dataset1_save.py
[test_dataset2_load.py]: https://github.com/SINTEF/dlite/blob/master/bindings/python/tests/test_dataset2_load.py
[PR #796]: https://github.com/SINTEF/dlite/pull/796
