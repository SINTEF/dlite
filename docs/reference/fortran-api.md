# Fortran API

The Fortran bindings are provided by the `dlite` module.  This page is
generated from the documentation comments in
[bindings/fortran/dlite.f90][dlite.f90].  See [](../how-to/use-fortran.md)
for how to build and use the bindings, with examples.

```{fortran-module} bindings/fortran/dlite.f90
:passed: dlite_instance=inst dlite_storage=storage
:note-get-set: The type-bound procedures `get()`, `set()`, `get_string()` and `get_pointer()` for property values are generated for all property types and ranks, and are not listed here.  See [Property values](../how-to/use-fortran.md#property-values).
```

[dlite.f90]: https://github.com/SINTEF/dlite/blob/master/bindings/fortran/dlite.f90
