/* dh5lite.c -- DLite plugin for hdf5 */
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>

#include <hdf5.h>

#include "config.h"

#include "boolean.h"
#include "utils/err.h"

#include "dlite.h"
#include "dlite-storage-plugins.h"
#include "dlite-macros.h"


/* Macro for getting rid of unused parameter warnings... */
#define UNUSED(x) (void)(x)


/* Storage for hdf5 backend. */
typedef struct {
  DLiteStorage_HEAD
  hid_t root;       /* h5 file identifier to root */
} DH5Storage;


/* Context used in error messages.  The field names match what the
   DFAIL macros in dlite-macros.h expect. */
typedef struct {
  const DLiteStorage *s;  /* storage */
  const char *uuid;       /* uuid of the instance being loaded or saved */
} DH5Context;


/* HDF5 groups for an instance.

   An instance is stored in the following layout:

       /<uuid>/meta/{name,version,namespace}  -- metadata uri
       /<uuid>/dimensions/<dimname>           -- dimension sizes (int64)
       /<uuid>/properties/<propname>          -- property values
       /<uuid>/dataname                       -- instance uri (optional)
*/
typedef struct {
  hid_t instance;     /* h5 group identifier to instance */
  hid_t meta;         /* h5 group identifier to metadata */
  hid_t dimensions;   /* h5 group identifier to dimensions */
  hid_t properties;   /* h5 group identifier to properties */
} DH5Groups;





/* Returns the HDF5 type identifier corresponding to `type` and `size`.
   Returns -1 on error.

   On success, the returned identifier should be closed with H5Tclose(). */
static hid_t get_memtype(DLiteType type, size_t size)
{
  hid_t stat, memtype;
  errno = 0;
  switch (type) {

  case dliteBlob:
    memtype = H5Tcopy(H5T_NATIVE_OPAQUE);
    if ((stat = H5Tset_size(memtype, size)) < 0)
      return err(dliteMemoryError, "cannot set opaque memtype size to %d",
                 (int)size);
    return memtype;
  case dliteInt:
    switch (size) {
    case 1:     return H5Tcopy(H5T_NATIVE_INT8);
    case 2:     return H5Tcopy(H5T_NATIVE_INT16);
    case 4:     return H5Tcopy(H5T_NATIVE_INT32);
    case 8:     return H5Tcopy(H5T_NATIVE_INT64);
    default:    return errx(dliteValueError, "invalid int size: %d",
                            (int)size);
    }
  case dliteBool:
  case dliteUInt:
    switch (size) {
    case 1:     return H5Tcopy(H5T_NATIVE_UINT8);
    case 2:     return H5Tcopy(H5T_NATIVE_UINT16);
    case 4:     return H5Tcopy(H5T_NATIVE_UINT32);
    case 8:     return H5Tcopy(H5T_NATIVE_UINT64);
    default:    return errx(dliteValueError, "invalid uint size: %d",
                            (int)size);
    }
  case dliteFloat:
    switch (size) {
    case sizeof(float):  return H5Tcopy(H5T_NATIVE_FLOAT);
    case sizeof(double): return H5Tcopy(H5T_NATIVE_DOUBLE);
    default:             return errx(dliteValueError,
                                     "no native float with size %d", (int)size);
    }
  case dliteFixString:
    memtype = H5Tcopy(H5T_C_S1);
    if ((stat = H5Tset_size(memtype, size)) < 0)
      return err(dliteValueError, "cannot set string memtype size to %d",
                 (int)size);
    return memtype;

  case dliteStringPtr:
    if (size != sizeof(char *))
      return errx(dliteValueError,
                  "size for DStringPtr must equal pointer size");
    memtype = H5Tcopy(H5T_C_S1);
    if ((stat = H5Tset_size(memtype, H5T_VARIABLE)) < 0)
      return err(dliteAttributeError, "cannot set DStringPtr memtype size");
    return memtype;

  default:      return errx(dliteValueError, "Invalid type number: %d", type);
  }
  abort();  /* sould never be reached */
}


/* Returns the HDF5 data space identifier corresponding to `ndims` and `shape`.
   If ` shape` is NULL, length of all dimensions are assumed to be one.
   Returns -1 on error.

   On success, the returned identifier should be closed with H5Sclose(). */
static hid_t get_space(size_t ndims, const size_t *shape)
{
  hid_t space=-1;
  hsize_t *hdims=NULL;
  size_t i;
  if (!(hdims = calloc(ndims, sizeof(hsize_t))))
    return err(dliteMemoryError, "allocation failure");
  for (i=0; i<ndims; i++) hdims[i] = (shape) ? shape[i] : 1;
  if ((space = H5Screate_simple(ndims, hdims, NULL)) < 0)
    space = errx(dliteIOError, "cannot create hdf5 data space");
 /* fail: */
  if (hdims) free(hdims);
  return space;
}


/* Returns DLiteType corresponding to hdf5 dtype.

   Note: bool is returned ad int (since we store it as int). */
static DLiteType get_type(hid_t dtype)
{
  /* hid_t booltype=0; */
  htri_t isvariable;
  H5T_sign_t sign;
  H5T_class_t dclass;

  if ((dclass = H5Tget_class(dtype)) < 0)
    return err(dliteValueError, "cannot get hdf5 class");
  switch (dclass) {
  case H5T_OPAQUE:
    return dliteBlob;
  case H5T_INTEGER:
    if ((sign = H5Tget_sign(dtype)) < 0)
      return err(dliteValueError, "cannot determine hdf5 signedness");
    return (sign == H5T_SGN_NONE) ? dliteUInt : dliteInt;
  case H5T_FLOAT:
    return dliteFloat;
  case H5T_STRING:
    if ((isvariable = H5Tis_variable_str(dtype)) < 0)
      return err(dliteValueError,"cannot dtermine wheter hdf5 string is of variable length");
    return (isvariable) ? dliteStringPtr : dliteFixString;
  default:
    return err(dliteValueError, "hdf5 data class is not opaque, integer, float or string");
  }
}


/* Copied hdf5  dataset `name` in `group` to memory pointed to by `ptr`.

   Multi-dimensional arrays are supported.  `size` is the size of each
   data element, `ndims` is the number of dimensions and ` shape` is an
   array of dimension sizes.

   Returns non-zero on error.
 */
static int get_data(const DH5Context *d, hid_t group,
                    const char *name, void *ptr,
                    DLiteType type, size_t size,
                    size_t ndims, const size_t *shape)
{
  hid_t memtype=0, space=0, dspace=0, dset=0, dtype=0;
  htri_t isvariable;
  herr_t stat;
  hsize_t *ddims=NULL;
  DLiteType savedtype;
  size_t i, nmemb=1;
  int dsize, dndims, retval=-1;
  void *buff=ptr;

  errno=0;
  if ((memtype = get_memtype(type, size)) < 0) goto fail;
  if ((space = get_space(ndims, shape)) < 0) goto fail;

  /* Get: dset, dtype, dsize, dspace, dndims, ddims, */
  if ((dset = H5Dopen2(group, name, H5P_DEFAULT)) < 0)
    DFAIL1(dliteStorageOpenError, d, "cannot open dataset '%s'", name);
  if ((dtype = H5Dget_type(dset)) < 0)
    DFAIL1(dliteStorageLoadError, d, "cannot get hdf5 type of '%s'", name);
  if ((dsize = H5Tget_size(dtype)) == 0)
    DFAIL1(dliteStorageLoadError, d, "cannot get size of '%s'", name);
  if ((dspace = H5Dget_space(dset)) < 0)
    DFAIL1(dliteStorageLoadError, d, "cannot get data space of '%s'", name);
  if ((dndims = H5Sget_simple_extent_ndims(dspace)) < 0)
    DFAIL1(dliteStorageLoadError, d, "cannot get number of dimimensions of '%s'", name);
  if (!(ddims = calloc(dndims, sizeof(hsize_t))))
    FAILCODE(dliteMemoryError, "allocation failure");
  if ((stat = H5Sget_simple_extent_dims(dspace, ddims, NULL)) < 0)
    DFAIL1(dliteStorageLoadError, d, "cannot get shape of '%s'", name);

  /* Check that dimensions matches */
  if (dndims == 0 && ndims == 1) {
    if (shape && shape[0] != 1)
      DFAIL2(dliteIndexError, d, "'%s' is a scalar, expected length %d",
             name, (int)shape[0]);
  } else if (dndims != (int)ndims) {
    DFAIL3(dliteIndexError, d, "trying to read '%s' with ndims=%d, but ndims=%d",
           name, (int)ndims, dndims);
  } else {
    for (i=0; i<ndims; i++)
      if (ddims[i] != (hsize_t)((shape) ? shape[i] : 1))
        DFAIL4(dliteIndexError, d, "dimension %d of '%s': expected %d, got %d",
               (int)i, name, (shape) ? (int)shape[i] : 1, (int)ddims[i]);
  }
  for (i=0; i<ndims; i++) nmemb *= (shape) ? shape[i] : 1;

  /* Get type of data saved in the hdf5 file */
  if ((savedtype = get_type(dtype)) < 0)
    DFAIL1(dliteValueError, d, "cannot get type of '%s'", name);

  /* Add space for NUL-termination for non-variable strings */
  if (savedtype == dliteFixString) {
    if((isvariable = H5Tis_variable_str(dtype)) < 0)
      DFAIL1(dliteValueError, d, "cannot determine if '%s' is stored as variable length string",
             name);
    if (!isvariable) dsize++;
  }

  /* Allocate temporary buffer for data type convertion */
  if (type == dliteStringPtr && savedtype == dliteFixString) {
    if (!(buff = calloc(nmemb, dsize)))
     FAILCODE(dliteMemoryError, "allocation failure");
    if (memtype > 0) H5Tclose(memtype);
    if ((memtype = get_memtype(dliteFixString, dsize)) < 0) goto fail;
  } else if (type == dliteFixString && savedtype == dliteStringPtr) {
    if (!(buff = calloc(nmemb, sizeof(void *))))
     FAILCODE(dliteMemoryError, "allocation failure");
    if (memtype > 0) H5Tclose(memtype);
    if ((memtype = get_memtype(dliteStringPtr, sizeof(void *))) < 0) goto fail;
  } else if (type == dliteBool && savedtype == dliteUInt) {
    ;  /* pass, bool is saved as uint */
  } else if (savedtype != type) {
    DFAIL3(dliteValueError, d, "trying to read '%s' as %s, but it is %s",
           name, dlite_type_get_dtypename(type),
           dlite_type_get_dtypename(savedtype));
  }

  if ((stat = H5Dread(dset, memtype, H5S_ALL, H5S_ALL, H5P_DEFAULT, buff)) < 0)
    DFAIL1(dliteStorageLoadError, d, "cannot read dataset '%s'", name);

#if _WIN32
  /* On Windows it seems that free() cannot be used to release memory
     allocated by H5Dread() for variable length strings...

     As a work around we allocate new strings with malloc() and reclaim
     the memory allocated by H5Dread().
  */
  if (savedtype == dliteStringPtr) {
    char **tmp;
    if (!(tmp = malloc(nmemb*sizeof(char *)))) FAILCODE(dliteMemoryError, "allocation failure");
    for (i=0; i<nmemb; i++)
      if (!(tmp[i] = strdup(((char **)buff)[i])))
        FAILCODE(dliteMemoryError, "allocation failure");
    if (H5Dvlen_reclaim(memtype, space, H5P_DEFAULT, buff) < 0)
      DFAIL1(dliteMemoryError, d, "cannot reclaim memory for dataset '%s'", name);
    for (i=0; i<nmemb; i++)
      ((char **)buff)[i] = tmp[i];
    free(tmp);
  }
#endif

  /* Convert data type */
  if (type == dliteStringPtr && savedtype == dliteFixString) {
    for (i=0; i<nmemb; i++)
      if (!(((char **)ptr)[i] = strdup((char *)buff + i*dsize)))
        FAILCODE(dliteMemoryError, "allocation failure");
  } else if (type == dliteFixString && savedtype == dliteStringPtr) {
    for (i=0; i<nmemb; i++) {
      strncpy((char *)ptr + i*size, ((char **)buff)[i], size);
      free(((char **)buff)[i]);
    }
  }

  retval = 0;
 fail:
  if (dset > 0) H5Dclose(dset);
  if (dtype > 0) H5Tclose(dtype);
  if (space > 0) H5Sclose(space);
  if (dspace > 0) H5Sclose(dspace);
  if (memtype > 0) H5Tclose(memtype);
  if (buff != ptr) free(buff);
  if (ddims) free(ddims);
  return retval;
}


/* Copies memory pointed to by `ptr` to hdf5 dataset `name` in `group`.

   Multi-dimensional arrays are supported.  `size` is the size of each
   data element, `ndims` is the number of dimensions and ` shape` is an
   array of dimension sizes.

   Returns non-zero on error.
 */
static int set_data(const DH5Context *d, hid_t group,
                    const char *name, const void *ptr,
                    DLiteType type, size_t size,
                    size_t ndims, const size_t *shape)
{
  hid_t memtype=0, space=0, dset=0;
  herr_t stat;
  htri_t exists;
  int retval=-1;

  errno=0;
  if ((exists = H5Lexists(group, name, H5P_DEFAULT)) < 0)
    DFAIL1(dliteAttributeError, d, "cannot determine if dataset '%s' already exists", name);

  /* Delete dataset if it already exists */
  if (exists && H5Ldelete(group, name, H5P_DEFAULT) < 0)
    DFAIL1(dliteIOError, d, "cannot delete dataset '%s' for overwrite", name);

  if ((memtype = get_memtype(type, size)) < 0) goto fail;
  if ((space = get_space(ndims, shape)) < 0) goto fail;

  if ((dset = H5Dcreate(group, name, memtype, space,
                        H5P_DEFAULT, H5P_DEFAULT, H5P_DEFAULT)) < 0)
    DFAIL1(dliteIOError, d, "cannot create dataset '%s'", name);

  if ((stat = H5Dwrite(dset, memtype, H5S_ALL, H5S_ALL, H5P_DEFAULT, ptr)) < 0)
    DFAIL1(dliteIOError, d, "cannot write dataset '%s'", name);

  retval = 0;
 fail:
  if (dset > 0) H5Dclose(dset);
  if (space > 0) H5Sclose(space);
  if (memtype > 0) H5Tclose(memtype);
  return retval;
}


/* Entry in the linked list of entries created by find_entries() */
typedef struct _EntryList {
  char *name;
  struct _EntryList *next;
} EntryList;

/* Callback function for H5Literate(). For each visited entry, add its
   name to the front of the EntryList pointed to by `op_data`. */
static herr_t find_entries(hid_t loc_id, const char *name,
                           const H5L_info_t *info, void *op_data)
{
  herr_t stat;
  H5O_info_t infobuf;
  EntryList *e, **ep = op_data;
  UNUSED(info);

  if ((stat = H5Oget_info_by_name(loc_id, name, &infobuf, H5P_DEFAULT)) < 0)
    err(dliteAttributeError, "cannot get info about '%s'", name);
  else {
    int n = strlen(name) + 1;
    if (!(e = malloc(sizeof(EntryList)))) return err(dliteMemoryError, NULL);
    if (!(e->name = malloc(n))) {
      free(e);
      return err(dliteMemoryError, NULL);
    }
    memcpy(e->name, name, n);
    e->next = *ep;
    *ep = e;
  }

  return 0;
}

/* Free's all items in an EntryList. */
static void entrylist_free(EntryList *e)
{
  EntryList *next;
  while (e) {
    next = e->next;
    free(e->name);
    free(e);
    e = next;
  }
}


/********************************************************************
 * Required api
 ********************************************************************/

/**
  Returns a pointer to storage located at uri.

  Valid \a options are:

  - mode : append | r | rw | w
      Valid values are:
      - append   Append to existing file or create new file (default)
      - r        Open existing file for read-only
      - rw       Open existing file for read and write
      - w        Truncate existing file or create new file

 */
DLiteStorage *
dh5_open(const DLiteStoragePlugin *api, const char *uri, const char *options)
{
  DH5Storage *s=NULL;
  DLiteStorage *retval=NULL;
  char *mode_descr = "How to open storage.  Valid values are: "
    "\"append\" (appends to existing storage or creates a new one); "
    "\"r\" (read-only); "
    "\"rw\" (read and write existing storage); "
    "\"w\" (truncate existing storage or create a new one)";
  DLiteOpt opts[] = {
    {'m', "mode",    "append", mode_descr},
    {0, NULL, NULL, NULL}
  };
  char *optcopy = (options) ? strdup(options) : NULL;
  const char **mode = &opts[0].value;
  UNUSED(api);

  if (dlite_option_parse(optcopy, opts, 0)) goto fail;

  H5open();  /* Opens hdf5 library */

  if (!(s = calloc(1, sizeof(DH5Storage))))
   FAILCODE(dliteMemoryError, "allocation failure");

  s->flags |= dliteGeneric;
  if (strcmp(*mode, "append") == 0) {  /* default */
    s->root = H5Fopen(uri, H5F_ACC_RDWR | H5F_ACC_CREAT, H5P_DEFAULT);
    s->flags |= dliteReadable;
    s->flags |= dliteWritable;
  } else if (strcmp(*mode, "r") == 0) {
    s->root = H5Fopen(uri, H5F_ACC_RDONLY, H5P_DEFAULT);
    s->flags |= dliteReadable;
    s->flags &= ~dliteWritable;
  } else if (strcmp(*mode, "rw") == 0) {
    s->root = H5Fopen(uri, H5F_ACC_RDWR, H5P_DEFAULT);
    s->flags |= dliteReadable;
    s->flags |= dliteWritable;
  } else if (strcmp(*mode, "w") == 0) {
    s->root = H5Fcreate(uri, H5F_ACC_TRUNC, H5P_DEFAULT, H5P_DEFAULT);
    s->flags &= ~dliteReadable;
    s->flags |= dliteWritable;
  } else {
    FAILCODE1(dliteValueError, "invalid \"mode\" value: '%s'. Must be "
              "\"append\", \"r\" (read-only), \"rw\" (read and write) or "
              "\"w\" (write)", *mode);
  }

  if (s->root < 0)
    FAILCODE2(dliteIOError, "cannot open: '%s' with options '%s'", uri, options);

  s->idflag = dliteIDTranslateToUUID;

  retval = (DLiteStorage *)s;
 fail:
  if (optcopy) free(optcopy);
  if (!retval && s) free(s);
  return retval;
}


/**
  Closes data handle dh5. Returns non-zero on error.
 */
int dh5_close(DLiteStorage *s)
{
  DH5Storage *sh5 = (DH5Storage *)s;
  int nerr=0;
  if (H5Fclose(sh5->root) < 0)
    nerr += err(dliteIOError, "cannot close %s", s->location);
  return nerr;
}


/**
  Returns a NULL-terminated array of string pointers to instance UUID's.
  The caller is responsible to free the returned array.

  Returns NULL (or a partly  on error.
*/
char **dh5_get_uuids(const DLiteStorage *s)
{
  DH5Storage *sh5 = (DH5Storage *)s;
  herr_t stat;
  EntryList *entries=NULL, *e;
  int i, n;
  char **names=NULL;

  if ((stat = H5Literate(sh5->root, H5_INDEX_NAME, H5_ITER_NATIVE, NULL,
                         find_entries, &entries)) < 0)
    FAILCODE(dliteAttributeError, "error finding instances");

  for (n=0, e=entries; e; e=e->next) n++;
  if (!(names = calloc((n + 1), sizeof(char *))))
   FAILCODE(dliteMemoryError, "allocation failure");
  for (i=0, e=entries; e; i++, e=e->next) {
    size_t len = strlen(e->name) + 1;
    if (!(names[i] = malloc(len)))
     FAILCODE(dliteMemoryError, "allocation failure");
    memcpy(names[i], e->name, len);
  }

 fail:
  if (entries) entrylist_free(entries);
  return names;
}



/* Returns non-zero if properties of type `type` can be stored in HDF5. */
static int supported_type(DLiteType type)
{
  switch (type) {
  case dliteBlob:
  case dliteBool:
  case dliteInt:
  case dliteUInt:
  case dliteFloat:
  case dliteFixString:
  case dliteStringPtr:
    return 1;
  default:
    return 0;
  }
}

/* Returns non-zero if all properties of `meta` can be stored in HDF5.
   Otherwise an error is reported. */
static int check_types(const DH5Context *d, const DLiteMeta *meta)
{
  size_t i;
  for (i=0; i<meta->_nproperties; i++) {
    const DLiteProperty *p = meta->_properties + i;
    if (!supported_type(p->type)) {
      errx(dliteUnsupportedError,
           "%s/%s: HDF5 storage does not support property '%s' of type %s",
           d->s->location, d->uuid, p->name,
           dlite_type_get_dtypename(p->type));
      return 0;
    }
  }
  return 1;
}

/* Closes all open groups in `g`.  Returns non-zero on error. */
static int close_groups(const DH5Context *d, DH5Groups *g)
{
  int nerr=0;
  if (g->properties >= 0 && H5Gclose(g->properties) < 0)
    nerr += err(dliteIOError, "cannot close /%s/properties in %s",
                d->uuid, d->s->location);
  if (g->dimensions >= 0 && H5Gclose(g->dimensions) < 0)
    nerr += err(dliteIOError, "cannot close /%s/dimensions in %s",
                d->uuid, d->s->location);
  if (g->meta >= 0 && H5Gclose(g->meta) < 0)
    nerr += err(dliteIOError, "cannot close /%s/meta in %s",
                d->uuid, d->s->location);
  if (g->instance >= 0 && H5Gclose(g->instance) < 0)
    nerr += err(dliteIOError, "cannot close /%s in %s",
                d->uuid, d->s->location);
  g->instance = g->meta = g->dimensions = g->properties = -1;
  return nerr;
}

/* Opens the groups of instance `d->uuid` and assigns them to `g`.  If
   `create` is non-zero, the groups are created (replacing an existing
   instance with the same uuid).  Returns non-zero on error. */
static int open_groups(const DH5Context *d, DH5Groups *g, int create)
{
  DH5Storage *sh5 = (DH5Storage *)d->s;
  const char *uuid = d->uuid, *loc = d->s->location;
  htri_t exists;

  g->instance = g->meta = g->dimensions = g->properties = -1;

  if ((exists = H5Lexists(sh5->root, uuid, H5P_DEFAULT)) < 0)
    FAILCODE2(dliteIOError, "cannot determine if '%s' exists in %s",
              uuid, loc);

  if (!create) {
    if (!exists)
      FAILCODE2(dliteMissingInstanceError, "no instance with id '%s' in %s",
                uuid, loc);
    if ((g->instance = H5Gopen(sh5->root, uuid, H5P_DEFAULT)) < 0)
      FAILCODE2(dliteIOError, "cannot open '/%s' in %s", uuid, loc);
    if ((g->meta = H5Gopen(g->instance, "meta", H5P_DEFAULT)) < 0)
      FAILCODE2(dliteIOError, "cannot open '/%s/meta' in %s", uuid, loc);
    if ((g->dimensions = H5Gopen(g->instance, "dimensions", H5P_DEFAULT)) < 0)
      FAILCODE2(dliteIOError, "cannot open '/%s/dimensions' in %s",
                uuid, loc);
    if ((g->properties = H5Gopen(g->instance, "properties", H5P_DEFAULT)) < 0)
      FAILCODE2(dliteIOError, "cannot open '/%s/properties' in %s",
                uuid, loc);
  } else {
    /* Replace existing instance, such that no stale datasets are left */
    if (exists && H5Ldelete(sh5->root, uuid, H5P_DEFAULT) < 0)
      FAILCODE2(dliteIOError, "cannot delete '/%s' in %s for overwrite",
                uuid, loc);
    if ((g->instance = H5Gcreate(sh5->root, uuid, H5P_DEFAULT, H5P_DEFAULT,
                                 H5P_DEFAULT)) < 0)
      FAILCODE2(dliteIOError, "cannot create group '/%s' in %s", uuid, loc);
    if ((g->meta = H5Gcreate(g->instance, "meta", H5P_DEFAULT, H5P_DEFAULT,
                             H5P_DEFAULT)) < 0)
      FAILCODE2(dliteIOError, "cannot create group '/%s/meta' in %s",
                uuid, loc);
    if ((g->dimensions = H5Gcreate(g->instance, "dimensions", H5P_DEFAULT,
                                   H5P_DEFAULT, H5P_DEFAULT)) < 0)
      FAILCODE2(dliteIOError, "cannot create group '/%s/dimensions' in %s",
                uuid, loc);
    if ((g->properties = H5Gcreate(g->instance, "properties", H5P_DEFAULT,
                                   H5P_DEFAULT, H5P_DEFAULT)) < 0)
      FAILCODE2(dliteIOError, "cannot create group '/%s/properties' in %s",
                uuid, loc);
  }
  return 0;
 fail:
  close_groups(d, g);
  return 1;
}

/* Writes string `value` to dataset `name` in `group`.  Returns non-zero
   on error. */
static int set_string(const DH5Context *d, hid_t group, const char *name,
                      const char *value, size_t ndims)
{
  size_t shape[1]={1};
  /* HDF5 does not support fixed-length strings of size zero */
  if (!*value)
    return set_data(d, group, name, &value, dliteStringPtr, sizeof(char *),
                    ndims, shape);
  return set_data(d, group, name, value, dliteFixString, strlen(value),
                  ndims, shape);
}


/********************************************************************
 * Instance api
 ********************************************************************/

/**
  Loads instance `id` from storage `s`.  If `id` is NULL, the storage
  must contain exactly one instance, which is loaded.

  Returns a new instance or NULL on error.
 */
DLiteInstance *dh5_load_instance(const DLiteStorage *s, const char *id)
{
  DH5Groups g = {-1, -1, -1, -1};
  DH5Context ctx = {s, NULL};
  DH5Context *d = &ctx;
  DLiteMeta *meta=NULL;
  DLiteInstance *inst=NULL, *retval=NULL;
  char uuid[DLITE_UUID_LENGTH+1], tmp[DLITE_UUID_LENGTH+1];
  char **uuids=NULL, *uri=NULL, *dataname=NULL;
  char *name=NULL, *version=NULL, *namespace=NULL;
  const char *instid;
  size_t i, *dims=NULL;
  htri_t exists;

  /* Allow `id` to be NULL if the storage only contains one instance */
  if (!id || !*id) {
    int n=0;
    if (!(uuids = dh5_get_uuids(s))) goto fail;
    while (uuids[n]) n++;
    if (n != 1)
      FAILCODE2(dliteLookupError,
                "`id` required to load from storage \"%s\" with %d instances",
                s->location, n);
    id = uuids[0];
  }
  if (dlite_get_uuid(uuid, id) < 0) goto fail;
  ctx.uuid = uuid;

  if (open_groups(d, &g, 0)) goto fail;

  /* Get metadata */
  if (get_data(d, g.meta, "name", &name, dliteStringPtr,
               sizeof(char *), 1, NULL)) goto fail;
  if (get_data(d, g.meta, "version", &version, dliteStringPtr,
               sizeof(char *), 1, NULL)) goto fail;
  if (get_data(d, g.meta, "namespace", &namespace, dliteStringPtr,
               sizeof(char *), 1, NULL)) goto fail;
  if (!(uri = dlite_join_meta_uri(name, version, namespace))) goto fail;
  if (!(meta = dlite_meta_get(uri))) {
    char muuid[DLITE_UUID_LENGTH+1];
    if (dlite_get_uuid(muuid, uri) < 0) goto fail;
    if (!(meta = dlite_meta_load(s, muuid)))
      DFAIL1(dliteMissingMetadataError, d, "cannot find metadata: %s", uri);
  }
  if (strcmp(uri, meta->uri) != 0)
    DFAIL2(dliteMissingMetadataError, d,
           "metadata uri (%s) does not correspond to that in storage (%s)",
           meta->uri, uri);
  if (!check_types(d, meta)) goto fail;

  /* Get dimensions */
  if (!(dims = calloc(meta->_ndimensions + 1, sizeof(size_t))))
    FAILCODE(dliteMemoryError, "allocation failure");
  for (i=0; i<meta->_ndimensions; i++) {
    int64_t dimsize;
    const char *dimname = meta->_dimensions[i].name;
    if (get_data(d, g.dimensions, dimname, &dimsize, dliteInt,
                 sizeof(dimsize), 1, NULL)) goto fail;
    if (dimsize < 0)
      DFAIL2(dliteIndexError, d, "negative size of dimension '%s': %d",
             dimname, (int)dimsize);
    dims[i] = dimsize;
  }

  /* Use the stored dataname as id if it corresponds to the uuid, such
     that the instance gets back its uri */
  instid = id;
  if ((exists = H5Lexists(g.instance, "dataname", H5P_DEFAULT)) < 0)
    DFAIL0(dliteIOError, d, "cannot determine if 'dataname' exists");
  if (exists) {
    if (get_data(d, g.instance, "dataname", &dataname, dliteStringPtr,
                 sizeof(char *), 1, NULL)) goto fail;
    if (dlite_get_uuid(tmp, dataname) >= 0 && strcmp(tmp, uuid) == 0)
      instid = dataname;
  }

  /* Create instance and read properties */
  if (!(inst = dlite_instance_create(meta, dims, instid))) goto fail;
  for (i=0; i<meta->_nproperties; i++) {
    DLiteProperty *p = meta->_properties + i;
    void *ptr = dlite_instance_get_property_by_index(inst, i);
    size_t *pdims = DLITE_PROP_DIMS(inst, i);
    if (get_data(d, g.properties, p->name, ptr, p->type, p->size,
                 p->ndims, pdims)) goto fail;
  }

  retval = inst;
 fail:
  close_groups(d, &g);
  if (!retval && inst) dlite_instance_decref(inst);
  if (meta) dlite_meta_decref(meta);
  if (uuids) dlite_storage_uuids_free(uuids);
  if (dims) free(dims);
  if (dataname) free(dataname);
  if (uri) free(uri);
  if (name) free(name);
  if (version) free(version);
  if (namespace) free(namespace);
  return retval;
}


/**
  Saves instance `inst` to storage `s`.  An existing instance with the
  same uuid is replaced.

  Returns non-zero on error.
 */
int dh5_save_instance(DLiteStorage *s, const DLiteInstance *inst)
{
  DH5Groups g = {-1, -1, -1, -1};
  DH5Context ctx = {s, inst->uuid};
  DH5Context *d = &ctx;
  const DLiteMeta *meta = inst->meta;
  char *name=NULL, *version=NULL, *namespace=NULL;
  size_t i, *dims = DLITE_DIMS(inst);
  int retval=1;

  if (!(s->flags & dliteWritable))
    FAILCODE1(dliteStorageSaveError, "storage is not writable: %s",
              s->location);
  if (!check_types(d, meta)) goto fail;
  if (open_groups(d, &g, 1)) goto fail;

  /* Metadata */
  if (dlite_split_meta_uri(meta->uri, &name, &version, &namespace))
    goto fail;
  if (set_string(d, g.meta, "name", name, 1) ||
      set_string(d, g.meta, "version", version, 1) ||
      set_string(d, g.meta, "namespace", namespace, 1)) goto fail;

  /* Dimensions */
  for (i=0; i<meta->_ndimensions; i++) {
    size_t shape[1]={1};
    int64_t dimsize = dims[i];
    if (set_data(d, g.dimensions, meta->_dimensions[i].name, &dimsize,
                 dliteInt, sizeof(dimsize), 1, shape)) goto fail;
  }

  /* Properties */
  for (i=0; i<meta->_nproperties; i++) {
    const DLiteProperty *p = meta->_properties + i;
    const void *ptr = dlite_instance_get_property_by_index(inst, i);
    size_t *pdims = DLITE_PROP_DIMS(inst, i);
    if (set_data(d, g.properties, p->name, ptr, p->type, p->size,
                 p->ndims, pdims)) goto fail;
  }

  /* Instance uri */
  if (inst->uri && set_string(d, g.instance, "dataname", inst->uri, 1))
    goto fail;

  retval = 0;
 fail:
  if (close_groups(d, &g)) retval = 1;
  if (name) free(name);
  if (version) free(version);
  if (namespace) free(namespace);
  return retval;
}


/**
  Deletes instance `id` from storage `s`.  Returns non-zero on error.
 */
int dh5_delete_instance(DLiteStorage *s, const char *id)
{
  DH5Storage *sh5 = (DH5Storage *)s;
  char uuid[DLITE_UUID_LENGTH+1];
  htri_t exists;
  if (!(s->flags & dliteWritable))
    return errx(dliteStorageSaveError, "storage is not writable: %s",
                s->location);
  if (dlite_get_uuid(uuid, id) < 0) return 1;
  if ((exists = H5Lexists(sh5->root, uuid, H5P_DEFAULT)) < 0)
    return errx(dliteIOError, "cannot determine if '%s' exists in %s",
                uuid, s->location);
  if (!exists)
    return errx(dliteMissingInstanceError, "no instance with id '%s' in %s",
                id, s->location);
  if (H5Ldelete(sh5->root, uuid, H5P_DEFAULT) < 0)
    return errx(dliteIOError, "cannot delete '%s' from %s", id, s->location);
  return 0;
}



static DLiteStoragePlugin h5_plugin = {
  "hdf5",
  NULL,

  /* basic api */
  dh5_open,                            // open
  dh5_close,                           // close
  NULL,                                // flush
  NULL,                                // help

  /* query api */
  NULL,                                // iterCreate
  NULL,                                // iterNext
  NULL,                                // iterFree

  /* direct api */
  dh5_load_instance,                   // loadInstance
  dh5_save_instance,                   // saveInstance
  dh5_delete_instance,                 // deleteInstance

  /* In-memory api */
  NULL,                                // memLoadInstance
  NULL,                                // memSaveInstance

  /* === API to deprecate === */
  dh5_get_uuids,

  /* datamodel api */
  NULL,                                // dataModel
  NULL,                                // dataModelFree

  NULL,                                // getMetaURI
  NULL,                                // resolveDimensions
  NULL,                                // getDimensionSize
  NULL,                                // getProperty

  /* -- datamodel api (optional) */
  NULL,                                // setMetaURI
  NULL,                                // setDimensionSize
  NULL,                                // setProperty

  NULL,                                // hasDimension
  NULL,                                // hasProperty

  NULL,                                // getDataName
  NULL,                                // setDataName

  /* internal data */
  NULL
};


DSL_EXPORT const DLiteStoragePlugin *
get_dlite_storage_plugin_api(void *state, int *iter)
{
  UNUSED(iter);
  dlite_globals_set(state);
  return &h5_plugin;
}
