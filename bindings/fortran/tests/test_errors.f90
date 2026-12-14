!> Tests error handling in the `dlite` module.
program test_errors
  use, intrinsic :: iso_fortran_env, only: int64, real64
  use dlite
  use test_utils
  implicit none

  type(dlite_instance) :: inst, meta, none
  type(dlite_storage) :: storage
  integer :: stat
  character(len=:), allocatable :: msg
  real(real64) :: x
  integer(int64) :: n

  call init_tests()

  ! Loading non-existing files
  inst = dlite_load('json://non-existing.json?mode=r', stat, msg)
  call check(stat /= 0, 'load non-existing file')
  call check(len(msg) > 0, 'error message is set')
  call check(.not. inst%is_associated(), 'instance is not associated')

  storage = dlite_open('json', 'non-existing.json', 'mode=r', stat, msg)
  call check(stat /= 0, 'open non-existing file')
  call check(.not. storage%is_associated(), 'storage is not associated')

  ! Loading non-existing instance
  meta = dlite_load('json://' // srcdir // '/entities/Person.json?mode=r')
  storage = dlite_open('json', srcdir // '/input/persons.json', 'mode=r')
  inst = storage%load('00000000-0000-0000-0000-000000000000', stat, msg)
  call check(stat /= 0, 'load non-existing id')
  call check(.not. inst%is_associated(), 'no instance on error')

  ! A successful call resets stat and the error state
  inst = storage%load('d473aa6f-2da3-4889-a88d-0c96186c3fa2', stat, msg)
  call check(stat == 0, 'stat is reset on success')
  call check(inst%is_associated(), 'instance is loaded')

  ! Non-existing properties and dimensions
  call inst%get('nonexisting', x, stat, msg)
  call check(stat == DLITE_NAME_ERROR, 'non-existing property')
  call check(index(msg, 'DLiteNameError') == 1, 'error name in message')
  call check(index(msg, "'nonexisting'") > 0, 'property name in message')
  n = inst%dimension_size('X', stat, msg)
  call check(stat == DLITE_NAME_ERROR, 'non-existing dimension')
  msg = inst%dimension_name(10, stat)
  call check(stat == DLITE_INDEX_ERROR, 'dimension index out of range')

  ! Wrong type
  call inst%get('name', x, stat, msg)
  call check(stat == DLITE_TYPE_ERROR, 'string to real')

  ! Unassociated objects
  n = none%dimension_size('N', stat, msg)
  call check(stat == DLITE_NULL_REFERENCE_ERROR, 'unassociated instance')
  call none%save('json://x.json', stat)
  call check(stat == DLITE_NULL_REFERENCE_ERROR, 'save unassociated')
  call check(none%uuid(stat) == '', 'uuid of unassociated instance')
  call check(stat == DLITE_NULL_REFERENCE_ERROR, 'uuid stat')

  ! Creating instances of unknown metadata
  inst = dlite_create('http://example.com/unknown/0.1/X', [1], stat=stat)
  call check(stat /= 0, 'create unknown metadata')
  inst = dlite_create(meta%uri(), [-1, 1], stat=stat)
  call check(stat == DLITE_VALUE_ERROR, 'negative dimension')

  ! Invalid JSON
  inst = dlite_from_json('{"invalid', stat=stat, errmsg=msg)
  call check(stat /= 0, 'invalid JSON')

  ! dlite_error()
  call dlite_error(DLITE_VALUE_ERROR, 'my message', stat, msg)
  call check(stat == DLITE_VALUE_ERROR, 'dlite_error() stat')
  call check(msg == 'DLiteValueError: my message', 'dlite_error() message')

  deallocate(msg)
  call finish_tests()
end program test_errors
