---
html_theme.sidebar_secondary.remove: true
---

# DLite

**A lightweight data-centric framework for semantic interoperability.**

DLite is a framework for describing scientific and engineering data with
simple, self-describing data models.  It moves that data between files,
databases, programming languages and ontologies without losing its
meaning.

```shell
pip install dlite-python[full]
```

```python
import dlite

# Load a data model and create an instance of it
Person = dlite.Instance.from_location("yaml", "Person.yaml", options="mode=r")
holmes = Person(dimensions={"nskills": 2})
holmes.name = "Sherlock Holmes"
holmes.skills = ["observing", "violin"]

# Save the instance in another format
holmes.save("json", "holmes.json", options="mode=w")
```

See the [quickstart](get-started/quickstart.md) for the full example.

```{image} figures/overview-light.svg
:alt: DLite overview
:class: only-light
:align: center
```
```{image} figures/overview-dark.svg
:alt: DLite overview
:class: only-dark
:align: center
```

::::{grid} 1 2 2 3
:gutter: 3

:::{grid-item-card} {fas}`rocket` Get started
:link: get-started/index
:link-type: doc

What DLite is, how to install it, and tutorials to get you going.
:::

:::{grid-item-card} {fas}`lightbulb` Concepts
:link: concepts/index
:link-type: doc

Instances, data models, collections, plugins, mappings and transactions.
:::

:::{grid-item-card} {fas}`list-check` How-to guides
:link: how-to/index
:link-type: doc

Step-by-step guides for common tasks.
:::

:::{grid-item-card} {fas}`book` Reference
:link: reference/index
:link-type: doc

The Python, C and Fortran APIs, plugins, tools and configuration.
:::

:::{grid-item-card} {fas}`code` Development
:link: development/index
:link-type: doc

Build DLite from source and contribute to it.
:::

:::{grid-item-card} {fas}`scale-balanced` License
:link: license
:link-type: doc

DLite is licensed under the MIT license.
:::
::::

```{toctree}
:hidden:

get-started/index
concepts/index
how-to/index
reference/index
development/index
license
```
