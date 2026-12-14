"""DLite storage plugin for OO-LD (Object-Oriented Linked Data).

[OO-LD] combines JSON Schema and JSON-LD.  An OO-LD schema is a JSON
Schema document with a JSON-LD `@context` that maps its properties to
IRIs.  An OO-LD instance is a JSON-LD document that refers to its schema
via `$schema` and `@context`.

This plugin maps between DLite and OO-LD as follows:

- DLite metadata (data models) <-> OO-LD schemas
- DLite data instances <-> OO-LD instances

OO-LD has no notion of DLite dimensions, multi-dimensional shapes, units
or fixed-size types.  These are stored with the extension keywords
`x-dlite-dimensions`, `x-dlite-shape`, `x-dlite-unit` and `x-dlite-type`,
such that DLite metadata survive a round trip.  OO-LD schemas without
these keywords can also be loaded; DLite types and dimensions are then
inferred from the JSON Schema.

[OO-LD]: https://github.com/OO-LD
"""
import fnmatch
import json
import re
import uuid as _uuid
from pathlib import Path
from urllib.parse import urljoin

import dlite
from dlite.options import Options
from dlite.utils import infer_dimensions


OOLD_META_SCHEMA = "https://oo-ld.org/latest/meta/oold-meta-schema.json"
UUID_PREFIX = "urn:uuid:"

_SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:[-+].*)?$")
_SIZED_TYPE = re.compile(r"^([a-z]+?)(\d*)$")


# ---------------------------------------------------------------------
# DLite metadata -> OO-LD schema
# ---------------------------------------------------------------------
def _item_schema(prop):
    """Return JSON Schema for a single item of DLite property `prop`."""
    typename = prop.type
    match = _SIZED_TYPE.match(typename)
    base, size = (match.group(1), match.group(2)) if match else (typename, "")

    if base == "bool":
        return {"type": "boolean"}
    if base in ("int", "uint"):
        nbits = int(size) if size else 64
        if base == "int":
            lo, hi = -(2 ** (nbits - 1)), 2 ** (nbits - 1) - 1
        else:
            lo, hi = 0, 2**nbits - 1
        return {"type": "integer", "minimum": lo, "maximum": hi}
    if base == "float":
        return {"type": "number"}
    if base == "string":
        schema = {"type": "string"}
        if size:
            schema["maxLength"] = int(size)
        return schema
    if base == "blob":
        # DLite serialises blobs as hexadecimal strings
        schema = {"type": "string", "contentEncoding": "base16"}
        if size:
            schema["minLength"] = schema["maxLength"] = 2 * int(size)
        return schema
    if base == "ref":
        schema = {"type": "string", "format": "iri-reference"}
        if prop.ref:
            schema["x-oold-range"] = prop.ref
        return schema
    if base == "relation":
        return {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 3,
            "maxItems": 4,
        }
    # dimension, property and other compound types
    return {"type": "object"}


def _property_schema(prop):
    """Return JSON Schema for DLite property `prop`."""
    schema = _item_schema(prop)
    if prop.ndims and schema["type"] == "string" and "maxLength" not in schema:
        # Unset items of string and ref arrays are serialised as null
        schema["type"] = ["string", "null"]
    for _ in range(prop.ndims):
        schema = {"type": "array", "items": schema}
    if prop.description:
        schema["description"] = prop.description
    schema["x-dlite-type"] = prop.type
    if prop.ndims:
        schema["x-dlite-shape"] = prop.shape.tolist()
    if prop.unit:
        schema["x-dlite-unit"] = prop.unit
    return schema


def _keywords(names):
    """Return the keys used for "@id" and "@type" in documents with the
    given property names.  The aliases "id" and "type" are only used if
    they don't collide with a property name."""
    id_key = "@id" if "id" in names else "id"
    type_key = "@type" if "type" in names else "type"
    return id_key, type_key


def meta_to_oold(meta):
    """Return an OO-LD schema (as a dict) for DLite metadata `meta`."""
    if not meta.is_meta:
        raise dlite.DLiteTypeError(f"not metadata: {meta.uri or meta.uuid}")
    props = meta.properties["properties"]
    names = [p.name for p in props]
    id_key, type_key = _keywords(names)

    context = {"@version": 1.1}
    if id_key == "id":
        context["id"] = "@id"
    if type_key == "type":
        context["type"] = "@type"
    properties = {}
    if id_key == "id":
        properties["id"] = {
            "type": "string",
            "format": "iri",
            "description": "IRI of the instance.",
        }
    if type_key == "type":
        properties["type"] = {
            "type": "string",
            "format": "iri",
            "description": "IRI of the type (metadata) of the instance.",
        }
    for prop in props:
        term = {"@id": f"{meta.uri}#{prop.name}"}
        if prop.type == "ref":
            term["@type"] = "@id"
        if prop.ndims:
            term["@container"] = "@list"
        context[prop.name] = term["@id"] if len(term) == 1 else term
        properties[prop.name] = _property_schema(prop)

    schema = {
        "$schema": OOLD_META_SCHEMA,
        "$id": meta.uri,
        "x-oold-uuid": meta.uuid,
    }
    if meta.version and _SEMVER.match(meta.version):
        schema["x-oold-version"] = meta.version
    schema["x-oold-instance-rdf-type"] = [meta.uri]
    schema["@context"] = context
    schema["title"] = meta.name
    if meta.description:
        schema["description"] = meta.description
    schema["type"] = "object"
    schema["properties"] = properties
    schema["x-dlite-dimensions"] = {
        dim.name: dim.description for dim in meta.properties["dimensions"]
    }
    return schema


# ---------------------------------------------------------------------
# OO-LD schema -> DLite metadata
# ---------------------------------------------------------------------
def _context_dict(context):
    """Return the inline term definitions of JSON-LD context `context`
    as a single dict.  Remote contexts (strings) are ignored."""
    if isinstance(context, dict):
        return context
    if isinstance(context, list):
        d = {}
        for c in context:
            if isinstance(c, dict):
                d.update(c)
        return d
    return {}


def _keyword_aliases(context):
    """Return the keys used for "@id" and "@type" in `context`."""
    ctx = _context_dict(context)
    id_key = next((k for k, v in ctx.items() if v == "@id"), "@id")
    type_key = next((k for k, v in ctx.items() if v == "@type"), "@type")
    return id_key, type_key


def _infer_type(name, schema):
    """Infer DLite type, ref and number of dimensions from JSON Schema
    `schema` of property `name`.  Returns `(type, ref, ndims)`."""
    ndims = 0
    while schema.get("type") == "array" and "x-dlite-type" not in schema:
        schema = schema.get("items", {})
        ndims += 1
        if not isinstance(schema, dict):
            raise dlite.DLiteUnsupportedError(
                f"OO-LD property '{name}': tuple validation is not supported"
            )

    jstype = schema.get("type")
    if isinstance(jstype, list):  # e.g. ["string", "null"]
        types = [t for t in jstype if t != "null"]
        jstype = types[0] if len(types) == 1 else None

    if jstype == "boolean":
        return "bool", None, ndims
    if jstype == "integer":
        return "int64", None, ndims
    if jstype == "number":
        return "float64", None, ndims
    if jstype == "string":
        # This includes references to instances of other schemas
        # (`x-oold-range`).  They are represented as IRI strings, since
        # the referred schema is not necessarily available as DLite
        # metadata.
        return "string", None, ndims
    raise dlite.DLiteUnsupportedError(
        f"OO-LD property '{name}': cannot map JSON Schema type "
        f"{schema.get('type', schema.get('$ref'))!r} to a DLite type.  "
        "Nested objects, `$ref` and `allOf` are not supported."
    )


def oold_to_meta(schema, base_iri=None):
    """Return DLite metadata created from OO-LD schema `schema` (a dict).

    Arguments:
        schema: OO-LD schema.
        base_iri: Base IRI used to resolve a relative `$id`.
    """
    if "allOf" in schema or "$ref" in schema:
        raise dlite.DLiteUnsupportedError(
            "OO-LD schema inheritance (`allOf`/`$ref`) is not supported: "
            f"{schema.get('$id')}"
        )
    uri = _resolve(schema["$id"], base_iri)
    id_key, type_key = _keyword_aliases(schema.get("@context", {}))

    dimensions = dict(schema.get("x-dlite-dimensions", {}))
    properties = {}
    for name, ps in schema.get("properties", {}).items():
        if name in (id_key, type_key, "@id", "@type", "@context", "$schema"):
            continue
        prop = {}
        if "x-dlite-type" in ps:
            prop["type"] = ps["x-dlite-type"]
            item = ps
            for _ in ps.get("x-dlite-shape", []):
                item = item.get("items", {})
            if prop["type"] == "ref" and "x-oold-range" in item:
                prop["$ref"] = _resolve(item["x-oold-range"], base_iri)
            shape = ps.get("x-dlite-shape")
        else:
            dtype, ref, ndims = _infer_type(name, ps)
            prop["type"] = dtype
            if ref:
                prop["$ref"] = ref
            shape = []
            for i in range(ndims):
                dim = f"n_{name}" if i == 0 else f"n_{name}_{i}"
                dimensions.setdefault(
                    dim, f"Length of axis {i} of property '{name}'."
                )
                shape.append(dim)
        if shape:
            prop["shape"] = shape
        if "x-dlite-unit" in ps:
            prop["unit"] = ps["x-dlite-unit"]
        if "description" in ps:
            prop["description"] = ps["description"]
        properties[name] = prop

    d = {
        "uri": uri,
        "description": schema.get("description", schema.get("title", "")),
        "dimensions": dimensions,
        "properties": properties,
    }
    return dlite.Instance.from_dict(d, check_storages=False)


# ---------------------------------------------------------------------
# DLite instance <-> OO-LD instance
# ---------------------------------------------------------------------
def _instance_iri(inst):
    """Return IRI of DLite instance `inst`."""
    return inst.uri if inst.uri else f"{UUID_PREFIX}{inst.uuid}"


def _map_nested(value, fun):
    """Apply `fun` to all non-list items of (nested) list `value`."""
    if isinstance(value, list):
        return [_map_nested(v, fun) for v in value]
    return fun(value)


def _ref_to_iri(value):
    """Convert DLite reference (uuid or uri) to an IRI."""
    if not value:
        return None
    if _is_uuid(value):
        try:
            with dlite.HideDLiteWarnings():
                ref = dlite.get_instance(value, check_storages=False)
        except dlite.DLiteError:
            ref = None
        return _instance_iri(ref) if ref else f"{UUID_PREFIX}{value}"
    return value


def _iri_to_ref(value):
    """Convert IRI to a DLite reference (uuid or uri)."""
    if isinstance(value, dict):  # JSON-LD node reference {"id": ...}
        value = value.get("id", value.get("@id"))
    if isinstance(value, str) and value.startswith(UUID_PREFIX):
        return value[len(UUID_PREFIX):]
    return value


def _is_uuid(value):
    try:
        _uuid.UUID(value)
    except (ValueError, TypeError, AttributeError):
        return False
    return True


def instance_to_oold(inst, inline_context=False):
    """Return an OO-LD instance (as a dict) for DLite data instance `inst`.

    Arguments:
        inst: DLite data instance.
        inline_context: Whether to include the JSON-LD context of the
            schema in the instance.  By default, `@context` refers to
            the schema IRI.
    """
    if inst.is_meta:
        raise dlite.DLiteTypeError(f"not a data instance: {inst.uri}")
    meta = inst.meta
    names = [p.name for p in meta.properties["properties"]]
    id_key, type_key = _keywords(names)

    doc = {
        "@context": (
            meta_to_oold(meta)["@context"] if inline_context else meta.uri
        ),
        "$schema": meta.uri,
        id_key: _instance_iri(inst),
        # Materialise the rdf:type given by `x-oold-instance-rdf-type`
        type_key: meta.uri,
    }
    values = json.loads(inst.asjson(single=True))["properties"]
    for prop in meta.properties["properties"]:
        value = values.get(prop.name)
        if prop.type == "ref":
            value = _map_nested(value, _ref_to_iri)
        elif prop.type.startswith("float"):
            # Keep floats as floats (DLite writes 1.0 as 1), such that
            # JSON-LD maps them to xsd:double instead of xsd:integer
            value = _map_nested(value, float)
        if value is not None:  # unset strings and references are omitted
            doc[prop.name] = value

    # Only store dimensions if they cannot be inferred from the values
    try:
        inferred = infer_dimensions(meta, values)
    except Exception:  # pylint: disable=broad-except
        # infer_dimensions() raises different exceptions when the
        # dimensions cannot be inferred, e.g. for empty arrays
        inferred = None
    if inferred != inst.dimensions:
        doc["x-dlite-dimensions"] = inst.dimensions
    return doc


def oold_to_instance(doc, base_iri=None):
    """Return a DLite instance created from OO-LD instance `doc` (a dict).

    The metadata is looked up from the `$schema` (or `@context`) IRI of
    `doc`.  It must be available to DLite, e.g. by having been loaded
    from an OO-LD schema.
    """
    schema_iri = doc.get("$schema")
    if not schema_iri and isinstance(doc.get("@context"), str):
        schema_iri = doc["@context"]
    if not schema_iri:
        raise dlite.DLiteValueError(
            "OO-LD instance must refer to its schema via `$schema` or "
            "`@context`"
        )
    meta = dlite.get_instance(_resolve(schema_iri, base_iri))
    props = meta.properties["properties"]
    id_key, _ = _keywords([p.name for p in props])
    if id_key not in doc:
        # Instance created by another tool; look up the "@id" alias
        id_key, _ = _keyword_aliases(doc.get("@context", {}))

    values = {}
    for prop in props:
        if prop.name not in doc:
            continue
        value = doc[prop.name]
        if prop.type == "ref":
            value = _map_nested(value, _iri_to_ref)
        values[prop.name] = value

    if "x-dlite-dimensions" in doc:
        dimensions = doc["x-dlite-dimensions"]
    else:
        dimensions = infer_dimensions(meta, values)

    d = {"meta": meta.uri, "dimensions": dimensions, "properties": values}
    iri = doc.get(id_key)
    if not iri:
        d["uuid"] = str(_uuid.uuid4())
    elif iri.startswith(UUID_PREFIX):
        d["uuid"] = iri[len(UUID_PREFIX):]
    else:
        d["uri"] = iri
    return dlite.Instance.from_dict(d, check_storages=False)


# ---------------------------------------------------------------------
# Help functions
# ---------------------------------------------------------------------
def is_schema(doc):
    """Return true if `doc` is an OO-LD schema (as opposed to an instance).
    """
    return (
        isinstance(doc, dict)
        and "$id" in doc
        and ("properties" in doc or doc.get("$schema") == OOLD_META_SCHEMA)
    )


def to_oold(inst, inline_context=False):
    """Return OO-LD representation of DLite instance or metadata `inst`."""
    if inst.is_meta:
        return meta_to_oold(inst)
    return instance_to_oold(inst, inline_context=inline_context)


def from_oold(doc, base_iri=None):
    """Return DLite instance or metadata from OO-LD document `doc`."""
    if is_schema(doc):
        return oold_to_meta(doc, base_iri=base_iri)
    return oold_to_instance(doc, base_iri=base_iri)


def _resolve(iri, base_iri):
    """Resolve `iri` against `base_iri` if it is relative."""
    if base_iri and not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", iri):
        return urljoin(base_iri, iri)
    return iri


def _doc_iri(doc, base_iri=None):
    """Return the IRI identifying OO-LD document `doc`."""
    if is_schema(doc):
        return _resolve(doc["$id"], base_iri)
    ctx_id, _ = _keyword_aliases(doc.get("@context", {}))
    for key in ("id", "@id", ctx_id):
        if isinstance(doc.get(key), str):
            return doc[key]
    return None


def _doc_uuid(doc, base_iri=None):
    """Return the DLite UUID of OO-LD document `doc`, or None.

    For schemas, this is the UUID DLite derives from the schema IRI.  It
    may differ from `x-oold-uuid` for schemas not created by DLite.
    """
    iri = _doc_iri(doc, base_iri)
    if not iri:
        return None
    if iri.startswith(UUID_PREFIX):
        return iri[len(UUID_PREFIX):]
    return dlite.get_uuid(iri)


def _doc_metaid(doc, base_iri=None):
    """Return the IRI of the metadata of OO-LD document `doc`."""
    if is_schema(doc):
        return dlite.ENTITY_SCHEMA
    return _resolve(doc.get("$schema", ""), base_iri)


def _loads(buffer, fmt):
    """Parse OO-LD document(s) from string or bytes."""
    if isinstance(buffer, (bytes, bytearray)):
        buffer = bytes(buffer).decode()
    if fmt == "yaml":
        import yaml as pyyaml

        return pyyaml.safe_load(buffer)
    return json.loads(buffer)


def _dumps(data, fmt, indent=2):
    """Serialise OO-LD document(s) to a string."""
    if fmt == "yaml":
        import yaml as pyyaml

        return pyyaml.safe_dump(
            data, default_flow_style=False, sort_keys=False,
            allow_unicode=True,
        )
    return json.dumps(data, indent=indent, ensure_ascii=False) + "\n"


def _format_from_location(location):
    """Return "yaml" or "json" depending on the file extension."""
    suffix = Path(location).suffix.lower()
    return "yaml" if suffix in (".yaml", ".yml") else "json"


# ---------------------------------------------------------------------
# Storage plugin
# ---------------------------------------------------------------------
class oold(dlite.DLiteStorageBase):
    """DLite storage plugin for OO-LD (Object-Oriented Linked Data).

    DLite metadata are stored as OO-LD schemas and DLite data instances
    as OO-LD instances.  A file may contain a single OO-LD document or a
    JSON array of documents.
    """

    def open(self, location: str, options=None):
        """Opens `location`.

        Arguments:
            location: Path to OO-LD file (JSON or YAML).
            options: Supported options:
            - `mode`: Mode for opening.  Valid values are:
                - `a`: Open for writing, add to existing `location` (default).
                - `r`: Open existing `location` for reading.
                - `w`: Open for writing. If `location` exists, it is truncated.
            - `format`: File format, "json" or "yaml".  The default is
              inferred from the file extension (json if unknown).
            - `inline-context`: Whether to embed the JSON-LD context of
              the schema in OO-LD instances, instead of referring to the
              schema IRI (default: false).
            - `base-iri`: Base IRI used to resolve relative schema IRIs.
              The default is the directory of `location`.
            - `indent`: Indentation of JSON output (default: 2).
        """
        self.options = Options(
            options, defaults="mode=a;inline-context=false;indent=2"
        )
        mode = self.options.mode
        self.writable = "w" in mode or "a" in mode
        self.generic = True
        self.location = location
        self.format = self.options.get("format") or _format_from_location(
            location
        )
        self.base_iri = self.options.get("base-iri") or (
            Path(location).resolve().parent.as_uri() + "/"
        )
        self.flushed = True  # whether buffered data has been written to file
        self.docs = []
        if ("r" in mode or "a" in mode) and Path(location).exists():
            data = _loads(Path(location).read_text(), self.format)
            if isinstance(data, dict) and "@graph" in data:
                data = data["@graph"]
            if isinstance(data, dict):
                self.docs = [data]
            elif data:
                self.docs = list(data)
        elif "r" in mode:
            raise dlite.DLiteStorageOpenError(f"no such file: {location}")

    def flush(self):
        """Flush cached data to storage."""
        if self.writable and not self.flushed:
            data = self.docs[0] if len(self.docs) == 1 else self.docs
            Path(self.location).write_text(
                _dumps(data, self.format, int(self.options.indent))
            )
            self.flushed = True

    def _find(self, id):
        """Return index of document with given `id`, or -1 if not found."""
        if id is None:
            if len(self.docs) == 1:
                return 0
            raise dlite.DLiteLookupError(
                "`id` must be given when loading from an OO-LD storage "
                f"with {len(self.docs)} documents: {self.location}"
            )
        uuid = id[len(UUID_PREFIX):] if id.startswith(UUID_PREFIX) else (
            dlite.get_uuid(id)
        )
        for i, doc in enumerate(self.docs):
            if (
                id == _doc_iri(doc, self.base_iri)
                or uuid == _doc_uuid(doc, self.base_iri)
                or (is_schema(doc) and id == doc.get("x-oold-uuid"))
            ):
                return i
        return -1

    def load(self, id):
        """Loads `id` from current storage and return it as a new instance."""
        i = self._find(id)
        if i < 0:
            raise dlite.DLiteLookupError(
                f"no OO-LD document with id '{id}' in {self.location}"
            )
        doc = self.docs[i]
        if not is_schema(doc):
            # Make sure that the schema is available if it is stored in
            # the same storage
            metaid = _doc_metaid(doc, self.base_iri)
            j = self._find(metaid)
            if j >= 0 and not dlite.has_instance(metaid, False):
                from_oold(self.docs[j], base_iri=self.base_iri)
        return from_oold(doc, base_iri=self.base_iri)

    def save(self, inst: dlite.Instance):
        """Stores `inst` in current storage.

        Arguments:
            inst: A DLite instance or metadata to store in the storage.
        """
        doc = to_oold(
            inst, inline_context=dlite.asbool(self.options["inline-context"])
        )
        i = self._find(inst.uuid)
        if i >= 0:
            self.docs[i] = doc
        else:
            self.docs.append(doc)
        self.flushed = False

    def delete(self, id):
        """Delete instance with given `id` from storage."""
        i = self._find(id)
        if i < 0:
            raise dlite.DLiteLookupError(
                f"no OO-LD document with id '{id}' in {self.location}"
            )
        del self.docs[i]
        self.flushed = False

    def query(self, pattern=None):
        """Generator method that iterates over all UUIDs in the storage
        whose metadata URI matches glob pattern `pattern`.

        Arguments:
            pattern: A glob pattern to filter the yielded UUIDs.

        Yields:
            UUIDs of the instances in the storage.
        """
        for doc in self.docs:
            metaid = _doc_metaid(doc, self.base_iri)
            if pattern and not fnmatch.fnmatchcase(metaid, pattern):
                continue
            uuid = _doc_uuid(doc, self.base_iri)
            if uuid:
                yield uuid

    @classmethod
    def from_bytes(cls, buffer, id=None, options=None):
        """Load instance from OO-LD document in `buffer`.

        Arguments:
            buffer: Bytes or bytearray object to load the instance from.
            id: Unused.
            options: Supported options:
            - `format`: Format of `buffer`, "json" (default) or "yaml".
            - `base-iri`: Base IRI used to resolve relative schema IRIs.

        Returns:
            New instance.
        """
        opts = Options(options, defaults="format=json")
        doc = _loads(buffer, opts.format)
        return from_oold(doc, base_iri=opts.get("base-iri"))

    @classmethod
    def to_bytes(cls, inst, options=None):
        """Save instance `inst` to a bytes object as an OO-LD document.

        Arguments:
            inst: Instance or metadata to save.
            options: Supported options:
            - `format`: Output format, "json" (default) or "yaml".
            - `inline-context`: Whether to embed the JSON-LD context of
              the schema in OO-LD instances (default: false).
            - `indent`: Indentation of JSON output (default: 2).

        Returns:
            The bytes object that the instance is saved to.
        """
        opts = Options(
            options, defaults="format=json;inline-context=false;indent=2"
        )
        doc = to_oold(
            inst, inline_context=dlite.asbool(opts["inline-context"])
        )
        return _dumps(doc, opts.format, int(opts.indent)).encode()
