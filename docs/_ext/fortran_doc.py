"""Extract the API documentation from a Fortran module.

This is a small parser for modules documented with FORD-style comments,
where a documentation comment starts with `!>` and continues with `!!`
before the documented entity.  It is used by the `fortran-module`
directive in `dlite_docs.py`.

It understands what the DLite Fortran bindings use: public procedures,
generic interfaces and derived types with type-bound procedures.  It is
not a general Fortran parser.
"""

import re
from dataclasses import dataclass, field

DECL_RE = re.compile(
    r"^(type|class|integer|real|complex|character|logical|procedure)\b.*::",
    re.I,
)
PROC_RE = re.compile(
    r"^(?:(?:pure|elemental|recursive|impure|module)\s+)*"
    r"(function|subroutine)\s+(\w+)\s*\(([^)]*)\)"
    r"(?:\s*result\s*\(\s*(\w+)\s*\))?",
    re.I,
)
TYPE_RE = re.compile(r"^type\s*(?:,\s*([\w\s,]+))?::\s*(\w+)", re.I)
BINDING_RE = re.compile(
    r"^(procedure|generic)\s*(?:,\s*([\w\s,]+))?::\s*(\w+)\s*=>\s*(.+)$",
    re.I,
)
INTERFACE_RE = re.compile(r"^interface\s+(\w+)", re.I)
PUBLIC_RE = re.compile(r"^public\s*::\s*(.+)$", re.I)


@dataclass
class Procedure:
    """A Fortran function or subroutine."""

    kind: str  # "function" or "subroutine"
    name: str
    args: list
    result: str = None
    doc: str = ""
    decls: list = field(default_factory=list)


@dataclass
class Binding:
    """A type-bound procedure."""

    name: str
    procedures: list  # names of the specific procedures
    private: bool = False


@dataclass
class DerivedType:
    """A derived type."""

    name: str
    doc: str = ""
    public: bool = False
    components: list = field(default_factory=list)
    bindings: list = field(default_factory=list)


@dataclass
class Module:
    """A parsed Fortran module."""

    doc: str = ""
    public: set = field(default_factory=set)
    procedures: dict = field(default_factory=dict)
    interfaces: dict = field(default_factory=dict)
    interface_docs: dict = field(default_factory=dict)
    types: list = field(default_factory=list)
    constants: list = field(default_factory=list)


def statements(text):
    """Yield (statement, doc, trailing_comment) for each statement.

    `doc` is the documentation comment (without the comment markers)
    preceding the statement.  Continuation lines are joined.
    """
    doc = []
    in_doc = False
    buf = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("!>"):
            doc = [stripped[2:].strip()]
            in_doc = True
            continue
        if stripped.startswith("!!") and in_doc:
            doc.append(stripped[2:].lstrip() if stripped[2:3] == " "
                       else stripped[2:])
            continue
        if stripped.startswith("!") or not stripped:
            continue
        in_doc = False
        code, _, comment = stripped.partition("!")
        code = code.rstrip()
        if code.startswith("&"):
            code = code[1:].lstrip()
        if code.endswith("&"):
            buf += code[:-1].rstrip() + " "
            continue
        stmt = buf + code
        buf = ""
        trailing = comment[1:].strip() if comment.startswith("<") else ""
        yield stmt, "\n".join(doc).strip(), trailing
        doc = []


def parse(text):
    """Parse the Fortran module in `text` and return a Module."""
    module = Module()
    lines = text.splitlines()
    # The module documentation is the comment block at the top of the file
    head = []
    for line in lines:
        s = line.strip()
        if s.startswith("!>"):
            head = [s[2:].strip()]
        elif s.startswith("!!") and head:
            head.append(s[3:] if s[2:3] == " " else s[2:])
        else:
            break
    module.doc = "\n".join(head).strip()

    current_type = None
    in_contains = False
    current_interface = None
    current_proc = None
    in_decls = False

    for stmt, doc, trailing in statements(text):
        low = stmt.lower()

        if current_type is not None:
            if low.startswith("end type"):
                module.types.append(current_type)
                current_type = None
                continue
            if low == "contains":
                in_contains = True
                continue
            if in_contains:
                m = BINDING_RE.match(stmt)
                if m:
                    attrs = (m.group(2) or "").lower()
                    names = [n.strip() for n in m.group(4).split(",")]
                    current_type.bindings.append(
                        Binding(m.group(3), names, "private" in attrs)
                    )
            elif "::" in stmt and not low.startswith(("private", "sequence")):
                current_type.components.append((stmt, trailing))
            continue

        if current_interface is not None:
            if low.startswith("end interface"):
                current_interface = None
            elif low.startswith("module procedure"):
                names = stmt.split(None, 2)[2]
                module.interfaces[current_interface].extend(
                    n.strip() for n in names.split(",")
                )
            continue

        if current_proc is not None:
            if in_decls:
                if DECL_RE.match(stmt):
                    current_proc.decls.append(stmt)
                    continue
                if low.startswith(("use ", "implicit ")):
                    continue
                in_decls = False
            if re.match(rf"^end\s+(function|subroutine)\s+{current_proc.name}"
                        r"\b", low):
                current_proc = None
            continue

        m = PUBLIC_RE.match(stmt)
        if m:
            module.public.update(n.strip() for n in m.group(1).split(","))
            continue
        m = TYPE_RE.match(stmt)
        if m and not low.startswith("type("):
            attrs = (m.group(1) or "").lower()
            current_type = DerivedType(m.group(2), doc, "public" in attrs)
            in_contains = False
            continue
        m = INTERFACE_RE.match(stmt)
        if m:
            current_interface = m.group(1)
            module.interfaces.setdefault(current_interface, [])
            if doc:
                module.interface_docs[current_interface] = doc
            continue
        if re.match(r"^integer\s*,\s*parameter\s*,\s*public", low):
            module.constants.append(stmt.split("::", 1)[1].strip())
            continue
        m = PROC_RE.match(stmt)
        if m:
            args = [a.strip() for a in m.group(3).split(",") if a.strip()]
            result = m.group(4)
            if m.group(1).lower() == "function" and not result:
                result = m.group(2)
            current_proc = Procedure(
                m.group(1).lower(), m.group(2), args, result, doc
            )
            module.procedures[current_proc.name.lower()] = current_proc
            in_decls = True
            continue

    # Only keep declarations of arguments and the result
    for proc in module.procedures.values():
        names = {a.lower() for a in proc.args}
        if proc.result:
            names.add(proc.result.lower())
        decls = []
        for decl in proc.decls:
            declared = [
                re.split(r"[\s(=]", n.strip(), maxsplit=1)[0].lower()
                for n in split_top_level(decl.split("::", 1)[1])
            ]
            if any(n in names for n in declared):
                decls.append(decl)
        proc.decls = decls
    return module


def split_top_level(s):
    """Split `s` on commas that are not inside parentheses."""
    parts, depth, buf = [], 0, ""
    for c in s:
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        if c == "," and depth == 0:
            parts.append(buf)
            buf = ""
        else:
            buf += c
    parts.append(buf)
    return parts


def signature(proc, name=None, passed=None):
    """Return a call signature for `proc`.

    `name` is the name that the procedure is called with, if it is not the
    name of the procedure itself (like for type-bound procedures and
    generic interfaces).  If `passed` is given, it is the name of the
    object that a type-bound procedure is called on, and the first
    argument is left out.
    """
    args = proc.args[1:] if passed else proc.args
    call = f"{name or proc.name}({', '.join(args)})"
    if passed:
        call = f"{passed}%{call}"
    if proc.kind == "subroutine":
        return f"call {call}"
    return f"{proc.result} = {call}" if proc.result else call
