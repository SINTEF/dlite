/* dlite-fortran.c -- C helper functions for the Fortran bindings
 *
 * Copyright (C) 2026 SINTEF
 *
 * Distributed under terms of the MIT license.
 */

/*
  This file contains small C helper functions used by the Fortran
  bindings.  They give the Fortran side access to the parts of
  DLite instances that are only available as C structs or macros,
  and implement copying of property values between DLite instances
  and Fortran arrays.

  Fortran arrays are stored in column-major order.  The functions
  dlite_fortran_get() and dlite_fortran_set() copy values such that
  the Fortran array has the same index order as the DLite property,
  i.e. element `a(i,j)` in Fortran corresponds to element `a[i][j]`
  in C (with 1-based indices in Fortran).

  All values are converted with range checking, such that values that
  cannot be represented in the destination type are reported as an
  error instead of silently being truncated.
*/

#include <assert.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#include "dlite.h"
#include "dlite-entity.h"
#include "dlite-errors.h"
#include "dlite-storage-plugins.h"
#include "dlite-type.h"
#include "triple.h"

/* Use the public DLite error function, such that the errors are stored in
   the same error state as the rest of DLite. */
#undef err
#define err dlite_errx

#ifdef _MSC_VER
#  define DLITE_FORTRAN_API __declspec(dllexport)
#else
#  define DLITE_FORTRAN_API
#endif


/* ----------------------------------------------------- */
/* Error handling                                         */
/* ----------------------------------------------------- */

/*
  Disable printing of DLite errors.  The Fortran bindings report errors
  themselves, either via the `stat`/`errmsg` arguments or by stopping
  the program.

  Returns the previous error mask, to be restored with
  dlite_fortran_errmask_pop().
 */
DLITE_FORTRAN_API int64_t dlite_fortran_errmask_push(void)
{
  DLiteErrMask *mask = _dlite_err_mask_get();
  DLiteErrMask old = (mask) ? *mask : 0;
  _dlite_err_mask_set(~(DLiteErrMask)0);
  return old;
}

/* Restore error mask returned by dlite_fortran_errmask_push(). */
DLITE_FORTRAN_API void dlite_fortran_errmask_pop(int64_t mask)
{
  _dlite_err_mask_set(mask);
}

/* Free memory allocated by DLite. */
DLITE_FORTRAN_API void dlite_fortran_free(void *ptr)
{
  free(ptr);
}


/* ----------------------------------------------------- */
/* Reference counting                                     */
/* ----------------------------------------------------- */

/* Returns the reference count of `inst`. */
DLITE_FORTRAN_API int dlite_fortran_refcount(const DLiteInstance *inst)
{
  return (inst) ? inst->_refcount : 0;
}

/* Increases the reference count of storage `s`. */
DLITE_FORTRAN_API void dlite_fortran_storage_incref(DLiteStorage *s)
{
  if (s) s->refcount++;
}


/* ----------------------------------------------------- */
/* Instance and metadata information                      */
/* ----------------------------------------------------- */

/* Returns a new reference to the metadata of `inst`. */
DLITE_FORTRAN_API DLiteInstance *dlite_fortran_meta(const DLiteInstance *inst)
{
  if (!inst || !inst->meta)
    return err(dliteNullReferenceError, "instance has no metadata"), NULL;
  dlite_meta_incref((DLiteMeta *)inst->meta);
  return (DLiteInstance *)inst->meta;
}

/* Returns non-zero if `inst` is metadata. */
DLITE_FORTRAN_API int dlite_fortran_is_meta(const DLiteInstance *inst)
{
  return (inst && dlite_meta_is_metameta(inst->meta)) ? 1 : 0;
}

/* Returns number of dimensions of `inst`. */
DLITE_FORTRAN_API int dlite_fortran_ndimensions(const DLiteInstance *inst)
{
  return (int)inst->meta->_ndimensions;
}

/* Returns number of properties of `inst`. */
DLITE_FORTRAN_API int dlite_fortran_nproperties(const DLiteInstance *inst)
{
  return (int)inst->meta->_nproperties;
}

/* Returns name of dimension `i` (0-based) or NULL on error. */
DLITE_FORTRAN_API const char *
dlite_fortran_dimension_name(const DLiteInstance *inst, int i)
{
  if (i < 0 || i >= (int)inst->meta->_ndimensions)
    return err(dliteIndexError, "dimension index %d out of range", i+1), NULL;
  return inst->meta->_dimensions[i].name;
}

/* Returns name of property `i` (0-based) or NULL on error. */
DLITE_FORTRAN_API const char *
dlite_fortran_property_name(const DLiteInstance *inst, int i)
{
  if (i < 0 || i >= (int)inst->meta->_nproperties)
    return err(dliteIndexError, "property index %d out of range", i+1), NULL;
  return inst->meta->_properties[i].name;
}

/* Returns index (0-based) of dimension `name` or -1 on error. */
DLITE_FORTRAN_API int
dlite_fortran_dimension_index(const DLiteInstance *inst, const char *name)
{
  size_t i;
  for (i=0; i < inst->meta->_ndimensions; i++)
    if (strcmp(inst->meta->_dimensions[i].name, name) == 0) return (int)i;
  return err(dliteNameError, "%s has no dimension named '%s'",
             inst->meta->uri, name), -1;
}

/* Returns size of dimension `i` (0-based). */
DLITE_FORTRAN_API int64_t
dlite_fortran_dimension_size(const DLiteInstance *inst, int i)
{
  return (int64_t)DLITE_DIM(inst, i);
}

/* Returns index (0-based) of property `name` or -1 on error. */
DLITE_FORTRAN_API int
dlite_fortran_property_index(const DLiteInstance *inst, const char *name)
{
  size_t i;
  for (i=0; i < inst->meta->_nproperties; i++)
    if (strcmp(inst->meta->_properties[i].name, name) == 0) return (int)i;
  return err(dliteNameError, "%s has no property named '%s'",
             inst->meta->uri, name), -1;
}

/*
  Assigns `type`, `size` and `ndims` of property `i` (0-based).
  Returns non-zero on error.
 */
DLITE_FORTRAN_API int
dlite_fortran_property_info(const DLiteInstance *inst, int i,
                            int *type, size_t *size, int *ndims)
{
  const DLiteProperty *p;
  if (i < 0 || i >= (int)inst->meta->_nproperties)
    return err(dliteIndexError, "property index %d out of range", i+1);
  p = inst->meta->_properties + i;
  *type = p->type;
  *size = p->size;
  *ndims = p->ndims;
  return 0;
}

/*
  Writes the shape of property `i` (0-based) to `shape`, which must have
  length ndims.  Returns non-zero on error.
 */
DLITE_FORTRAN_API int
dlite_fortran_property_shape(const DLiteInstance *inst, int i, int64_t *shape)
{
  int j;
  const DLiteProperty *p;
  size_t *dims;
  if (i < 0 || i >= (int)inst->meta->_nproperties)
    return err(dliteIndexError, "property index %d out of range", i+1);
  p = inst->meta->_properties + i;
  dims = DLITE_PROP_DIMS(inst, i);
  for (j=0; j < p->ndims; j++) shape[j] = (int64_t)dims[j];
  return 0;
}

/*
  Writes type name of property `i` (0-based) to `buf`, which has size `n`.
  Returns non-zero on error.
 */
DLITE_FORTRAN_API int
dlite_fortran_property_typename(const DLiteInstance *inst, int i,
                                char *buf, size_t n)
{
  const DLiteProperty *p;
  if (i < 0 || i >= (int)inst->meta->_nproperties)
    return err(dliteIndexError, "property index %d out of range", i+1);
  p = inst->meta->_properties + i;
  return dlite_type_set_typename(p->type, p->size, buf, n);
}

/* Returns pointer to the data of property `i` (0-based). */
DLITE_FORTRAN_API void *
dlite_fortran_property_data(const DLiteInstance *inst, int i)
{
  return dlite_instance_get_property_by_index(inst, i);
}


/* ----------------------------------------------------- */
/* Copying property values                                */
/* ----------------------------------------------------- */

/* Returns the type name of `type` and `size` (for error messages). */
static const char *tname(DLiteType type, size_t size, char *buf, size_t n)
{
  if (dlite_type_set_typename(type, size, buf, n)) {
    dlite_errclr();
    snprintf(buf, n, "type%d", (int)type);
  }
  return buf;
}

/*
  Reads a numeric value (bool, int, uint or float) of given `type` and
  `size` at `src`.  The value is stored in `i`, `u` or `f` depending on
  `type`.  Returns non-zero on error.
 */
static int read_number(const void *src, DLiteType type, size_t size,
                       int64_t *i, uint64_t *u, long double *f)
{
  switch (type) {
  case dliteBool:
    *i = (*(const bool *)src) ? 1 : 0;
    return 0;
  case dliteInt:
    switch (size) {
    case 1: *i = *(const int8_t *)src;  return 0;
    case 2: *i = *(const int16_t *)src; return 0;
    case 4: *i = *(const int32_t *)src; return 0;
    case 8: *i = *(const int64_t *)src; return 0;
    }
    break;
  case dliteUInt:
    switch (size) {
    case 1: *u = *(const uint8_t *)src;  return 0;
    case 2: *u = *(const uint16_t *)src; return 0;
    case 4: *u = *(const uint32_t *)src; return 0;
    case 8: *u = *(const uint64_t *)src; return 0;
    }
    break;
  case dliteFloat:
    switch (size) {
    case 4: *f = *(const float *)src;  return 0;
    case 8: *f = *(const double *)src; return 0;
    default:
      if (size == sizeof(long double)) {
        *f = *(const long double *)src;
        return 0;
      }
    }
    break;
  default:
    break;
  }
  return 1;
}

/*
  Converts one numeric element from `src` to `dest`.
  Returns non-zero on error.
 */
static int convert_number(void *dest, DLiteType dtype, size_t dsize,
                          const void *src, DLiteType stype, size_t ssize)
{
  int64_t i=0;
  uint64_t u=0;
  long double f=0;
  int isint, isuint, isfloat;
  char b1[32], b2[32];

  if (read_number(src, stype, ssize, &i, &u, &f))
    goto fail;
  isint = (stype == dliteInt || stype == dliteBool);
  isuint = (stype == dliteUInt);
  isfloat = (stype == dliteFloat);

  /* Booleans can only be converted to/from booleans */
  if ((dtype == dliteBool) != (stype == dliteBool)) goto fail;

  switch (dtype) {
  case dliteBool:
    *(bool *)dest = (i) ? 1 : 0;
    return 0;

  case dliteInt:
    {
      int64_t min, max;
      if (isfloat) goto fail;  /* no implicit float -> int conversion */
      switch (dsize) {
      case 1: min = INT8_MIN;  max = INT8_MAX;  break;
      case 2: min = INT16_MIN; max = INT16_MAX; break;
      case 4: min = INT32_MIN; max = INT32_MAX; break;
      case 8: min = INT64_MIN; max = INT64_MAX; break;
      default: goto fail;
      }
      if (isuint) {
        if (u > (uint64_t)max) goto range;
        i = (int64_t)u;
      } else if (i < min || i > max) {
        goto range;
      }
      switch (dsize) {
      case 1: *(int8_t *)dest  = (int8_t)i;  return 0;
      case 2: *(int16_t *)dest = (int16_t)i; return 0;
      case 4: *(int32_t *)dest = (int32_t)i; return 0;
      case 8: *(int64_t *)dest = (int64_t)i; return 0;
      }
      goto fail;
    }

  case dliteUInt:
    {
      uint64_t max;
      if (isfloat) goto fail;
      switch (dsize) {
      case 1: max = UINT8_MAX;  break;
      case 2: max = UINT16_MAX; break;
      case 4: max = UINT32_MAX; break;
      case 8: max = UINT64_MAX; break;
      default: goto fail;
      }
      if (isint) {
        if (i < 0) goto range;
        u = (uint64_t)i;
      }
      if (u > max) goto range;
      switch (dsize) {
      case 1: *(uint8_t *)dest  = (uint8_t)u;  return 0;
      case 2: *(uint16_t *)dest = (uint16_t)u; return 0;
      case 4: *(uint32_t *)dest = (uint32_t)u; return 0;
      case 8: *(uint64_t *)dest = (uint64_t)u; return 0;
      }
      goto fail;
    }

  case dliteFloat:
    if (isint) f = (long double)i;
    if (isuint) f = (long double)u;
    switch (dsize) {
    case 4:
      if (isfinite(f) && fabsl(f) > 3.40282347e38L) goto range;
      *(float *)dest = (float)f;
      return 0;
    case 8:
      if (isfinite(f) && fabsl(f) > 1.7976931348623157e308L) goto range;
      *(double *)dest = (double)f;
      return 0;
    default:
      if (dsize == sizeof(long double)) {
        *(long double *)dest = f;
        return 0;
      }
    }
    goto fail;

  default:
    break;
  }

 fail:
  return err(dliteTypeError, "cannot convert %s to %s",
             tname(stype, ssize, b1, sizeof(b1)),
             tname(dtype, dsize, b2, sizeof(b2)));
 range:
  return err(dliteOverflowError, "value of %s cannot be represented as %s",
             tname(stype, ssize, b1, sizeof(b1)),
             tname(dtype, dsize, b2, sizeof(b2)));
}

static int is_number(DLiteType type)
{
  return (type == dliteBool || type == dliteInt || type == dliteUInt ||
          type == dliteFloat);
}

/*
  Iterates over all elements of property `i` in Fortran (column-major)
  order.  For each element, `fun` is called with a pointer to the
  element in the instance and its 0-based position `k` in the Fortran
  array.  Returns non-zero on error.
 */
typedef int (*ElementFun)(void *elem, int64_t k, void *data);

static int foreach_element(const DLiteInstance *inst, int i, int64_t n,
                           ElementFun fun, void *data)
{
  const DLiteProperty *p = inst->meta->_properties + i;
  char *ptr = dlite_instance_get_property_by_index(inst, i);
  size_t *dims = (p->ndims) ? DLITE_PROP_DIMS(inst, i) : NULL;
  size_t idx[32], cstrides[32];
  int64_t N=1, k;
  int j;

  if (!ptr) return 1;
  if (p->ndims > 32)
    return err(dliteIndexError, "too many dimensions: %d", p->ndims);
  for (j=p->ndims-1; j >= 0; j--) {
    cstrides[j] = (size_t)N;
    N *= dims[j];
  }
  if (N != n)
    return err(dliteIndexError,
               "property '%s' has %lld elements, but the Fortran array has "
               "%lld", p->name, (long long)N, (long long)n);
  if (p->ndims == 0)
    return fun(ptr, 0, data);

  memset(idx, 0, sizeof(idx));
  for (k=0; k < N; k++) {
    size_t offset = 0;
    int status;
    for (j=0; j < p->ndims; j++) offset += idx[j] * cstrides[j];
    if ((status = fun(ptr + offset * p->size, k, data))) return status;
    /* Increase index, first index fastest (Fortran order) */
    for (j=0; j < p->ndims; j++) {
      if (++idx[j] < dims[j]) break;
      idx[j] = 0;
    }
  }
  return 0;
}

typedef struct {
  const DLiteProperty *p;  /* property */
  DLiteType ftype;         /* type of Fortran array */
  size_t fsize;            /* size of each element in Fortran array */
  char *buf;               /* Fortran buffer */
} CopyData;

static int get_element(void *elem, int64_t k, void *data)
{
  CopyData *d = data;
  const DLiteProperty *p = d->p;
  char *dest = d->buf + k * d->fsize;
  char b1[32], b2[32];

  if (is_number(p->type) && is_number(d->ftype))
    return convert_number(dest, d->ftype, d->fsize, elem, p->type, p->size);

  switch (d->ftype) {
  case dliteFixString:
    /* Fortran string of length fsize, padded with blanks */
    if (p->type == dliteFixString || p->type == dliteStringPtr) {
      const char *s = (p->type == dliteFixString) ?
        (const char *)elem : *(char **)elem;
      size_t len = (s) ? strlen(s) : 0;
      if (len > d->fsize)
        return err(dliteIndexError, "string value of property '%s' has "
                   "length %lu, which is longer than the Fortran string "
                   "length %lu", p->name, (unsigned long)len,
                   (unsigned long)d->fsize);
      if (len) memcpy(dest, s, len);
      memset(dest + len, ' ', d->fsize - len);
      return 0;
    }
    break;
  case dliteBlob:
    if (p->type == dliteBlob && p->size == d->fsize) {
      memcpy(dest, elem, p->size);
      return 0;
    }
    break;
  case dliteRef:
    if (p->type == dliteRef) {
      DLiteInstance *ref = *(DLiteInstance **)elem;
      if (ref) dlite_instance_incref(ref);
      *(DLiteInstance **)dest = ref;
      return 0;
    }
    break;
  default:
    break;
  }
  return err(dliteTypeError, "cannot convert property '%s' of type %s "
             "to Fortran type %s", p->name,
             tname(p->type, p->size, b1, sizeof(b1)),
             tname(d->ftype, d->fsize, b2, sizeof(b2)));
}

static int set_element(void *elem, int64_t k, void *data)
{
  CopyData *d = data;
  const DLiteProperty *p = d->p;
  const char *src = d->buf + k * d->fsize;
  char b1[32], b2[32];

  if (is_number(p->type) && is_number(d->ftype))
    return convert_number(elem, p->type, p->size, src, d->ftype, d->fsize);

  switch (d->ftype) {
  case dliteFixString:
    /* Fortran string of length fsize, trailing blanks are stripped */
    if (p->type == dliteFixString || p->type == dliteStringPtr) {
      size_t len = d->fsize;
      while (len > 0 && src[len-1] == ' ') len--;
      if (p->type == dliteFixString) {
        if (len > p->size - 1)
          return err(dliteIndexError, "string of length %lu is too long "
                     "for property '%s' of type string%lu",
                     (unsigned long)len, p->name,
                     (unsigned long)p->size - 1);
        memcpy(elem, src, len);
        memset((char *)elem + len, 0, p->size - len);
      } else {
        char *s = realloc(*(char **)elem, len + 1);
        if (!s) return err(dliteMemoryError, "allocation failure");
        memcpy(s, src, len);
        s[len] = '\0';
        *(char **)elem = s;
      }
      return 0;
    }
    break;
  case dliteBlob:
    if (p->type == dliteBlob && p->size == d->fsize) {
      memcpy(elem, src, p->size);
      return 0;
    }
    break;
  case dliteRef:
    if (p->type == dliteRef) {
      DLiteInstance *new = *(DLiteInstance **)src;
      DLiteInstance *old = *(DLiteInstance **)elem;
      if (new) dlite_instance_incref(new);
      if (old) dlite_instance_decref(old);
      *(DLiteInstance **)elem = new;
      return 0;
    }
    break;
  default:
    break;
  }
  return err(dliteTypeError, "cannot assign Fortran type %s to property "
             "'%s' of type %s", tname(d->ftype, d->fsize, b1, sizeof(b1)),
             p->name, tname(p->type, p->size, b2, sizeof(b2)));
}

/* Initialise copy data.  Returns non-zero on error. */
static int init_copy(CopyData *d, const DLiteInstance *inst, int i,
                     int ftype, size_t fsize, int64_t *n, void *buf)
{
  if (i < 0 || i >= (int)inst->meta->_nproperties)
    return err(dliteIndexError, "property index %d out of range", i+1);
  d->p = inst->meta->_properties + i;
  d->ftype = ftype;
  d->fsize = fsize;
  d->buf = buf;

  /* A blob property can be accessed as an int8 array with an extra
     leading dimension of length equal to the blob size. */
  if (d->p->type == dliteBlob && ftype == dliteInt && fsize == 1) {
    if (*n % d->p->size)
      return err(dliteIndexError, "Fortran array size %lld is not a "
                 "multiple of the blob size %lu", (long long)*n,
                 (unsigned long)d->p->size);
    d->ftype = dliteBlob;
    d->fsize = d->p->size;
    *n /= d->p->size;
  }
  return 0;
}

/*
  Copies the value of property `i` (0-based) of `inst` to the Fortran
  array `buf` with `n` elements of type `ftype` and size `fsize`.

  The Fortran array has the same index order as the property.
  For `ftype` equal to dliteFixString, `fsize` is the length of the
  Fortran strings.  For dliteRef, `buf` is an array of DLiteInstance
  pointers and new references are returned.

  Returns non-zero on error.
 */
DLITE_FORTRAN_API int dlite_fortran_get(const DLiteInstance *inst, int i,
                                        int ftype, size_t fsize,
                                        int64_t n, void *buf)
{
  CopyData d;
  if (init_copy(&d, inst, i, ftype, fsize, &n, buf)) return 1;
  return foreach_element(inst, i, n, get_element, &d);
}

/*
  Assigns property `i` (0-based) of `inst` from the Fortran array `buf`
  with `n` elements of type `ftype` and size `fsize`.

  See dlite_fortran_get() for a description of the arguments.

  Returns non-zero on error.
 */
DLITE_FORTRAN_API int dlite_fortran_set(DLiteInstance *inst, int i,
                                        int ftype, size_t fsize,
                                        int64_t n, const void *buf)
{
  CopyData d;
  if (init_copy(&d, inst, i, ftype, fsize, &n, (void *)buf)) return 1;
  return foreach_element(inst, i, n, set_element, &d);
}

/* Same as dlite_fortran_get(), but for a Fortran character buffer. */
DLITE_FORTRAN_API int dlite_fortran_get_chars(const DLiteInstance *inst, int i,
                                              int ftype, size_t fsize,
                                              int64_t n, char *buf)
{
  return dlite_fortran_get(inst, i, ftype, fsize, n, buf);
}

/* Same as dlite_fortran_set(), but for a Fortran character buffer. */
DLITE_FORTRAN_API int dlite_fortran_set_chars(DLiteInstance *inst, int i,
                                              int ftype, size_t fsize,
                                              int64_t n, const char *buf)
{
  return dlite_fortran_set(inst, i, ftype, fsize, n, buf);
}

static int maxlen_element(void *elem, int64_t k, void *data)
{
  const DLiteProperty *p = ((CopyData *)data)->p;
  int64_t *maxlen = (int64_t *)((CopyData *)data)->buf;
  const char *s = (p->type == dliteFixString) ?
    (const char *)elem : *(char **)elem;
  int64_t len = (s) ? (int64_t)strlen(s) : 0;
  (void)k;
  if (len > *maxlen) *maxlen = len;
  return 0;
}

/*
  Returns the length of the longest string in string property `i`
  (0-based) or -1 on error.
 */
DLITE_FORTRAN_API int64_t
dlite_fortran_string_maxlen(const DLiteInstance *inst, int i)
{
  CopyData d;
  int64_t maxlen = 0, n=1;
  int j;
  size_t *dims;
  if (i < 0 || i >= (int)inst->meta->_nproperties)
    return err(dliteIndexError, "property index %d out of range", i+1), -1;
  d.p = inst->meta->_properties + i;
  if (d.p->type != dliteFixString && d.p->type != dliteStringPtr)
    return err(dliteTypeError, "property '%s' is not a string",
               d.p->name), -1;
  d.buf = (char *)&maxlen;
  dims = (d.p->ndims) ? DLITE_PROP_DIMS(inst, i) : NULL;
  for (j=0; j < d.p->ndims; j++) n *= dims[j];
  if (foreach_element(inst, i, n, maxlen_element, &d)) return -1;
  return maxlen;
}


/* ----------------------------------------------------- */
/* Relations                                              */
/* ----------------------------------------------------- */

/* Returns pointer to relation number `k` (0-based) in property `i`. */
static Triple *get_relation(const DLiteInstance *inst, int i, int64_t k)
{
  const DLiteProperty *p;
  int64_t n=1;
  int j;
  size_t *dims;
  if (i < 0 || i >= (int)inst->meta->_nproperties)
    return err(dliteIndexError, "property index %d out of range", i+1), NULL;
  p = inst->meta->_properties + i;
  if (p->type != dliteRelation)
    return err(dliteTypeError, "property '%s' is not a relation",
               p->name), NULL;
  if (p->ndims > 1)
    return err(dliteUnsupportedError, "relation property '%s' has more "
               "than one dimension", p->name), NULL;
  dims = (p->ndims) ? DLITE_PROP_DIMS(inst, i) : NULL;
  for (j=0; j < p->ndims; j++) n *= dims[j];
  if (k < 0 || k >= n)
    return err(dliteIndexError, "relation index %lld out of range",
               (long long)k+1), NULL;
  return (Triple *)dlite_instance_get_property_by_index(inst, i) + k;
}

/*
  Returns field `field` of relation `k` (0-based) of property `i`.
  `field` is one of 's', 'p', 'o', 'd' or 'i' (for id).
  Returns NULL if the field is not set or on error.
 */
DLITE_FORTRAN_API const char *
dlite_fortran_get_relation(const DLiteInstance *inst, int i, int64_t k,
                           char field)
{
  Triple *t = get_relation(inst, i, k);
  if (!t) return NULL;
  switch (field) {
  case 's': return t->s;
  case 'p': return t->p;
  case 'o': return t->o;
  case 'd': return t->d;
  case 'i': return t->id;
  }
  return err(dliteValueError, "invalid relation field: '%c'", field), NULL;
}

/*
  Assigns relation `k` (0-based) of property `i`.  `d` and `id` may be
  NULL.  Returns non-zero on error.
 */
DLITE_FORTRAN_API int
dlite_fortran_set_relation(DLiteInstance *inst, int i, int64_t k,
                           const char *s, const char *p, const char *o,
                           const char *d, const char *id)
{
  Triple *t = get_relation(inst, i, k);
  if (!t) return 1;
  if (t->s || t->p || t->o)
    return triple_reset(t, s, p, o, d, id);
  return triple_set(t, s, p, o, d, id);
}
