# Generates the specific procedures for the generic type-bound procedures
# get(), set(), get_string() and get_pointer() of `dlite_instance`.
#
# Fortran has no generic programming, so one specific procedure is needed
# for each combination of type, kind and rank.  This script writes them
# to two include files:
#
#   - dlite_typed_bindings.inc: type-bound procedure bindings, included
#     in the definition of `dlite_instance`.
#   - dlite_typed_procedures.inc: the procedures, included in the
#     `contains` part of the `dlite` module.
#
# Usage:
#
#   generate_typed_access(<output_dir> <maxrank>)

# Numeric types: <suffix> <declaration> <dlite type> <size expression>
set(_numeric_types
  "cbool|logical(c_bool)|DLITE_TYPE_BOOL|storage_size(.true._c_bool)/8"
  "int8|integer(int8)|DLITE_TYPE_INT|storage_size(0_int8)/8"
  "int16|integer(int16)|DLITE_TYPE_INT|storage_size(0_int16)/8"
  "int32|integer(int32)|DLITE_TYPE_INT|storage_size(0_int32)/8"
  "int64|integer(int64)|DLITE_TYPE_INT|storage_size(0_int64)/8"
  "real32|real(real32)|DLITE_TYPE_FLOAT|storage_size(0.0_real32)/8"
  "real64|real(real64)|DLITE_TYPE_FLOAT|storage_size(0.0_real64)/8"
)

# Common declarations of the `self`, `name`, `stat` and `errmsg` arguments
set(_args [=[
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg]=])


# --- numeric get ------------------------------------------------------
set(_get_numeric_r0 [=[
  subroutine get_@N@_r0(self, name, value, stat, errmsg)
@ARGS@
    @DECL@, intent(out), target :: value
    type(prop_t) :: p
    integer(int64) :: shp(0)
    if (.not. lookup(self, name, 0, @FTYPE@, int(@FSIZE@, c_size_t), p, &
         shp, stat, errmsg)) return
    if (.not. copy_get(self, p, @FTYPE@, int(@FSIZE@, c_size_t), 1_int64, &
         c_loc(value), stat, errmsg)) return
  end subroutine get_@N@_r0
]=])

set(_get_numeric [=[
  subroutine get_@N@_r@R@(self, name, value, stat, errmsg)
@ARGS@
    @DECL@, allocatable, intent(inout), target :: value@DIMS@
    type(prop_t) :: p
    integer(int64) :: shp(@R@)
    if (.not. lookup(self, name, @R@, @FTYPE@, int(@FSIZE@, c_size_t), p, &
         shp, stat, errmsg)) return
    if (allocated(value)) then
       if (any(shape(value, kind=int64) /= shp)) deallocate(value)
    end if
    if (.not. allocated(value)) allocate(value@ALLOC@)
    if (size(value, kind=int64) == 0) return
    if (.not. copy_get(self, p, @FTYPE@, int(@FSIZE@, c_size_t), &
         size(value, kind=int64), c_loc(value), stat, errmsg)) return
  end subroutine get_@N@_r@R@
]=])

# --- numeric set ------------------------------------------------------
set(_set_numeric_r0 [=[
  subroutine set_@N@_r0(self, name, value, stat, errmsg)
@ARGS@
    @DECL@, intent(in), target :: value
    type(prop_t) :: p
    integer(int64) :: shp(0)
    if (.not. lookup(self, name, 0, @FTYPE@, int(@FSIZE@, c_size_t), p, &
         shp, stat, errmsg)) return
    if (.not. copy_set(self, p, @FTYPE@, int(@FSIZE@, c_size_t), 1_int64, &
         c_loc(value), stat, errmsg)) return
  end subroutine set_@N@_r0
]=])

set(_set_numeric [=[
  subroutine set_@N@_r@R@(self, name, value, stat, errmsg)
@ARGS@
    @DECL@, intent(in), target, contiguous :: value@DIMS@
    type(prop_t) :: p
    integer(int64) :: shp(@R@)
    if (.not. lookup(self, name, @R@, @FTYPE@, int(@FSIZE@, c_size_t), p, &
         shp, stat, errmsg)) return
    if (.not. check_shape(name, shape(value, kind=int64), shp, stat, &
         errmsg)) return
    if (size(value, kind=int64) == 0) return
    if (.not. copy_set(self, p, @FTYPE@, int(@FSIZE@, c_size_t), &
         size(value, kind=int64), c_loc(value), stat, errmsg)) return
  end subroutine set_@N@_r@R@
]=])

# --- numeric get_pointer ----------------------------------------------
set(_pointer_numeric_r0 [=[
  subroutine get_pointer_@N@_r0(self, name, ptr, stat, errmsg)
@ARGS@
    @DECL@, pointer, intent(out) :: ptr
    type(prop_t) :: p
    integer(int64) :: shp(0)
    nullify(ptr)
    if (.not. lookup(self, name, 0, @FTYPE@, int(@FSIZE@, c_size_t), p, &
         shp, stat, errmsg)) return
    if (.not. check_exact(name, p, @FTYPE@, int(@FSIZE@, c_size_t), stat, &
         errmsg)) return
    call c_f_pointer(dlite_fortran_property_data(self%ptr, p%index), ptr)
  end subroutine get_pointer_@N@_r0
]=])

set(_pointer_numeric [=[
  subroutine get_pointer_@N@_r@R@(self, name, ptr, stat, errmsg)
@ARGS@
    @DECL@, pointer, intent(out) :: ptr@DIMS@
    type(prop_t) :: p
    integer(int64) :: shp(@R@)
    nullify(ptr)
    if (.not. lookup(self, name, @R@, @FTYPE@, int(@FSIZE@, c_size_t), p, &
         shp, stat, errmsg)) return
    if (.not. check_exact(name, p, @FTYPE@, int(@FSIZE@, c_size_t), stat, &
         errmsg)) return
    call c_f_pointer(dlite_fortran_property_data(self%ptr, p%index), ptr, &
         shp(@R@:1:-1))
  end subroutine get_pointer_@N@_r@R@
]=])

# --- default logical (via logical(c_bool)) ----------------------------
set(_get_logical_r0 [=[
  subroutine get_logical_r0(self, name, value, stat, errmsg)
@ARGS@
    logical, intent(out) :: value
    logical(c_bool) :: tmp
    integer :: istat
    character(len=:), allocatable :: msg
    value = .false.
    tmp = .false.
    call self%get(name, tmp, istat, msg)
    if (istat /= 0) then
       call report(istat, msg, stat, errmsg)
       return
    end if
    value = tmp
    call success(stat)
  end subroutine get_logical_r0
]=])

set(_get_logical [=[
  subroutine get_logical_r@R@(self, name, value, stat, errmsg)
@ARGS@
    logical, allocatable, intent(inout) :: value@DIMS@
    logical(c_bool), allocatable :: tmp@DIMS@
    integer :: istat
    character(len=:), allocatable :: msg
    call self%get(name, tmp, istat, msg)
    if (istat /= 0) then
       call report(istat, msg, stat, errmsg)
       return
    end if
    value = tmp
    call success(stat)
  end subroutine get_logical_r@R@
]=])

set(_set_logical_r0 [=[
  subroutine set_logical_r0(self, name, value, stat, errmsg)
@ARGS@
    logical, intent(in) :: value
    call self%set(name, logical(value, kind=c_bool), stat, errmsg)
  end subroutine set_logical_r0
]=])

set(_set_logical [=[
  subroutine set_logical_r@R@(self, name, value, stat, errmsg)
@ARGS@
    logical, intent(in) :: value@DIMS@
    call self%set(name, logical(value, kind=c_bool), stat, errmsg)
  end subroutine set_logical_r@R@
]=])

# --- fixed-length strings ---------------------------------------------
set(_get_string_r0 [=[
  subroutine get_string_r0(self, name, value, stat, errmsg)
@ARGS@
    character(len=*), intent(out) :: value
    type(prop_t) :: p
    integer(int64) :: shp(0)
    value = ''
    if (.not. lookup(self, name, 0, DLITE_TYPE_FIXSTRING, &
         int(len(value), c_size_t), p, shp, stat, errmsg)) return
    if (.not. copy_get_chars(self, p, len(value), 1_int64, value, stat, &
         errmsg)) return
  end subroutine get_string_r0
]=])

set(_get_string [=[
  subroutine get_string_r@R@(self, name, value, stat, errmsg)
@ARGS@
    character(len=*), allocatable, intent(inout) :: value@DIMS@
    type(prop_t) :: p
    integer(int64) :: shp(@R@)
    if (.not. lookup(self, name, @R@, DLITE_TYPE_FIXSTRING, &
         int(len(value), c_size_t), p, shp, stat, errmsg)) return
    if (allocated(value)) then
       if (any(shape(value, kind=int64) /= shp)) deallocate(value)
    end if
    if (.not. allocated(value)) allocate(value@ALLOC@)
    if (size(value, kind=int64) == 0) return
    if (.not. copy_get_chars(self, p, len(value), size(value, kind=int64), &
         value, stat, errmsg)) return
  end subroutine get_string_r@R@
]=])

set(_set_string_r0 [=[
  subroutine set_string_r0(self, name, value, stat, errmsg)
@ARGS@
    character(len=*), intent(in) :: value
    type(prop_t) :: p
    integer(int64) :: shp(0)
    if (.not. lookup(self, name, 0, DLITE_TYPE_FIXSTRING, &
         int(len(value), c_size_t), p, shp, stat, errmsg)) return
    if (.not. copy_set_chars(self, p, len(value), 1_int64, value, stat, &
         errmsg)) return
  end subroutine set_string_r0
]=])

set(_set_string [=[
  subroutine set_string_r@R@(self, name, value, stat, errmsg)
@ARGS@
    character(len=*), intent(in), contiguous :: value@DIMS@
    type(prop_t) :: p
    integer(int64) :: shp(@R@)
    if (.not. lookup(self, name, @R@, DLITE_TYPE_FIXSTRING, &
         int(len(value), c_size_t), p, shp, stat, errmsg)) return
    if (.not. check_shape(name, shape(value, kind=int64), shp, stat, &
         errmsg)) return
    if (size(value, kind=int64) == 0) return
    if (.not. copy_set_chars(self, p, len(value), size(value, kind=int64), &
         value, stat, errmsg)) return
  end subroutine set_string_r@R@
]=])

# --- deferred-length strings (get_string) -----------------------------
set(_get_alloc_string_r0 [=[
  subroutine get_alloc_string_r0(self, name, value, stat, errmsg)
@ARGS@
    character(len=:), allocatable, intent(out) :: value
    type(prop_t) :: p
    integer(int64) :: shp(0)
    integer :: n
    value = ''
    if (.not. lookup(self, name, 0, DLITE_TYPE_FIXSTRING, 0_c_size_t, p, shp, &
         stat, errmsg)) return
    n = string_maxlen(self, p, stat, errmsg)
    if (n < 0) return
    deallocate(value)
    allocate(character(len=n) :: value)
    if (.not. copy_get_chars(self, p, n, 1_int64, value, stat, errmsg)) &
         return
  end subroutine get_alloc_string_r0
]=])

set(_get_alloc_string [=[
  subroutine get_alloc_string_r@R@(self, name, value, stat, errmsg)
@ARGS@
    character(len=:), allocatable, intent(inout) :: value@DIMS@
    type(prop_t) :: p
    integer(int64) :: shp(@R@)
    integer :: n
    if (.not. lookup(self, name, @R@, DLITE_TYPE_FIXSTRING, 0_c_size_t, p, shp, &
         stat, errmsg)) return
    n = string_maxlen(self, p, stat, errmsg)
    if (n < 0) return
    if (allocated(value)) deallocate(value)
    allocate(character(len=n) :: value@ALLOC@)
    if (size(value, kind=int64) == 0) return
    if (.not. copy_get_chars(self, p, n, size(value, kind=int64), value, &
         stat, errmsg)) return
  end subroutine get_alloc_string_r@R@
]=])

# --- references to instances ------------------------------------------
set(_get_ref_r0 [=[
  subroutine get_ref_r0(self, name, value, stat, errmsg)
@ARGS@
    type(dlite_instance), intent(out) :: value
    type(prop_t) :: p
    integer(int64) :: shp(0)
    type(c_ptr), target :: ptrs(1)
    if (.not. lookup(self, name, 0, DLITE_TYPE_REF, c_sizeof(c_null_ptr), p, &
         shp, stat, errmsg)) return
    ptrs = c_null_ptr
    if (.not. copy_get(self, p, DLITE_TYPE_REF, c_sizeof(c_null_ptr), 1_int64, &
         c_loc(ptrs), stat, errmsg)) return
    value%ptr = ptrs(1)
  end subroutine get_ref_r0
]=])

set(_get_ref [=[
  subroutine get_ref_r@R@(self, name, value, stat, errmsg)
@ARGS@
    type(dlite_instance), allocatable, intent(inout) :: value@DIMS@
    type(prop_t) :: p
    integer(int64) :: shp(@R@)
    type(c_ptr), allocatable, target :: ptrs(:)
    if (.not. lookup(self, name, @R@, DLITE_TYPE_REF, c_sizeof(c_null_ptr), p, &
         shp, stat, errmsg)) return
    if (allocated(value)) deallocate(value)
    allocate(value@ALLOC@)
    if (size(value, kind=int64) == 0) return
    allocate(ptrs(size(value, kind=int64)))
    ptrs = c_null_ptr
    if (.not. copy_get(self, p, DLITE_TYPE_REF, c_sizeof(c_null_ptr), &
         size(value, kind=int64), c_loc(ptrs), stat, errmsg)) return
    call wrap_refs(value, ptrs, size(value, kind=int64))
  end subroutine get_ref_r@R@
]=])

set(_set_ref_r0 [=[
  subroutine set_ref_r0(self, name, value, stat, errmsg)
@ARGS@
    type(dlite_instance), intent(in) :: value
    type(prop_t) :: p
    integer(int64) :: shp(0)
    type(c_ptr), target :: ptrs(1)
    if (.not. lookup(self, name, 0, DLITE_TYPE_REF, c_sizeof(c_null_ptr), p, &
         shp, stat, errmsg)) return
    ptrs(1) = value%ptr
    if (.not. copy_set(self, p, DLITE_TYPE_REF, c_sizeof(c_null_ptr), 1_int64, &
         c_loc(ptrs), stat, errmsg)) return
  end subroutine set_ref_r0
]=])

set(_set_ref [=[
  subroutine set_ref_r@R@(self, name, value, stat, errmsg)
@ARGS@
    type(dlite_instance), intent(in), contiguous :: value@DIMS@
    type(prop_t) :: p
    integer(int64) :: shp(@R@)
    type(c_ptr), allocatable, target :: ptrs(:)
    if (.not. lookup(self, name, @R@, DLITE_TYPE_REF, c_sizeof(c_null_ptr), p, &
         shp, stat, errmsg)) return
    if (.not. check_shape(name, shape(value, kind=int64), shp, stat, &
         errmsg)) return
    if (size(value, kind=int64) == 0) return
    allocate(ptrs(size(value, kind=int64)))
    call unwrap_refs(value, ptrs, size(value, kind=int64))
    if (.not. copy_set(self, p, DLITE_TYPE_REF, c_sizeof(c_null_ptr), &
         size(value, kind=int64), c_loc(ptrs), stat, errmsg)) return
  end subroutine set_ref_r@R@
]=])


# Appends the procedure generated from `template` to `procs` and its
# name to the list `names` (in parent scope).
macro(_emit template name)
  set(N "${_n}")
  set(DECL "${_decl}")
  set(FTYPE "${_ftype}")
  set(FSIZE "${_fsize}")
  set(ARGS "${_args}")
  string(CONFIGURE "${template}" _code @ONLY)
  string(APPEND _procs "\n${_code}")
  list(APPEND ${name} "${_procname}")
endmacro()


function(generate_typed_access outdir maxrank)
  set(_procs "")
  set(_list_get "")
  set(_list_set "")
  set(_list_get_string "")
  set(_list_get_pointer "")

  foreach(R RANGE 0 ${maxrank})
    # Rank-dependent substitutions
    if(R EQUAL 0)
      set(DIMS "")
      set(ALLOC "")
      set(_sfx "_r0")
    else()
      set(_colons ":")
      set(_alloc "shp(1)")
      if(R GREATER 1)
        foreach(i RANGE 2 ${R})
          string(APPEND _colons ",:")
          string(APPEND _alloc ",shp(${i})")
        endforeach()
      endif()
      set(DIMS "(${_colons})")
      set(ALLOC "(${_alloc})")
      set(_sfx "")
    endif()

    foreach(_t ${_numeric_types})
      string(REPLACE "|" ";" _t "${_t}")
      list(GET _t 0 _n)
      list(GET _t 1 _decl)
      list(GET _t 2 _ftype)
      list(GET _t 3 _fsize)
      set(_procname "get_${_n}_r${R}")
      _emit("${_get_numeric${_sfx}}" _list_get)
      set(_procname "set_${_n}_r${R}")
      _emit("${_set_numeric${_sfx}}" _list_set)
      set(_procname "get_pointer_${_n}_r${R}")
      _emit("${_pointer_numeric${_sfx}}" _list_get_pointer)
    endforeach()

    set(_n "")
    set(_decl "")
    set(_ftype "")
    set(_fsize "")
    foreach(_kind logical string ref)
      set(_procname "get_${_kind}_r${R}")
      _emit("${_get_${_kind}${_sfx}}" _list_get)
      set(_procname "set_${_kind}_r${R}")
      _emit("${_set_${_kind}${_sfx}}" _list_set)
    endforeach()
    set(_procname "get_alloc_string_r${R}")
    _emit("${_get_alloc_string${_sfx}}" _list_get_string)
  endforeach()

  # Type-bound procedure bindings
  set(_bindings "! Generated by GenerateTypedAccess.cmake -- do not edit\n")
  foreach(_generic get set get_string get_pointer)
    foreach(_name ${_list_${_generic}})
      string(APPEND _bindings "     procedure, private :: ${_name}\n")
    endforeach()
    foreach(_name ${_list_${_generic}})
      string(APPEND _bindings "     generic :: ${_generic} => ${_name}\n")
    endforeach()
  endforeach()

  file(WRITE "${outdir}/dlite_typed_bindings.inc.tmp" "${_bindings}")
  file(WRITE "${outdir}/dlite_typed_procedures.inc.tmp"
    "! Generated by GenerateTypedAccess.cmake -- do not edit\n${_procs}")

  # Only update the files if they have changed, to avoid recompilation
  foreach(_f dlite_typed_bindings.inc dlite_typed_procedures.inc)
    configure_file("${outdir}/${_f}.tmp" "${outdir}/${_f}" COPYONLY)
    file(REMOVE "${outdir}/${_f}.tmp")
  endforeach()
endfunction()
