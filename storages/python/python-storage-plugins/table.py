"""DLite storage plugin for tables, like CSV and Excel files.

Each table (e.g. a CSV file or a sheet in an Excel workbook) is
represented by a DLite instance with one dimension, `nrows`, and one
property per column.  The metadata is inferred from the table, unless
explicitly given with the `meta` option.

A list of tables is represented by an instance of
http://onto-ns.com/meta/0.1/Tables, which holds references to the table
instances.

This plugin uses tablestack (https://github.com/MaterialsCommons/tablestack)
for reading and writing.  Reading Excel files requires openpyxl.
"""

from __future__ import annotations

import hashlib
import math
import re
import warnings
from datetime import date, datetime, time
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

import dlite
from dlite.options import Options

try:
    import tablestack
    from tablestack.registry import get_reader, supports_multi_sheet
except ImportError:  # pragma: no cover
    tablestack = None

if TYPE_CHECKING:  # pragma: no cover
    from typing import Any, Generator, Optional


#: URI of the metadata describing a list of tables
TABLES_URI = "http://onto-ns.com/meta/0.1/Tables"


class table(dlite.DLiteStorageBase):
    """DLite storage plugin for tables, like CSV and Excel files."""

    def open(self, location: str, options: "Optional[str]" = None) -> None:
        """Opens `location`.

        Arguments:
            location: Path to a file.  The format is inferred from the
                extension, unless given with the `format` option.
                Supported formats are CSV (read/write), Excel (.xlsx and
                .xlsm, read/write), JSON (write only) and Markdown (write
                only).
                When writing multiple tables to CSV, a directory named
                after the stem of `location` is created, with one CSV file
                per table.
            options: Supported options:
            - `mode`: Mode for opening.  Valid values are:
                - `a`: Append to existing `location` (default).  Tables
                  in `location` are read if it exists and the format is
                  readable.
                - `r`: Open existing `location` for reading.
                - `w`: Open for writing.  If `location` exists, it is
                  truncated.
            - `format`: Explicit format, e.g. "csv" or "xlsx".  The
              default is inferred from the extension of `location`.
            - `meta`: URI of metadata describing the loaded tables.  The
              columns are mapped to the properties by name.  If the
              metadata cannot be found and `infer` is true, inferred
              metadata is created with this URI.
            - `infer`: Whether to infer metadata if it cannot be found.
              Defaults to true.
            - `id`: Explicit id of the instance returned by load() if
              no id is given.
            - `table`: Name of the table (e.g. Excel sheet) to load if no
              id is given.  Defaults to the first table.
            - `tables`: Whether load() without an id should return an
              instance of http://onto-ns.com/meta/0.1/Tables referring to
              all tables.  Defaults to false.
            - `infer_types`: Whether to infer the types of the cells.
              Otherwise all values are read as strings.  Defaults to true.
            - `delimiter`: CSV delimiter.  The default is to detect it.
            - `encoding`: Encoding of CSV files.  Defaults to "utf-8".
            - `cellrange`: Only read the cells within this range in Excel
              notation, e.g. "B2:D10".  The first row of the range is used
              as headers.

        The id of a table instance is the name of the table, which is the
        file stem for CSV files and the sheet name for Excel files.
        """
        if tablestack is None:
            raise dlite.DLiteError(
                "the table storage plugin requires tablestack: "
                "pip install tablestack"
            )
        self.options = Options(options, defaults="mode=a")
        mode = self.options.mode
        if mode not in ("r", "w", "a"):
            raise dlite.DLiteError(f"invalid mode for table storage: {mode!r}")
        self.location = location
        self.format = (
            self.options.get("format")
            or Path(location).suffix.lstrip(".").lower()
            or "csv"
        )
        self.readable = mode in ("r", "a")
        self.writable = mode in ("w", "a")
        self.generic = True
        self.modified = False
        self._hash = None  # hash of the content of `location`

        # Map table names to tablestack tables and to instances,
        # respectively.  The instances are created lazily.
        self._tables: "dict[str, Any]" = {}
        self._instances: "dict[str, dlite.Instance]" = {}

        if mode == "r" or (mode == "a" and _exists(location, self.format)):
            if not _readable_format(self.format):
                if mode == "r":
                    raise dlite.DLiteError(
                        f"table storage cannot read format: {self.format}"
                    )
            else:
                self._read()

    def _read(self) -> None:
        """Read tables from `self.location`."""
        kwargs = {}
        if "infer_types" in self.options:
            kwargs["infer_types"] = dlite.asbool(self.options.infer_types)
        if self.format == "csv":
            for key in ("delimiter", "encoding"):
                if key in self.options:
                    kwargs[key] = self.options[key]
        elif "cellrange" in self.options:
            kwargs["cellrange"] = self.options.cellrange

        tables = tablestack.read(self.location, format=self.format, **kwargs)
        for i, tbl in enumerate(tables):
            name = tbl.name if tbl.name else f"table{i}"
            if name in self._tables:
                raise dlite.DLiteError(
                    f"duplicated table name '{name}' in {self.location}"
                )
            self._tables[name] = tbl

    def flush(self) -> None:
        """Write tables to `self.location` if the storage is modified."""
        if not self.writable or not self.modified:
            return
        tables = list(self._tables.values())
        kwargs = {}
        if self.format == "csv":
            for key in ("delimiter", "encoding"):
                if key in self.options:
                    kwargs[key] = self.options[key]
        path = Path(self.location)
        directory = path.with_suffix("") if path.suffix else None

        if len(tables) == 1 or supports_multi_sheet(self.format):
            data = tables[0] if len(tables) == 1 else tablestack.Tables(tables)
            tablestack.write(data, path, format=self.format, **kwargs)
            # Remove tables from an earlier write to a directory, since
            # they would be confused with the written file when reading.
            # All tables are kept in memory, so nothing is lost.
            if directory and directory.is_dir():
                for p in directory.glob(f"*.{self.format}"):
                    p.unlink()
        else:
            # Write one file per table to a directory named after the
            # stem of `location`
            if directory is None:
                raise dlite.DLiteError(
                    f"cannot write multiple tables to {self.location} in "
                    f"format {self.format}: location has no extension"
                )
            directory.mkdir(parents=True, exist_ok=True)
            for p in directory.glob(f"*.{self.format}"):
                p.unlink()
            for tbl in tables:
                tablestack.write(
                    tbl, directory / f"{tbl.name}.{self.format}",
                    format=self.format, **kwargs
                )
            # A file at `location` would take precedence when reading
            if path.is_file():
                path.unlink()
        self.modified = False

    def load(self, id: "Optional[str]" = None) -> dlite.Instance:
        """Loads `id` from current storage and return it as a new instance.

        Arguments:
            id: Name or UUID of the table to load.  If not given, the
                table given by the `table` option or the first table is
                loaded.  If the `tables` option is true, an instance of
                http://onto-ns.com/meta/0.1/Tables referring to all
                tables is returned instead.

        Returns:
            New instance.
        """
        if not self._tables:
            raise dlite.DLiteError(f"no tables in {self.location}")

        if id:
            name = self._name_from_id(id)
            if name is None:
                raise dlite.DLiteMissingInstanceError(
                    f"no table '{id}' in {self.location}"
                )
            return self._get_instance(name)

        if dlite.asbool(self.options.get("tables", "false")):
            Tables = get_tables_meta()
            insts = [self._get_instance(name) for name in self._tables]
            inst = Tables(
                dimensions={"ntables": len(insts)},
                id=self.options.get("id"),
            )
            inst.tables = insts
            return inst

        if "table" in self.options:
            name = self.options.table
            if name not in self._tables:
                raise dlite.DLiteError(f"no table '{name}' in {self.location}")
        else:
            name = next(iter(self._tables))
        return self._get_instance(name, id=self.options.get("id"))

    def save(self, inst: dlite.Instance) -> None:
        """Stores `inst` in current storage.

        Arguments:
            inst: The instance to store.  It should either be a table,
                i.e. an instance whos properties all have the same
                one-dimensional shape, or an instance of
                http://onto-ns.com/meta/0.1/Tables.
        """
        if inst.meta.uri == TABLES_URI:
            for tbl in inst.tables:
                self._add(tbl)
        else:
            self._add(inst)

    def delete(self, id: str) -> None:
        """Delete table with given `id` from storage.

        Arguments:
            id: Name or UUID of table to delete.
        """
        name = self._name_from_id(id)
        if name is None:
            raise dlite.DLiteError(f"no table '{id}' in {self.location}")
        del self._tables[name]
        self._instances.pop(name, None)
        self.modified = True

    def query(self, pattern: "Optional[str]" = None) -> "Generator[str]":
        """Generator over the UUIDs of all tables in the storage whos
        metadata URI matches glob pattern `pattern`.

        Arguments:
            pattern: A glob pattern to filter the yielded UUIDs.

        Yields:
            UUIDs of the matching tables.
        """
        for name in list(self._tables):
            if pattern:
                inst = self._get_instance(name)
                if dlite.globmatch(pattern, inst.meta.uri):  # 0 on match
                    continue
            yield dlite.get_uuid(name)

    def _name_from_id(self, id: str) -> "Optional[str]":
        """Return the name of the table with given name or UUID, or None
        if there is no such table."""
        if id in self._tables:
            return id
        uuid = dlite.get_uuid(id)
        for name in self._tables:
            if dlite.get_uuid(name) == uuid:
                return name
        return None

    def _get_instance(self, name: str, id: "Optional[str]" = None):
        """Return an instance for the table with the given name.

        By default, the id of the instance is `name`.
        """
        key = id if id else name
        if key not in self._instances:
            self._instances[key] = self._table_to_instance(
                self._tables[name], id=key
            )
        return self._instances[key]

    def _table_to_instance(self, tbl, id: str) -> dlite.Instance:
        """Return a new instance created from tablestack table `tbl`."""
        names = column_names(tbl.headers)
        nrows = len(tbl.rows)
        columns = [[row[i] for row in tbl.rows] for i in range(len(names))]

        meta = None
        metauri = self.options.get("meta")
        if metauri:
            try:
                meta = dlite.get_instance(metauri)
            except dlite.DLiteError:
                if not dlite.asbool(self.options.get("infer", "true")):
                    raise
                dlite.errclr()
        elif not dlite.asbool(self.options.get("infer", "true")):
            raise dlite.DLiteError(
                "table option `meta` must be provided if `infer` is false"
            )

        if meta is None:
            if not metauri:
                metauri = self._generate_metauri(tbl.name)
            meta = infer_meta(tbl.headers, columns, metauri, self.location)

        inst = meta(dimensions={"nrows": nrows}, id=id)
        for prop in meta.properties["properties"]:
            if prop.name not in names:
                raise dlite.DLiteError(
                    f"table '{tbl.name}' in {self.location} has no column "
                    f"matching property '{prop.name}' of {meta.uri}"
                )
            column = columns[names.index(prop.name)]
            inst[prop.name] = convert_column(column, prop.type)
        return inst

    def _generate_metauri(self, name: "Optional[str]") -> str:
        """Return a generated metadata URI for table `name`.

        The URI is based on a hash of the content of `self.location`.  For
        formats with multiple tables, the name of the table is included in
        the hash.
        """
        if self._hash is None:
            path = Path(self.location)
            h = hashlib.sha256()
            if path.is_file():
                h.update(path.read_bytes())
            else:
                for p in sorted(path.with_suffix("").glob(f"*.{self.format}")):
                    h.update(p.read_bytes())
            self._hash = h
        h = self._hash.copy()
        if len(self._tables) > 1 and name:
            h.update(name.encode())
        return (
            "http://onto-ns.com/meta/1.0/"
            f"generated_from_{self.format}_{h.hexdigest()}"
        )

    def _add(self, inst: dlite.Instance) -> None:
        """Add table instance `inst` to the storage."""
        tbl = instance_to_table(inst)
        if tbl.name in self._tables:
            warnings.warn(
                f"replacing table '{tbl.name}' in {self.location}",
                stacklevel=2,
            )
        self._tables[tbl.name] = tbl
        self._instances.pop(tbl.name, None)
        self.modified = True


def _exists(location: str, fmt: str) -> bool:
    """Returns whether `location` exists.  For single-table formats, the
    directory created when writing multiple tables is also considered."""
    path = Path(location)
    if path.exists():
        return True
    directory = path.with_suffix("")
    return path.suffix != "" and directory.is_dir() and any(
        directory.glob(f"*.{fmt}")
    )


def _readable_format(fmt: str) -> bool:
    """Returns whether tablestack can read format `fmt`."""
    try:
        get_reader(fmt)
    except ValueError:
        return False
    return True


def get_tables_meta() -> dlite.Metadata:
    """Returns the http://onto-ns.com/meta/0.1/Tables metadata."""
    try:
        return dlite.get_instance(TABLES_URI)
    except dlite.DLiteError:
        dlite.errclr()
    # Fallback to the entity file next to this plugin, if available
    entityfile = Path(globals().get("__file__", "")).with_name("Tables.json")
    if entityfile.is_file():
        return dlite.Instance.from_location("json", entityfile, id=TABLES_URI)
    raise dlite.DLiteError(f"cannot find metadata: {TABLES_URI}")


def infer_prop_name(header: str) -> str:
    """Return inferred property name from column header.

    The unit (if any) is removed and the remaining name is converted to
    a valid identifier.
    """
    name = (
        str(header)
        .strip(' "')
        .rsplit("(", 1)[0]
        .rsplit("[", 1)[0]
        .strip()
    )
    name = re.sub(r"\W+", "_", name).strip("_")
    if name and name[0].isdigit():
        name = f"_{name}"
    return name


def infer_prop_unit(header: str) -> "Optional[str]":
    """Return inferred property unit from column header, or None if the
    header has no unit.

    The unit is given in square brackets or parentheses at the end of the
    header, e.g. "length [m]" or "length (m)".
    """
    header = str(header).strip(' "')
    match = re.search(r"[\[(]\s*([^\[\]()]*?)\s*[\])]$", header)
    return match.group(1) if match and match.group(1) else None


def column_names(headers: "list[str]") -> "list[str]":
    """Return a list of unique property names inferred from `headers`."""
    names = []
    for i, header in enumerate(headers):
        name = infer_prop_name(header) if header is not None else ""
        if not name:
            name = f"column{i}"
        base, n = name, 2
        while name in names:
            name = f"{base}_{n}"
            n += 1
        names.append(name)
    return names


def infer_type(column: list) -> str:
    """Return DLite type name for a column of values.

    Columns of only integers are `int64`.  Columns of numbers and
    integer columns with missing values are `float64`.  Columns of only
    booleans are `bool`.  All other columns are `string`.
    """
    types = {type(v) for v in column if v is not None}
    has_missing = any(v is None for v in column)
    if not types:
        return "string"
    if types == {bool}:
        return "string" if has_missing else "bool"
    if bool in types:
        return "string"
    if types == {int}:
        return "float64" if has_missing else "int64"
    if types <= {int, float}:
        return "float64"
    return "string"


def convert_column(column: list, dtype: str) -> "Any":
    """Return `column` converted to DLite type `dtype`.

    Missing values (None) are converted to NaN for floating point types
    and to empty strings for strings.
    """
    if dtype.startswith("float"):
        return np.array(
            [np.nan if v is None else float(v) for v in column], dtype=dtype
        )
    if dtype.startswith(("int", "uint", "bool")):
        if any(v is None for v in column):
            raise dlite.DLiteError(
                f"cannot convert column with missing values to {dtype}"
            )
        return np.array(column, dtype=dtype)
    return [_to_string(v) for v in column]


def _to_string(value: "Any") -> str:
    """Return `value` converted to a string."""
    if value is None:
        return ""
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    return str(value)


def infer_meta(
    headers: "list[str]", columns: "list[list]", metauri: str, location: str
) -> dlite.Metadata:
    """Infer DLite metadata from a table.

    Arguments:
        headers: List of column headers.
        columns: List of columns.
        metauri: URI of the metadata to create.
        location: The location of the table, used in the description.

    Returns:
        New metadata.
    """
    if dlite.has_instance(metauri, False):
        return dlite.get_instance(metauri, check_storages=False)

    dims = [dlite.Dimension("nrows", "Number of rows.")]
    props = []
    for header, name, column in zip(headers, column_names(headers), columns):
        props.append(
            dlite.Property(
                name=name,
                type=infer_type(column),
                shape=["nrows"],
                unit=infer_prop_unit(header) if header is not None else None,
                description=None,
            )
        )
    return dlite.Instance.create_metadata(
        metauri, dims, props, f"Inferred metadata for {location}"
    )


def instance_to_table(inst: dlite.Instance):
    """Return instance `inst` as a tablestack Table.

    Raises DLiteError if `inst` is not a table, i.e. if not all its
    properties have the same one-dimensional shape.
    """
    if inst.is_meta or inst.meta.uri == dlite.COLLECTION_ENTITY:
        raise dlite.DLiteError(
            f"cannot write {inst.uri or inst.uuid} as a table: "
            "metadata and collections are not tables"
        )
    props = inst.meta.properties["properties"]
    shapes = {tuple(p.shape) for p in props}
    if len(shapes) != 1 or len(next(iter(shapes))) != 1:
        raise dlite.DLiteError(
            f"cannot write {inst.uri or inst.uuid} as a table: all "
            "properties must have the same one-dimensional shape"
        )

    headers = []
    columns = []
    for prop in props:
        unit = prop.unit
        headers.append(f"{prop.name} [{unit}]" if unit else prop.name)
        value = inst[prop.name]
        values = value.tolist() if hasattr(value, "tolist") else list(value)
        columns.append(
            [
                None if isinstance(v, float) and math.isnan(v) else v
                for v in values
            ]
        )

    if inst.uri:
        name = re.split("[/#]", inst.uri.rstrip("/#"))[-1]
    else:
        name = inst.uuid
    rows = [list(row) for row in zip(*columns)]
    return tablestack.Table(name=name, headers=headers, rows=rows)
