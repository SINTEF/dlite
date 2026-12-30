Errors and exceptions
=====================
All errors in DLite are defined in the header file [src/dlite-errors.h].


Reading error messages
----------------------
Errors occuring in the C-code are written to standard errors as they happen, by default.
An error happening deep inside a nested function may be appended to by the calling functions.
For instance, if you try to create an instance of a data model with one
dimension, but give no dimensions, you will see the following error
message printed to stderr:

```text
** DLiteValueError: ndims=0, but http://example.com/meta/0.1/Molecule has 1 dimension(s)
 - DLiteParseError: http://example.com/meta/0.1/Molecule has 1 dimensions (0 given)
```

The first line is the error reported by the innermost function: the
number of dimensions (`ndims=0`) doesn't match the data model.
Each following line, starting with ` - `, is appended by a calling
function and adds context.
The last line also determines the type of the error, here
**DLiteParseError**.
In Python, this is the type of the raised exception.


Python exceptions
-----------------
If an error occurs in the C-code of DLite, a DLite exception will be raised.
All error codes defined in [src/dlite-errors.h] are exposed as DLite exceptions in the Python interface and all DLite exceptions inherits from `dlite.DLiteError`.

DLite maintains its own error state, which is cleared before calling a function or method in the DLite Python API.
The only exception to this rule are the functions `dlite.errval()`, `dlite.errmsg()` and `dlite.errcheck()`.

`dlite.errval()` and `dlite.errmsg()` lets you investigate the latest error, without changing the error state.

`dlite.errcheck()` will re-raise (and clear) the latest error.

You can use `dlite.errclr()` to clear the error state.


Controlling error messages
--------------------------

### Hiding error messages
Sometimes you don't want to show error messages, either from a specific code block or in general (e.g. to not clutter stderr).
A typical use case for this is when you handle an error in a specific code block.
There are several ways errors can be hidden:

#### Hiding error messages with environment variables
General error messages can be ignored or redirected to file with the **[ERR_STREAM]** environment variable.
If empty, nothing will be written, otherwise **[ERR_STREAM]** is the file name to which the error messages are appended.
The special values "stderr" (default) and "stdout" means write to standard error or standard output, respectively.

Whether to show warnings can be controlled with the **[ERR_WARN]** environment variable.


#### Hiding error messages from Python
In Python you can use `dlite.errctl()` to hide or redirect errors to a file.
`dlite.errctl()` can also be used as a context manager.
For example will:

```python
>>> with dlite.errctl(hide=dlite.DLiteStorageLoadError):
...     # Raises a dlite.DLiteStorageLoadError
...     dlite.Instance.from_location("json", "/")
```

hide the `DLiteStorageLoadError` that is raised when calling `Instance.from_location()` with an invalid path.


#### Hiding error messages in C
In C-code you can hide DLite error messages either by ignoring/redirecting them with `err_set_stream()` or with the `ErrTry` macro.
An `ErrTry` block for ignoring a `dliteValueError` may e.g. look like this:

```c
ErrTry:
 ... // code that may cause a dliteValueError...
ErrCatch(dliteValueError):
 break;  // ignoring dliteValueError
ErrEnd;
```

These error functions and macros can be found in the header file installed in `[include/dlite/utils/err.h]`.


### Colorised errors
By default errors are colorised (using [ANSI escape codes]) when printed to a terminal and not otherwise.
Uncolorised error messages are instead pre-pended with "** " to make them easier to spot.
Whether to colorise errors can be controlled with the **[ERR_COLOR]** environment variable.


### Debugging info
Additional debugging info, like source file and line number and function name can be added using the **[ERR_DEBUG]** environment variable.

To locate an error when debugging with e.g. gdb, it may sometimes be useful to call `abort()` when a DLite error is triggered.
This can be done by setting the **[ERR_ABORT]** environment variable to "abort".


Accessing errors at C-level
---------------------------
DLite functions normally indicate failures by returning NULL or a non-zero error code.
On failure, the error state can be accessed and cleared via the functions

```c
/* Return error code of last error. */
int dlite_errval(void);

/* Return error message of last error. */
const char *dlite_errmsg(void);

/* Clear the error indicator. */
void dlite_errclr(void);
```

which are defined in the header file installed in `[include/dlite/dlite-misc.h]`.



[ANSI escape codes]: https://en.wikipedia.org/wiki/ANSI_escape_code
[src/dlite-errors.h]: https://github.com/SINTEF/dlite/blob/master/src/dlite-errors.h
[include/dlite/utils/err.h]: https://github.com/SINTEF/dlite/blob/master/src/utils/err.h
[include/dlite/dlite-misc.h]: https://github.com/SINTEF/dlite/blob/master/src/dlite-misc.h
[ERR_STREAM]: ../reference/environment-variables.md
[ERR_WARN]: ../reference/environment-variables.md
[ERR_COLOR]: ../reference/environment-variables.md
[ERR_DEBUG]: ../reference/environment-variables.md
[ERR_ABORT]: ../reference/environment-variables.md
