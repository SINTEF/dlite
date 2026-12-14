/* Tests for the HDF5 storage plugin */
#include <stdlib.h>
#include <stdio.h>
#include <string.h>

#include "minunit/minunit.h"
#include "utils/integers.h"
#include "utils/boolean.h"
#include "utils/err.h"
#include "dlite.h"
#include "dlite-macros.h"

#define ENTITY_URI "http://onto-ns.com/meta/0.1/HDF5Types"

char *entityfile = STRINGIFY(dlite_SOURCE_DIR) "/src/tests/HDF5Types.json";
char *datafile = "test_hdf5_storage.h5";
char *datafile2 = "test_hdf5_storage2.h5";
char *id = "testdata";
DLiteMeta *meta = NULL;
char uuid[DLITE_UUID_LENGTH+1];
char uuid2[DLITE_UUID_LENGTH+1];


/* Returns a new instance of HDF5Types with id `id` and all properties
   assigned. */
static DLiteInstance *create_instance(const char *id)
{
  size_t dims[] = {1, 3, 2};  /* K, M, N */
  DLiteInstance *inst;
  size_t i;
  if (!(inst = dlite_instance_create(meta, dims, id))) return NULL;

  uint8_t *blob = dlite_instance_get_property(inst, "myblob");
  for (i=0; i<17; i++) blob[i] = i*2 + 1;

  bool *b = dlite_instance_get_property(inst, "mybool");
  b[0] = 1;
  b[1] = 0;

  int *iarr = dlite_instance_get_property(inst, "myint");
  int ivals[] = {-4, 5, 7, 42, 0, -13};
  memcpy(iarr, ivals, sizeof(ivals));

  *(int8_t *)dlite_instance_get_property(inst, "myint8") = -7;
  *(uint16_t *)dlite_instance_get_property(inst, "myuint16") = 42;
  *(float *)dlite_instance_get_property(inst, "myfloat") = 3.1415f;
  *(double *)dlite_instance_get_property(inst, "mydouble") = -1.2345e-6;
  strcpy(dlite_instance_get_property(inst, "mystring"), "A test string");
  *(char **)dlite_instance_get_property(inst, "mystringptr") =
    strdup("Another test string");

  char **sv = dlite_instance_get_property(inst, "mystringptr_vec");
  sv[0] = strdup("first");
  sv[1] = strdup("second");

  char (*sa)[6] = dlite_instance_get_property(inst, "mystring_arr");
  strcpy(sa[0], "this");
  strcpy(sa[1], "is");
  strcpy(sa[2], "some");
  strcpy(sa[3], "words");

  uint64_t *u = dlite_instance_get_property(inst, "myuint64");
  uint64_t uvals[] = {10, 12, 9, 3, 0, 100};
  memcpy(u, uvals, sizeof(uvals));
  return inst;
}


/***************************************************************
 * Tests
 ***************************************************************/

MU_TEST(test_load_entity)
{
  char *url = malloc(strlen(entityfile) + 20);
  sprintf(url, "json://%s?mode=r", entityfile);
  mu_check((meta = dlite_meta_load_url(url)));
  mu_assert_string_eq(ENTITY_URI, meta->uri);
  free(url);
}

MU_TEST(test_save)
{
  DLiteStorage *s;
  DLiteInstance *inst, *inst2;
  mu_check((inst = create_instance(id)));
  mu_check((inst2 = create_instance(NULL)));
  strncpy(uuid, inst->uuid, sizeof(uuid));
  strncpy(uuid2, inst2->uuid, sizeof(uuid2));

  mu_check((s = dlite_storage_open("hdf5", datafile, "mode=w")));
  mu_assert_int_eq(0, dlite_instance_save(s, inst));
  mu_assert_int_eq(0, dlite_instance_save(s, inst2));
  mu_assert_int_eq(0, dlite_storage_close(s));

  /* Single-instance storage */
  mu_check((s = dlite_storage_open("hdf5", datafile2, "mode=w")));
  mu_assert_int_eq(0, dlite_instance_save(s, inst2));
  mu_assert_int_eq(0, dlite_storage_close(s));

  /* Release the instances, such that they are loaded from storage */
  mu_assert_int_eq(0, dlite_instance_decref(inst));
  mu_assert_int_eq(0, dlite_instance_decref(inst2));
}

MU_TEST(test_uuids)
{
  DLiteStorage *s;
  char **uuids;
  int n=0;
  mu_check((s = dlite_storage_open("hdf5", datafile, "mode=r")));
  mu_check((uuids = dlite_storage_uuids(s, NULL)));
  while (uuids[n]) n++;
  mu_assert_int_eq(2, n);
  mu_check((strcmp(uuids[0], uuid) == 0 && strcmp(uuids[1], uuid2) == 0) ||
           (strcmp(uuids[1], uuid) == 0 && strcmp(uuids[0], uuid2) == 0));
  dlite_storage_uuids_free(uuids);
  mu_assert_int_eq(0, dlite_storage_close(s));
}

MU_TEST(test_load)
{
  DLiteStorage *s;
  DLiteInstance *inst;
  size_t i;
  mu_check((s = dlite_storage_open("hdf5", datafile, "mode=r")));
  mu_check((inst = dlite_instance_load(s, id)));
  mu_assert_int_eq(0, dlite_storage_close(s));

  mu_assert_string_eq(uuid, inst->uuid);
  mu_assert_string_eq(id, inst->uri);
  mu_assert_string_eq(ENTITY_URI, inst->meta->uri);
  mu_assert_int_eq(1, dlite_instance_get_dimension_size(inst, "K"));
  mu_assert_int_eq(3, dlite_instance_get_dimension_size(inst, "M"));
  mu_assert_int_eq(2, dlite_instance_get_dimension_size(inst, "N"));

  uint8_t *blob = dlite_instance_get_property(inst, "myblob");
  for (i=0; i<17; i++) mu_assert_int_eq(i*2 + 1, blob[i]);

  bool *b = dlite_instance_get_property(inst, "mybool");
  mu_check(b[0] == 1 && b[1] == 0);

  int *iarr = dlite_instance_get_property(inst, "myint");
  int ivals[] = {-4, 5, 7, 42, 0, -13};
  for (i=0; i<6; i++) mu_assert_int_eq(ivals[i], iarr[i]);

  mu_assert_int_eq(-7, *(int8_t *)dlite_instance_get_property(inst, "myint8"));
  mu_assert_int_eq(42, *(uint16_t *)dlite_instance_get_property(inst,
                                                                "myuint16"));
  mu_check(3.1415f == *(float *)dlite_instance_get_property(inst, "myfloat"));
  mu_check(-1.2345e-6 ==
           *(double *)dlite_instance_get_property(inst, "mydouble"));
  mu_assert_string_eq("A test string",
                      dlite_instance_get_property(inst, "mystring"));
  mu_assert_string_eq("Another test string",
                      *(char **)dlite_instance_get_property(inst,
                                                            "mystringptr"));
  mu_check(NULL == *(char **)dlite_instance_get_property(inst,
                                                         "mynullstring"));

  char **sv = dlite_instance_get_property(inst, "mystringptr_vec");
  mu_assert_string_eq("first", sv[0]);
  mu_assert_string_eq("second", sv[1]);

  char (*sa)[6] = dlite_instance_get_property(inst, "mystring_arr");
  mu_assert_string_eq("this", sa[0]);
  mu_assert_string_eq("is", sa[1]);
  mu_assert_string_eq("some", sa[2]);
  mu_assert_string_eq("words", sa[3]);

  uint64_t *u = dlite_instance_get_property(inst, "myuint64");
  uint64_t uvals[] = {10, 12, 9, 3, 0, 100};
  for (i=0; i<6; i++) mu_check(uvals[i] == u[i]);

  mu_assert_int_eq(0, dlite_instance_decref(inst));
}

MU_TEST(test_load_by_uuid)
{
  /* The uri is restored from the stored dataname */
  DLiteStorage *s;
  DLiteInstance *inst;
  mu_check((s = dlite_storage_open("hdf5", datafile, "mode=r")));
  mu_check((inst = dlite_instance_load(s, uuid)));
  mu_assert_string_eq(uuid, inst->uuid);
  mu_assert_string_eq(id, inst->uri);
  mu_assert_int_eq(0, dlite_instance_decref(inst));
  mu_assert_int_eq(0, dlite_storage_close(s));
}

MU_TEST(test_load_without_id)
{
  DLiteStorage *s;
  DLiteInstance *inst;

  /* Single instance: id is not needed */
  mu_check((s = dlite_storage_open("hdf5", datafile2, "mode=r")));
  mu_check((inst = dlite_instance_load(s, NULL)));
  mu_assert_string_eq(uuid2, inst->uuid);
  mu_assert_int_eq(0, dlite_instance_decref(inst));
  mu_assert_int_eq(0, dlite_storage_close(s));

  /* Several instances: id is required */
  mu_check((s = dlite_storage_open("hdf5", datafile, "mode=r")));
  ErrTry:
    mu_check(!dlite_instance_load(s, NULL));
  ErrOther:
    break;
  ErrEnd;
  mu_assert_int_eq(0, dlite_storage_close(s));
}

MU_TEST(test_load_missing)
{
  DLiteStorage *s;
  mu_check((s = dlite_storage_open("hdf5", datafile, "mode=r")));
  ErrTry:
    mu_check(!dlite_instance_load(s, "no-such-instance"));
  ErrOther:
    break;
  ErrEnd;
  mu_assert_int_eq(0, dlite_storage_close(s));
}

MU_TEST(test_overwrite)
{
  DLiteStorage *s;
  DLiteInstance *inst;
  char **uuids;
  int n=0;

  mu_check((s = dlite_storage_open("hdf5", datafile, "mode=append")));
  mu_check((inst = dlite_instance_load(s, id)));
  *(uint16_t *)dlite_instance_get_property(inst, "myuint16") = 7;
  mu_assert_int_eq(0, dlite_instance_save(s, inst));
  mu_assert_int_eq(0, dlite_instance_decref(inst));

  mu_check((uuids = dlite_storage_uuids(s, NULL)));
  while (uuids[n]) n++;
  mu_assert_int_eq(2, n);
  dlite_storage_uuids_free(uuids);

  mu_check((inst = dlite_instance_load(s, id)));
  mu_assert_int_eq(7, *(uint16_t *)dlite_instance_get_property(inst,
                                                               "myuint16"));
  mu_assert_int_eq(0, dlite_instance_decref(inst));
  mu_assert_int_eq(0, dlite_storage_close(s));
}

MU_TEST(test_readonly)
{
  DLiteStorage *s;
  DLiteInstance *inst;
  mu_check((inst = create_instance(NULL)));
  mu_check((s = dlite_storage_open("hdf5", datafile, "mode=r")));
  ErrTry:
    mu_check(dlite_instance_save(s, inst) != 0);
  ErrOther:
    break;
  ErrEnd;
  mu_assert_int_eq(0, dlite_storage_close(s));
  mu_assert_int_eq(0, dlite_instance_decref(inst));
}

MU_TEST(test_unsupported_type)
{
  /* Metadata has properties of type dimension and property, which
     cannot be stored in HDF5 */
  DLiteStorage *s;
  mu_check((s = dlite_storage_open("hdf5", datafile2, "mode=append")));
  ErrTry:
    mu_check(dlite_instance_save(s, (DLiteInstance *)meta) != 0);
  ErrOther:
    break;
  ErrEnd;
  mu_assert_int_eq(0, dlite_storage_close(s));
}

MU_TEST(test_delete)
{
  DLiteStorage *s;
  char **uuids;
  int n=0;
  mu_check((s = dlite_storage_open("hdf5", datafile, "mode=append")));
  mu_assert_int_eq(0, dlite_storage_delete(s, id));
  mu_check((uuids = dlite_storage_uuids(s, NULL)));
  while (uuids[n]) n++;
  mu_assert_int_eq(1, n);
  mu_assert_string_eq(uuid2, uuids[0]);
  dlite_storage_uuids_free(uuids);
  mu_assert_int_eq(0, dlite_storage_close(s));
}

MU_TEST(test_free)
{
  dlite_meta_decref(meta);
}


/***********************************************************************/

MU_TEST_SUITE(test_suite)
{
  MU_RUN_TEST(test_load_entity);
  MU_RUN_TEST(test_save);
  MU_RUN_TEST(test_uuids);
  MU_RUN_TEST(test_load);
  MU_RUN_TEST(test_load_by_uuid);
  MU_RUN_TEST(test_load_without_id);
  MU_RUN_TEST(test_load_missing);
  MU_RUN_TEST(test_overwrite);
  MU_RUN_TEST(test_readonly);
  MU_RUN_TEST(test_unsupported_type);
  MU_RUN_TEST(test_delete);
  MU_RUN_TEST(test_free);
}


int main()
{
  MU_RUN_SUITE(test_suite);
  MU_REPORT();
  return minunit_status;
}
