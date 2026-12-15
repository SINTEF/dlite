# -*- Mode: cmake -*-
project(dlite-tools C)

# Whether to build the tools as shared libraries instead of executables.
#
# A Python wheel (built with scikit-build-core) can be installed in any
# Python version >= DLITE_PYTHON_MIN_VERSION.  The tools in the wheel
# can therefore not be standalone executables embedding a specific
# Python version.  On Linux and macOS they cannot even be linked as
# executables, since the wheel does not link against libpython (see
# DLITE_LINK_PYTHON in the top-level CMakeLists.txt).
#
# Instead the tools are built as shared libraries, where `main()` is
# renamed to `dlite_<tool>_main()`.  They are called within the running
# interpreter by the console entry points in bindings/python/_tools.py.
if(WITH_PYTHON AND SKBUILD)
  set(DLITE_TOOLS_AS_LIBRARIES ON)
else()
  set(DLITE_TOOLS_AS_LIBRARIES OFF)
endif()

set(tools dlite-getuuid dlite-codegen dlite-env)

foreach(tool ${tools})
  if(DLITE_TOOLS_AS_LIBRARIES)
    string(REPLACE "-" "_" entry "${tool}_main")
    add_library(${tool} SHARED ${tool}.c)
    target_compile_definitions(${tool} PRIVATE main=${entry})
    # Name the libraries <tool>.so, <tool>.dylib and <tool>.dll
    set_target_properties(${tool} PROPERTIES
      PREFIX ""
      WINDOWS_EXPORT_ALL_SYMBOLS ON
    )
    # Link with the shared libraries, such that the tools share the
    # DLite state with the Python extension module
    target_link_libraries(${tool}
      dlite
      dlite-utils
    )
    # Without a system getopt() (MSVC), dlite-utils provides it from
    # compat-src/getopt.c.  Its global variables (optarg, optind, ...)
    # cannot be used from another DLL, since they are not declared with
    # __declspec(dllimport).  Compile getopt() into the tool instead.
    if(NOT HAVE_GETOPT)
      target_sources(${tool} PRIVATE
        ${dlite_SOURCE_DIR}/src/utils/compat-src/getopt.c
      )
    endif()
  else()
    # TODO - It would be preferable to link with the shared libraries.
    # How to do that without breaking the docker build?
    add_executable(${tool} ${tool}.c)
    target_link_libraries(${tool}
      dlite-static
      dlite-utils-static
      ${extra_link_libraries}
    )
  endif()
  target_include_directories(${tool} PRIVATE
    ${dlite_SOURCE_DIR}/src
    ${dlite_BINARY_DIR}/src
  )
endforeach()

if(CMAKE_SIZEOF_VOID_P EQUAL 4)
  # Additional link libraries on 32-bit systems
  target_link_libraries(dlite-codegen m -pthread)
endif()


# EXECUTABLE RPATH/ RUNPATH: dlite-getuuid dlite-codegen dlite-env
# ================================================================
# 
# This executable will be in three different paths:
# 
# Build
#   ${CMAKE_BINARY_DIR}/tools
# 
# Install
#   ${CMAKE_INSTALL_PREFIX}/bin
#   ${DLITE_PYTHONPATH}/dlite/share/dlite/bin
# 
#   Where:
#     ${DLITE_PYTHONPATH} = ${CMAKE_INSTALL_PREFIX}/lib/python${Python3_VERSION_MAJOR}.${Python3_VERSION_MINOR}/site-packages
# 
# The two linked libraries will be copied into the below locations:
#   ${CMAKE_INSTALL_PREFIX}/lib
#   ${DLITE_PYTHONPATH}/dlite
# 
# 
# Two relative paths are thus needed for the install; absolute paths given for build versions.
# The 'bin' versions locate the ../lib libraries; the 'share' versions locate the extension module libraries.
# 
# Note: lib can be lib64 on some Linux platforms e.g. Fedora and SuSE:
#   https://docs.python.org/3/using/configure.html#cmdoption-with-platlibdir

if(APPLE)
  set_target_properties(dlite-getuuid dlite-codegen dlite-env PROPERTIES
    BUILD_WITH_INSTALL_RPATH FALSE
    BUILD_RPATH "${dlite_BINARY_DIR}/src;${dlite_BINARY_DIR}/src/utils"
    INSTALL_RPATH "@executable_path/../lib;@executable_path/../../.."
  )
else()
  set_target_properties(dlite-getuuid dlite-codegen dlite-env PROPERTIES
    BUILD_WITH_INSTALL_RPATH FALSE
    BUILD_RPATH "${dlite_BINARY_DIR}/src;${dlite_BINARY_DIR}/src/utils"
    INSTALL_RPATH "$ORIGIN/../lib;$ORIGIN/../lib64;$ORIGIN/../../.."
  )
endif()


# Subdirectories
if(NOT DLITE_TOOLS_AS_LIBRARIES)
  add_subdirectory(tests)
endif()


# Install
install(
  TARGETS dlite-getuuid dlite-codegen dlite-env
  DESTINATION bin
)
# Ensure RPATHS updated correctly
install(
  TARGETS dlite-getuuid dlite-codegen dlite-env
  DESTINATION ${Python3_PREFIX}share/dlite/bin
)
install(
  PROGRAMS dlite-docker
  DESTINATION bin
)
install(
  DIRECTORY templates
  DESTINATION ${DLITE_PKG_ROOT}/share/dlite
  PATTERN "*~" EXCLUDE
)
