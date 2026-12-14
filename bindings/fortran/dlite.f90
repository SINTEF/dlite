!> Fortran interface to DLite.
!!
!! The module provides the following types:
!!
!!   - `dlite_instance`: a reference to a DLite instance (data instance
!!     or metadata).
!!   - `dlite_storage`: a reference to an open DLite storage.
!!   - `dlite_relation`: a subject-predicate-object relation.
!!
!! `dlite_instance` and `dlite_storage` are reference counted.  An
!! object releases its reference when it goes out of scope, when it is
!! assigned a new value or when its `release()` method is called.
!! Assignment (`a = b`) creates a new reference to the same underlying
!! instance or storage.
!!
!! All procedures that may fail take the optional arguments
!!
!!   - `stat`: set to zero on success and to a (negative) DLite error
!!     code on failure.
!!   - `errmsg`: set to the error message on failure.
!!
!! If `stat` is not given and an error occurs, the error message is
!! written to standard error and the program stops.
!!
!! Property values are accessed with the generic type-bound procedures
!! `get()`, `set()`, `get_string()` and `get_pointer()`.  Arrays have the
!! same index order in Fortran as in DLite, i.e. `points(i, j)` in
!! Fortran corresponds to `points[i-1][j-1]` in C and Python.
module dlite
  use, intrinsic :: iso_c_binding
  use, intrinsic :: iso_fortran_env, only: int8, int16, int32, int64, &
       real32, real64, error_unit
  use dlite_capi
  use dlite_strings, only: f_c_str, f_c_chars, c_f_str
  implicit none
  private

  ! Public procedures
  public :: dlite_version
  public :: dlite_load
  public :: dlite_create
  public :: dlite_get
  public :: dlite_has
  public :: dlite_from_json
  public :: dlite_from_cptr
  public :: dlite_open
  public :: dlite_error

  ! DLite error codes (DLiteErrCode in dlite-errors.h)
  integer, parameter, public :: DLITE_SUCCESS = 0
  integer, parameter, public :: DLITE_UNKNOWN_ERROR = -1
  integer, parameter, public :: DLITE_IO_ERROR = -2
  integer, parameter, public :: DLITE_RUNTIME_ERROR = -3
  integer, parameter, public :: DLITE_INDEX_ERROR = -4
  integer, parameter, public :: DLITE_TYPE_ERROR = -5
  integer, parameter, public :: DLITE_DIVISION_BY_ZERO_ERROR = -6
  integer, parameter, public :: DLITE_OVERFLOW_ERROR = -7
  integer, parameter, public :: DLITE_SYNTAX_ERROR = -8
  integer, parameter, public :: DLITE_VALUE_ERROR = -9
  integer, parameter, public :: DLITE_SYSTEM_ERROR = -10
  integer, parameter, public :: DLITE_ATTRIBUTE_ERROR = -11
  integer, parameter, public :: DLITE_MEMORY_ERROR = -12
  integer, parameter, public :: DLITE_NULL_REFERENCE_ERROR = -13
  integer, parameter, public :: DLITE_OS_ERROR = -14
  integer, parameter, public :: DLITE_KEY_ERROR = -15
  integer, parameter, public :: DLITE_NAME_ERROR = -16
  integer, parameter, public :: DLITE_LOOKUP_ERROR = -17
  integer, parameter, public :: DLITE_PARSE_ERROR = -18
  integer, parameter, public :: DLITE_PERMISSION_ERROR = -19
  integer, parameter, public :: DLITE_SERIALISE_ERROR = -20
  integer, parameter, public :: DLITE_UNSUPPORTED_ERROR = -21
  integer, parameter, public :: DLITE_VERIFY_ERROR = -22
  integer, parameter, public :: DLITE_INCONSISTENT_DATA_ERROR = -23
  integer, parameter, public :: DLITE_INVALID_METADATA_ERROR = -24
  integer, parameter, public :: DLITE_STORAGE_OPEN_ERROR = -25
  integer, parameter, public :: DLITE_STORAGE_LOAD_ERROR = -26
  integer, parameter, public :: DLITE_STORAGE_SAVE_ERROR = -27
  integer, parameter, public :: DLITE_OPTION_ERROR = -28
  integer, parameter, public :: DLITE_MISSING_INSTANCE_ERROR = -29
  integer, parameter, public :: DLITE_MISSING_METADATA_ERROR = -30
  integer, parameter, public :: DLITE_METADATA_EXIST_ERROR = -31
  integer, parameter, public :: DLITE_MAPPING_ERROR = -32
  integer, parameter, public :: DLITE_PROTOCOL_ERROR = -33
  integer, parameter, public :: DLITE_PYTHON_ERROR = -34
  integer, parameter, public :: DLITE_TIMEOUT_ERROR = -35

  !> A subject-predicate-object relation.
  !!
  !! `d` is an optional datatype of the object and `id` an optional
  !! identifier of the relation.  Unset fields are empty strings.
  type, public :: dlite_relation
     character(len=:), allocatable :: s   !< subject
     character(len=:), allocatable :: p   !< predicate
     character(len=:), allocatable :: o   !< object
     character(len=:), allocatable :: d   !< datatype of object
     character(len=:), allocatable :: id  !< id of the relation
  end type dlite_relation

  interface dlite_relation
     module procedure relation_create
  end interface dlite_relation

  !> Reference to a DLite instance.
  type, public :: dlite_instance
     private
     type(c_ptr) :: ptr = c_null_ptr
   contains
     procedure :: is_associated => instance_is_associated
     procedure :: release => instance_release
     procedure :: cptr => instance_cptr
     procedure :: refcount => instance_refcount
     procedure :: uuid => instance_uuid
     procedure :: uri => instance_uri
     procedure :: meta_uri => instance_meta_uri
     procedure :: meta => instance_meta
     procedure :: is_meta => instance_is_meta
     procedure :: ndimensions => instance_ndimensions
     procedure :: nproperties => instance_nproperties
     procedure :: dimension_name => instance_dimension_name
     procedure :: property_name => instance_property_name
     procedure :: has_dimension => instance_has_dimension
     procedure :: has_property => instance_has_property
     procedure :: dimension_size => instance_dimension_size
     procedure :: set_dimension_size => instance_set_dimension_size
     procedure :: property_shape => instance_property_shape
     procedure :: property_type => instance_property_type
     procedure :: to_json => instance_to_json
     procedure, private :: save_url => instance_save_url
     procedure, private :: save_storage => instance_save_storage
     generic :: save => save_url, save_storage
     procedure, private :: get_relation_r0
     procedure, private :: get_relation_r1
     procedure, private :: set_relation_r0
     procedure, private :: set_relation_r1
     generic :: get => get_relation_r0, get_relation_r1
     generic :: set => set_relation_r0, set_relation_r1
     include "dlite_typed_bindings.inc"
     procedure, private :: instance_assign
     generic :: assignment(=) => instance_assign
     final :: instance_final
  end type dlite_instance

  !> Reference to an open DLite storage.
  type, public :: dlite_storage
     private
     type(c_ptr) :: ptr = c_null_ptr
   contains
     procedure :: is_associated => storage_is_associated
     procedure :: close => storage_close
     procedure :: release => storage_close
     procedure :: is_writable => storage_is_writable
     procedure :: uuids => storage_uuids
     procedure :: load => storage_load
     procedure, private :: storage_assign
     generic :: assignment(=) => storage_assign
     final :: storage_final
  end type dlite_storage

  !> Load an instance from a URL or an open storage.
  interface dlite_load
     module procedure load_url, load_storage
  end interface dlite_load

  !> Create a new instance.
  interface dlite_create
     module procedure create_int32, create_int64
  end interface dlite_create

  ! Information about a property, used internally.
  type :: prop_t
     integer(c_int) :: index = -1
     integer(c_int) :: type = -1
     integer(c_size_t) :: size = 0
     integer(c_int) :: ndims = 0
  end type prop_t

contains

  ! =====================================================================
  ! Error handling (internal)
  ! =====================================================================

  ! Reports an error.  If `stat` is present, `stat` and `errmsg` are
  ! assigned.  Otherwise the message is written to standard error and
  ! the program stops.
  subroutine report(code, msg, stat, errmsg)
    integer, intent(in) :: code
    character(len=*), intent(in) :: msg
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    if (present(stat)) then
       stat = code
       if (present(errmsg)) errmsg = msg
    else
       write(error_unit, '(a)') '** ' // msg
       error stop 1
    end if
  end subroutine report

  ! Returns the name of error `code`, like "DLiteValueError".
  function errname(code) result(name)
    integer, intent(in) :: code
    character(len=:), allocatable :: name
    name = c_f_str(dlite_errname(int(code, c_int)))
    if (len(name) < 5) then
       name = name // 'Error'
    else if (name(len(name)-4:) /= 'Error') then
       name = name // 'Error'
    end if
  end function errname

  ! Reports the current DLite error and clears it.
  subroutine c_error(stat, errmsg)
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    integer :: code
    character(len=:), allocatable :: msg
    code = dlite_errval()
    if (code == 0) code = DLITE_UNKNOWN_ERROR
    msg = c_f_str(dlite_errmsg())
    if (len(msg) == 0) msg = 'unknown error'
    msg = errname(code) // ': ' // msg
    call dlite_errclr()
    call report(code, msg, stat, errmsg)
  end subroutine c_error

  ! Reports an error detected on the Fortran side.
  subroutine f_error(code, msg, stat, errmsg)
    integer, intent(in) :: code
    character(len=*), intent(in) :: msg
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    call report(code, errname(code) // ': ' // msg, stat, errmsg)
  end subroutine f_error

  !> Reports an error with the given DLite error code and message.
  !!
  !! If `stat` is present, `stat` is set to `code` and `errmsg` (if
  !! present) to the message.  Otherwise the message is written to
  !! standard error and the program stops.
  !!
  !! This follows the error handling of the procedures in this module and
  !! is intended for libraries built on top of it.
  subroutine dlite_error(code, msg, stat, errmsg)
    integer, intent(in) :: code
    character(len=*), intent(in) :: msg
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    call f_error(code, msg, stat, errmsg)
  end subroutine dlite_error

  ! Sets `stat` to zero if present.
  subroutine success(stat)
    integer, intent(out), optional :: stat
    if (present(stat)) stat = DLITE_SUCCESS
  end subroutine success

  ! Returns the integer `n` as a string.
  pure function str(n) result(s)
    integer(int64), intent(in) :: n
    character(len=:), allocatable :: s
    character(len=24) :: buf
    write(buf, '(i0)') n
    s = trim(buf)
  end function str

  ! Returns false and reports an error if `self` is not associated.
  function check_instance(self, stat, errmsg) result(ok)
    class(dlite_instance), intent(in) :: self
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    logical :: ok
    ok = c_associated(self%ptr)
    if (ok) then
       call success(stat)
    else
       call f_error(DLITE_NULL_REFERENCE_ERROR, &
            'instance is not associated', stat, errmsg)
    end if
  end function check_instance

  ! =====================================================================
  ! Module procedures
  ! =====================================================================

  !> Returns the DLite version.
  function dlite_version() result(version)
    character(len=:), allocatable :: version
    version = c_f_str(dlite_get_version())
  end function dlite_version

  ! Makes `inst` own the C pointer `ptr`.  Reports an error if `ptr` is
  ! NULL.
  subroutine wrap(inst, ptr, stat, errmsg)
    type(dlite_instance), intent(inout) :: inst
    type(c_ptr), intent(in) :: ptr
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    call inst%release()
    if (c_associated(ptr)) then
       inst%ptr = ptr
       call success(stat)
    else
       call c_error(stat, errmsg)
    end if
  end subroutine wrap

  !> Loads an instance from `url`, which is of the form
  !! `driver://location?options#id`.
  function load_url(url, stat, errmsg) result(inst)
    character(len=*), intent(in) :: url
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(dlite_instance) :: inst
    type(c_ptr) :: ptr
    integer(c_int64_t) :: mask
    mask = dlite_fortran_errmask_push()
    ptr = dlite_instance_load_url(f_c_str(url))
    call dlite_fortran_errmask_pop(mask)
    call wrap(inst, ptr, stat, errmsg)
  end function load_url

  !> Loads instance `id` from an open storage.  If `id` is not given,
  !! the storage must contain exactly one instance.
  function load_storage(storage, id, stat, errmsg) result(inst)
    type(dlite_storage), intent(in) :: storage
    character(len=*), intent(in), optional :: id
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(dlite_instance) :: inst
    call load_sub(storage, inst, id, stat, errmsg)
  end function load_storage

  ! Creates a new instance.  `dims` are the dimension sizes.
  subroutine create(inst, metaid, dims, id, stat, errmsg)
    type(dlite_instance), intent(inout) :: inst
    character(len=*), intent(in) :: metaid
    integer(int64), intent(in) :: dims(:)
    character(len=*), intent(in), optional :: id
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    integer(c_size_t) :: cdims(max(size(dims), 1))
    character(kind=c_char), allocatable, target :: cid(:)
    type(c_ptr) :: idptr, ptr
    integer(c_int64_t) :: mask
    if (any(dims < 0)) then
       call f_error(DLITE_VALUE_ERROR, 'dimensions must be non-negative', &
            stat, errmsg)
       return
    end if
    cdims = 0
    cdims(1:size(dims)) = int(dims, c_size_t)
    idptr = c_null_ptr
    if (present(id)) then
       if (len_trim(id) > 0) then
          cid = f_c_chars(id)
          idptr = c_loc(cid)
       end if
    end if
    mask = dlite_fortran_errmask_push()
    ptr = dlite_instance_create_from_id(f_c_str(metaid), cdims, idptr)
    call dlite_fortran_errmask_pop(mask)
    call wrap(inst, ptr, stat, errmsg)
  end subroutine create

  !> Creates a new instance of metadata `metaid` with dimension sizes
  !! `dims` (in the order defined by the metadata).  `id` is an optional
  !! URI or UUID of the new instance.
  function create_int32(metaid, dims, id, stat, errmsg) result(inst)
    character(len=*), intent(in) :: metaid
    integer(int32), intent(in) :: dims(:)
    character(len=*), intent(in), optional :: id
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(dlite_instance) :: inst
    call create(inst, metaid, int(dims, int64), id, stat, errmsg)
  end function create_int32

  !> Like create_int32(), but with 64-bit dimension sizes.
  function create_int64(metaid, dims, id, stat, errmsg) result(inst)
    character(len=*), intent(in) :: metaid
    integer(int64), intent(in) :: dims(:)
    character(len=*), intent(in), optional :: id
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(dlite_instance) :: inst
    call create(inst, metaid, dims, id, stat, errmsg)
  end function create_int64

  !> Returns a new reference to the instance with the given URI or UUID.
  !!
  !! The instance is looked up in memory first and then in the storage
  !! plugin path (`DLITE_STORAGES`).  It is an error if it cannot be found.
  function dlite_get(id, stat, errmsg) result(inst)
    character(len=*), intent(in) :: id
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(dlite_instance) :: inst
    type(c_ptr) :: ptr
    integer(c_int64_t) :: mask
    mask = dlite_fortran_errmask_push()
    ptr = dlite_instance_get(f_c_str(id))
    call dlite_fortran_errmask_pop(mask)
    call wrap(inst, ptr, stat, errmsg)
  end function dlite_get

  !> Returns whether an instance with the given URI or UUID exists.
  !!
  !! If `check_storages` is true (default: false), the storage plugin
  !! path is also searched.
  function dlite_has(id, check_storages) result(has)
    character(len=*), intent(in) :: id
    logical, intent(in), optional :: check_storages
    logical :: has
    logical(c_bool) :: check
    integer(c_int64_t) :: mask
    check = .false.
    if (present(check_storages)) check = check_storages
    mask = dlite_fortran_errmask_push()
    has = c_associated(dlite_instance_has(f_c_str(id), check))
    call dlite_errclr()
    call dlite_fortran_errmask_pop(mask)
  end function dlite_has

  !> Creates an instance from its JSON representation.
  !!
  !! If `json` contains several instances, `id` selects which one to
  !! return.
  function dlite_from_json(json, id, stat, errmsg) result(inst)
    character(len=*), intent(in) :: json
    character(len=*), intent(in), optional :: id
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(dlite_instance) :: inst
    character(kind=c_char), allocatable, target :: cid(:)
    type(c_ptr) :: idptr, ptr
    integer(c_int64_t) :: mask
    idptr = c_null_ptr
    if (present(id)) then
       cid = f_c_chars(id)
       idptr = c_loc(cid)
    end if
    mask = dlite_fortran_errmask_push()
    ptr = dlite_json_sscan(json // c_null_char, idptr, c_null_ptr)
    call dlite_fortran_errmask_pop(mask)
    call wrap(inst, ptr, stat, errmsg)
  end function dlite_from_json

  !> Returns an instance referring to the C pointer `ptr` (a
  !! `DLiteInstance *`), for interoperability with C code.
  !!
  !! If `steal` is true, the returned instance takes over the reference
  !! owned by the caller.  Otherwise (default) a new reference is created.
  function dlite_from_cptr(ptr, steal) result(inst)
    type(c_ptr), intent(in) :: ptr
    logical, intent(in), optional :: steal
    type(dlite_instance) :: inst
    integer(c_int) :: n
    logical :: steal_
    steal_ = .false.
    if (present(steal)) steal_ = steal
    if (c_associated(ptr) .and. .not. steal_) n = dlite_instance_incref(ptr)
    inst%ptr = ptr
  end function dlite_from_cptr

  !> Opens a storage.
  !!
  !! `driver` is the name of the storage plugin, `location` is typically
  !! a file name and `options` a semicolon-separated string of options,
  !! like `"mode=r"`.
  function dlite_open(driver, location, options, stat, errmsg) &
       result(storage)
    character(len=*), intent(in) :: driver
    character(len=*), intent(in) :: location
    character(len=*), intent(in), optional :: options
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(dlite_storage) :: storage
    type(c_ptr) :: ptr
    integer(c_int64_t) :: mask
    character(len=:), allocatable :: opts
    opts = ''
    if (present(options)) opts = options
    mask = dlite_fortran_errmask_push()
    ptr = dlite_storage_open(f_c_str(driver), f_c_str(location), &
         f_c_str(opts))
    call dlite_fortran_errmask_pop(mask)
    if (c_associated(ptr)) then
       storage%ptr = ptr
       call success(stat)
    else
       call c_error(stat, errmsg)
    end if
  end function dlite_open

  ! =====================================================================
  ! dlite_relation
  ! =====================================================================

  !> Creates a new relation.
  function relation_create(s, p, o, d, id) result(rel)
    character(len=*), intent(in) :: s, p, o
    character(len=*), intent(in), optional :: d, id
    type(dlite_relation) :: rel
    rel%s = s
    rel%p = p
    rel%o = o
    rel%d = ''
    rel%id = ''
    if (present(d)) rel%d = d
    if (present(id)) rel%id = id
  end function relation_create

  ! =====================================================================
  ! dlite_instance: life time
  ! =====================================================================

  impure elemental subroutine instance_assign(lhs, rhs)
    class(dlite_instance), intent(inout) :: lhs
    class(dlite_instance), intent(in) :: rhs
    type(c_ptr) :: old
    integer(c_int) :: n
    old = lhs%ptr
    if (c_associated(rhs%ptr)) n = dlite_instance_incref(rhs%ptr)
    lhs%ptr = rhs%ptr
    if (c_associated(old)) n = dlite_instance_decref(old)
  end subroutine instance_assign

  impure elemental subroutine instance_final(self)
    type(dlite_instance), intent(inout) :: self
    call self%release()
  end subroutine instance_final

  !> Releases the reference to the instance.  The instance is freed
  !! when its last reference is released.
  impure elemental subroutine instance_release(self)
    class(dlite_instance), intent(inout) :: self
    integer(c_int) :: n
    if (c_associated(self%ptr)) n = dlite_instance_decref(self%ptr)
    self%ptr = c_null_ptr
  end subroutine instance_release

  !> Returns whether this object refers to an instance.
  pure function instance_is_associated(self) result(associated)
    class(dlite_instance), intent(in) :: self
    logical :: associated
    associated = c_associated(self%ptr)
  end function instance_is_associated

  !> Returns a C pointer (`DLiteInstance *`) to the instance.  The
  !! reference is borrowed: it is valid as long as this object refers to
  !! the instance.
  function instance_cptr(self) result(ptr)
    class(dlite_instance), intent(in) :: self
    type(c_ptr) :: ptr
    ptr = self%ptr
  end function instance_cptr

  !> Returns the reference count of the instance (0 if not associated).
  function instance_refcount(self) result(count)
    class(dlite_instance), intent(in) :: self
    integer :: count
    count = int(dlite_fortran_refcount(self%ptr))
  end function instance_refcount

  ! =====================================================================
  ! dlite_instance: information
  ! =====================================================================

  !> Returns the UUID of the instance.
  function instance_uuid(self, stat, errmsg) result(uuid)
    class(dlite_instance), intent(in) :: self
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    character(len=:), allocatable :: uuid
    uuid = ''
    if (.not. check_instance(self, stat, errmsg)) return
    uuid = c_f_str(dlite_instance_get_uuid(self%ptr))
  end function instance_uuid

  !> Returns the URI of the instance or an empty string if it has none.
  function instance_uri(self, stat, errmsg) result(uri)
    class(dlite_instance), intent(in) :: self
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    character(len=:), allocatable :: uri
    uri = ''
    if (.not. check_instance(self, stat, errmsg)) return
    uri = c_f_str(dlite_instance_get_uri(self%ptr))
  end function instance_uri

  !> Returns the URI of the metadata of the instance.
  function instance_meta_uri(self, stat, errmsg) result(uri)
    class(dlite_instance), intent(in) :: self
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    character(len=:), allocatable :: uri
    uri = ''
    if (.not. check_instance(self, stat, errmsg)) return
    uri = c_f_str(dlite_instance_get_meta_uri(self%ptr))
  end function instance_meta_uri

  !> Returns the metadata of the instance.
  function instance_meta(self, stat, errmsg) result(meta)
    class(dlite_instance), intent(in) :: self
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(dlite_instance) :: meta
    if (.not. check_instance(self, stat, errmsg)) return
    call wrap(meta, dlite_fortran_meta(self%ptr), stat, errmsg)
  end function instance_meta

  !> Returns whether the instance is metadata.
  function instance_is_meta(self) result(ismeta)
    class(dlite_instance), intent(in) :: self
    logical :: ismeta
    ismeta = .false.
    if (c_associated(self%ptr)) ismeta = dlite_fortran_is_meta(self%ptr) /= 0
  end function instance_is_meta

  !> Returns the number of dimensions of the instance.
  function instance_ndimensions(self, stat, errmsg) result(n)
    class(dlite_instance), intent(in) :: self
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    integer :: n
    n = 0
    if (.not. check_instance(self, stat, errmsg)) return
    n = int(dlite_fortran_ndimensions(self%ptr))
  end function instance_ndimensions

  !> Returns the number of properties of the instance.
  function instance_nproperties(self, stat, errmsg) result(n)
    class(dlite_instance), intent(in) :: self
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    integer :: n
    n = 0
    if (.not. check_instance(self, stat, errmsg)) return
    n = int(dlite_fortran_nproperties(self%ptr))
  end function instance_nproperties

  !> Returns the name of dimension number `i` (1-based).
  function instance_dimension_name(self, i, stat, errmsg) result(name)
    class(dlite_instance), intent(in) :: self
    integer, intent(in) :: i
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    character(len=:), allocatable :: name
    type(c_ptr) :: ptr
    integer(c_int64_t) :: mask
    name = ''
    if (.not. check_instance(self, stat, errmsg)) return
    mask = dlite_fortran_errmask_push()
    ptr = dlite_fortran_dimension_name(self%ptr, int(i - 1, c_int))
    call dlite_fortran_errmask_pop(mask)
    if (c_associated(ptr)) then
       name = c_f_str(ptr)
    else
       call c_error(stat, errmsg)
    end if
  end function instance_dimension_name

  !> Returns the name of property number `i` (1-based).
  function instance_property_name(self, i, stat, errmsg) result(name)
    class(dlite_instance), intent(in) :: self
    integer, intent(in) :: i
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    character(len=:), allocatable :: name
    type(c_ptr) :: ptr
    integer(c_int64_t) :: mask
    name = ''
    if (.not. check_instance(self, stat, errmsg)) return
    mask = dlite_fortran_errmask_push()
    ptr = dlite_fortran_property_name(self%ptr, int(i - 1, c_int))
    call dlite_fortran_errmask_pop(mask)
    if (c_associated(ptr)) then
       name = c_f_str(ptr)
    else
       call c_error(stat, errmsg)
    end if
  end function instance_property_name

  !> Returns whether the instance has a dimension with the given name.
  function instance_has_dimension(self, name) result(has)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    logical :: has
    integer(c_int64_t) :: mask
    has = .false.
    if (.not. c_associated(self%ptr)) return
    mask = dlite_fortran_errmask_push()
    has = dlite_fortran_dimension_index(self%ptr, f_c_str(name)) >= 0
    call dlite_errclr()
    call dlite_fortran_errmask_pop(mask)
  end function instance_has_dimension

  !> Returns whether the instance has a property with the given name.
  function instance_has_property(self, name) result(has)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    logical :: has
    integer(c_int64_t) :: mask
    has = .false.
    if (.not. c_associated(self%ptr)) return
    mask = dlite_fortran_errmask_push()
    has = dlite_fortran_property_index(self%ptr, f_c_str(name)) >= 0
    call dlite_errclr()
    call dlite_fortran_errmask_pop(mask)
  end function instance_has_property

  !> Returns the size of dimension `name`.
  function instance_dimension_size(self, name, stat, errmsg) result(n)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    integer(int64) :: n
    integer(c_int) :: i
    integer(c_int64_t) :: mask
    n = -1
    if (.not. check_instance(self, stat, errmsg)) return
    mask = dlite_fortran_errmask_push()
    i = dlite_fortran_dimension_index(self%ptr, f_c_str(name))
    call dlite_fortran_errmask_pop(mask)
    if (i < 0) then
       call c_error(stat, errmsg)
       return
    end if
    n = dlite_fortran_dimension_size(self%ptr, i)
  end function instance_dimension_size

  !> Changes the size of dimension `name` to `n`.
  !!
  !! All properties depending on the dimension are reallocated.  New
  !! elements are zeroed.  For multi-dimensional properties where another
  !! dimension than the first is changed, the existing values should be
  !! considered invalidated.
  subroutine instance_set_dimension_size(self, name, n, stat, errmsg)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    integer(int64), intent(in) :: n
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    integer(c_int) :: istat
    integer(c_int64_t) :: mask
    if (.not. check_instance(self, stat, errmsg)) return
    if (n < 0) then
       call f_error(DLITE_VALUE_ERROR, 'dimension size must be non-negative', &
            stat, errmsg)
       return
    end if
    mask = dlite_fortran_errmask_push()
    istat = dlite_instance_set_dimension_size(self%ptr, f_c_str(name), &
         int(n, c_size_t))
    call dlite_fortran_errmask_pop(mask)
    if (istat /= 0) call c_error(stat, errmsg)
  end subroutine instance_set_dimension_size

  ! Looks up property `name` and returns its information in `p`.
  ! If `shape` is present, it is allocated and assigned the shape of the
  ! property.  Returns false on error.
  function prop_info(self, name, p, shape, stat, errmsg) result(ok)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    type(prop_t), intent(out) :: p
    integer(int64), allocatable, intent(out), optional :: shape(:)
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    logical :: ok
    integer(c_int) :: istat
    integer(c_int64_t) :: mask
    integer(c_int64_t), allocatable :: cshape(:)
    ok = .false.
    if (.not. check_instance(self, stat, errmsg)) return
    mask = dlite_fortran_errmask_push()
    istat = 1
    p%index = dlite_fortran_property_index(self%ptr, f_c_str(name))
    if (p%index >= 0) istat = dlite_fortran_property_info( &
         self%ptr, p%index, p%type, p%size, p%ndims)
    if (istat == 0 .and. present(shape)) then
       allocate(cshape(max(p%ndims, 1)))
       istat = dlite_fortran_property_shape(self%ptr, p%index, cshape)
       shape = int(cshape(1:p%ndims), int64)
    end if
    call dlite_fortran_errmask_pop(mask)
    if (istat /= 0) then
       call c_error(stat, errmsg)
       return
    end if
    ok = .true.
  end function prop_info

  !> Returns the shape of property `name`.  Scalars have shape `[]`.
  function instance_property_shape(self, name, stat, errmsg) result(shape)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    integer(int64), allocatable :: shape(:)
    type(prop_t) :: p
    if (.not. prop_info(self, name, p, shape, stat, errmsg)) then
       if (.not. allocated(shape)) allocate(shape(0))
    end if
  end function instance_property_shape

  !> Returns the type name of property `name`, like `"float64"`,
  !! `"string20"` or `"ref"`.
  function instance_property_type(self, name, stat, errmsg) result(typename)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    character(len=:), allocatable :: typename
    type(prop_t) :: p
    character(kind=c_char) :: buf(64)
    integer :: i
    integer(c_int) :: istat
    integer(c_int64_t) :: mask
    typename = ''
    if (.not. prop_info(self, name, p, stat=stat, errmsg=errmsg)) return
    mask = dlite_fortran_errmask_push()
    istat = dlite_fortran_property_typename(self%ptr, p%index, buf, &
         int(size(buf), c_size_t))
    call dlite_fortran_errmask_pop(mask)
    if (istat /= 0) then
       call c_error(stat, errmsg)
       return
    end if
    do i = 1, size(buf)
       if (buf(i) == c_null_char) exit
       typename = typename // buf(i)
    end do
  end function instance_property_type

  !> Returns a JSON representation of the instance.
  function instance_to_json(self, indent, stat, errmsg) result(json)
    class(dlite_instance), intent(in) :: self
    integer, intent(in), optional :: indent
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    character(len=:), allocatable :: json
    type(c_ptr) :: ptr
    integer(c_int) :: indent_
    integer(c_int64_t) :: mask
    json = ''
    if (.not. check_instance(self, stat, errmsg)) return
    indent_ = 0
    if (present(indent)) indent_ = int(indent, c_int)
    mask = dlite_fortran_errmask_push()
    ptr = dlite_json_aprint(self%ptr, indent_, DLITE_JSON_SINGLE)
    call dlite_fortran_errmask_pop(mask)
    if (.not. c_associated(ptr)) then
       call c_error(stat, errmsg)
       return
    end if
    json = c_f_str(ptr)
    call dlite_fortran_free(ptr)
  end function instance_to_json

  !> Saves the instance to `url`, which is of the form
  !! `driver://location?options`.
  subroutine instance_save_url(self, url, stat, errmsg)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: url
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    integer(c_int) :: istat
    integer(c_int64_t) :: mask
    if (.not. check_instance(self, stat, errmsg)) return
    mask = dlite_fortran_errmask_push()
    istat = dlite_instance_save_url(f_c_str(url), self%ptr)
    call dlite_fortran_errmask_pop(mask)
    if (istat /= 0) call c_error(stat, errmsg)
  end subroutine instance_save_url

  !> Saves the instance to an open storage.
  subroutine instance_save_storage(self, storage, stat, errmsg)
    class(dlite_instance), intent(in) :: self
    type(dlite_storage), intent(in) :: storage
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    integer(c_int) :: istat
    integer(c_int64_t) :: mask
    if (.not. check_instance(self, stat, errmsg)) return
    if (.not. c_associated(storage%ptr)) then
       call f_error(DLITE_NULL_REFERENCE_ERROR, &
            'storage is not associated', stat, errmsg)
       return
    end if
    mask = dlite_fortran_errmask_push()
    istat = dlite_instance_save(storage%ptr, self%ptr)
    call dlite_fortran_errmask_pop(mask)
    if (istat /= 0) call c_error(stat, errmsg)
  end subroutine instance_save_storage

  ! =====================================================================
  ! dlite_instance: property access (internal helpers)
  ! =====================================================================

  ! Looks up property `name` and checks that it can be accessed as a
  ! Fortran variable of rank `rank` and type `ftype`/`fsize`.  On
  ! success, the property information is returned in `p` and the shape
  ! of the corresponding Fortran array in `shp`.
  !
  ! A blob property can be accessed as an int8 array with an extra
  ! leading dimension of length equal to the blob size.
  function lookup(self, name, rank, ftype, fsize, p, shp, stat, errmsg) &
       result(ok)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    integer, intent(in) :: rank
    integer(c_int), intent(in) :: ftype
    integer(c_size_t), intent(in) :: fsize
    type(prop_t), intent(out) :: p
    integer(int64), intent(out) :: shp(rank)
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    logical :: ok
    integer(int64), allocatable :: pshape(:)
    integer :: extra
    ok = .false.
    if (.not. prop_info(self, name, p, pshape, stat, errmsg)) return
    extra = 0
    if (p%type == DLITE_TYPE_BLOB .and. ftype == DLITE_TYPE_INT .and. fsize == 1) &
         extra = 1
    if (p%ndims + extra /= rank) then
       call f_error(DLITE_INDEX_ERROR, "property '" // trim(name) // &
            "' has " // str(int(p%ndims + extra, int64)) // &
            " dimension(s), but the Fortran variable has rank " // &
            str(int(rank, int64)), stat, errmsg)
       return
    end if
    if (extra == 1) shp(1) = int(p%size, int64)
    shp(1+extra:) = pshape
    ok = .true.
  end function lookup

  ! Checks that the shape of a Fortran array matches the property.
  function check_shape(name, fshape, shp, stat, errmsg) result(ok)
    character(len=*), intent(in) :: name
    integer(int64), intent(in) :: fshape(:)
    integer(int64), intent(in) :: shp(:)
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    logical :: ok
    character(len=:), allocatable :: s1, s2
    integer :: i
    ok = all(fshape == shp)
    if (ok) return
    s1 = ''
    s2 = ''
    do i = 1, size(shp)
       s1 = s1 // str(shp(i))
       s2 = s2 // str(fshape(i))
       if (i < size(shp)) then
          s1 = s1 // ','
          s2 = s2 // ','
       end if
    end do
    call f_error(DLITE_INDEX_ERROR, "property '" // trim(name) // &
         "' has shape (" // s1 // "), but the Fortran array has shape (" // &
         s2 // ")", stat, errmsg)
  end function check_shape

  ! Checks that property `p` has exactly the type `ftype` and size `fsize`.
  function check_exact(name, p, ftype, fsize, stat, errmsg) result(ok)
    character(len=*), intent(in) :: name
    type(prop_t), intent(in) :: p
    integer(c_int), intent(in) :: ftype
    integer(c_size_t), intent(in) :: fsize
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    logical :: ok
    ok = (p%type == ftype .and. p%size == fsize)
    if (ok) return
    call f_error(DLITE_TYPE_ERROR, "the type of the Fortran pointer does " // &
         "not match the type of property '" // trim(name) // "' exactly", &
         stat, errmsg)
  end function check_exact

  ! Copies `n` elements from property `p` to the Fortran buffer `buf`.
  function copy_get(self, p, ftype, fsize, n, buf, stat, errmsg) result(ok)
    class(dlite_instance), intent(in) :: self
    type(prop_t), intent(in) :: p
    integer(c_int), intent(in) :: ftype
    integer(c_size_t), intent(in) :: fsize
    integer(int64), intent(in) :: n
    type(c_ptr), intent(in) :: buf
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    logical :: ok
    integer(c_int) :: istat
    integer(c_int64_t) :: mask
    mask = dlite_fortran_errmask_push()
    istat = dlite_fortran_get(self%ptr, p%index, ftype, fsize, &
         int(n, c_int64_t), buf)
    call dlite_fortran_errmask_pop(mask)
    ok = (istat == 0)
    if (ok) then
       call success(stat)
    else
       call c_error(stat, errmsg)
    end if
  end function copy_get

  ! Assigns property `p` from `n` elements in the Fortran buffer `buf`.
  function copy_set(self, p, ftype, fsize, n, buf, stat, errmsg) result(ok)
    class(dlite_instance), intent(in) :: self
    type(prop_t), intent(in) :: p
    integer(c_int), intent(in) :: ftype
    integer(c_size_t), intent(in) :: fsize
    integer(int64), intent(in) :: n
    type(c_ptr), intent(in) :: buf
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    logical :: ok
    integer(c_int) :: istat
    integer(c_int64_t) :: mask
    mask = dlite_fortran_errmask_push()
    istat = dlite_fortran_set(self%ptr, p%index, ftype, fsize, &
         int(n, c_int64_t), buf)
    call dlite_fortran_errmask_pop(mask)
    ok = (istat == 0)
    if (ok) then
       call success(stat)
    else
       call c_error(stat, errmsg)
    end if
  end function copy_set

  ! Copies `n` strings of length `flen` from property `p` to `buf`.
  function copy_get_chars(self, p, flen, n, buf, stat, errmsg) result(ok)
    class(dlite_instance), intent(in) :: self
    type(prop_t), intent(in) :: p
    integer, intent(in) :: flen
    integer(int64), intent(in) :: n
    character(kind=c_char), intent(inout) :: buf(*)
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    logical :: ok
    integer(c_int) :: istat
    integer(c_int64_t) :: mask
    mask = dlite_fortran_errmask_push()
    istat = dlite_fortran_get_chars(self%ptr, p%index, DLITE_TYPE_FIXSTRING, &
         int(flen, c_size_t), int(n, c_int64_t), buf)
    call dlite_fortran_errmask_pop(mask)
    ok = (istat == 0)
    if (ok) then
       call success(stat)
    else
       call c_error(stat, errmsg)
    end if
  end function copy_get_chars

  ! Assigns property `p` from `n` strings of length `flen` in `buf`.
  function copy_set_chars(self, p, flen, n, buf, stat, errmsg) result(ok)
    class(dlite_instance), intent(in) :: self
    type(prop_t), intent(in) :: p
    integer, intent(in) :: flen
    integer(int64), intent(in) :: n
    character(kind=c_char), intent(in) :: buf(*)
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    logical :: ok
    integer(c_int) :: istat
    integer(c_int64_t) :: mask
    mask = dlite_fortran_errmask_push()
    istat = dlite_fortran_set_chars(self%ptr, p%index, DLITE_TYPE_FIXSTRING, &
         int(flen, c_size_t), int(n, c_int64_t), buf)
    call dlite_fortran_errmask_pop(mask)
    ok = (istat == 0)
    if (ok) then
       call success(stat)
    else
       call c_error(stat, errmsg)
    end if
  end function copy_set_chars

  ! Returns the length of the longest string in property `p` or -1 on
  ! error.
  function string_maxlen(self, p, stat, errmsg) result(n)
    class(dlite_instance), intent(in) :: self
    type(prop_t), intent(in) :: p
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    integer :: n
    integer(c_int64_t) :: mask
    mask = dlite_fortran_errmask_push()
    n = int(dlite_fortran_string_maxlen(self%ptr, p%index))
    call dlite_fortran_errmask_pop(mask)
    if (n < 0) call c_error(stat, errmsg)
  end function string_maxlen

  ! Makes the elements of `arr` own the instance pointers in `ptrs`.
  subroutine wrap_refs(arr, ptrs, n)
    type(dlite_instance), intent(inout) :: arr(*)
    type(c_ptr), intent(in) :: ptrs(*)
    integer(int64), intent(in) :: n
    integer(int64) :: k
    do k = 1, n
       call arr(k)%release()
       arr(k)%ptr = ptrs(k)
    end do
  end subroutine wrap_refs

  ! Copies the instance pointers of the elements of `arr` to `ptrs`.
  subroutine unwrap_refs(arr, ptrs, n)
    type(dlite_instance), intent(in) :: arr(*)
    type(c_ptr), intent(out) :: ptrs(*)
    integer(int64), intent(in) :: n
    integer(int64) :: k
    do k = 1, n
       ptrs(k) = arr(k)%ptr
    end do
  end subroutine unwrap_refs

  ! =====================================================================
  ! dlite_instance: relations
  ! =====================================================================

  ! Returns relation `k` (0-based) of property `p`.
  function relation_get(self, p, k) result(rel)
    class(dlite_instance), intent(in) :: self
    type(prop_t), intent(in) :: p
    integer(int64), intent(in) :: k
    type(dlite_relation) :: rel
    rel%s = c_f_str(dlite_fortran_get_relation(self%ptr, p%index, k, 's'))
    rel%p = c_f_str(dlite_fortran_get_relation(self%ptr, p%index, k, 'p'))
    rel%o = c_f_str(dlite_fortran_get_relation(self%ptr, p%index, k, 'o'))
    rel%d = c_f_str(dlite_fortran_get_relation(self%ptr, p%index, k, 'd'))
    rel%id = c_f_str(dlite_fortran_get_relation(self%ptr, p%index, k, 'i'))
  end function relation_get

  ! Assigns relation `k` (0-based) of property `p`.
  function relation_set(self, p, k, rel, stat, errmsg) result(ok)
    class(dlite_instance), intent(in) :: self
    type(prop_t), intent(in) :: p
    integer(int64), intent(in) :: k
    type(dlite_relation), intent(in) :: rel
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    logical :: ok
    character(kind=c_char), allocatable, target :: cd(:), cid(:)
    type(c_ptr) :: dptr, idptr
    integer(c_int) :: istat
    integer(c_int64_t) :: mask
    if (.not. (allocated(rel%s) .and. allocated(rel%p) .and. &
         allocated(rel%o))) then
       call f_error(DLITE_VALUE_ERROR, &
            'relation subject, predicate and object must be set', &
            stat, errmsg)
       ok = .false.
       return
    end if
    dptr = c_null_ptr
    idptr = c_null_ptr
    if (allocated(rel%d)) then
       if (len_trim(rel%d) > 0) then
          cd = f_c_chars(rel%d)
          dptr = c_loc(cd)
       end if
    end if
    if (allocated(rel%id)) then
       if (len_trim(rel%id) > 0) then
          cid = f_c_chars(rel%id)
          idptr = c_loc(cid)
       end if
    end if
    mask = dlite_fortran_errmask_push()
    istat = dlite_fortran_set_relation(self%ptr, p%index, k, &
         f_c_str(rel%s), f_c_str(rel%p), f_c_str(rel%o), dptr, idptr)
    call dlite_fortran_errmask_pop(mask)
    ok = (istat == 0)
    if (ok) then
       call success(stat)
    else
       call c_error(stat, errmsg)
    end if
  end function relation_set

  subroutine get_relation_r0(self, name, value, stat, errmsg)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    type(dlite_relation), intent(out) :: value
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(prop_t) :: p
    integer(int64) :: shp(0)
    if (.not. lookup(self, name, 0, DLITE_TYPE_RELATION, 0_c_size_t, p, shp, &
         stat, errmsg)) return
    if (p%type /= DLITE_TYPE_RELATION) then
       call f_error(DLITE_TYPE_ERROR, "property '" // trim(name) // &
            "' is not a relation", stat, errmsg)
       return
    end if
    value = relation_get(self, p, 0_int64)
  end subroutine get_relation_r0

  subroutine get_relation_r1(self, name, value, stat, errmsg)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    type(dlite_relation), allocatable, intent(inout) :: value(:)
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(prop_t) :: p
    integer(int64) :: shp(1), k
    if (.not. lookup(self, name, 1, DLITE_TYPE_RELATION, 0_c_size_t, p, shp, &
         stat, errmsg)) return
    if (p%type /= DLITE_TYPE_RELATION) then
       call f_error(DLITE_TYPE_ERROR, "property '" // trim(name) // &
            "' is not a relation", stat, errmsg)
       return
    end if
    if (allocated(value)) deallocate(value)
    allocate(value(shp(1)))
    do k = 1, shp(1)
       value(k) = relation_get(self, p, k - 1)
    end do
  end subroutine get_relation_r1

  subroutine set_relation_r0(self, name, value, stat, errmsg)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    type(dlite_relation), intent(in) :: value
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(prop_t) :: p
    integer(int64) :: shp(0)
    if (.not. lookup(self, name, 0, DLITE_TYPE_RELATION, 0_c_size_t, p, shp, &
         stat, errmsg)) return
    if (.not. relation_set(self, p, 0_int64, value, stat, errmsg)) return
  end subroutine set_relation_r0

  subroutine set_relation_r1(self, name, value, stat, errmsg)
    class(dlite_instance), intent(in) :: self
    character(len=*), intent(in) :: name
    type(dlite_relation), intent(in) :: value(:)
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(prop_t) :: p
    integer(int64) :: shp(1), k
    if (.not. lookup(self, name, 1, DLITE_TYPE_RELATION, 0_c_size_t, p, shp, &
         stat, errmsg)) return
    if (.not. check_shape(name, shape(value, kind=int64), shp, stat, &
         errmsg)) return
    do k = 1, shp(1)
       if (.not. relation_set(self, p, k - 1, value(k), stat, errmsg)) return
    end do
  end subroutine set_relation_r1

  ! Generated specific procedures for get(), set(), get_string() and
  ! get_pointer()
  include "dlite_typed_procedures.inc"

  ! =====================================================================
  ! dlite_storage
  ! =====================================================================

  impure elemental subroutine storage_assign(lhs, rhs)
    class(dlite_storage), intent(inout) :: lhs
    class(dlite_storage), intent(in) :: rhs
    type(c_ptr) :: old
    integer(c_int) :: istat
    old = lhs%ptr
    if (c_associated(rhs%ptr)) call dlite_fortran_storage_incref(rhs%ptr)
    lhs%ptr = rhs%ptr
    if (c_associated(old)) istat = dlite_storage_close(old)
  end subroutine storage_assign

  impure elemental subroutine storage_final(self)
    type(dlite_storage), intent(inout) :: self
    call self%close()
  end subroutine storage_final

  !> Releases the reference to the storage.  The storage is closed when
  !! its last reference is released.
  impure elemental subroutine storage_close(self)
    class(dlite_storage), intent(inout) :: self
    integer(c_int) :: istat
    if (c_associated(self%ptr)) istat = dlite_storage_close(self%ptr)
    self%ptr = c_null_ptr
  end subroutine storage_close

  !> Returns whether this object refers to an open storage.
  pure function storage_is_associated(self) result(associated)
    class(dlite_storage), intent(in) :: self
    logical :: associated
    associated = c_associated(self%ptr)
  end function storage_is_associated

  !> Returns whether the storage is writable.
  function storage_is_writable(self) result(writable)
    class(dlite_storage), intent(in) :: self
    logical :: writable
    writable = .false.
    if (c_associated(self%ptr)) &
         writable = dlite_storage_is_writable(self%ptr) /= 0
  end function storage_is_writable

  !> Returns the UUIDs of all instances in the storage.  If `pattern` is
  !! given, only instances whose metadata URI matches the glob pattern
  !! are included.
  function storage_uuids(self, pattern, stat, errmsg) result(uuids)
    class(dlite_storage), intent(in) :: self
    character(len=*), intent(in), optional :: pattern
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    character(len=36), allocatable :: uuids(:)
    character(kind=c_char), allocatable, target :: cpattern(:)
    type(c_ptr) :: patptr, ptr
    type(c_ptr), pointer :: ptrs(:)
    integer :: i, n
    integer(c_int64_t) :: mask
    allocate(uuids(0))
    if (.not. c_associated(self%ptr)) then
       call f_error(DLITE_NULL_REFERENCE_ERROR, &
            'storage is not associated', stat, errmsg)
       return
    end if
    patptr = c_null_ptr
    if (present(pattern)) then
       cpattern = f_c_chars(pattern)
       patptr = c_loc(cpattern)
    end if
    ! dlite_storage_uuids() returns NULL both on error and when no
    ! instance matches, so the error state is used to tell them apart.
    call dlite_errclr()
    mask = dlite_fortran_errmask_push()
    ptr = dlite_storage_uuids(self%ptr, patptr)
    call dlite_fortran_errmask_pop(mask)
    if (.not. c_associated(ptr)) then
       if (dlite_errval() /= 0) then
          call c_error(stat, errmsg)
       else if (present(stat)) then
          stat = DLITE_SUCCESS
       end if
       return
    end if
    ! Count the number of UUIDs (the array is NULL-terminated)
    n = 0
    do
       call c_f_pointer(ptr, ptrs, [n + 1])
       if (.not. c_associated(ptrs(n + 1))) exit
       n = n + 1
    end do
    deallocate(uuids)
    allocate(uuids(n))
    do i = 1, n
       uuids(i) = c_f_str(ptrs(i))
    end do
    call dlite_storage_uuids_free(ptr)
    call success(stat)
  end function storage_uuids

  !> Loads instance `id` from the storage.  If `id` is not given, the
  !! storage must contain exactly one instance.
  function storage_load(self, id, stat, errmsg) result(inst)
    class(dlite_storage), intent(in) :: self
    character(len=*), intent(in), optional :: id
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    type(dlite_instance) :: inst
    call load_sub(self, inst, id, stat, errmsg)
  end function storage_load

  ! Loads instance `id` from storage `storage` into `inst`.
  subroutine load_sub(storage, inst, id, stat, errmsg)
    class(dlite_storage), intent(in) :: storage
    type(dlite_instance), intent(inout) :: inst
    character(len=*), intent(in), optional :: id
    integer, intent(out), optional :: stat
    character(len=:), allocatable, intent(out), optional :: errmsg
    character(kind=c_char), allocatable, target :: cid(:)
    type(c_ptr) :: idptr, ptr
    integer(c_int64_t) :: mask
    if (.not. c_associated(storage%ptr)) then
       call f_error(DLITE_NULL_REFERENCE_ERROR, &
            'storage is not associated', stat, errmsg)
       return
    end if
    idptr = c_null_ptr
    if (present(id)) then
       cid = f_c_chars(id)
       idptr = c_loc(cid)
    end if
    mask = dlite_fortran_errmask_push()
    ptr = dlite_instance_load(storage%ptr, idptr)
    call dlite_fortran_errmask_pop(mask)
    call wrap(inst, ptr, stat, errmsg)
  end subroutine load_sub

end module dlite
