Code generation
===============

Content
-------
  1. [Introduction](#introduction)
  2. [Example](#example)
  3. [Custom extension of the metadata struct](#custom-extension-of-the-metadata-struct)
  4. [Code generation of meta-metadata](#code-generation-of-meta-metadata)
  5. [Writing a template](#writing-a-template)


Introduction
------------
In C and Fortran, the layout of the data in memory must be known at
compile time.  The `dlite-codegen` tool generates this code from a
{term}`data model`, so that you don't have to write and maintain it by
hand.  When the data model changes, you just generate the code again.
Python doesn't need generated code, since it creates the classes at
runtime.

`dlite-codegen` is installed with DLite.  It takes a data model and a
template, and writes the generated code:

```console
dlite-codegen -f c-header -o person.h Person.json
```

The `-f` option selects one of the templates that ship with DLite:

| Template         | Generates                                                     |
|:---------------- |:------------------------------------------------------------- |
| `c-header`       | A C header with a struct for instances of the data model      |
| `c-meta-header`  | A C header with a struct for the data model itself            |
| `c-source`       | A C source file with the data model compiled into the program |
| `fortran-module` | A Fortran module with a derived type for the data model       |

The input is a URL of the form `driver://location?options#id`.  A plain
file name is read with the `json` storage plugin.  For other storage
plugins, give the driver and, if the storage has more than one instance,
the id of the data model.
For example:

```console
dlite-codegen -f c-header -o person.h "yaml://Person.yaml#http://onto-ns.com/meta/0.1/Person"
```

Run `dlite-codegen --help` for all options.

If you use CMake, the `dlite_codegen()` macro regenerates the code when
the data model changes.  See [dlite-codegen] in the command-line tools
reference.
For the Fortran template, see the [Fortran bindings].


Example
-------
This example uses the `Person` data model from the [quickstart], saved
as `Person.json`.  Generate a header and run

```console
dlite-codegen -f c-header -o person.h Person.json
```

The generated header declares the struct `Person`, with one field for
each dimension and property of the data model:

```c
typedef struct _Person {
  Person_HEAD                 /*!< Common head for all instances */

  /* -- dimension values */
  size_t nskills;             /*!< Number of skills. */

  /* -- property values */
  char *name;                 /*!< Full name.  */
  float32_t age;              /*!< Age of person.  */
  char **skills;              /*!< List of skills. ; [nskills] */

  Person_TAIL
} Person;
```

An instance of `Person` is a valid DLite instance.  You can access its
properties directly as struct fields, and cast it to `DLiteInstance *`
to use the DLite C API:

```c
#include <string.h>
#include "dlite.h"
#include "person.h"

int main()
{
  DLiteMeta *meta = dlite_meta_load_url("json://Person.json?mode=r");
  size_t dims[] = {2};  /* nskills */
  Person *ada = (Person *)dlite_instance_create(meta, dims, "ada");

  ada->name = strdup("Ada Lovelace");
  ada->age = 36;
  ada->skills[0] = strdup("mathematics");
  ada->skills[1] = strdup("poetry");

  dlite_instance_save_url("json://ada.json?mode=w", (DLiteInstance *)ada);

  dlite_instance_decref((DLiteInstance *)ada);
  dlite_meta_decref(meta);
  return 0;
}
```

DLite allocates the arrays when it creates the instance, and frees the
strings when the instance is freed.  Define the macro `HAVE_DLITE`, or
include `dlite.h` before the generated header.  Without them, the header
can be used without DLite, but the instance is then just a plain struct.

The program above loads the data model from `Person.json` at runtime.
To compile the data model into the program instead, also generate a
header for the data model itself and a source file:

```console
dlite-codegen -f c-meta-header -o person_schema.h Person.json
dlite-codegen -f c-source -o person.c Person.json
```

`person.c` defines the function `get_person()`, which returns the data
model.  Replace the call to `dlite_meta_load_url()` with

```c
#include "person_schema.h"

const PersonSchema *get_person(void);
...
DLiteMeta *meta = (DLiteMeta *)get_person();
```

and compile `person.c` together with your program.
The [C tutorial] and the example [ex1] show the generated header in a
complete program.


Custom extension of the metadata struct
---------------------------------------
You can add your own fields to the generated struct, for example to
cache derived values or to keep pointers to data that DLite should not
save.  Define the macro `<Name>_HEAD` before you include the generated
header.  It must start with `DLiteInstance_HEAD`:

```c
#include "dlite.h"

#define Person_HEAD                              \
  DLiteInstance_HEAD                             \
  int nfriends;  /* custom field, not saved */

#include "person.h"
```

The custom fields come before the dimensions, so DLite must be told
where the dimensions start.  Call `DLITE_UPDATE_EXTENEDE_META()` with
the data model, the struct and the name of the first dimension, before
you create or load any instances:

```c
DLiteMeta *meta = dlite_meta_load_url("json://Person.json?mode=r");
DLITE_UPDATE_EXTENEDE_META(meta, Person, nskills);

Person *ada = (Person *)dlite_instance_create(meta, dims, "ada");
ada->nfriends = 3;
```

DLite only reads and writes the dimensions and properties, so the custom
fields are not saved.  The test [test_ext_header.c] shows a complete
example.


Code generation of meta-metadata
--------------------------------
Metadata are themselves instances, of {term}`meta-metadata` like
`EntitySchema`.  So you can also generate a struct for a data model
itself.  This is what the `c-meta-header` template does.

There is a subtle issue with this, which is a result of the memory
layout of metadata in DLite.  The struct for an instance of
`EntitySchema` ends with the arrays `__propdiminds[]` and
`__propoffsets[]`, which have one element per property of the data
model.  Their length depends on the data model, not on `EntitySchema`.
Hence, it is not possible to generate one struct that fits every
instance of `EntitySchema`.

For this reason, `c-meta-header` takes the data model as input, not the
meta-metadata.  It generates a struct for this specific data model,
with arrays of the right length.  For `Person.json`, it generates the
struct `PersonSchema`:

```c
#define PersonSchema_TAIL                                                     \
  size_t __propdims[2];       /*!< property dimension values */               \
  size_t __propdiminds[3];    /*!< index of first dim for each property */    \
  size_t __propoffsets[3];    /*!< offset of each property */

typedef struct _PersonSchema {
  PersonSchema_HEAD           /*!< Common head for all instances */

  /* -- dimension values */
  size_t ndimensions;         /*!< Number of dimensions. */
  size_t nproperties;         /*!< Number of properties. */

  /* -- property values */
  char *name;                 /*!< Entity name.  */
  char *version;              /*!< Entity version.  */
  char *namespace;            /*!< Entity namespace.  */
  char *description;          /*!< Description of entity.  */
  DLiteDimension *dimensions; /*!< Entity dimensions. ; [ndimensions] */
  DLiteProperty *properties;  /*!< Entity properties. ; [nproperties] */

  PersonSchema_TAIL
} PersonSchema;
```

The fields in the middle come from `EntitySchema`, while the sizes of
the arrays in the tail come from `Person`.
The `c-source` template uses this struct to compile the data model into
the program, as shown in the [example](#example).
Set the variable `struct_name` to give the struct another name.


Writing a template
------------------
A template is a text file with *tags* in braces, which `dlite-codegen`
replaces with values from the data model.  Use your own template with
the `-t` option, or put it in a directory in the template [search paths]
(`DLITE_TEMPLATE_DIRS`) and select it by name with `-f`.  The name is the
file name without the `.txt` extension.

The following template documents a data model as a Markdown table:

```text
# {name}

{descr}

URI: `{_uri}`

| Property | Type | Shape | Unit | Description |
|----------|------|-------|------|-------------|
{list_properties:| {prop.name} | {prop.typename} | {prop.shape:{dim.name}{, }\.} | {prop.unit} | {prop.descr} |\n}\
{@if: {footer?} }
{footer}
{@endif}\
```

Running

```console
dlite-codegen -t markdown-table.txt -v "footer=Generated by dlite-codegen." Person.json
```

gives

```markdown
# Person

A person.

URI: `http://onto-ns.com/meta/0.1/Person`

| Property | Type | Shape | Unit | Description |
|----------|------|-------|------|-------------|
| name | string |  |  | Full name. |
| age | float32 |  | year | Age of person. |
| skills | string | nskills |  | List of skills. |

Generated by dlite-codegen.
```

### Tags

| Tag                       | Meaning                                                        |
|:------------------------- |:-------------------------------------------------------------- |
| `{VAR}`                   | The value of variable `VAR`                                    |
| `{VAR%FMT}`               | The value, formatted.  See [formats](#formats)                 |
| `{LIST:TEMPL}`            | Expands the sub-template `TEMPL` once for each item in `LIST`  |
| `{VAR?}`                  | `1` if `VAR` is defined, otherwise `0`                         |
| `{VAR=VALUE}`             | Assigns `VALUE` to `VAR`.  Produces no output                  |
| `{@if:COND}` ... `{@elif:COND}` ... `{@else}` ... `{@endif}` | Conditional output       |
| `{@eval:EXPR}`            | The value of the integer expression `EXPR`                     |
| `{@N}`                    | Pads with spaces up to column `N`                              |
| `{@error:MESSAGE}`        | Stops with an error                                            |

Write `{{` and `}}` for literal braces.  A backslash at the end of a line
joins it with the next line, and `\.` expands to nothing.  Use `\.` to
separate closing braces, like `{prop.shape:{dim.name}{, }\.}` above.

A condition is either an integer expression with the operators
`| & = ! > < + - * / % ^`, or a comparison of quoted strings, like
`'{prop.unit}' = 'm'`.  Note that a condition can't end with `}`, since
`}}` is read as a literal brace.  Add a space instead, like
`{@if: {footer?} }`.

### Variables

The most useful variables for a data model are:

| Variable                         | Value                                              |
|:-------------------------------- |:-------------------------------------------------- |
| `name`, `version`, `namespace`   | The parts of the URI of the data model             |
| `descr`                          | The description of the data model                  |
| `_uri`, `_uuid`                  | The URI and UUID of the data model                 |
| `meta.uri`, `meta.name`, ...     | The same for its meta-metadata                     |
| `_ndimensions`, `_nproperties`   | The number of dimensions and properties            |
| `isdata`, `ismeta`, `ismetameta` | `1` or `0`, depending on the kind of the input     |
| `dlite.version`                  | The version of DLite                               |

Within `{list_dimensions:...}`, each dimension has the variables
`dim.name`, `dim.descr` and `dim.i` (the index).

Within `{list_properties:...}`, each property has the variables

| Variable          | Value                                                    |
|:----------------- |:-------------------------------------------------------- |
| `prop.name`       | Name                                                     |
| `prop.typename`   | Type name, like `float32` or `string`                    |
| `prop.type`       | Type without size, like `float`                          |
| `prop.cdecl`      | C declaration, like `float32_t age`                      |
| `prop.ftype`      | Fortran type                                             |
| `prop.unit`       | Unit                                                     |
| `prop.descr`      | Description                                              |
| `prop.ndims`      | Number of dimensions                                     |
| `prop.shape`      | A list of the dimensions, with the variable `dim.name`   |
| `prop.i`          | Index                                                    |

All lists also define the variables `,` and `, `, which are empty for
the last item.  Use them for separators, like `{, }` above.
Variables given with `-v` are also available, like `footer` above.
See the [built-in templates] for more examples.

### Formats

The `%FMT` part of a tag has the form `[ALIGN][WIDTH][.PREC][CASE]`.
`ALIGN` is `-` for left alignment, `WIDTH` is the minimum width and
`PREC` is the maximum number of characters.
`CASE` converts the value:

| Case | Conversion                 | Example (`name` = `MyData`) |
|:---- |:-------------------------- |:--------------------------- |
| `s`  | None                       | `MyData`                    |
| `c`  | Lower case                 | `mydata`                    |
| `C`  | Upper case                 | `MYDATA`                    |
| `u`  | Lower case with underscore | `my_data`                   |
| `U`  | Upper case with underscore | `MY_DATA`                   |
| `m`  | Lower camelCase            | `myData`                    |
| `M`  | Upper CamelCase            | `MyData`                    |
| `T`  | Title case                 | `Mydata`                    |
| `i`  | Valid C identifier         | `MyData`                    |

For example, `{name%U}` gives `MY_DATA`.

The template language is implemented in [tgen.h], which documents all
the details.


[dlite-codegen]: ../reference/cli.md#dlite-codegen
[Fortran bindings]: use-fortran.md#generated-modules
[quickstart]: ../get-started/quickstart.md
[C tutorial]: ../get-started/tutorial-c.md
[ex1]: https://github.com/SINTEF/dlite/tree/master/examples/ex1
[test_ext_header.c]: https://github.com/SINTEF/dlite/blob/master/tools/tests/test_ext_header.c
[search paths]: search-paths.md
[built-in templates]: https://github.com/SINTEF/dlite/tree/master/tools/templates
[tgen.h]: ../reference/c-api/utils-tgen.md
