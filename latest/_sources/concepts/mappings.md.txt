Mappings
========

Content
-------
  1. [Introduction](#introduction)
  2. [Instance mappings](#instance-mappings)
  3. [Property mappings](#property-mappings)
  4. [Which kind of mapping to choose](#which-kind-of-mapping-to-choose)


Introduction
------------
Mappings convert data described by one datamodel into data described by
another datamodel.  DLite distinguishes between two kinds of mappings:

- **Instance mappings** convert a whole instance of one metadata into an
  instance of another metadata.  They are implemented by *mapping
  plugins*, which may be written in C or Python, and are typically used
  for metadata that represent the same kind of thing at different levels
  of detail.
- **Property mappings** map individual properties between datamodels via
  an ontology, using the [tripper] library.  They make it possible to
  describe *how* the properties of a datamodel correspond to concepts in
  an ontology, and let DLite use these descriptions to automatically
  instantiate new instances from existing data.


Instance mappings
-----------------
An instance mapping plugin converts a sequence of input instances into
an instance of a given output metadata.

Instance mappings are invoked when you ask for an instance of a
metadata that you don't have, for example from a [collection]:

```python
>>> substance = coll.get('C2H6', 'http://onto-ns.com/meta/0.1/Substance')
```

If the instance labelled `'C2H6'` is an instance of some other metadata
(say `Molecule`), DLite looks for mapping plugins that can produce a
`Substance` from it.  If no plugin does it directly, DLite combines
several plugins.  Each plugin has a *cost*, and DLite selects the
combination with the lowest total cost.

See [](../how-to/use-mappings.md) for how to use and write mapping
plugins.


Property mappings
-----------------
Property mappings are based on [tripper] and describe, via an ontology,
how the properties of datamodels correspond to each other.  Combined
with mapping functions, this allows new instances to be automatically
instantiated from data described by other datamodels.

```{image} ../figures/mappings-light.svg
:alt: Property mappings
:class: only-light
:align: center
```
```{image} ../figures/mappings-dark.svg
:alt: Property mappings
:class: only-dark
:align: center
```

_**Figure.** Property mappings.
The properties of the source and target data models map to the same
ontology concept.  DLite finds a mapping route from the source to the
target property, which here includes a mapping function that converts
between units._

Property mappings require the optional dependencies in the `mappings`
extra (most notably [tripper] and [pint]).  Install them with
`pip install DLite-Python[mappings]`.

### How it works

A property mapping is expressed as triples in a triplestore connecting
properties of datamodels to concepts in an ontology.  The example below
(from [examples/mappings]) maps properties of two datamodels to concepts
of the [Elementary Multiperspective Material Ontology (EMMO)] and
provides Python functions for the concepts that require computation:

```python
>>> from tripper import EMMO, Triplestore
>>> import dlite

>>> coll = dlite.Collection()          # our knowledge base
>>> ts = Triplestore(backend="collection", collection=coll)
>>> DON = ts.bind("don", "http://example.com/demo-ontology#")

# Add mappings from the input datamodels -- data provider
>>> ts.map(AT.symbols, DON.ChemicalSymbol)
>>> ts.map(RES.potential_energy, EMMO.PotentialEnergy)
>>> ts.map(RES.forces, EMMO.Force)

# Add mappings to the output datamodel -- modeller
>>> ts.map(MOL.energy, EMMO.PotentialEnergy)
>>> ts.map(MOL.maxforce, DON.MaxForce)

# Add mapping functions -- ontologist
>>> ts.add_function(norm, expects=[EMMO.Force], returns=[DON.ForceNorm])
```

With these mappings in place, an instance of `MOL` can be created
directly from the collection:

```python
>>> molecule, = coll.get_instances(metaid=MOL, property_mappings=True)
```

DLite resolves the mapping routes from the source properties to the
target properties, applies the mapping functions and returns a new
instance with all properties populated.

### Lower-level mapping functions

The `dlite.mappings` module provides the underlying functionality:

- `instance_routes(meta, instances, triplestore)`: returns a dict of
  all possible mapping routes for populating an instance of `meta`.
- `instantiate(meta, instances, triplestore)`: creates a new instance of
  `meta` populated with the selected mapping routes.
- `instantiate_all(meta, instances, triplestore)`: like `instantiate()`,
  but returns a generator over all possible instances.

See the docstrings of these functions for a complete description of
their arguments.  Units are handled with [pint] and shapes with numpy,
so mappings between properties with different units and dimensions are
resolved automatically.

:::{warning}
Some older examples in the repository (under
`examples/dehydrogenation/3-property-mappings/`) refer to a
`make_instance()` function that no longer exists.  Use
`instantiate()` or `coll.get_instances(..., property_mappings=True)`
instead.
:::


Which kind of mapping to choose
--------------------------------

| | Instance mappings | Property mappings |
|---|---|---|
| Granularity | Whole instances | Individual properties |
| Ontology | Not required | Required (tripper/triplestore) |
| Implementation | Mapping plugin (C/Python) | RDF triples + mapping functions |
| Units | Manual | Automatic (pint) |
| Best suited for | Connecting workflows with known datamodels | Semantic interoperability across domains |

In short: use an **instance mapping** when you know both datamodels and
just need to convert between them.  Use **property mappings** when the
correspondences should be expressed with proper semantics, e.g. in a
setting where datamodels and ontologies evolve independently.


[tripper]: https://github.com/EMMC-ASBL/tripper
[pint]: https://pint.readthedocs.io/
[collection]: collections.md
[examples/mappings]: https://github.com/SINTEF/dlite/tree/master/examples/mappings
[Elementary Multiperspective Material Ontology (EMMO)]: https://emmo-repo.github.io/
