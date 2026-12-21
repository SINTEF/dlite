# Python API

The Python API is provided by the `dlite` package, which is installed with
`pip install dlite-python`.  The main classes and functions are available
directly from the `dlite` package, while the submodules listed at the
bottom provide additional features.

```{toctree}
:hidden:

dlite
datamodel
dataset
factory
mappings
protocol
rdf
utils
```

| Module | Description |
|--------|-------------|
| [`dlite`](dlite.md) | Instances, metadata, collections, storages and the core API |
| [`dlite.datamodel`](datamodel.md) | Create data models from Python |
| [`dlite.dataset`](dataset.md) | Represent data models and instances as EMMO datasets in RDF, using Tripper |
| [`dlite.factory`](factory.md) | Make DLite-aware subclasses of existing Python classes |
| [`dlite.mappings`](mappings.md) | Mappings between data models via ontological concepts, with unit conversion |
| [`dlite.protocol`](protocol.md) | Transfer data with protocol plugins |
| [`dlite.rdf`](rdf.md) | Represent data models and instances in RDF, using the datamodel ontology |
| [`dlite.utils`](utils.md) | Utility functions |
