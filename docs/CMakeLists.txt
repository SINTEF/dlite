# Convenience target for building the documentation with Sphinx.
#
# The documentation can also be built without CMake, see
# docs/development/contributing-docs.md.  This target documents the
# Python package in the build directory, such that the Python API
# reference matches the current source.
find_package(Sphinx REQUIRED)
project(dlite-docs)

set(SPHINX_HTML_DIR "${CMAKE_CURRENT_BINARY_DIR}/html")
set(SPHINX_CACHE_DIR "${CMAKE_CURRENT_BINARY_DIR}/_doctrees")

add_custom_target(Sphinx ALL
  COMMAND
    ${CMAKE_COMMAND} -E env
      "PYTHONPATH=${dlite_PYTHONPATH_NATIVE}"
      "LD_LIBRARY_PATH=${dlite_LD_LIBRARY_PATH_NATIVE}"
    ${SPHINX_EXECUTABLE}
      -q -b html
      -d "${SPHINX_CACHE_DIR}"
      "${CMAKE_CURRENT_SOURCE_DIR}"
      "${SPHINX_HTML_DIR}"
  WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
  COMMENT "Building HTML documentation with Sphinx"
  VERBATIM
)
add_dependencies(Sphinx dlitepy python_package)
