Guideline for contributing documentation
========================================

The DLite documentation is written in [Markdown].
This includes both the README files and the documentation in the `docs/` subdirectory.


Generate documentation locally
------------------------------
When writing documentation it is practical to build and check the
documentation locally before submitting a pull request.

The documentation is built with [Sphinx] directly from the `docs/`
directory.  No CMake configuration or compilation is needed, except for
building the `dlite-python` package that the Python API reference is
generated from.

1. Install DLite and the documentation requirements.  From the root of
   the repository:

   ```shell
   pip install .[full]       # or: pip install dlite-python[full]
   pip install --group doc   # requires pip>=25.1
   ```

   Installing DLite from PyPI is faster, but then the Python API reference
   documents the released version, not your changes.

   The C API reference is generated with [Hawkmoth], which parses the C
   headers with libclang.  It asks a C compiler (`clang`, or `gcc` if clang
   is not installed) for the system include directories.

2. Build the documentation:

   ```shell
   sphinx-build -W --keep-going docs build/html
   ```

   The `-W --keep-going` options turn warnings into errors, like in CI.
   Open `build/html/index.html` in a browser to see the result.

   Use [sphinx-autobuild] to rebuild the documentation and reload the
   browser whenever you change a file:

   ```shell
   sphinx-autobuild docs build/html
   ```


Structure
---------
The documentation is organised by the [Diátaxis] framework:

- `docs/get-started/`: Installation, quickstart and tutorials, for new
  users.
- `docs/concepts/`: Explanations of the ideas that DLite is built on.
- `docs/how-to/`: Guides for solving specific tasks.
- `docs/reference/`: Technical reference.  The Python, C and Fortran API
  references are generated from the source code.
- `docs/development/`: Building from source and contributing.

Each topic should be explained in one place.  Link to it from other
pages instead of repeating it.

Links between pages should be relative links to the Markdown source
files, like `[collections](../concepts/collections.md)`, such that they
work both on GitHub and in the generated documentation.
Use roles like `` {func}`dlite.get_instance` `` to link to the API
reference and `` {term}`data model` `` to link to the [glossary].

`docs/conf.py` maps the URLs of pages that have been moved to their new
location, such that old links keep working.  Add an entry to `redirects`
when you move or rename a page.


Style recommendations and guidelines
------------------------------------
Common to both is that the text should be as easy and natural as possible to read and write both from the terminal, in an editor and rendered in a web browser.

Hence, the following recommendations:

* Write one sentence per line, in order to get an easier to read output from `git diff`.
  This improves readability and understandability when performing reviews on GitHub.

* For README files, use the underline ([setext]) style format for main and sub-headers.
  For example:

      Header level 1
      ==============
      ...

      Header level 2
      --------------
      ...

  For documentation, follow the style used by the original contributor.

* Avoid the use of raw HTML.

* Links become more readable if you place them at the end of the document using square brackets.
  Example:

```markdown
A link to [tripper].
...

End of document.


[tripper]: https://github.com/EMMC-ASBL/tripper
```

* Use `.md` as file extension for all Markdown files.

The README files are intended to document the overall project or the content in a subdirectory.
These should therefore render nicely on GitHub.
Hence, use [CommonMark] or possible [GitHub-flavored Markdown].
For README files, keep the maximum line length at 79 characters for easy viewing in a 80 character wide terminal.

The Markdown files in the `docs/` subdirectory are intended to be included in the [Sphinx]-generated [online documentation].
We make use of the [MyST Markdown extension] to convert all markdown syntax to rich structured text (RST) prior to letting Sphinx generate the HTML (or other) documentation.


Figures
-------
Figures live in `docs/figures/` and come in two versions, one for light
and one for dark backgrounds:

- `docs/figures/src/<name>.drawio`: the editable [draw.io] source,
  drawn with the light version of the palette below;
- `docs/figures/<name>-light.svg` and `docs/figures/<name>-dark.svg`:
  generated from the source.

After changing a source, regenerate the SVG files with

```shell
python docs/figures/build_figures.py [NAME ...]
```

It needs the draw.io desktop application (set the `DRAWIO` environment
variable if its executable isn't called `drawio`), and makes the dark
version by swapping the dark and light shades of the palette.
Commit both the source and the generated SVG files: the figures are not
rendered when the documentation is built.

Include a figure with both versions, such that the theme shows the one
matching the light or dark mode:

````markdown
```{image} ../figures/<name>-light.svg
:alt: Description of the figure
:class: only-light
:align: center
```
```{image} ../figures/<name>-dark.svg
:alt: Description of the figure
:class: only-dark
:align: center
```
````

In `README.md`, which is shown both on GitHub and PyPI, use a
`<picture>` element with a `prefers-color-scheme: dark` source instead.

**Palette.**
All figures use the same eight colour families, each with a dark, a main
and a light shade:

| Colour | Dark | Main | Light |
|--------|------|------|-------|
| blue   | `#002855` | `#4872ae` | `#8ca7cc` |
| teal   | `#005353` | `#2a9898` | `#8fc7c6` |
| green  | `#345f2b` | `#6da361` | `#b1d2aa` |
| ochre  | `#7f6e2a` | `#c6b05f` | `#ebdeaf` |
| orange | `#804816` | `#cd854b` | `#f1c3a2` |
| red    | `#641922` | `#b25258` | `#d39596` |
| purple | `#4d3566` | `#8e70b0` | `#bdabd4` |
| grey   | `#44484d` | `#81878d` | `#b7bbbf` |

In the source, use the colours by role:

- **fill:** main;
- **outlines, arrows and text on the background:** dark;
- **text on a main fill:** `#1e1f24`;
- **items stacked behind others:** light;
- **shadow:** draw.io shadow (the build script sets its colour).

`build_figures.py` warns about colours that are not in the palette.
Don't rely on colour alone to distinguish things: teal/grey and
blue/purple are hard to tell apart for colour-blind readers, so use
labels or line styles as well.

Small diagrams can also be drawn directly in the Markdown source with
[Mermaid].


Examples
--------
Write your python examples in the same way as done in the [official Python documentation], by preceeding expressions with `>>> ` and the expected output on the next line below the `>>> `.
Add a blank line at the end of the code listing.
For example

    ```python
        # Here is a python example
        >>> x = 1 + 1
        >>> x
        2

    ```

This will show up nicely highlighted in the generated documentation:

```python
    # Here is a python example
    >>> x = 1 + 1
    >>> x
    2

```

and will facilitate checking the examples by running

```shell
python -m doctest <filename>
```

on your markdown file.

It is recommended to indent your code examples with 4 spaces.
That makes it easy to copy the correct doctest output into your example.
For more info, see the guide for [documentation testing].

Code listings in the generated documentation have a copy button in the top right corner.
It copies the code without the `>>>` prompts and the output, making it easy to copy/paste from examples.



[Markdown]: https://en.wikipedia.org/wiki/Markdown
[setext]: https://github.com/DavidAnson/markdownlint/blob/main/doc/md003.md
[CommonMark]: https://github.com/adam-p/markdown-here/wiki/Markdown-Cheatsheet
[GitHub-flavored Markdown]: https://docs.github.com/en/get-started/writing-on-github
[MyST Markdown extension]: https://myst-parser.readthedocs.io/en/latest/syntax/optional.html
[Sphinx]: https://www.sphinx-doc.org/
[online documentation]: ../index.md
[draw.io]: https://app.diagrams.net/
[Mermaid]: https://mermaid.js.org/
[Hawkmoth]: https://hawkmoth.readthedocs.io/
[sphinx-autobuild]: https://github.com/sphinx-doc/sphinx-autobuild
[Diátaxis]: https://diataxis.fr/
[glossary]: ../concepts/glossary.md
[doctest]: https://docs.python.org/3/library/doctest.html
[official Python documentation]: https://docs.python.org/3/tutorial/introduction.html#numbers
[documentation testing]: testing.md
