"""Local Sphinx extension for the DLite documentation.

Directives:

``wheels-table``
    Table of the provided binary wheels and the Python versions they are
    tested with.  It is generated from `.github/platforms.txt`, which is the
    single source of truth for the supported platforms.

``behavior-table``
    Table of the behavior changes, generated from the behavior table in
    `src/dlite-behavior.c`.

``fortran-module``
    Reference documentation for a Fortran module, generated from its
    FORD-style documentation comments (see fortran_doc.py).

It also works around a limitation in Hawkmoth, see `patch_hawkmoth()`.
"""

import importlib.util
import re
from pathlib import Path

from clang.cindex import CursorKind, TokenKind
from docutils import nodes
from docutils.parsers.rst import Directive, directives
from docutils.statemachine import StringList
from sphinx.util.docutils import SphinxDirective

import fortran_doc

ROOTDIR = Path(__file__).resolve().parents[2]
PLATFORMS_TXT = ROOTDIR / ".github" / "platforms.txt"
PLATFORMS_PY = ROOTDIR / ".github" / "scripts" / "platforms.py"
BEHAVIOR_C = ROOTDIR / "src" / "dlite-behavior.c"

# Human readable names of the SYSTEM and ARCH columns
SYSTEM_NAMES = {
    "manylinux": "Linux (manylinux{type})",
    "musllinux": "Linux (musllinux{type})",
    "win": "Windows",
    "macosx": "macOS",
}
ARCH_NAMES = {"amd64": "x86_64"}


def load_platforms_module():
    """Import .github/scripts/platforms.py, which parses platforms.txt."""
    spec = importlib.util.spec_from_file_location("platforms", PLATFORMS_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def format_versions(minors):
    """Return a compact string of Python versions, like "3.11–3.15"."""
    minors = sorted(int(v) for v in minors.split(","))
    if len(minors) > 2 and minors == list(range(minors[0], minors[-1] + 1)):
        return f"3.{minors[0]}–3.{minors[-1]}"
    return ", ".join(f"3.{v}" for v in minors)


def wheel_rows():
    """Return a list of (platform, arch, Python versions) for the wheels."""
    platforms = load_platforms_module()
    rows = []
    for row in platforms.read_table(PLATFORMS_TXT):
        if row["use"] != "wheel":
            continue
        name = SYSTEM_NAMES.get(row["system"], row["system"])
        name = name.format(type=row["type"] or "")
        if row["macos"]:
            name += f" {row['macos']}+"
        arch = ARCH_NAMES.get(row["arch"], row["arch"])
        rows.append((name, arch, format_versions(row["py_release"])))
    return rows


def make_table(header, rows):
    """Return a docutils table node."""
    table = nodes.table()
    tgroup = nodes.tgroup(cols=len(header))
    table += tgroup
    for _ in header:
        tgroup += nodes.colspec(colwidth=1)

    def make_row(values):
        row = nodes.row()
        for value in values:
            entry = nodes.entry()
            entry += nodes.paragraph(text=value)
            row += entry
        return row

    thead = nodes.thead()
    thead += make_row(header)
    tgroup += thead
    tbody = nodes.tbody()
    for values in rows:
        tbody += make_row(values)
    tgroup += tbody
    return table


class WheelsTable(Directive):
    """Directive for the table of provided wheels."""

    def run(self):
        env = self.state.document.settings.env
        env.note_dependency(str(PLATFORMS_TXT))
        return [
            make_table(
                ("Platform", "Architecture", "Tested Python versions"),
                wheel_rows(),
            )
        ]


def behavior_rows():
    """Return a list of (name, added, default, removed, description) for
    the behavior changes in the behavior table in src/dlite-behavior.c."""
    text = BEHAVIOR_C.read_text(encoding="utf-8")
    match = re.search(r"behavior_table\[\]\s*=\s*\{(.*?)\n\};", text, re.DOTALL)
    if not match:
        raise RuntimeError(f"cannot find behavior_table in {BEHAVIOR_C}")
    table = re.sub(r"/\*.*?\*/", "", match.group(1), flags=re.DOTALL)
    rows = []
    for entry in re.findall(r"\{(.*?)\}", table, re.DOTALL):
        # Each field is a sequence of adjacent C string literals
        fields = [
            "".join(re.findall(r'"((?:[^"\\]|\\.)*)"', field))
            for field in re.findall(r'((?:\s*"(?:[^"\\]|\\.)*")+)', entry)
        ]
        if len(fields) != 5:  # the NULL sentinel
            continue
        name, added, new, removed, descr = (
            f.replace('\\"', '"') for f in fields
        )
        # A behavior whose new version is not later than the version it
        # was added in, is enabled by default from the start
        if _version_tuple(new) <= _version_tuple(added):
            new = added
        rows.append((name, added, new, removed, descr))
    return rows


def _version_tuple(version):
    """Return a tuple of integers for comparing version numbers."""
    return tuple(int(v) for v in re.findall(r"\d+", version))


class BehaviorTable(Directive):
    """Directive for the table of behavior changes."""

    def run(self):
        env = self.state.document.settings.env
        env.note_dependency(str(BEHAVIOR_C))
        return [
            make_table(
                ("Name", "Added", "Default from", "Removed", "Description"),
                behavior_rows(),
            )
        ]


class FortranModule(SphinxDirective):
    """Directive that documents a Fortran module.

    The argument is the path to the module source file, relative to the
    root of the repository.  See fortran_doc.py.
    """

    required_arguments = 1
    option_spec = {
        "passed": directives.unchanged,
        "note-get-set": directives.unchanged,
    }

    def run(self):
        path = ROOTDIR / self.arguments[0]
        self.env.note_dependency(str(path))
        module = fortran_doc.parse(path.read_text(encoding="utf-8"))
        passed = {
            k: v for k, v in (
                item.split("=") for item in
                self.options.get("passed", "").split()
            )
        }
        result = self.parse_markdown(module.doc)

        # Derived types
        types = self.section("Derived types", "fortran-derived-types")
        for dtype in module.types:
            if not dtype.public:
                continue
            sec = self.section(f"type({dtype.name})", dtype.name)
            sec += self.parse_markdown(dtype.doc)
            if dtype.name in module.interfaces:
                for name in module.interfaces[dtype.name]:
                    sec += self.procedure(module, name, call=dtype.name)
            public_components = [
                c for c in dtype.components if "private" not in c[0].lower()
                and not c[0].lower().startswith("type(c_ptr)")
            ]
            if public_components:
                code = "\n".join(
                    f"{decl}  ! {comment}" if comment else decl
                    for decl, comment in public_components
                )
                sec += self.parse_markdown(
                    f"Components:\n\n```fortran\n{code}\n```"
                )
            obj = passed.get(dtype.name, "obj")
            for binding in dtype.bindings:
                if binding.private:
                    continue
                for name in binding.procedures:
                    # Generic bindings refer to other bindings
                    target = next(
                        (b for b in dtype.bindings if b.name == name), None
                    )
                    proc_name = target.procedures[0] if target else name
                    sec += self.procedure(
                        module, proc_name, call=binding.name, passed=obj
                    )
            if self.options.get("note-get-set") and any(
                b.name == "get" for b in dtype.bindings
            ):
                sec += self.parse_markdown(self.options["note-get-set"])
            types += sec
        result.append(types)

        # Procedures
        procs = self.section("Procedures", "fortran-procedures")
        for name in sorted(module.public):
            if name in module.interfaces:
                doc = module.interface_docs.get(name, "")
                if doc:
                    procs += self.parse_markdown(f"**{name}**: {doc}")
                for specific in module.interfaces[name]:
                    procs += self.procedure(module, specific, call=name)
            elif name.lower() in module.procedures:
                procs += self.procedure(module, name)
        result.append(procs)

        # Constants
        if module.constants:
            consts = self.section("Error codes", "fortran-error-codes")
            consts += self.parse_markdown(
                "Integer constants for the DLite error codes, which are "
                "returned in the `stat` argument.\n\n```fortran\n"
                + "\n".join(module.constants)
                + "\n```"
            )
            result.append(consts)
        return result

    def section(self, title, name):
        """Return a new section node."""
        section = nodes.section(ids=[nodes.make_id(name)], names=[name])
        section += nodes.title(text=title)
        self.state.document.note_implicit_target(section)
        return section

    def parse_markdown(self, text):
        """Parse markdown `text` and return a list of nodes."""
        container = nodes.container()
        self.state.nested_parse(
            StringList(text.splitlines(), source=self.arguments[0]),
            self.content_offset,
            container,
        )
        return container.children

    def procedure(self, module, name, call=None, passed=None):
        """Return nodes documenting procedure `name`."""
        proc = module.procedures.get(name.lower())
        if proc is None:
            return []
        sig = fortran_doc.signature(proc, name=call, passed=passed)
        decls = proc.decls[1:] if passed else proc.decls
        code = "\n".join([sig] + [f"  {d}" for d in decls])
        container = nodes.container(classes=["fortran-procedure"])
        container += self.parse_markdown(
            f"```fortran\n{code}\n```\n\n{proc.doc}"
        )
        return [container]


class _NonDocComment:
    """A token that looks like an empty (non-documentation) comment."""

    kind = TokenKind.COMMENT
    spelling = "/**/"


class _TranslationUnitProxy:
    """Proxy for a libclang translation unit that inserts an empty comment
    before each #include directive."""

    def __init__(self, tu):
        self._tu = tu

    def __getattr__(self, name):
        return getattr(self._tu, name)

    def get_tokens(self, **kwargs):
        for token in self._tu.get_tokens(**kwargs):
            if token.kind != TokenKind.COMMENT:
                cursor = token.cursor
                if cursor and cursor.kind == CursorKind.INCLUSION_DIRECTIVE:
                    yield _NonDocComment()
            yield token


def patch_hawkmoth():
    """Keep documentation comments that are followed by an #include.

    Hawkmoth attaches a documentation comment to the next token.  If that is
    an #include directive, the comment is dropped with a warning.  The DLite
    headers often start with a file comment followed by #include
    directives.  Inserting an empty comment `/**/` before each #include
    makes Hawkmoth treat such comments as top-level comments, which is the
    workaround that Hawkmoth recommends.  This does it without having to
    change the headers.
    """
    from hawkmoth import parser

    if getattr(parser._comment_extract, "_dlite_patched", False):
        return
    comment_extract = parser._comment_extract

    def _comment_extract(tu):
        return comment_extract(_TranslationUnitProxy(tu))

    _comment_extract._dlite_patched = True
    parser._comment_extract = _comment_extract


def setup(app):
    patch_hawkmoth()
    app.add_directive("wheels-table", WheelsTable)
    app.add_directive("behavior-table", BehaviorTable)
    app.add_directive("fortran-module", FortranModule)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
