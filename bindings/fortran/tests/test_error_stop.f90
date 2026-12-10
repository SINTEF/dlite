!> Tests that the program stops with an error message if an error occurs
!! and `stat` is not given.  The test passes if the output matches the
!! expected error message.
program test_error_stop
  use, intrinsic :: iso_fortran_env, only: real64
  use dlite
  use test_utils
  implicit none

  type(dlite_instance) :: meta, inst
  real(real64) :: x

  call init_tests()
  meta = dlite_load('json://' // srcdir // '/entities/Person.json?mode=r')
  inst = dlite_create(meta%uri(), [1, 1])
  call inst%get('nonexisting', x)
  print *, 'This line should not be reached'
end program test_error_stop
