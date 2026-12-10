!> Tests the `dlite` module: instances, property access, reference
!! counting, storages and JSON serialisation.
program test_instance
  use, intrinsic :: iso_fortran_env, only: int8, int16, int32, int64, &
       real32, real64
  use, intrinsic :: iso_c_binding, only: c_bool
  use dlite
  use test_utils
  implicit none

  character(len=*), parameter :: uri = &
       'http://onto-ns.com/meta/fortran-test/0.1/AllTypes'

  call init_tests()
  call test_metadata()
  call test_scalars()
  call test_conversions()
  call test_arrays()
  call test_strings()
  call test_blobs()
  call test_refs()
  call test_relations()
  call test_refcount()
  call test_storage()
  call test_json()
  call finish_tests()

contains

  ! Loads the AllTypes data model and creates an instance of it.
  function new_instance(n, m, k) result(inst)
    integer, intent(in) :: n, m, k
    type(dlite_instance) :: inst
    type(dlite_instance) :: meta
    if (.not. dlite_has(uri)) &
         meta = dlite_load('json://' // srcdir // &
         '/entities/AllTypes.json?mode=r')
    inst = dlite_create(uri, [n, m, k])
  end function new_instance

  subroutine test_metadata()
    type(dlite_instance) :: inst, meta
    integer(int64), allocatable :: shp(:)

    meta = dlite_load('json://' // srcdir // '/entities/AllTypes.json?mode=r')
    call check(meta%is_associated(), 'metadata is loaded')
    call check(meta%is_meta(), 'metadata is metadata')
    call check(meta%uri() == uri, 'metadata uri')
    call check(dlite_has(uri), 'dlite_has() finds metadata')

    inst = dlite_create(uri, [2, 3, 4], 'http://example.com/inst1')
    call check(inst%is_associated(), 'instance is created')
    call check(.not. inst%is_meta(), 'instance is not metadata')
    call check(inst%uri() == 'http://example.com/inst1', 'instance uri')
    call check(len(inst%uuid()) == 36, 'uuid has length 36')
    call check(inst%meta_uri() == uri, 'meta_uri()')
    meta = inst%meta()
    call check(meta%uri() == uri, 'meta()')
    call check(inst%ndimensions() == 3, 'ndimensions()')
    call check(inst%nproperties() == 27, 'nproperties()')
    call check(inst%dimension_name(2) == 'M', 'dimension_name()')
    call check(inst%property_name(1) == 'blob', 'property_name()')
    call check(inst%has_dimension('K'), 'has_dimension()')
    call check(.not. inst%has_dimension('X'), 'not has_dimension()')
    call check(inst%has_property('cube'), 'has_property()')
    call check(.not. inst%has_property('nope'), 'not has_property()')
    call check(inst%dimension_size('M') == 3, 'dimension_size()')
    shp = inst%property_shape('cube')
    call check(size(shp) == 3, 'property_shape() size')
    call check(all(shp == [2, 3, 4]), 'property_shape() values')
    shp = inst%property_shape('flag')
    call check(size(shp) == 0, 'property_shape() of scalar')
    call check(inst%property_type('fixstr') == 'string10', 'property_type()')
    call check(inst%property_type('u16') == 'uint16', 'property_type() uint')

    call inst%set_dimension_size('N', 5_int64)
    call check(inst%dimension_size('N') == 5, 'set_dimension_size()')
    shp = inst%property_shape('reals')
    call check(all(shp == [5, 3]), 'property shape after resize')

    ! Create with uuid as id
    inst = dlite_create(uri, [1_int64, 1_int64, 1_int64], &
         '8f7d0c4e-6a30-4b3e-9f62-6f3e4c5d1a2b')
    call check(inst%uuid() == '8f7d0c4e-6a30-4b3e-9f62-6f3e4c5d1a2b', &
         'create with uuid')
    call check(inst%uri() == '', 'no uri')
  end subroutine test_metadata

  subroutine test_scalars()
    type(dlite_instance) :: inst
    logical :: flag
    logical(c_bool) :: cflag
    integer(int8) :: i8
    integer(int16) :: i16
    integer(int32) :: i32
    integer(int64) :: i64
    real(real32) :: f32
    real(real64) :: f64

    inst = new_instance(1, 1, 1)

    call inst%set('flag', .true.)
    call inst%get('flag', flag)
    call check(flag, 'logical')
    call inst%get('flag', cflag)
    call check(logical(cflag), 'logical(c_bool)')
    call inst%set('flag', .false._c_bool)
    call inst%get('flag', flag)
    call check(.not. flag, 'logical false')

    call inst%set('i8', -huge(0_int8))
    call inst%get('i8', i8)
    call check(i8 == -huge(0_int8), 'int8')
    call inst%set('i16', -huge(0_int16))
    call inst%get('i16', i16)
    call check(i16 == -huge(0_int16), 'int16')
    call inst%set('i32', huge(i32))
    call inst%get('i32', i32)
    call check(i32 == huge(i32), 'int32')
    call inst%set('i64', -huge(i64))
    call inst%get('i64', i64)
    call check(i64 == -huge(i64), 'int64')

    call inst%set('f32', 1.5_real32)
    call inst%get('f32', f32)
    call check(f32 == 1.5_real32, 'real32')
    call inst%set('f64', 2.25_real64)
    call inst%get('f64', f64)
    call check(f64 == 2.25_real64, 'real64')
  end subroutine test_scalars

  subroutine test_conversions()
    type(dlite_instance) :: inst
    integer(int8) :: i8
    integer(int32) :: i32
    integer(int64) :: i64
    real(real32) :: f32
    real(real64) :: f64
    logical :: flag
    integer :: stat
    character(len=:), allocatable :: msg

    inst = new_instance(1, 1, 1)

    ! Integer kinds are converted
    call inst%set('i64', 42)
    call inst%get('i64', i8)
    call check(i8 == 42, 'int64 -> int8')
    call inst%set('i8', 100_int64)
    call inst%get('i8', i64)
    call check(i64 == 100, 'int64 -> int8 property')

    ! Unsigned integers
    call inst%set('u8', 255)
    call inst%get('u8', i32)
    call check(i32 == 255, 'uint8 max')
    call inst%set('u8', 256, stat, msg)
    call check(stat == DLITE_OVERFLOW_ERROR, 'uint8 overflow')
    call inst%set('u16', -1, stat, msg)
    call check(stat == DLITE_OVERFLOW_ERROR, 'negative to uint16')
    call inst%set('u32', 4000000000_int64)
    call inst%get('u32', i64)
    call check(i64 == 4000000000_int64, 'uint32 -> int64')
    call inst%get('u32', i32, stat)
    call check(stat == DLITE_OVERFLOW_ERROR, 'uint32 -> int32 overflow')
    call inst%set('u64', huge(i64))
    call inst%get('u64', i64)
    call check(i64 == huge(i64), 'uint64 -> int64')

    ! Narrowing integers is range checked
    call inst%set('i64', 1000)
    call inst%get('i64', i8, stat, msg)
    call check(stat == DLITE_OVERFLOW_ERROR, 'int64 -> int8 overflow')
    call check(index(msg, 'cannot be represented') > 0, &
         'overflow message: ' // msg)

    ! Integers can be converted to reals, but not the other way
    call inst%set('f64', 3)
    call inst%get('f64', f64)
    call check(f64 == 3.0_real64, 'int -> real64')
    call inst%get('f64', i32, stat)
    call check(stat == DLITE_TYPE_ERROR, 'real64 -> int is an error')
    call inst%set('i32', 1.0_real64, stat)
    call check(stat == DLITE_TYPE_ERROR, 'set real to int is an error')

    ! Reals
    call inst%set('f32', 0.5_real64)
    call inst%get('f32', f64)
    call check(f64 == 0.5_real64, 'real64 -> real32 -> real64')
    call inst%set('f64', 1.0e300_real64)
    call inst%get('f64', f32, stat)
    call check(stat == DLITE_OVERFLOW_ERROR, 'real64 -> real32 overflow')

    ! Booleans cannot be converted
    call inst%get('i32', flag, stat)
    call check(stat == DLITE_TYPE_ERROR, 'int -> logical is an error')
    call inst%set('flag', 1, stat)
    call check(stat == DLITE_TYPE_ERROR, 'set int to logical is an error')
  end subroutine test_conversions

  subroutine test_arrays()
    type(dlite_instance) :: inst
    integer(int32), allocatable :: ints(:)
    integer(int64), allocatable :: imat(:,:), imat2(:,:)
    integer(int64), pointer :: pmat(:,:)
    real(real64), allocatable :: reals(:,:)
    real(real32), allocatable :: cube(:,:,:), cube2(:,:,:)
    real(real32), allocatable :: badcube(:,:,:)
    real(real64), allocatable :: badrank(:,:)
    logical, allocatable :: flags(:)
    integer, allocatable :: uints(:)
    character(len=:), allocatable :: json
    integer :: i, j, k, stat

    inst = new_instance(2, 3, 4)

    call inst%set('ints', [10, 20])
    call inst%get('ints', ints)
    call check(all(ints == [10, 20]), 'rank-1 int32')

    ! Index order is the same as in DLite
    allocate(imat(2, 3))
    do i = 1, 2
       do j = 1, 3
          imat(i, j) = 10 * i + j
       end do
    end do
    call inst%set('imat', imat)
    call inst%get('imat', imat2)
    call check(all(shape(imat2) == [2, 3]), 'rank-2 shape')
    call check(all(imat2 == imat), 'rank-2 values')
    json = inst%to_json()
    call check(index(json, '[[11, 12, 13], [21, 22, 23]]') > 0, &
         'index order in JSON')

    ! get_pointer() gives a view with reversed indices
    call inst%get_pointer('imat', pmat)
    call check(all(shape(pmat) == [3, 2]), 'pointer shape')
    call check(pmat(3, 1) == 13 .and. pmat(1, 2) == 21, 'pointer values')
    pmat(2, 2) = 99
    call inst%get('imat', imat2)
    call check(imat2(2, 2) == 99, 'write through pointer')
    call inst%get_pointer('reals', pmat, stat)
    call check(stat == DLITE_TYPE_ERROR, 'pointer requires exact type')

    ! Conversion of arrays
    call inst%set('reals', reshape([1, 2, 3, 4, 5, 6], [2, 3]))
    call inst%get('reals', reals)
    call check(reals(2, 1) == 2.0_real64 .and. reals(1, 3) == 5.0_real64, &
         'rank-2 int -> real64')

    allocate(cube(2, 3, 4))
    do k = 1, 4
       do j = 1, 3
          do i = 1, 2
             cube(i, j, k) = real(100 * i + 10 * j + k, real32)
          end do
       end do
    end do
    call inst%set('cube', cube)
    allocate(cube2(1, 1, 1))  ! is reallocated
    call inst%get('cube', cube2)
    call check(all(shape(cube2) == [2, 3, 4]), 'rank-3 shape')
    call check(all(cube2 == cube), 'rank-3 values')
    call check(index(inst%to_json(), '[[[111, 112, 113, 114]') > 0, &
         'rank-3 index order in JSON')

    ! Shape and rank mismatch
    allocate(badcube(2, 3, 5))
    badcube = 0
    call inst%set('cube', badcube, stat)
    call check(stat == DLITE_INDEX_ERROR, 'shape mismatch')
    call inst%get('cube', badrank, stat)
    call check(stat == DLITE_INDEX_ERROR, 'rank mismatch')
    call check(.not. allocated(badrank), 'not allocated on error')

    call inst%set('flags', [.true., .false.])
    call inst%get('flags', flags)
    call check(flags(1) .and. .not. flags(2), 'logical array')

    call inst%set('uints', [0, 65535])
    call inst%get('uints', uints)
    call check(all(uints == [0, 65535]), 'uint16 array')
    call inst%set('uints', [1, -1], stat)
    call check(stat == DLITE_OVERFLOW_ERROR, 'negative in uint16 array')

    ! Zero-sized arrays
    inst = new_instance(0, 3, 4)
    call inst%set('ints', [integer(int32) ::])
    call inst%get('ints', ints)
    call check(size(ints) == 0, 'zero-sized array')
  end subroutine test_arrays

  subroutine test_strings()
    type(dlite_instance) :: inst
    character(len=10) :: s10
    character(len=3) :: s3
    character(len=30) :: s30
    character(len=:), allocatable :: s
    character(len=5), allocatable :: fixstrs(:)
    character(len=:), allocatable :: strs(:)
    integer :: stat
    character(len=:), allocatable :: msg

    inst = new_instance(2, 1, 1)

    ! Fixed-size strings
    call inst%set('fixstr', 'hello')
    call inst%get('fixstr', s10)
    call check(s10 == 'hello', 'fixstr')
    call inst%get_string('fixstr', s)
    call check(s == 'hello' .and. len(s) == 5, 'get_string() of fixstr')
    call inst%get('fixstr', s3, stat, msg)
    call check(stat == DLITE_INDEX_ERROR, 'too short Fortran string')
    call inst%set('fixstr', '0123456789A', stat)
    call check(stat == DLITE_INDEX_ERROR, 'too long value for string10')
    call inst%set('fixstr', '012345678   ')
    call inst%get('fixstr', s10)
    call check(s10 == '012345678', 'trailing blanks are removed')

    ! String pointers
    call inst%set('str', 'a longer string value')
    call inst%get_string('str', s)
    call check(s == 'a longer string value', 'string')
    call inst%get('str', s30)
    call check(s30 == 'a longer string value', 'string into fixed')

    ! Arrays
    call inst%set('fixstrs', ['ab   ', 'cdefg'])
    call inst%get('fixstrs', fixstrs)
    call check(fixstrs(1) == 'ab' .and. fixstrs(2) == 'cdefg', &
         'fixed string array')
    call inst%set('fixstrs', ['abcdef', 'x     '], stat)
    call check(stat == DLITE_INDEX_ERROR, 'too long string in array')

    call inst%set('strs', ['first ', 'second'])
    call inst%get_string('strs', strs)
    call check(len(strs) == 6, 'string array length')
    call check(strs(1) == 'first' .and. strs(2) == 'second', 'string array')
  end subroutine test_strings

  subroutine test_blobs()
    type(dlite_instance) :: inst
    integer(int8), allocatable :: blob(:), blobs(:,:)
    integer :: stat

    inst = new_instance(2, 1, 1)
    call inst%set('blob', [1_int8, 2_int8, -1_int8])
    call inst%get('blob', blob)
    call check(all(blob == [1_int8, 2_int8, -1_int8]), 'blob')
    call check(index(inst%to_json(), '"0102ff"') > 0, 'blob in JSON')
    call inst%set('blob', [1_int8, 2_int8], stat)
    call check(stat /= 0, 'wrong blob size')

    call inst%set('blobs', reshape([1_int8, 2_int8, 3_int8, 4_int8], [2, 2]))
    call inst%get('blobs', blobs)
    call check(all(shape(blobs) == [2, 2]), 'blob array shape')
    call check(blobs(1, 2) == 3_int8, 'blob array value')
    call check(index(inst%to_json(), '["0102", "0304"]') > 0, &
         'blob array in JSON')
  end subroutine test_blobs

  subroutine test_refs()
    type(dlite_instance) :: inst, a, b, c
    type(dlite_instance), allocatable :: refs(:)

    inst = new_instance(2, 1, 1)
    a = new_instance(1, 1, 1)
    b = new_instance(1, 1, 1)

    call inst%set('ref', a)
    call check(a%refcount() == 2, 'ref increases refcount')
    call inst%get('ref', c)
    call check(c%uuid() == a%uuid(), 'get ref')
    call check(a%refcount() == 3, 'refcount after get')
    call c%release()
    call inst%set('ref', b)
    call check(a%refcount() == 1, 'old ref is released')
    call check(b%refcount() == 2, 'new ref')

    call inst%set('refs', [a, b])
    call inst%get('refs', refs)
    call check(size(refs) == 2, 'ref array size')
    call check(refs(1)%uuid() == a%uuid() .and. refs(2)%uuid() == b%uuid(), &
         'ref array')
    call check(a%refcount() == 3, 'refcount with ref array')
    deallocate(refs)
    call check(a%refcount() == 2, 'deallocate releases references')
  end subroutine test_refs

  subroutine test_relations()
    type(dlite_instance) :: inst
    type(dlite_relation) :: rel
    type(dlite_relation), allocatable :: rels(:)

    inst = new_instance(2, 1, 1)
    call inst%set('rel', dlite_relation('s', 'p', 'o'))
    call inst%get('rel', rel)
    call check(rel%s == 's' .and. rel%p == 'p' .and. rel%o == 'o', &
         'relation')
    call check(len(rel%id) > 0, 'relation id is generated')

    ! Note: gfortran (at least up to 14) leaks the allocatable components
    ! of function results inside array constructors, so the array is
    ! filled element by element.
    allocate(rels(2))
    rels(1) = dlite_relation('a', 'b', 'c')
    rels(2) = dlite_relation('d', 'e', 'f', id='myid')
    call inst%set('rels', rels)
    deallocate(rels)
    call inst%get('rels', rels)
    call check(size(rels) == 2, 'relation array size')
    call check(rels(2)%o == 'f' .and. rels(2)%id == 'myid', &
         'relation array')
  end subroutine test_relations

  subroutine test_refcount()
    type(dlite_instance) :: inst, inst2, inst3

    inst = new_instance(1, 1, 1)
    call check(inst%refcount() == 1, 'new instance has refcount 1')
    inst2 = inst
    call check(inst%refcount() == 2, 'assignment creates reference')
    call check(inst2%uuid() == inst%uuid(), 'same instance')
    call inst2%release()
    call check(.not. inst2%is_associated(), 'release()')
    call check(inst%refcount() == 1, 'refcount after release()')
    inst = inst
    call check(inst%refcount() == 1, 'self assignment')

    block
      type(dlite_instance) :: tmp
      tmp = inst
      call check(inst%refcount() == 2, 'local reference')
    end block
    call check(inst%refcount() == 1, 'local variable is finalized')

    ! Function results are finalized
    inst3 = dlite_get(inst%uuid())
    call check(inst%refcount() == 2, 'function result is finalized')

    inst2 = inst
    inst2 = new_instance(1, 1, 1)
    call check(inst%refcount() == 2, 'reassignment releases old reference')

    call inst%release()
    call inst%release()  ! releasing twice is harmless
    call check(inst3%is_associated(), 'other reference is kept')
  end subroutine test_refcount

  subroutine test_storage()
    type(dlite_instance) :: inst, loaded
    type(dlite_storage) :: storage, storage2
    character(len=36), allocatable :: uuids(:)
    character(len=:), allocatable :: uuid
    integer(int32), allocatable :: ints(:)

    inst = new_instance(2, 1, 1)
    call inst%set('ints', [3, 4])
    uuid = inst%uuid()

    storage = dlite_open('json', 'test_instance.json', 'mode=w')
    call check(storage%is_writable(), 'storage is writable')
    call inst%save(storage)
    call storage%close()
    call check(.not. storage%is_associated(), 'close()')

    storage = dlite_open('json', 'test_instance.json', 'mode=r')
    call check(.not. storage%is_writable(), 'storage is read-only')
    uuids = storage%uuids()
    call check(size(uuids) == 1, 'number of uuids')
    call check(uuids(1) == uuid, 'uuid in storage')
    uuids = storage%uuids(uri)
    call check(size(uuids) == 1, 'uuids with pattern')
    uuids = storage%uuids('http://nomatch/*')
    call check(size(uuids) == 0, 'uuids with non-matching pattern')

    ! A copy keeps the storage open
    storage2 = storage
    call storage%close()
    loaded = storage2%load(uuid)
    call check(loaded%uuid() == uuid, 'load from storage')
    loaded = dlite_load(storage2)
    call check(loaded%uuid() == uuid, 'load single instance from storage')
    call loaded%get('ints', ints)
    call check(all(ints == [3, 4]), 'loaded values')
    call storage2%close()

    loaded = dlite_load('json://test_instance.json?mode=r#' // uuid)
    call check(loaded%uuid() == uuid, 'load url')

    call inst%save('json://test_instance2.json?mode=w')
    loaded = dlite_load('json://test_instance2.json?mode=r')
    call check(loaded%uuid() == uuid, 'save url')
  end subroutine test_storage

  subroutine test_json()
    type(dlite_instance) :: inst, inst2
    character(len=:), allocatable :: json
    integer(int32), allocatable :: ints(:)

    inst = new_instance(2, 1, 1)
    call inst%set('ints', [5, 6])
    json = inst%to_json(indent=2)
    call check(index(json, '"ints": [5, 6]') > 0, 'to_json()')
    call inst%release()

    inst2 = dlite_from_json(json)
    call inst2%get('ints', ints)
    call check(all(ints == [5, 6]), 'dlite_from_json()')
  end subroutine test_json

end program test_instance
