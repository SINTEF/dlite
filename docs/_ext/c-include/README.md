Minimal stand-ins for the headers that CMake generates from `*.h.in`
templates when building DLite.  They are only used when parsing the C
headers for the API documentation with Hawkmoth (see `docs/conf.py`), such
that the documentation can be built without configuring DLite with CMake.

`hawkmoth-prelude.h` is included before each header that Hawkmoth parses.
It provides declarations that headers which are not self-contained rely
on.
