# - Try to find dlite
#
# Once done this will define:
#
#   DLITE_FOUND - system has DLite
#   DLITE_INCLUDE_DIRS - the DLite include directory
#   DLITE_LIBRARIES - Link these to use DLite
#   DLITE_LIBRARY_DIR - Add to link_directories
#   DLITE_RUNTIME_DIR - Directory with executables (and DLLs on Windows)
#   DLITE_TEMPLATE_DIR - Directory where templates are stored
#   DLITE_STORAGE_PLUGINS - Directory path for storage plugins
#   DLITE_MAPPINGS_PLUGINS - Directory path for mappings plugins
#   DLITE_PYTHON_STORAGE_PLUGINS - Directory path for Python storage plugins
#   DLITE_PYTHON_MAPPING_PLUGINS - Directory path for Python mapping plugins
#   DLITE_ROOT - Root of install directory
#   DLITE_FORTRAN_MODULE_DIR - Directory with the Fortran module files
#                              (only if DLite is built with Fortran and
#                              the project uses the same Fortran compiler)
#   DLITE_FORTRAN_LIBRARIES - Link these to use the DLite Fortran bindings
#
# Additionally the following variables will be defined, used for setting
# up the environment for DLite
#
#   dlite_PATH - path to dlite executables
#   dlite_LD_LIBRARY_PATH - path to dlite libraries
#   dlite_STORAGE_PLUGINS - path to storage plugins
#   dlite_MAPPINGS_PLUGINS - path to storage plugins
#
# Att call time, the following may be set to modify the behaviour of this
# module:
#
#   DLITE_ROOT - look for dlite at this location
#   DLITE_REQUIRED - if true, it will be an error if DLite is not found
#

if(DLITE_LIBRARIES AND DLITE_INCLUDE_DIRS)
  # in cache already
  set(DLITE_FOUND TRUE)
else()

  # DLITE_INCLUDE_DIRS
  find_path(DLITE_INCLUDE_DIR
    NAMES
      dlite.h
    PATHS
      ${DLITE_ROOT}/include/dlite
      $ENV{HOME}/.local/include/dlite
      /usr/include/dlite
      /usr/local/include/dlite
      /opt/local/include/dlite
      /sw/include/dlite
    )
  list(APPEND DLITE_INCLUDE_DIRS ${DLITE_INCLUDE_DIR})

  # DLITE_ROOT
  get_filename_component(INCLUDES ${DLITE_INCLUDE_DIR} DIRECTORY)
  get_filename_component(DLITE_ROOT "${INCLUDES}" DIRECTORY)

  if(DLITE_ROOT)
    message(STATUS "Found DLite: ${DLITE_ROOT}")
  elseif(DLITE_REQUIRED)
    message(FATAL_ERROR "DLite not found (try to specify DLITE_ROOT)")
  else()
    message(STATUS "DLite not found")
    return()
  endif()

  # DLITE_LIBRARY_DIR
  set(DLITE_LIBRARY_DIR ${DLITE_ROOT}/lib)

  # DLITE_RUNTIME_DIR
  set(DLITE_RUNTIME_DIR ${DLITE_ROOT}/bin)

  # DLITE_TEMPLATE_DIR
  set(DLITE_TEMPLATE_DIR ${DLITE_ROOT}/share/dlite/templates)

  # DLITE_STORAGE_PLUGINS
  set(DLITE_STORAGE_PLUGINS ${DLITE_ROOT}/share/dlite/storages)

  # DLITE_MAPPINGS_PLUGINS
  set(DLITE_MAPPINGS_PLUGINS ${DLITE_ROOT}/share/dlite/mappings)

  # DLITE_PYTHON_STORAGE_PLUGINS
  set(DLITE_PYTHON_STORAGE_PLUGINS ${DLITE_ROOT}/share/dlite/python-storages)

  # DLITE_PYTHON_MAPPING_PLUGINS
  set(DLITE_PYTHON_MAPPING_PLUGINS ${DLITE_ROOT}/share/dlite/python-mappings)

  # DLITE_LIBRARIES
  find_library(DLITE_LIBRARY
    NAMES dlite
    PATHS ${DLITE_LIBRARY_DIR}
    )
  find_library(DLITE_UTILS_LIBRARY
    NAMES dlite-utils
    PATHS ${DLITE_LIBRARY_DIR}
    )
  list(APPEND DLITE_LIBRARIES
    ${DLITE_LIBRARY}
    ${DLITE_UTILS_LIBRARY}
    )

  # Find HDF5.  Only add its libraries if found, since a "-NOTFOUND"
  # item would make DLITE_LIBRARIES evaluate to false.
  find_package(HDF5 QUIET COMPONENTS C)
  if(HDF5_FOUND)
    list(APPEND DLITE_LIBRARIES ${HDF5_LIBRARIES})
  endif()

  # FIXME - should we also find redland?

  # Fortran bindings (only if DLite was built with them)
  find_library(DLITE_FORTRAN_LIBRARY
    NAMES dlite-fortran
    PATHS ${DLITE_LIBRARY_DIR}
    NO_DEFAULT_PATH
    )
  # The module files are installed in a subdirectory named after the
  # compiler and its major version, e.g. include/dlite/fortran/GNU-14.
  # They can only be used with the same compiler.
  if(DLITE_FORTRAN_LIBRARY AND CMAKE_Fortran_COMPILER_ID)
    string(REGEX MATCH "^[0-9]+" _dlite_fortran_major
      "${CMAKE_Fortran_COMPILER_VERSION}")
    set(_dlite_fortran_moddir
      ${DLITE_ROOT}/include/dlite/fortran/${CMAKE_Fortran_COMPILER_ID}-${_dlite_fortran_major})
    if(EXISTS ${_dlite_fortran_moddir}/dlite.mod)
      set(DLITE_FORTRAN_MODULE_DIR ${_dlite_fortran_moddir})
      set(DLITE_FORTRAN_LIBRARIES ${DLITE_FORTRAN_LIBRARY} ${DLITE_LIBRARIES})
    else()
      file(GLOB _dlite_fortran_available
        RELATIVE ${DLITE_ROOT}/include/dlite/fortran
        ${DLITE_ROOT}/include/dlite/fortran/*)
      message(WARNING
        "No DLite Fortran modules for ${CMAKE_Fortran_COMPILER_ID} "
        "${_dlite_fortran_major}.  DLite is installed with Fortran modules "
        "for: ${_dlite_fortran_available}.  Fortran module files can only "
        "be used with the compiler they were built with.")
    endif()
  endif()

  # Append to CMAKE_MODULE_PATH
  list(APPEND CMAKE_MODULE_PATH ${DLITE_ROOT}/share/dlite/cmake)
  list(APPEND CMAKE_MODULE_PATH ${DLITE_ROOT}/cmake)

  # Define variables for setting up environment needed by dlite
  if(WIN32)
    set(dlite_PATH
      "${DLITE_RUNTIME_DIR};${DLITE_LIBRARY_DIR};$ENV{PATH}")
    set(dlite_LD_LIBRARY_PATH
      "")
    set(dlite_STORAGE_PLUGINS
      "${DLITE_STORAGE_PLUGINS};$ENV{DLITE_STORAGE_PLUGINS}")
    set(dlite_MAPPINGS_PLUGINS
      "${DLITE_MAPPINGS_PLUGINS};$ENV{DLITE_MAPPINGS_PLUGINS}")
  else()
    set(dlite_PATH
      "${DLITE_RUNTIME_DIR}:$ENV{PATH}")
    set(dlite_LD_LIBRARY_PATH
      "${DLITE_LIBRARY_DIR}:$ENV{LD_LIBRARY_PATH}")
    set(dlite_STORAGE_PLUGINS
      "${DLITE_STORAGE_PLUGINS}:$ENV{DLITE_STORAGE_PLUGINS}")
    set(dlite_MAPPINGS_PLUGINS
      "${DLITE_MAPPINGS_PLUGINS}:$ENV{DLITE_MAPPINGS_PLUGINS}")
  endif()

  include(FindPackageHandleStandardArgs)
  if(WIN32)
    find_package_handle_standard_args(dlite DEFAULT_MSG
      DLITE_INCLUDE_DIRS
      DLITE_LIBRARIES
      DLITE_LIBRARY_DIR
      DLITE_RUNTIME_DIR
      DLITE_TEMPLATE_DIR
      DLITE_STORAGE_PLUGINS
      DLITE_MAPPINGS_PLUGINS
      DLITE_ROOT

      dlite_PATH
      dlite_STORAGE_PLUGINS
      dlite_MAPPINGS_PLUGINS
      )
  else()
    find_package_handle_standard_args(dlite DEFAULT_MSG
      DLITE_INCLUDE_DIRS
      DLITE_LIBRARIES
      DLITE_LIBRARY_DIR
      DLITE_RUNTIME_DIR
      DLITE_TEMPLATE_DIR
      DLITE_STORAGE_PLUGINS
      DLITE_MAPPINGS_PLUGINS
      DLITE_ROOT

      dlite_PATH
      dlite_LD_LIBRARY_PATH
      dlite_STORAGE_PLUGINS
      dlite_MAPPINGS_PLUGINS
      )
  endif()

  # Show the DLITE_INCLUDE_DIRS and DLITE_LIBRARIES variables only in
  # the advanced view
  mark_as_advanced(
    DLITE_INCLUDE_DIRS
    DLITE_LIBRARIES
    DLITE_LIBRARY_DIR
    DLITE_RUNTIME_DIR
    DLITE_TEMPLATE_DIR
    DLITE_STORAGE_PLUGINS
    DLITE_MAPPINGS_PLUGINS
    DLITE_ROOT

    dlite_PATH
    dlite_LD_LIBRARY_PATH
    dlite_STORAGE_PLUGINS
    dlite_MAPPINGS_PLUGINS
    )

endif()
