!> Tests Fortran modules generated with dlite-codegen.
program test_entity
  use, intrinsic :: iso_fortran_env, only: int8, int16, int32, int64, &
       real32, real64
  use dlite
  use test_utils
  use Person, only: TPerson, PERSON_URI
  use Scan3D, only: TScan3D
  use AllTypes, only: TAllTypes, ALL_TYPES_URI
  implicit none

  call init_tests()
  call test_meta_lookup()
  call test_load()
  call test_storage()
  call test_errors()
  call test_create_and_save()
  call test_resize()
  call test_alltypes()
  call finish_tests()

contains

  ! The test sets DLITE_STORAGES to Person.json (see CMakeLists.txt), so
  ! the Person data model is obtained from DLite, while AllTypes is
  ! created from the JSON embedded in the generated module.
  subroutine test_meta_lookup()
    type(TPerson) :: p
    type(TAllTypes) :: t
    call check(.not. dlite_has(PERSON_URI), 'Person not in memory')
    call check(dlite_has(PERSON_URI, check_storages=.true.), &
         'Person in storage search path')
    call check(.not. dlite_has(ALL_TYPES_URI, check_storages=.true.), &
         'AllTypes not in storage search path')
    p = TPerson(1, 1)
    call p%to_instance()
    call check(p%instance%meta_uri() == PERSON_URI, 'Person metadata')
    t = TAllTypes(1, 1, 1)
    call t%to_instance()
    call check(t%instance%meta_uri() == ALL_TYPES_URI, &
         'AllTypes metadata from embedded JSON')
  end subroutine test_meta_lookup

  subroutine test_load()
    type(TPerson) :: p

    call p%load('json://' // srcdir // &
         '/input/persons.json?mode=r#d473aa6f-2da3-4889-a88d-0c96186c3fa2')
    call check(p%instance%uuid() == 'd473aa6f-2da3-4889-a88d-0c96186c3fa2', &
         'uuid')
    call check(p%N == 2 .and. p%M == 3, 'dimensions')
    call check(p%name == 'first name middle name last name -!!--- names', &
         'name')
    call check(p%age == 23.0_real64, 'age')
    call check(size(p%skills) == 2, 'size of skills')
    call check(p%skills(1) == 'python' .and. p%skills(2) == 'fortran', &
         'skills')
    call check(all(p%temperature == [37.5_real64, 36.9_real64, 37.1_real64]), &
         'temperature')

    ! Load another instance into the same object
    call p%load('json://' // srcdir // &
         '/input/persons.json?mode=r#ccdcb6a5-b730-4fd4-a98b-3cd8470c928b')
    call check(p%name == 'Elisa', 'name of second person')
    call check(size(p%skills) == 3 .and. p%skills(3) == 'c++', &
         'arrays are reallocated')
  end subroutine test_load

  subroutine test_storage()
    type(dlite_storage) :: storage
    type(TPerson) :: p
    type(TScan3D) :: scan

    storage = dlite_open('json', srcdir // '/input/inputs.json', 'mode=r')
    call p%load(storage, 'b04965e6-a9bb-591f-8f8a-1adcb2c8dc39')
    call check(p%name == 'Joe', 'person from storage')
    call scan%load(storage, '4b166dbe-d99d-5091-abdd-95b83330ed3a')
    call check(scan%date == '2020-09-05', 'scan date')
    call check(scan%P == 5 .and. scan%N == 3, 'scan dimensions')
    call check(all(shape(scan%points) == [5, 3]), 'scan shape')
    call check(all(scan%points(1, :) == [1.0_real64, 2.0_real64, 3.0_real64]),&
         'index order of points')
    call check(scan%points(5, 3) == 15.0_real64, 'last point')
  end subroutine test_storage

  subroutine test_errors()
    type(TPerson) :: p
    type(TScan3D) :: scan
    integer :: stat
    character(len=:), allocatable :: msg

    call p%load('json://' // srcdir // &
         '/input/persons.json?mode=r#00000000-0000-0000-0000-000000000000', &
         stat, msg)
    call check(stat /= 0, 'load non-existing instance')
    call check(.not. p%instance%is_associated(), 'no instance on error')

    call scan%load('json://' // srcdir // &
         '/input/persons.json?mode=r#d473aa6f-2da3-4889-a88d-0c96186c3fa2', &
         stat, msg)
    call check(stat == DLITE_TYPE_ERROR, 'load person into scan')
    call check(index(msg, PERSON_URI) > 0, 'type error message: ' // msg)
  end subroutine test_errors

  subroutine test_create_and_save()
    type(TPerson) :: john, p
    character(len=:), allocatable :: uuid

    john = TPerson(2, 4)
    call check(john%N == 2 .and. john%M == 4, 'constructor dimensions')
    call check(size(john%skills) == 2 .and. size(john%temperature) == 4, &
         'constructor allocates arrays')
    call check(all(john%temperature == 0), 'arrays are initialised')
    john%name = 'John Doe'
    john%age = 45
    john%skills = [character(len=10) :: 'c++', 'py']
    john%temperature = [37.5, 37.6, 37.9, 36.8]
    call john%save('json://test_entity_person.json?mode=w')
    call check(john%instance%is_associated(), 'save creates instance')
    uuid = john%instance%uuid()

    call p%load('json://test_entity_person.json?mode=r#' // uuid)
    call check(p%name == 'John Doe', 'saved name')
    call check(p%age == 45, 'saved age')
    call check(p%skills(2) == 'py', 'saved skills')
    call check(all(p%temperature == john%temperature), 'saved temperature')

    ! Saving again updates the same instance
    john%age = 46
    call john%save('json://test_entity_person.json?mode=w')
    call check(john%instance%uuid() == uuid, 'uuid is kept')
    call p%load('json://test_entity_person.json?mode=r#' // uuid)
    call check(p%age == 46, 'updated age')
  end subroutine test_create_and_save

  subroutine test_resize()
    type(TPerson) :: john, p
    character(len=:), allocatable :: uuid
    integer :: stat

    john = TPerson(2, 2)
    john%name = 'John'
    call john%to_instance()
    uuid = john%instance%uuid()

    ! Reallocate arrays with other sizes
    john%skills = [character(len=10) :: 'a', 'b', 'c', 'd', 'e']
    john%temperature = [36.6]
    call john%save('json://test_entity_resize.json?mode=w')
    call check(john%N == 5 .and. john%M == 1, &
         'dimensions are updated from arrays')
    call check(john%instance%uuid() == uuid, 'uuid is kept after resize')
    call check(john%instance%dimension_size('N') == 5, 'instance is resized')
    call p%load('json://test_entity_resize.json?mode=r#' // uuid)
    call check(size(p%skills) == 5 .and. p%skills(5) == 'e', 'resized skills')
    call check(size(p%temperature) == 1, 'resized temperature')

    ! Too long string
    john%skills(1) = 'abcdefghij'
    call john%save('json://test_entity_resize.json?mode=w', stat)
    call check(stat == 0, 'string of maximum length')
  end subroutine test_resize

  subroutine test_alltypes()
    type(TAllTypes) :: t, t2, other
    character(len=:), allocatable :: uuid
    integer :: i, j, k

    other = TAllTypes(1, 1, 1)
    call other%to_instance()

    t = TAllTypes(2, 3, 2)
    t%blob = [1_int8, 2_int8, 3_int8]
    t%flag = .true.
    t%i8 = -8
    t%i16 = -16
    t%i32 = -32
    t%i64 = -64
    t%u8 = 255
    t%u16 = 65535
    t%u32 = 4294967295_int64
    t%u64 = huge(0_int64)
    t%f32 = 3.25
    t%f64 = 6.5_real64
    t%fixstr = 'fixed'
    t%str = "It's a string"
    t%ref = other%instance
    t%rel = dlite_relation('subject', 'predicate', 'object')
    t%flags = [.true., .false.]
    t%ints = [1, 2]
    t%uints = [3, 4]
    t%imat = reshape([11, 21, 12, 22, 13, 23], [2, 3])
    t%reals = 0.5_real64
    do k = 1, 2
       do j = 1, 3
          do i = 1, 2
             t%cube(i, j, k) = real(100 * i + 10 * j + k, real32)
          end do
       end do
    end do
    t%fixstrs = ['ab   ', 'cdefg']
    t%strs = ['short ', 'longer']
    t%blobs = reshape([1_int8, 2_int8, 3_int8, 4_int8], [2, 2])
    t%refs = [other%instance, other%instance]
    ! Filled element by element to avoid a gfortran leak with function
    ! results in array constructors
    t%rels(1) = dlite_relation('a', 'b', 'c')
    t%rels(2) = dlite_relation('d', 'e', 'f')

    call t%save('json://test_entity_alltypes.json?mode=w')
    uuid = t%instance%uuid()
    call check(index(t%instance%to_json(), '"imat": [[11, 12, 13], [21, 22, 23]]') &
         > 0, 'index order of generated module')

    call t2%load('json://test_entity_alltypes.json?mode=r#' // uuid)
    call check(t2%instance%meta_uri() == ALL_TYPES_URI, 'meta uri')
    call check(all(t2%blob == t%blob), 'blob')
    call check(t2%flag, 'flag')
    call check(t2%i8 == -8 .and. t2%i16 == -16 .and. t2%i32 == -32 .and. &
         t2%i64 == -64, 'signed integers')
    call check(t2%u8 == 255 .and. t2%u16 == 65535 .and. &
         t2%u32 == 4294967295_int64 .and. t2%u64 == huge(0_int64), &
         'unsigned integers')
    call check(t2%f32 == 3.25 .and. t2%f64 == 6.5_real64, 'reals')
    call check(t2%fixstr == 'fixed', 'fixstr')
    call check(t2%str == "It's a string", 'str')
    call check(t2%ref%uuid() == other%instance%uuid(), 'ref')
    call check(t2%rel%s == 'subject' .and. t2%rel%o == 'object', 'rel')
    call check(t2%flags(1) .and. .not. t2%flags(2), 'flags')
    call check(all(t2%ints == [1, 2]) .and. all(t2%uints == [3, 4]), &
         'integer arrays')
    call check(all(t2%imat == t%imat), 'imat')
    call check(all(t2%reals == 0.5_real64), 'reals array')
    call check(all(t2%cube == t%cube), 'cube')
    call check(t2%fixstrs(2) == 'cdefg', 'fixstrs')
    call check(t2%strs(1) == 'short' .and. t2%strs(2) == 'longer', 'strs')
    call check(all(t2%blobs == t%blobs), 'blobs')
    call check(t2%refs(2)%uuid() == other%instance%uuid(), 'refs')
    call check(t2%rels(2)%p == 'e', 'rels')
  end subroutine test_alltypes

end program test_entity
