# `dlite`

```{module} dlite
```

The main DLite API.  Everything on this page is available directly from
the `dlite` package, for example as `dlite.Instance`.

## Instances and metadata

```{autoclass} dlite.Instance
```

```{autoclass} dlite.Metadata
```

```{autoclass} dlite.Dimension
```

```{autoclass} dlite.Property
```

```{autoclass} dlite.Relation
```

```{autoclass} dlite.Collection
```

## Storages and plugins

```{autoclass} dlite.Storage
```

```{autoclass} dlite.StorageIterator
```

```{autoclass} dlite.StoragePluginIter
```

```{autoclass} dlite.DLiteStorageBase
```

```{autoclass} dlite.DLiteProtocolBase
```

```{autoclass} dlite.DLiteMappingBase
```

```{autofunction} dlite.mapping
```

```{autofunction} dlite.mapping_plugin_unload
```

```{autofunction} dlite.python_mapping_unload
```

## Search paths

Search paths for storages, plugins and templates.  They are instances of
{class}`dlite.FUPath`, which behaves like a list of paths.  See
[](../../how-to/search-paths.md).

```{autoclass} dlite.FUPath
```

```{autodata} dlite.storage_path
:no-value:
```

```{autodata} dlite.storage_plugin_path
:no-value:
```

```{autodata} dlite.mapping_plugin_path
:no-value:
```

```{autodata} dlite.python_storage_plugin_path
:no-value:
```

```{autodata} dlite.python_mapping_plugin_path
:no-value:
```

```{autodata} dlite.python_protocol_plugin_path
:no-value:
```

```{autodata} dlite.template_path
:no-value:
```

## Getting instances

```{autofunction} dlite.get_instance
```

```{autofunction} dlite.get_collection
```

```{autofunction} dlite.has_instance
```

```{autofunction} dlite.instance_cast
```

```{autofunction} dlite.istore_get_uuids
```

## Identifiers and URLs

```{autofunction} dlite.get_uuid
```

```{autofunction} dlite.normalise_id
```

```{autofunction} dlite.get_idtype
```

```{autofunction} dlite.join_meta_uri
```

```{autofunction} dlite.split_meta_uri
```

```{autofunction} dlite.join_url
```

```{autofunction} dlite.split_url
```

```{autofunction} dlite.uriencode
```

```{autofunction} dlite.uridecode
```

## Types

```{autofunction} dlite.to_typename
```

```{autofunction} dlite.from_typename
```

```{autofunction} dlite.to_typenumber
```

```{autofunction} dlite.get_alignment
```

```{autofunction} dlite.standardise
```

```{autofunction} dlite.format_dict
```

## Errors and warnings

See [](../../how-to/handle-errors.md) for how to work with errors, and
[](#exceptions) for the exceptions that DLite raises.

```{autoclass} dlite.errctl
```

```{autodata} dlite.silent
:no-value:
```

```{autoclass} dlite.HideDLiteWarnings
```

```{autofunction} dlite.errval
```

```{autofunction} dlite.errmsg
```

```{autofunction} dlite.errclr
```

```{autofunction} dlite.errcheck
```

```{autofunction} dlite.errgetexc
```

```{autofunction} dlite.err_get_levelname
```

```{autofunction} dlite.err_set_levelname
```

```{autofunction} dlite.err_get_stream
```

```{autofunction} dlite.err_set_stream
```

```{autofunction} dlite.err_set_file
```

```{autofunction} dlite.get_warnings_hide
```

```{autofunction} dlite.set_warnings_hide
```

```{autofunction} dlite.deprecation_warning
```

## Behavior changes

Behavior changes are configured with the `dlite.Behavior` object.  See
[](../../how-to/configure-behavior.md).

## Miscellaneous

```{autofunction} dlite.get_version
```

```{autofunction} dlite.get_license
```

```{autofunction} dlite.asbool
```

```{autofunction} dlite.chk_semver
```

```{autofunction} dlite.cmp_semver
```

```{autofunction} dlite.globmatch
```

```{autofunction} dlite.run_file
```

## Constants

```{autodata} dlite.BASIC_METADATA_SCHEMA
```

```{autodata} dlite.ENTITY_SCHEMA
```

```{autodata} dlite.COLLECTION_ENTITY
```

```{autodata} dlite.DATA_NS
```

(exceptions)=
## Exceptions

All exceptions raised by DLite are subclasses of {exc}`dlite.DLiteError`.

```{autoexception} dlite.DLiteError
```
```{autoexception} dlite.DLiteAttributeError
```

```{autoexception} dlite.DLiteDivisionByZeroError
```

```{autoexception} dlite.DLiteIOError
```

```{autoexception} dlite.DLiteInconsistentDataError
```

```{autoexception} dlite.DLiteIndexError
```

```{autoexception} dlite.DLiteInvalidMetadataError
```

```{autoexception} dlite.DLiteKeyError
```

```{autoexception} dlite.DLiteLookupError
```

```{autoexception} dlite.DLiteMappingError
```

```{autoexception} dlite.DLiteMemoryError
```

```{autoexception} dlite.DLiteMetadataExistError
```

```{autoexception} dlite.DLiteMissingInstanceError
```

```{autoexception} dlite.DLiteMissingMetadataError
```

```{autoexception} dlite.DLiteNameError
```

```{autoexception} dlite.DLiteNullReferenceError
```

```{autoexception} dlite.DLiteOSError
```

```{autoexception} dlite.DLiteOptionError
```

```{autoexception} dlite.DLiteOverflowError
```

```{autoexception} dlite.DLiteParseError
```

```{autoexception} dlite.DLitePermissionError
```

```{autoexception} dlite.DLiteProtocolError
```

```{autoexception} dlite.DLitePythonError
```

```{autoexception} dlite.DLiteRuntimeError
```

```{autoexception} dlite.DLiteSerialiseError
```

```{autoexception} dlite.DLiteStorageLoadError
```

```{autoexception} dlite.DLiteStorageOpenError
```

```{autoexception} dlite.DLiteStorageSaveError
```

```{autoexception} dlite.DLiteSyntaxError
```

```{autoexception} dlite.DLiteSystemError
```

```{autoexception} dlite.DLiteTimeoutError
```

```{autoexception} dlite.DLiteTypeError
```

```{autoexception} dlite.DLiteUnknownError
```

```{autoexception} dlite.DLiteUnsupportedError
```

```{autoexception} dlite.DLiteValueError
```

```{autoexception} dlite.DLiteVerifyError
```

