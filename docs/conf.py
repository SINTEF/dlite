"""Configuration file for the Sphinx documentation builder.

Build the documentation from the repository root with:

    pip install dlite-python   # or a locally built wheel
    pip install --group doc
    sphinx-build docs build/html

The Python API is documented from the installed `dlite` package, and the
C API directly from the headers in the source tree with Hawkmoth.

See https://www.sphinx-doc.org/en/master/usage/configuration.html
"""

import os
import re
import shutil
import sys
import sysconfig
from pathlib import Path

DOCDIR = Path(__file__).resolve().parent
ROOTDIR = DOCDIR.parent

sys.path.insert(0, str(DOCDIR / "_ext"))


# -- Project information -----------------------------------------------------


def get_version():
    """Return the DLite version from the top-level CMakeLists.txt."""
    text = (ROOTDIR / "CMakeLists.txt").read_text(encoding="utf-8")
    match = re.search(r"project\(dlite\s+VERSION\s+([0-9.]+)", text)
    return match.group(1) if match else "unknown"


project = "DLite"
author = "SINTEF"
copyright = "SINTEF"
release = version = get_version()


# -- General configuration ---------------------------------------------------

extensions = [
    "myst_nb",  # Markdown and Jupyter notebooks
    "sphinx.ext.autodoc",  # Python API
    "sphinx.ext.intersphinx",  # Links to other Sphinx documentation
    "sphinx.ext.napoleon",  # Google and NumPy style docstrings
    "sphinx.ext.viewcode",
    "hawkmoth",  # C API
    "hawkmoth.ext.javadoc",  # Javadoc-style tags in C comments
    "sphinx_copybutton",
    "sphinx_design",  # Grids, cards and tabs
    "sphinx_reredirects",  # Redirects from old URLs
    "sphinxcontrib.mermaid",  # Diagrams, rendered in the browser
    "dlite_docs",  # Local extension, see _ext/dlite_docs.py
]

exclude_patterns = [
    "_build",
    "Thumbs.db",
    ".DS_Store",
    "**.ipynb_checkpoints",
    "figures/src",
    "_ext",
]

myst_enable_extensions = ["colon_fence", "deflist"]
myst_heading_anchors = 5
suppress_warnings = [
    "myst.mathjax",
    # Section titles in the C header comments start at level 3
    "myst.header",
]

# Notebooks are executed when the documentation is built, and the results
# are cached
nb_execution_mode = "cache"
nb_execution_allow_errors = False
if os.getenv("CI"):
    nb_kernel_rgx_aliases = {".*": "python"}


# -- Python API --------------------------------------------------------------

autodoc_default_options = {
    "members": True,
    "show-inheritance": True,
}
autodoc_member_order = "bysource"
autodoc_typehints = "description"
autodoc_typehints_format = "short"
autodoc_inherit_docstrings = True

napoleon_use_admonition_for_examples = True
napoleon_use_admonition_for_notes = True
napoleon_use_admonition_for_references = True
napoleon_preprocess_types = True
napoleon_attr_annotations = True

intersphinx_mapping = {
    "numpy": ("https://numpy.org/doc/stable/", None),
    "pandas": ("https://pandas.pydata.org/docs/", None),
    "pint": ("https://pint.readthedocs.io/en/stable/", None),
    "pymongo": ("https://pymongo.readthedocs.io/en/stable/", None),
    "python": ("https://docs.python.org/3", None),
    "rdflib": ("https://rdflib.readthedocs.io/en/stable/", None),
    "tripper": ("https://emmc-asbl.github.io/tripper/latest/", None),
}


# -- C API -------------------------------------------------------------------

hawkmoth_root = str(ROOTDIR / "src")
# Hawkmoth asks the compiler for the system include directories, since the
# libclang wheel on PyPI doesn't include the standard C headers
hawkmoth_compiler = shutil.which("clang") and "clang" or "gcc"
hawkmoth_clang = [
    f"-I{ROOTDIR / 'src'}",
    f"-I{ROOTDIR / 'src' / 'utils'}",
    f"-I{ROOTDIR / 'src' / 'pyembed'}",
    # Stand-ins for the headers that CMake generates when building
    f"-I{DOCDIR / '_ext' / 'c-include'}",
    f"-I{sysconfig.get_paths()['include']}",  # Python.h
    "-include",
    "hawkmoth-prelude.h",
    "-Wno-macro-redefined",
    "-DHAVE_CONFIG_H",
]
# The comments in the C sources use Javadoc-style tags, like @param
hawkmoth_transform_default = "javadoc"

c_extra_keywords = [
    "alignas",
    "bool",
    "complex",
    "imaginary",
    "noreturn",
    "static_assert",
    "thread_local",
]


# -- HTML output -------------------------------------------------------------

html_theme = "pydata_sphinx_theme"
html_title = "DLite"
html_logo = "_static/logo.svg"
html_favicon = "_static/favicon.ico"
html_static_path = ["_static"]
templates_path = ["_templates"]
# Roboto, the font used by the Material theme of the related projects
# (tripper, EMMOntoPy, TableStack), such that the documentation looks alike
html_css_files = [
    "https://fonts.googleapis.com/css2?family=Roboto:ital,wght@0,400;0,500;"
    "0,700;1,400&family=Roboto+Mono:wght@400;500&display=swap",
    "dlite.css",
]

# The CD workflow sets DOCS_VERSION to "latest" or to the release tag.
# It also publishes versions.json, which the version switcher reads.
docs_version = os.getenv("DOCS_VERSION", "latest")

html_theme_options = {
    "github_url": "https://github.com/SINTEF/dlite",
    "icon_links": [
        {
            "name": "PyPI",
            "url": "https://pypi.org/project/DLite-Python/",
            "icon": "fa-brands fa-python",
        },
    ],
    "navbar_end": [
        "related-projects",
        "version-switcher",
        "theme-switcher",
        "navbar-icon-links",
    ],
    "switcher": {
        "json_url": "https://sintef.github.io/dlite/versions.json",
        "version_match": docs_version,
    },
    # Don't fail the build if versions.json cannot be downloaded
    "check_switcher": False,
    "show_version_warning_banner": True,
    "header_links_before_dropdown": 6,
    "show_toc_level": 2,
    "use_edit_page_button": True,
}
html_context = {
    "github_user": "SINTEF",
    "github_repo": "dlite",
    "github_version": "master",
    "doc_path": "docs",
    "default_mode": "auto",
}

# Copy button: don't copy prompts
copybutton_prompt_text = (
    r">>> |\.\.\. |\$ |In \[\d*\]: | {2,5}\.\.\.: | {5,8}: "
)
copybutton_prompt_is_regexp = True


# -- Redirects from the URLs of the old documentation structure --------------

redirects = {
    # Getting started
    "getting_started/index": "../get-started/index.html",
    "getting_started/about": "../get-started/what-is-dlite.html",
    "getting_started/features": "../get-started/what-is-dlite.html",
    "getting_started/installation": "../get-started/installation.html",
    "getting_started/tutorial": "../get-started/tutorial-datamodel.html",
    "getting_started/more_advanced_example": "../get-started/tutorial-c.html",
    "getting_started/build/index":
        "../../development/build-from-source.html",
    "getting_started/build/build":
        "../../development/build-from-source.html",
    "getting_started/build/build_dependencies":
        "../../development/build-dependencies.html",
    "getting_started/build/runtime_dependencies":
        "../../development/runtime-dependencies.html",
    "getting_started/build/build_against_python_env":
        "../../development/build-against-python-env.html",
    "getting_started/build/build_with_vs":
        "../../development/build-with-visual-studio.html",
    "getting_started/build/patch_activate":
        "../../development/build-against-python-env.html",
    "getting_started/build/cmake_variables":
        "../../reference/cmake-options.html",
    # User guide
    "user_guide/index": "../concepts/index.html",
    "user_guide/concepts": "../concepts/instances-and-metadata.html",
    "user_guide/datamodels": "../how-to/define-a-datamodel.html",
    "user_guide/type-system": "../concepts/type-system.html",
    "user_guide/exceptions": "../how-to/handle-errors.html",
    "user_guide/collections": "../concepts/collections.html",
    "user_guide/plugin_system": "../concepts/plugins.html",
    "user_guide/storage_plugins": "../how-to/use-storages.html",
    "user_guide/storage_plugins_mongodb": "../how-to/use-mongodb.html",
    "user_guide/protocol_plugins": "../how-to/use-protocols.html",
    "user_guide/plugin_reference": "../reference/storage-plugins.html",
    "user_guide/search_paths": "../how-to/search-paths.html",
    "user_guide/mappings": "../concepts/mappings.html",
    "user_guide/transactions": "../concepts/transactions.html",
    "user_guide/tools": "../reference/cli.html",
    "user_guide/code_generation": "../how-to/generate-code.html",
    "user_guide/fortran": "../how-to/use-fortran.html",
    "user_guide/configure_behavior_changes":
        "../how-to/configure-behavior.html",
    "user_guide/environment_variables":
        "../reference/environment-variables.html",
    "user_guide/features": "../get-started/what-is-dlite.html",
    "user_guide/vocabulary": "../concepts/glossary.html",
    "user_guide/history": "../get-started/what-is-dlite.html",
    # Contributor's guide
    "contributors_guide/index": "../development/index.html",
    "contributors_guide/coding_guideline":
        "../development/coding-guidelines.html",
    "contributors_guide/documentation_contributors":
        "../development/contributing-docs.html",
    "contributors_guide/documentation_testing":
        "../development/testing.html",
    "contributors_guide/release_instructions":
        "../development/release-process.html",
    "contributors_guide/code_changes": "../development/code-changes.html",
    "contributors_guide/python_limited_api":
        "../development/python-limited-api.html",
    "contributors_guide/docker_images": "../development/docker-images.html",
    "contributors_guide/tips_and_tricks":
        "../development/tips-and-tricks.html",
    # API reference
    "api": "reference/index.html",
    "autoapi/index": "../reference/python-api/index.html",
    "autoapi/dlite/index": "../../reference/python-api/dlite.html",
    "c-api/src": "../reference/c-api/index.html",
}

# Old API reference pages (from AutoAPI and Doxygen/Breathe)
for _name in ("datamodel", "dataset", "factory", "mappings", "protocol",
              "rdf", "utils"):
    redirects[f"autoapi/dlite/{_name}/index"] = (
        f"../../../reference/python-api/{_name}.html"
    )
redirects["autoapi/dlite/dlite/index"] = (
    "../../../reference/python-api/dlite.html"
)
# Modules that are not part of the public API
for _name in ("options", "paths", "quantity", "table", "testutils"):
    redirects[f"autoapi/dlite/{_name}/index"] = (
        "../../../reference/python-api/index.html"
    )
# Headers that are not documented
for _name in ("compat", "compat-src", "md5", "uuid"):
    redirects[f"c-api/src/utils/{_name}"] = "../../../reference/c-api/index.html"
for _name in ("dirent", "getopt"):
    redirects[f"c-api/src/utils/compat-src/{_name}"] = (
        "../../../../reference/c-api/index.html"
    )
redirects["c-api/src/pyembed"] = "../../reference/c-api/index.html"
redirects["c-api/src/utils"] = "../../reference/c-api/index.html"
for _page in (DOCDIR / "reference" / "c-api").glob("*.md"):
    if _page.stem == "index":
        continue
    if _page.stem.startswith("utils-"):
        _old = f"c-api/src/utils/{_page.stem[6:]}"
    elif (ROOTDIR / "src" / "pyembed" / f"{_page.stem}.h").exists():
        _old = f"c-api/src/pyembed/{_page.stem}"
    else:
        _old = f"c-api/src/{_page.stem}"
    _up = "../" * _old.count("/")
    redirects[_old] = f"{_up}reference/c-api/{_page.stem}.html"


# -- Link check (sphinx-build -b linkcheck) ----------------------------------

linkcheck_ignore = [
    # Refuses requests from link checkers
    r"https?://cppcheck\.sourceforge\.(net|io)/?",
]
# GitHub creates the anchors of line numbers and headings with JavaScript
linkcheck_anchors_ignore_for_url = [r"https://github\.com/.*"]
