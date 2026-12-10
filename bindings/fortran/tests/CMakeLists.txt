# -*- Mode: cmake -*-
#
# Tests for the Fortran bindings
#
include(dliteCodeGen)

# Generate Fortran modules for the test data models
set(entities
  Person
  Scan3D
  AllTypes
)
set(generated "")
foreach(name ${entities})
  dlite_codegen(
    ${CMAKE_CURRENT_BINARY_DIR}/${name}.f90
    ${dlite_SOURCE_DIR}/tools/templates/fortran-module.txt
    json://${CMAKE_CURRENT_SOURCE_DIR}/entities/${name}.json?mode=r
    ENV_OPTIONS --build
    --build-root
  )
  list(APPEND generated ${CMAKE_CURRENT_BINARY_DIR}/${name}.f90)
endforeach()

add_library(dlite-fortran-tests STATIC
  test_utils.f90
  ${generated}
)
set_target_properties(dlite-fortran-tests PROPERTIES
  Fortran_MODULE_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/modules
)
target_include_directories(dlite-fortran-tests PUBLIC
  ${CMAKE_CURRENT_BINARY_DIR}/modules
)
target_link_libraries(dlite-fortran-tests PUBLIC dlite-fortran)

# The tests compare exactly representable real values
if(CMAKE_Fortran_COMPILER_ID STREQUAL "GNU")
  set(test_options -Wno-compare-reals)
else()
  set(test_options "")
endif()

set(tests
  test_instance
  test_errors
  test_error_stop
  test_entity
)

foreach(test ${tests})
  # Target names are suffixed with "-f90" to avoid clashes with C tests
  set(name ${test}-f90)
  add_executable(${name} ${test}.f90)
  target_link_libraries(${name} dlite-fortran-tests)
  target_compile_options(${name} PRIVATE ${test_options})
  set_target_properties(${name} PROPERTIES
    BUILD_WITH_INSTALL_RPATH FALSE
    BUILD_RPATH "${dlite_BINARY_DIR}/src;${dlite_BINARY_DIR}/src/utils;$<TARGET_FILE_DIR:dlite-fortran>"
  )

  add_test(
    NAME ${name}
    COMMAND ${RUNNER} $<TARGET_FILE:${name}> ${CMAKE_CURRENT_SOURCE_DIR}
    WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}
  )
  if(WIN32 AND NOT MINGW)
    set_property(TEST ${name} PROPERTY
      ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<JOIN:${dlite_PATH_NATIVE},\\\;>")
  else()
    set_property(TEST ${name} PROPERTY
      ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:${dlite_PATH_UNIX}")
  endif()
  set_property(TEST ${name} APPEND PROPERTY
    ENVIRONMENT "WINEPATH=${dlite_WINEPATH_NATIVE}")
  set_property(TEST ${name} APPEND PROPERTY
    ENVIRONMENT "PYTHONPATH=${dlite_PYTHONPATH_NATIVE}")
  set_property(TEST ${name} APPEND PROPERTY
    ENVIRONMENT "LD_LIBRARY_PATH=${dlite_LD_LIBRARY_PATH_NATIVE}")
  set_property(TEST ${name} APPEND PROPERTY
    ENVIRONMENT "DLITE_USE_BUILD_ROOT=YES")
endforeach()

# Make the Person data model available from the storage search path, so
# that test_entity covers both ways the generated modules obtain their
# metadata: from DLite (Person) and from the embedded JSON (the others)
set_property(TEST test_entity-f90 APPEND PROPERTY
  ENVIRONMENT "DLITE_STORAGES=${CMAKE_CURRENT_SOURCE_DIR}/entities/Person.json")

# The program should stop with an error message, since `stat` is not given
set_property(TEST test_error_stop-f90 PROPERTY
  PASS_REGULAR_EXPRESSION
  "\\*\\* DLiteNameError: .* has no property named 'nonexisting'"
)
