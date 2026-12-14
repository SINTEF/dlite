# -*- Mode: cmake -*-
#

# test_python_bindings.py runs all the other tests in this directory in a
# single process.  It is used to test installed wheels (see
# pyproject.toml and .github/docker/build_and_test.sh), but duplicates
# the tests below, so it is not run by ctest by default.
option(TEST_PYTHON_BINDINGS_SUITE
  "Whether ctest should also run all Python tests in one process (test_python_bindings-py)"
  NO)
mark_as_advanced(TEST_PYTHON_BINDINGS_SUITE)

set(tests
  test_collection
  test_collection_load
  test_collection_refcount
  test_entity
  test_factory
  test_misc
  test_python_storage
  test_storage
  test_storage_plugins
  test_paths
  test_utils
  test_global_dlite_state
  test_property_mappings
  test_datamodel
  test_transaction
  test_mapping
  test_rdf
  test_postgresql1_write
  test_postgresql2_read
  test_ref_type
  test_pydantic
  test_relation
  test_iri
  test_dataset1_save
  test_dataset2_load
  test_protocol
  test_isolated_plugins
  test_options
  test_plugin
  test_memory
  test_jstore
  test_table
)
if(TEST_PYTHON_BINDINGS_SUITE)
  list(APPEND tests test_python_bindings)
endif()

foreach(test ${tests})
  set(name ${test}-py)
  add_test(
    NAME ${name}
    COMMAND ${RUNNER} ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/${test}.py
    )

  set_property(TEST ${name} PROPERTY
    ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<JOIN:${dlite_PATH_NATIVE},\\\;>")
  set_property(TEST ${name} APPEND PROPERTY
    ENVIRONMENT "PYTHONPATH=${dlite_PYTHONPATH_NATIVE}")
  if (UNIX AND NOT APPLE)
    set_property(TEST ${name} APPEND PROPERTY
    ENVIRONMENT "LD_LIBRARY_PATH=${dlite_LD_LIBRARY_PATH_NATIVE}")
  endif()
  set_property(TEST ${name} APPEND PROPERTY
    ENVIRONMENT "DLITE_USE_BUILD_ROOT=YES")

  # Skip tests that exit with return code 44
  set_property(TEST ${name} APPEND PROPERTY
    ENVIRONMENT "DLITE_IMPORTSKIP_EXITCODE=$ENV{DLITE_IMPORTSKIP_EXITCODE}")
  set_property(TEST ${name} PROPERTY SKIP_RETURN_CODE 44)

endforeach()

# Additional properties
set_property(TEST test_postgresql2_read-py PROPERTY
  DEPENDS test_postgresql1_write-py)

# Don't run tests using the same PostgreSQL database concurrently
set_property(TEST test_postgresql1_write-py test_postgresql2_read-py
  APPEND PROPERTY RESOURCE_LOCK postgresql)
set_property(TEST test_collection_load-py APPEND PROPERTY
  DEPENDS test_collection-py)
set_property(TEST test_dataset2_load-py APPEND PROPERTY
  DEPENDS test_dataset1_save-py)
