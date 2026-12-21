# -*- Mode: cmake -*-
#
# Example showing how to use DLite from Fortran.
#
# Requires DLite to be installed with the Fortran bindings
# (-DWITH_FORTRAN=YES) and a Fortran 2018 compiler (gfortran >= 13 or
# Intel ifx >= 2023).
cmake_minimum_required(VERSION 3.14)
if(CMAKE_VERSION VERSION_GREATER_EQUAL "3.27")
  cmake_policy(SET CMP0144 OLD)
endif()

project(dlite-example-4
  VERSION 0.1
  LANGUAGES Fortran C)

set(CMAKE_MODULE_PATH
  ${CMAKE_MODULE_PATH}
  ${DLITE_ROOT}/share/Modules
  ${DLITE_ROOT}/share/dlite/cmake
  )
find_package(dlite REQUIRED)

if(NOT DLITE_FORTRAN_MODULE_DIR)
  message(FATAL_ERROR
    "Cannot find the DLite Fortran bindings for this compiler in "
    "${DLITE_ROOT}.  Build DLite with WITH_FORTRAN=YES and install it, "
    "using the same Fortran compiler as for this example.")
endif()

include(dliteCodeGen)

# Generate the Fortran module `Chemistry` from the data model
dlite_codegen(
  Chemistry.f90
  fortran-module
  json://${CMAKE_CURRENT_SOURCE_DIR}/Chemistry-0.1.json?mode=r
  )

add_executable(dlite-example-4 Chemistry.f90 main.f90)
target_link_libraries(dlite-example-4 ${DLITE_FORTRAN_LIBRARIES})
target_include_directories(dlite-example-4 PRIVATE
  ${DLITE_FORTRAN_MODULE_DIR}
  )
set_target_properties(dlite-example-4 PROPERTIES
  Fortran_MODULE_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/modules
  )

enable_testing()
add_test(
  NAME dlite-example-4
  COMMAND dlite-example-4
  WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}
  )

# Let DLite find the Chemistry data model locally.  Otherwise DLite
# tries to download it from its URI (http://sintef.no/calm/0.1/Chemistry),
# which doesn't serve it, before the generated module falls back to its
# embedded copy of the data model.  That takes several seconds to time out.
set_property(TEST dlite-example-4 PROPERTY
  ENVIRONMENT
    "DLITE_ROOT=${DLITE_ROOT}"
    "DLITE_STORAGES=${CMAKE_CURRENT_SOURCE_DIR}/Chemistry-0.1.json")
if(UNIX)
  # Prepend to LD_LIBRARY_PATH instead of replacing it, since it may also
  # be needed to find other libraries, like the Python library that
  # DLite links to.
  set_property(TEST dlite-example-4 APPEND PROPERTY
    ENVIRONMENT_MODIFICATION "LD_LIBRARY_PATH=path_list_prepend:${DLITE_LIBRARY_DIR}")
elseif(WIN32)
  set_property(TEST dlite-example-4 APPEND PROPERTY
    ENVIRONMENT_MODIFICATION
      "PATH=path_list_prepend:$<JOIN:${DLITE_RUNTIME_DIR},\\\;>")
endif()
