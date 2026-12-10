# -*- Mode: cmake -*-
#
# Fortran bindings for DLite
#
project(dlite-bindings-fortran Fortran C)

# The bindings rely on Fortran 2008 finalization of function results and
# impure elemental finalizers, which are only correctly implemented in
# recent compilers.
if(CMAKE_Fortran_COMPILER_ID STREQUAL "GNU")
  if(CMAKE_Fortran_COMPILER_VERSION VERSION_LESS 13)
    message(FATAL_ERROR
      "The DLite Fortran bindings require gfortran 13 or newer, but "
      "gfortran ${CMAKE_Fortran_COMPILER_VERSION} was found.  "
      "Upgrade the compiler or configure with -DWITH_FORTRAN=OFF")
  endif()
elseif(CMAKE_Fortran_COMPILER_ID STREQUAL "IntelLLVM")
  if(CMAKE_Fortran_COMPILER_VERSION VERSION_LESS 2023)
    message(FATAL_ERROR
      "The DLite Fortran bindings require ifx 2023 or newer, but "
      "ifx ${CMAKE_Fortran_COMPILER_VERSION} was found.")
  endif()
else()
  message(WARNING
    "The DLite Fortran bindings are only tested with gfortran (>= 13) "
    "and ifx (>= 2023), not with ${CMAKE_Fortran_COMPILER_ID} "
    "${CMAKE_Fortran_COMPILER_VERSION}")
endif()

# Fortran module files are compiler-specific, so they are installed into
# a subdirectory named after the compiler and its major version, like
# include/dlite/fortran/GNU-14.  Finddlite.cmake and dliteConfig.cmake
# pick the subdirectory matching the compiler of the project using DLite.
string(REGEX MATCH "^[0-9]+" _fortran_major "${CMAKE_Fortran_COMPILER_VERSION}")
set(DLITE_FORTRAN_MODULE_SUBDIR
  "${CMAKE_Fortran_COMPILER_ID}-${_fortran_major}"
  CACHE INTERNAL "Subdirectory of include/dlite/fortran with module files")

# Maximum rank of Fortran arrays supported by get(), set(), get_string()
# and get_pointer()
set(DLITE_FORTRAN_MAXRANK 4 CACHE STRING
  "Maximum rank of arrays supported by the Fortran bindings")
mark_as_advanced(DLITE_FORTRAN_MAXRANK)

# Generate specific procedures for typed property access
include(${CMAKE_CURRENT_SOURCE_DIR}/cmake/GenerateTypedAccess.cmake)
generate_typed_access(${CMAKE_CURRENT_BINARY_DIR} ${DLITE_FORTRAN_MAXRANK})
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
  ${CMAKE_CURRENT_SOURCE_DIR}/cmake/GenerateTypedAccess.cmake)

set(module_dir ${CMAKE_CURRENT_BINARY_DIR}/modules)

add_library(dlite-fortran SHARED
  dlite-fortran.c
  dlite_capi.f90
  dlite_strings.f90
  dlite.f90
)

set_target_properties(dlite-fortran PROPERTIES
  Fortran_MODULE_DIRECTORY ${module_dir}
)

target_include_directories(dlite-fortran
  PRIVATE
    ${CMAKE_CURRENT_BINARY_DIR}
    ${dlite_SOURCE_DIR}/src
    ${dlite_SOURCE_DIR}/src/utils
    ${dlite_BINARY_DIR}/src
    ${dlite_BINARY_DIR}/src/utils
  PUBLIC
    $<BUILD_INTERFACE:${module_dir}>
    $<INSTALL_INTERFACE:include/dlite/fortran/${DLITE_FORTRAN_MODULE_SUBDIR}>
)

target_link_libraries(dlite-fortran
  PUBLIC
    dlite
    dlite-utils
)

# RPATH: at build time, use absolute paths to the DLite libraries.  When
# installed, the libraries are in the same directory.
if(APPLE)
  set(_origin "@loader_path")
else()
  set(_origin "$ORIGIN")
endif()
set_target_properties(dlite-fortran PROPERTIES
  BUILD_WITH_INSTALL_RPATH FALSE
  BUILD_RPATH "${dlite_BINARY_DIR}/src;${dlite_BINARY_DIR}/src/utils"
  INSTALL_RPATH "${_origin}"
)

# Install next to the DLite libraries (see src/CMakeLists.txt)
install(
  TARGETS dlite-fortran
  LIBRARY DESTINATION lib
  ARCHIVE DESTINATION lib
  RUNTIME DESTINATION bin
)

# Fortran module files are compiler-specific
install(
  FILES
    ${module_dir}/dlite.mod
    ${module_dir}/dlite_capi.mod
    ${module_dir}/dlite_strings.mod
  DESTINATION include/dlite/fortran/${DLITE_FORTRAN_MODULE_SUBDIR}
)

add_subdirectory(tests)
