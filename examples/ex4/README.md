DLite example 4: Fortran
========================

This example shows how to use DLite from Fortran.

The Fortran module `Chemistry` is generated from the data model in
[Chemistry-0.1.json](Chemistry-0.1.json) with `dlite-codegen` and the
`fortran-module` template.
The program in [main.f90](main.f90) uses it to:

- create an alloy with four elements and three phases;
- store it to a json file;
- load it back;
- access the underlying DLite instance with the generic `dlite_instance`
  type.


## Requirements

- DLite installed with the Fortran bindings (configured with
  `-DWITH_FORTRAN=YES`).
- A Fortran 2018 compiler: gfortran 13 or newer, or Intel ifx 2023 or
  newer.
  The example must be compiled with the same compiler as DLite, since
  Fortran module files are compiler-specific.


## Build and run

```sh
mkdir build && cd build
cmake -DDLITE_ROOT=<dlite install prefix> ..
cmake --build .
ctest --output-on-failure
```
