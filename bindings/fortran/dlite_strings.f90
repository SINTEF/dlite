!> Conversion of strings between Fortran and C.
!!
!! Fortran strings have a fixed length and are padded with blanks,
!! while C strings are terminated by a NUL character.  Trailing blanks
!! are therefore removed when converting a Fortran string to C.
module dlite_strings
  use, intrinsic :: iso_c_binding, only: c_ptr, c_char, c_null_char, &
       c_size_t, c_associated, c_f_pointer
  implicit none
  private

  public :: f_c_str, f_c_chars, c_f_str

  interface
     function c_strlen(s) result(n) bind(C, name="strlen")
       import :: c_ptr, c_size_t
       type(c_ptr), value, intent(in) :: s
       integer(c_size_t) :: n
     end function c_strlen
  end interface

contains

  !> Returns Fortran string `s` without trailing blanks as a
  !! NUL-terminated C string.
  pure function f_c_str(s) result(cstr)
    character(len=*), intent(in) :: s
    character(len=:, kind=c_char), allocatable :: cstr
    cstr = trim(s) // c_null_char
  end function f_c_str

  !> Like f_c_str(), but returns the C string as an array of characters.
  !! The result is interoperable and can be passed to `c_loc()`.
  pure function f_c_chars(s) result(chars)
    character(len=*), intent(in) :: s
    character(kind=c_char), allocatable :: chars(:)
    integer :: i, n
    n = len_trim(s)
    allocate(chars(n + 1))
    do i = 1, n
       chars(i) = s(i:i)
    end do
    chars(n + 1) = c_null_char
  end function f_c_chars

  !> Returns a copy of the NUL-terminated C string pointed to by `ptr`.
  !! An empty string is returned if `ptr` is NULL.
  function c_f_str(ptr) result(fstr)
    type(c_ptr), intent(in) :: ptr
    character(len=:), allocatable :: fstr
    character(kind=c_char), pointer :: chars(:)
    integer :: i, n
    if (.not. c_associated(ptr)) then
       fstr = ''
       return
    end if
    n = int(c_strlen(ptr))
    call c_f_pointer(ptr, chars, [n])
    allocate(character(len=n) :: fstr)
    do i = 1, n
       fstr(i:i) = chars(i)
    end do
  end function c_f_str

end module dlite_strings
