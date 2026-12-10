Fortran bindings
================

DLite provides Fortran bindings in the form of the Fortran module `dlite`.
In addition, `dlite-codegen` can generate a Fortran module with a derived
type for a given data model.

Content
-------
  1. [Requirements and installation](#requirements-and-installation)
  2. [Using the bindings in your project](#using-the-bindings-in-your-project)
  3. [Overview](#overview)
  4. [Life time of DLite objects](#life-time-of-dlite-objects)
  5. [Error handling](#error-handling)
  6. [Working with instances](#working-with-instances)
  7. [Storages](#storages)
  8. [Generated modules](#generated-modules)
  9. [Interoperability with C](#interoperability-with-c)
 10. [Known compiler issues](#known-compiler-issues)


Requirements and installation
-----------------------------
The bindings use features from Fortran 2018, most importantly
finalisation of derived types, which handles the reference counting.
The following compilers are supported:

| Compiler     | Minimum version |
|:------------ |:--------------- |
| GNU gfortran | 13              |
| Intel ifx    | 2023            |

Other compilers that fully support Fortran 2018 finalisation may work,
but are not tested.
CMake issues a warning for other compilers or older versions.

Build DLite with the `WITH_FORTRAN` CMake option:

```console
cmake -B build -DWITH_FORTRAN=YES .
cmake --build build
cmake --install build
```

This installs:

- the library `libdlite-fortran` next to the DLite libraries;
- the module files `dlite.mod`, `dlite_capi.mod` and `dlite_strings.mod`
  in `<prefix>/include/dlite/fortran/<compiler>-<major version>`, for
  example `<prefix>/include/dlite/fortran/GNU-14`.

Module files are compiler-specific.
Programs that use the bindings must be compiled with the same compiler
(and major version) as DLite.

The Fortran bindings are not supported on Windows.


Using the bindings in your project
----------------------------------
With CMake, `find_package(dlite)` defines the variables
`DLITE_FORTRAN_MODULE_DIR` and `DLITE_FORTRAN_LIBRARIES` when DLite is
installed with Fortran bindings:

```cmake
find_package(dlite REQUIRED)
include(dliteCodeGen)

# Optional: generate a Fortran module from a data model
dlite_codegen(
  Person.f90
  fortran-module
  json://${CMAKE_CURRENT_SOURCE_DIR}/Person.json?mode=r
)

add_executable(myprog main.f90 Person.f90)
target_include_directories(myprog PRIVATE ${DLITE_FORTRAN_MODULE_DIR})
target_link_libraries(myprog ${DLITE_FORTRAN_LIBRARIES})
```

`DLITE_FORTRAN_MODULE_DIR` is only set if the project uses the same
Fortran compiler and major version as DLite was built with.
Otherwise CMake prints a warning.

Without CMake, add `-I<prefix>/include/dlite/fortran/GNU-14` (or the
directory for your compiler) to the compile
flags and `-L<prefix>/lib -ldlite-fortran -ldlite -ldlite-utils` to the
link flags.

See [ex4] for a complete example.


Overview
--------
The `dlite` module provides three derived types:

- `dlite_instance`: a reference to a DLite instance (a data instance or
  metadata).
- `dlite_storage`: a reference to an open storage.
- `dlite_relation`: a subject-predicate-object relation, with the
  allocatable character components `s`, `p`, `o`, `d` (datatype) and
  `id`.

and the following procedures:

| Procedure                                  | Description |
|:------------------------------------------ |:----------- |
| `dlite_load(url)`                          | Load an instance from `driver://location?options#id`. |
| `dlite_load(storage[, id])`                | Load an instance from an open storage. |
| `dlite_create(metaid, dims[, id])`         | Create a new instance of metadata `metaid`. |
| `dlite_get(id)`                            | Return an instance from the in-memory store or the search paths. |
| `dlite_has(id[, check_storages])`          | Whether an instance with the given id exists. |
| `dlite_from_json(json[, id])`              | Create an instance from a JSON string. |
| `dlite_open(driver, location[, options])`  | Open a storage. |
| `dlite_from_cptr(ptr[, steal])`            | Wrap a C `DLiteInstance` pointer. |
| `dlite_version()`                          | Return the DLite version. |
| `dlite_error(code, msg, stat, errmsg)`     | Report an error, following the conventions of the module. |

A minimal example:

```fortran
program example
  use dlite
  implicit none
  type(dlite_instance) :: inst
  real(8), allocatable :: values(:,:)

  inst = dlite_load('json://data.json?mode=r#my-instance')
  print *, 'Loaded ', inst%uri(), ' of type ', inst%meta_uri()
  call inst%get('values', values)
end program example
```


Life time of DLite objects
--------------------------
`dlite_instance` and `dlite_storage` are references to reference-counted
C objects.
They are managed automatically:

- **Assignment** (`a = b`) makes `a` a new reference to the same
  instance as `b`.
  It does not copy the instance.
  The object that `a` referred to before is released.
- **Going out of scope** releases the reference.
  This happens when a procedure returns, when a `block` ends and when an
  allocatable is deallocated.
- **`release()`** releases the reference explicitly.
  Afterwards `is_associated()` returns `.false.`.
  For storages, `close()` is an alias for `release()`.

A storage is closed and an instance is freed when the last reference
is released.

```fortran
subroutine process(url)
  character(len=*), intent(in) :: url
  type(dlite_instance) :: a, b
  a = dlite_load(url)   ! refcount 1
  b = a                 ! refcount 2: a and b refer to the same instance
  call a%release()      ! refcount 1
end subroutine process  ! b is released here and the instance is freed
```

Note that the Fortran standard does not finalise variables declared in
the main program.
Instances held by main-program variables are therefore not released at
program end, unless you release them explicitly.
Wrap the code in a procedure or a `block` construct if you need them to
be released.


Error handling
--------------
All procedures that can fail take two optional arguments:

- `integer, intent(out), optional :: stat`: set to `DLITE_SUCCESS` (0) on
  success and to a negative DLite error code on failure.
- `character(len=:), allocatable, intent(out), optional :: errmsg`: set
  to the error message on failure.

If `stat` is not given and an error occurs, the error message is
written to standard error and the program stops with `error stop`.
This follows the convention of the Fortran intrinsics:

```fortran
integer :: stat
character(len=:), allocatable :: errmsg

inst = dlite_load('json://missing.json?mode=r', stat=stat, errmsg=errmsg)
if (stat /= DLITE_SUCCESS) then
  print *, 'Cannot load: ', errmsg
end if
```

The error codes are available as named constants, for example
`DLITE_KEY_ERROR` and `DLITE_STORAGE_OPEN_ERROR`.
They correspond to the error codes in `dlite-errors.h` and to the
exceptions in Python (see [Exceptions]).
The messages start with the name of the error, like
`DLiteNameError: ...`.

DLite does not print errors that are returned through `stat`.

When writing libraries on top of the bindings, `dlite_error()` reports
an error following the same convention.


Working with instances
----------------------

### Metadata and dimensions

| Method                          | Description |
|:------------------------------- |:----------- |
| `uuid()`, `uri()`               | UUID and URI of the instance. `uri()` is empty if the instance has no URI. |
| `meta_uri()`, `meta()`          | URI and instance of the metadata. |
| `is_meta()`                     | Whether the instance is metadata. |
| `ndimensions()`, `nproperties()`| Number of dimensions and properties. |
| `dimension_name(i)`, `property_name(i)` | Name of dimension or property `i` (1-based). |
| `has_dimension(name)`, `has_property(name)` | Whether a dimension or property exists. |
| `dimension_size(name)`          | Size of a dimension, as `integer(int64)`. |
| `set_dimension_size(name, n)`   | Resize a dimension. Affected properties are reallocated and new elements are zeroed. Values of multi-dimensional properties where any but the first dimension changes should be considered invalid. |
| `property_shape(name)`          | Shape of a property, as an `integer(int64)` array. |
| `property_type(name)`           | Type name of a property, like `"float64"` or `"string10"`. |
| `to_json([indent])`             | JSON representation of the instance. |
| `save(url)`, `save(storage)`    | Save the instance. |
| `refcount()`, `cptr()`          | Reference count and the underlying C pointer. |

New instances are created with `dlite_create()`.
The dimensions are given in the same order as in the data model:

```fortran
inst = dlite_create('http://onto-ns.com/meta/0.1/Person', [3])
```

### Property values

Property values are copied in and out of the instance with the generic
type-bound procedures `get()` and `set()`:

```fortran
real(8) :: age
character(len=:), allocatable :: name
integer, allocatable :: skills_level(:)

call inst%set('age', 42.0d0)
call inst%get('age', age)
call inst%get_string('name', name)
call inst%get('skills_level', skills_level)
```

The following Fortran types are supported, as scalars and as arrays up
to rank 4:

| Fortran type                                  | DLite types |
|:--------------------------------------------- |:----------- |
| `logical`, `logical(c_bool)`                  | bool |
| `integer(int8)` ... `integer(int64)`          | int, uint, float (set only), blob (see below) |
| `real(real32)`, `real(real64)`                | float, int and uint (get only) |
| `character(len=*)`                            | string, fixstring |
| `type(dlite_instance)`                        | ref |
| `type(dlite_relation)` (scalar and rank 1)    | relation |

Values are converted between integer and floating point kinds.
A conversion that does not fit in the target type fails with
`DLITE_OVERFLOW_ERROR`.
There is no implicit conversion from floating point to integer: getting
a float property into an integer variable, or setting a real value to
an int property, fails with `DLITE_TYPE_ERROR`.
Booleans are only converted to and from booleans.
Unsigned DLite integers are read into signed Fortran integers, so use a
kind that is large enough (for example `integer(int16)` for `uint8`).

Arrays:

- Allocatable arrays passed to `get()` are (re)allocated to the shape of
  the property.
- Arrays passed to `set()` must have the shape of the property.
  A mismatch fails with `DLITE_INDEX_ERROR`.
- Arrays use the **same index order** as the data model.
  A property with shape `["N", "M"]` is accessed as an `(N, M)` array in
  Fortran, and `a(i, j)` in Fortran is `a[i-1][j-1]` in C and Python.
  The bindings convert between the row-major memory layout of DLite and
  the column-major layout of Fortran.

Strings:

- `get()` into a `character(len=n)` variable pads the value with blanks.
  It fails with `DLITE_INDEX_ERROR` if the value is longer than `n`.
- `get_string()` into a `character(len=:), allocatable` variable
  allocates it to the length of the value (for arrays, to the length of
  the longest element).
- `set()` strips trailing blanks, since they are padding in Fortran.
  Setting a value that is too long for a fixed-length string property
  fails with `DLITE_INDEX_ERROR`.

Blobs are accessed as `integer(int8)` arrays with an extra leading
dimension for the bytes.
For example, a scalar `blob16` property is an `integer(int8)` array of
shape `(16)`, and a `blob16` property with shape `["N"]` is an array of
shape `(16, N)`.

References (`ref` properties) are `type(dlite_instance)` values.
Getting a reference creates a new Fortran reference to the referred
instance.

### Zero-copy access

`get_pointer()` returns a Fortran pointer to the property data inside
the instance, without copying.
It requires the exact type of the property (for example
`real(real64)` for `float64`) and is only available for numeric and
bool properties.
Since the data is stored in row-major order, the pointer has the
**reversed** shape: a property with shape `["N", "M"]` gives an
`(M, N)` pointer.

```fortran
real(real64), pointer :: p(:,:)
call inst%get_pointer('matrix', p)
p(j, i) = 1.0d0   ! sets matrix[i-1][j-1]
```

The pointer is valid until the instance is freed or the dimensions of
the instance are changed.


Storages
--------
`dlite_open()` opens a storage and returns a `dlite_storage`:

```fortran
type(dlite_storage) :: storage
character(len=36), allocatable :: uuids(:)

storage = dlite_open('json', 'data.json', 'mode=r')
uuids = storage%uuids()                  ! UUIDs of all instances
uuids = storage%uuids('http://onto-ns.com/meta/0.1/*')  ! glob pattern
inst = storage%load(uuids(1))
call storage%close()
```

| Method              | Description |
|:------------------- |:----------- |
| `is_writable()`     | Whether the storage is opened for writing. |
| `uuids([pattern])`  | UUIDs of the instances whose metadata URI matches the glob pattern. |
| `load([id])`        | Load an instance. Without `id`, the storage must contain exactly one instance. |
| `close()`, `release()` | Release the reference. The storage is closed when the last reference is released. |

Instances are saved with `inst%save(storage)` or
`inst%save('driver://location?options')`.


Generated modules
-----------------
The `fortran-module` template of `dlite-codegen` generates a Fortran
module for a data model.
For a data model named `Person`, it generates the module `Person`
containing:

- the constant `PERSON_URI` with the URI of the data model;
- the derived type `TPerson`, with:
  - a component `instance` of type `dlite_instance`;
  - one `integer(int64)` component per dimension;
  - one component per property, with array properties as allocatable
    arrays;
- the constructor `TPerson(dim1, dim2, ...)`, which sets the dimensions
  and allocates the arrays.

`TPerson` has the following type-bound procedures:

| Procedure                         | Description |
|:--------------------------------- |:----------- |
| `load(url)`, `load(storage[, id])`| Load from a storage into the components. |
| `save(url)`, `save(storage)`      | Copy the components to the instance and save it. |
| `from_instance(inst)`             | Copy the properties of `inst` to the components. |
| `to_instance([inst])`             | Copy the components to `self%instance` (created if needed) and optionally return it. |

The data model is embedded in the generated module.
The first time it is needed, it is looked up in DLite: in memory and in
the storage search path (`DLITE_STORAGES`).
Only if it is not found, it is created from the embedded copy.
Hence, the data model file is not needed at runtime, but a data model
available from DLite takes precedence.

For example, for a data model `Person` with the dimension `N` and the
properties `name` (string), `age` (float) and `skills` (string array of
shape `["N"]`):

```fortran
use Person
type(TPerson) :: p

p = TPerson(2)             ! the dimension N = 2
p%name = 'Ada'
p%age = 36.0
p%skills = ['math   ', 'coding ']
call p%save('json://person.json?mode=w')
```

The dimension components are updated from the shapes of the allocated
arrays when saving, so you can also allocate the arrays yourself.

Because the derived type uses the property names as component names,
data models with properties named `instance`, `load`, `save`,
`from_instance` or `to_instance` (in any letter case) cannot be used
with the template.
The same applies to properties whose names are not valid Fortran
names.

A `ref` array component must be allocated before elements are assigned
to it (as for all allocatable arrays).


Interoperability with C
-----------------------
The module `dlite_capi` contains `bind(C)` interfaces to the parts of
the C API used by the bindings, and `dlite_strings` contains helpers for
converting between Fortran and C strings.
They can be used to call other C functions of DLite.

`inst%cptr()` returns the `DLiteInstance` pointer of an instance,
without changing the reference count.
`dlite_from_cptr(ptr)` wraps a C pointer and creates a new reference.
With `steal=.true.`, it takes over the reference owned by the caller.


Known compiler issues
---------------------
gfortran (at least up to version 14) does not free the allocatable
components of function results inside array constructors.
For example,

```fortran
call inst%set('rels', [dlite_relation('a', 'b', 'c'), dlite_relation('d', 'e', 'f')])
```

leaks the strings of the relations.
Assign the elements one by one to avoid this:

```fortran
type(dlite_relation) :: rels(2)
rels(1) = dlite_relation('a', 'b', 'c')
rels(2) = dlite_relation('d', 'e', 'f')
call inst%set('rels', rels)
```


[ex4]: https://github.com/SINTEF/dlite/tree/master/examples/ex4
[Exceptions]: https://sintef.github.io/dlite/user_guide/exceptions.html
