!> Interfaces to the DLite C library.
!!
!! This module is internal to the Fortran bindings.  It only contains
!! `bind(C)` interfaces that match the C prototypes exactly.  Use the
!! `dlite` module instead.
module dlite_capi
  use, intrinsic :: iso_c_binding, only: c_ptr, c_int, c_size_t, c_char, &
       c_int64_t, c_bool
  implicit none
  public

  ! DLite types (DLiteType in dlite-type.h)
  integer(c_int), parameter :: DLITE_TYPE_BLOB = 0
  integer(c_int), parameter :: DLITE_TYPE_BOOL = 1
  integer(c_int), parameter :: DLITE_TYPE_INT = 2
  integer(c_int), parameter :: DLITE_TYPE_UINT = 3
  integer(c_int), parameter :: DLITE_TYPE_FLOAT = 4
  integer(c_int), parameter :: DLITE_TYPE_FIXSTRING = 5
  integer(c_int), parameter :: DLITE_TYPE_STRINGPTR = 6
  integer(c_int), parameter :: DLITE_TYPE_REF = 7
  integer(c_int), parameter :: DLITE_TYPE_DIMENSION = 8
  integer(c_int), parameter :: DLITE_TYPE_PROPERTY = 9
  integer(c_int), parameter :: DLITE_TYPE_RELATION = 10

  ! Flags for dlite_json_aprint() (DLiteJsonFlag in dlite-json.h)
  integer(c_int), parameter :: DLITE_JSON_SINGLE = 1
  integer(c_int), parameter :: DLITE_JSON_URIKEY = 2
  integer(c_int), parameter :: DLITE_JSON_WITH_UUID = 4
  integer(c_int), parameter :: DLITE_JSON_WITH_META = 8

  interface

     ! ----------------------------------------------------------------
     ! dlite-misc.h, dlite-errors.h
     ! ----------------------------------------------------------------

     ! const char *dlite_get_version(void);
     function dlite_get_version() result(ptr) bind(C)
       import :: c_ptr
       type(c_ptr) :: ptr
     end function dlite_get_version

     ! const char *dlite_errmsg(void);
     function dlite_errmsg() result(ptr) bind(C)
       import :: c_ptr
       type(c_ptr) :: ptr
     end function dlite_errmsg

     ! int dlite_errval(void);
     function dlite_errval() result(code) bind(C)
       import :: c_int
       integer(c_int) :: code
     end function dlite_errval

     ! void dlite_errclr(void);
     subroutine dlite_errclr() bind(C)
     end subroutine dlite_errclr

     ! const char *dlite_errname(DLiteErrCode code);
     function dlite_errname(code) result(ptr) bind(C)
       import :: c_ptr, c_int
       integer(c_int), value, intent(in) :: code
       type(c_ptr) :: ptr
     end function dlite_errname

     ! ----------------------------------------------------------------
     ! dlite-storage.h
     ! ----------------------------------------------------------------

     ! DLiteStorage *dlite_storage_open(const char *driver,
     !                                  const char *location,
     !                                  const char *options);
     function dlite_storage_open(driver, location, options) result(s) &
          bind(C)
       import :: c_ptr, c_char
       character(kind=c_char), intent(in) :: driver(*)
       character(kind=c_char), intent(in) :: location(*)
       character(kind=c_char), intent(in) :: options(*)
       type(c_ptr) :: s
     end function dlite_storage_open

     ! int dlite_storage_close(DLiteStorage *s);
     function dlite_storage_close(s) result(stat) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: s
       integer(c_int) :: stat
     end function dlite_storage_close

     ! int dlite_storage_is_writable(const DLiteStorage *s);
     function dlite_storage_is_writable(s) result(writable) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: s
       integer(c_int) :: writable
     end function dlite_storage_is_writable

     ! char **dlite_storage_uuids(const DLiteStorage *s,
     !                            const char *pattern);
     function dlite_storage_uuids(s, pattern) result(uuids) bind(C)
       import :: c_ptr
       type(c_ptr), value, intent(in) :: s
       type(c_ptr), value, intent(in) :: pattern
       type(c_ptr) :: uuids
     end function dlite_storage_uuids

     ! void dlite_storage_uuids_free(char **uuids);
     subroutine dlite_storage_uuids_free(uuids) bind(C)
       import :: c_ptr
       type(c_ptr), value, intent(in) :: uuids
     end subroutine dlite_storage_uuids_free

     ! ----------------------------------------------------------------
     ! dlite-entity.h
     ! ----------------------------------------------------------------

     ! DLiteInstance *dlite_instance_create_from_id(const char *metaid,
     !                                              const size_t *dims,
     !                                              const char *id);
     function dlite_instance_create_from_id(metaid, dims, id) result(inst) &
          bind(C)
       import :: c_ptr, c_char, c_size_t
       character(kind=c_char), intent(in) :: metaid(*)
       integer(c_size_t), intent(in) :: dims(*)
       type(c_ptr), value, intent(in) :: id
       type(c_ptr) :: inst
     end function dlite_instance_create_from_id

     ! DLiteInstance *dlite_instance_get(const char *id);
     function dlite_instance_get(id) result(inst) bind(C)
       import :: c_ptr, c_char
       character(kind=c_char), intent(in) :: id(*)
       type(c_ptr) :: inst
     end function dlite_instance_get

     ! DLiteInstance *dlite_instance_has(const char *id,
     !                                   bool check_storages);
     ! Returns a borrowed reference or NULL.
     function dlite_instance_has(id, check_storages) result(inst) bind(C)
       import :: c_ptr, c_char, c_bool
       character(kind=c_char), intent(in) :: id(*)
       logical(c_bool), value, intent(in) :: check_storages
       type(c_ptr) :: inst
     end function dlite_instance_has

     ! DLiteInstance *dlite_instance_load(const DLiteStorage *s,
     !                                    const char *id);
     function dlite_instance_load(s, id) result(inst) bind(C)
       import :: c_ptr
       type(c_ptr), value, intent(in) :: s
       type(c_ptr), value, intent(in) :: id
       type(c_ptr) :: inst
     end function dlite_instance_load

     ! DLiteInstance *dlite_instance_load_url(const char *url);
     function dlite_instance_load_url(url) result(inst) bind(C)
       import :: c_ptr, c_char
       character(kind=c_char), intent(in) :: url(*)
       type(c_ptr) :: inst
     end function dlite_instance_load_url

     ! int dlite_instance_save(DLiteStorage *s, const DLiteInstance *inst);
     function dlite_instance_save(s, inst) result(stat) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: s
       type(c_ptr), value, intent(in) :: inst
       integer(c_int) :: stat
     end function dlite_instance_save

     ! int dlite_instance_save_url(const char *url,
     !                             const DLiteInstance *inst);
     function dlite_instance_save_url(url, inst) result(stat) bind(C)
       import :: c_ptr, c_char, c_int
       character(kind=c_char), intent(in) :: url(*)
       type(c_ptr), value, intent(in) :: inst
       integer(c_int) :: stat
     end function dlite_instance_save_url

     ! int dlite_instance_incref(DLiteInstance *inst);
     function dlite_instance_incref(inst) result(count) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: inst
       integer(c_int) :: count
     end function dlite_instance_incref

     ! int dlite_instance_decref(DLiteInstance *inst);
     function dlite_instance_decref(inst) result(count) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: inst
       integer(c_int) :: count
     end function dlite_instance_decref

     ! int dlite_instance_set_dimension_size(DLiteInstance *inst,
     !                                      const char *name, size_t size);
     function dlite_instance_set_dimension_size(inst, name, size) &
          result(stat) bind(C)
       import :: c_ptr, c_char, c_size_t, c_int
       type(c_ptr), value, intent(in) :: inst
       character(kind=c_char), intent(in) :: name(*)
       integer(c_size_t), value, intent(in) :: size
       integer(c_int) :: stat
     end function dlite_instance_set_dimension_size

     ! const char *dlite_instance_get_uuid(const DLiteInstance *inst);
     function dlite_instance_get_uuid(inst) result(ptr) bind(C)
       import :: c_ptr
       type(c_ptr), value, intent(in) :: inst
       type(c_ptr) :: ptr
     end function dlite_instance_get_uuid

     ! const char *dlite_instance_get_uri(const DLiteInstance *inst);
     function dlite_instance_get_uri(inst) result(ptr) bind(C)
       import :: c_ptr
       type(c_ptr), value, intent(in) :: inst
       type(c_ptr) :: ptr
     end function dlite_instance_get_uri

     ! const char *dlite_instance_get_meta_uri(const DLiteInstance *inst);
     function dlite_instance_get_meta_uri(inst) result(ptr) bind(C)
       import :: c_ptr
       type(c_ptr), value, intent(in) :: inst
       type(c_ptr) :: ptr
     end function dlite_instance_get_meta_uri

     ! ----------------------------------------------------------------
     ! dlite-json.h
     ! ----------------------------------------------------------------

     ! char *dlite_json_aprint(const DLiteInstance *inst, int indent,
     !                         DLiteJsonFlag flags);
     function dlite_json_aprint(inst, indent, flags) result(ptr) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: indent
       integer(c_int), value, intent(in) :: flags
       type(c_ptr) :: ptr
     end function dlite_json_aprint

     ! DLiteInstance *dlite_json_sscan(const char *src, const char *id,
     !                                 const char *metaid);
     function dlite_json_sscan(src, id, metaid) result(inst) bind(C)
       import :: c_ptr, c_char
       character(kind=c_char), intent(in) :: src(*)
       type(c_ptr), value, intent(in) :: id
       type(c_ptr), value, intent(in) :: metaid
       type(c_ptr) :: inst
     end function dlite_json_sscan

     ! ----------------------------------------------------------------
     ! dlite-fortran.c (helper functions for the Fortran bindings)
     ! ----------------------------------------------------------------

     function dlite_fortran_errmask_push() result(mask) bind(C)
       import :: c_int64_t
       integer(c_int64_t) :: mask
     end function dlite_fortran_errmask_push

     subroutine dlite_fortran_errmask_pop(mask) bind(C)
       import :: c_int64_t
       integer(c_int64_t), value, intent(in) :: mask
     end subroutine dlite_fortran_errmask_pop

     subroutine dlite_fortran_free(ptr) bind(C)
       import :: c_ptr
       type(c_ptr), value, intent(in) :: ptr
     end subroutine dlite_fortran_free

     function dlite_fortran_refcount(inst) result(count) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: inst
       integer(c_int) :: count
     end function dlite_fortran_refcount

     subroutine dlite_fortran_storage_incref(s) bind(C)
       import :: c_ptr
       type(c_ptr), value, intent(in) :: s
     end subroutine dlite_fortran_storage_incref

     function dlite_fortran_meta(inst) result(meta) bind(C)
       import :: c_ptr
       type(c_ptr), value, intent(in) :: inst
       type(c_ptr) :: meta
     end function dlite_fortran_meta

     function dlite_fortran_is_meta(inst) result(ismeta) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: inst
       integer(c_int) :: ismeta
     end function dlite_fortran_is_meta

     function dlite_fortran_ndimensions(inst) result(n) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: inst
       integer(c_int) :: n
     end function dlite_fortran_ndimensions

     function dlite_fortran_nproperties(inst) result(n) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: inst
       integer(c_int) :: n
     end function dlite_fortran_nproperties

     function dlite_fortran_dimension_name(inst, i) result(ptr) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       type(c_ptr) :: ptr
     end function dlite_fortran_dimension_name

     function dlite_fortran_property_name(inst, i) result(ptr) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       type(c_ptr) :: ptr
     end function dlite_fortran_property_name

     function dlite_fortran_dimension_index(inst, name) result(i) bind(C)
       import :: c_ptr, c_int, c_char
       type(c_ptr), value, intent(in) :: inst
       character(kind=c_char), intent(in) :: name(*)
       integer(c_int) :: i
     end function dlite_fortran_dimension_index

     function dlite_fortran_dimension_size(inst, i) result(n) bind(C)
       import :: c_ptr, c_int, c_int64_t
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       integer(c_int64_t) :: n
     end function dlite_fortran_dimension_size

     function dlite_fortran_property_index(inst, name) result(i) bind(C)
       import :: c_ptr, c_int, c_char
       type(c_ptr), value, intent(in) :: inst
       character(kind=c_char), intent(in) :: name(*)
       integer(c_int) :: i
     end function dlite_fortran_property_index

     function dlite_fortran_property_info(inst, i, type, size, ndims) &
          result(stat) bind(C)
       import :: c_ptr, c_int, c_size_t
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       integer(c_int), intent(out) :: type
       integer(c_size_t), intent(out) :: size
       integer(c_int), intent(out) :: ndims
       integer(c_int) :: stat
     end function dlite_fortran_property_info

     function dlite_fortran_property_shape(inst, i, shape) result(stat) &
          bind(C)
       import :: c_ptr, c_int, c_int64_t
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       integer(c_int64_t), intent(out) :: shape(*)
       integer(c_int) :: stat
     end function dlite_fortran_property_shape

     function dlite_fortran_property_typename(inst, i, buf, n) &
          result(stat) bind(C)
       import :: c_ptr, c_int, c_char, c_size_t
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       character(kind=c_char), intent(out) :: buf(*)
       integer(c_size_t), value, intent(in) :: n
       integer(c_int) :: stat
     end function dlite_fortran_property_typename

     function dlite_fortran_property_data(inst, i) result(ptr) bind(C)
       import :: c_ptr, c_int
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       type(c_ptr) :: ptr
     end function dlite_fortran_property_data

     function dlite_fortran_get(inst, i, ftype, fsize, n, buf) &
          result(stat) bind(C)
       import :: c_ptr, c_int, c_size_t, c_int64_t
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       integer(c_int), value, intent(in) :: ftype
       integer(c_size_t), value, intent(in) :: fsize
       integer(c_int64_t), value, intent(in) :: n
       type(c_ptr), value, intent(in) :: buf
       integer(c_int) :: stat
     end function dlite_fortran_get

     function dlite_fortran_set(inst, i, ftype, fsize, n, buf) &
          result(stat) bind(C)
       import :: c_ptr, c_int, c_size_t, c_int64_t
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       integer(c_int), value, intent(in) :: ftype
       integer(c_size_t), value, intent(in) :: fsize
       integer(c_int64_t), value, intent(in) :: n
       type(c_ptr), value, intent(in) :: buf
       integer(c_int) :: stat
     end function dlite_fortran_set

     ! Same as dlite_fortran_get(), but for a character buffer
     function dlite_fortran_get_chars(inst, i, ftype, fsize, n, buf) &
          result(stat) bind(C)
       import :: c_ptr, c_int, c_size_t, c_int64_t, c_char
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       integer(c_int), value, intent(in) :: ftype
       integer(c_size_t), value, intent(in) :: fsize
       integer(c_int64_t), value, intent(in) :: n
       character(kind=c_char), intent(inout) :: buf(*)
       integer(c_int) :: stat
     end function dlite_fortran_get_chars

     ! Same as dlite_fortran_set(), but for a character buffer
     function dlite_fortran_set_chars(inst, i, ftype, fsize, n, buf) &
          result(stat) bind(C)
       import :: c_ptr, c_int, c_size_t, c_int64_t, c_char
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       integer(c_int), value, intent(in) :: ftype
       integer(c_size_t), value, intent(in) :: fsize
       integer(c_int64_t), value, intent(in) :: n
       character(kind=c_char), intent(in) :: buf(*)
       integer(c_int) :: stat
     end function dlite_fortran_set_chars

     function dlite_fortran_string_maxlen(inst, i) result(n) bind(C)
       import :: c_ptr, c_int, c_int64_t
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       integer(c_int64_t) :: n
     end function dlite_fortran_string_maxlen

     function dlite_fortran_get_relation(inst, i, k, field) result(ptr) &
          bind(C)
       import :: c_ptr, c_int, c_int64_t, c_char
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       integer(c_int64_t), value, intent(in) :: k
       character(kind=c_char), value, intent(in) :: field
       type(c_ptr) :: ptr
     end function dlite_fortran_get_relation

     function dlite_fortran_set_relation(inst, i, k, s, p, o, d, id) &
          result(stat) bind(C)
       import :: c_ptr, c_int, c_int64_t, c_char
       type(c_ptr), value, intent(in) :: inst
       integer(c_int), value, intent(in) :: i
       integer(c_int64_t), value, intent(in) :: k
       character(kind=c_char), intent(in) :: s(*)
       character(kind=c_char), intent(in) :: p(*)
       character(kind=c_char), intent(in) :: o(*)
       type(c_ptr), value, intent(in) :: d
       type(c_ptr), value, intent(in) :: id
       integer(c_int) :: stat
     end function dlite_fortran_set_relation

  end interface

end module dlite_capi
