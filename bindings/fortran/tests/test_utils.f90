!> Utilities for the tests of the Fortran bindings.
module test_utils
  use, intrinsic :: iso_fortran_env, only: error_unit, output_unit
  implicit none
  private

  public :: init_tests, check, finish_tests, srcdir

  !> Source directory of the tests (first command-line argument)
  character(len=:), allocatable, save :: srcdir

  integer, save :: nchecks = 0
  integer, save :: nfailures = 0

contains

  !> Initialises the tests.  Reads the test source directory from the
  !! first command-line argument.
  subroutine init_tests()
    integer :: n, stat
    call get_command_argument(1, length=n, status=stat)
    if (stat /= 0 .or. n == 0) then
       srcdir = '.'
    else
       allocate(character(len=n) :: srcdir)
       call get_command_argument(1, srcdir)
    end if
  end subroutine init_tests

  !> Checks that `condition` is true.  Otherwise `msg` is reported.
  subroutine check(condition, msg)
    logical, intent(in) :: condition
    character(len=*), intent(in) :: msg
    nchecks = nchecks + 1
    if (.not. condition) then
       nfailures = nfailures + 1
       write(error_unit, '(a)') 'FAILED: ' // msg
    end if
  end subroutine check

  !> Reports the result and stops with a non-zero exit code if any
  !! check failed.
  subroutine finish_tests()
    write(output_unit, '(i0, a, i0, a)') nchecks - nfailures, ' of ', &
         nchecks, ' checks passed'
    if (nfailures > 0) error stop 1
  end subroutine finish_tests

end module test_utils
