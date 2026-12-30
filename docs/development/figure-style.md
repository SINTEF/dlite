Figure style
============
All figures in the documentation share one style, such that they look
like a consistent set and work in both light and dark mode.
This page describes the style and how to make and update figures.


Files and workflow
------------------
Each figure has one editable source and two generated SVG files:

| File | Description |
|------|-------------|
| `docs/figures/src/<name>.drawio` | Editable [draw.io] source, drawn with the light version of the palette. |
| `docs/figures/<name>-light.svg` | Generated figure for light backgrounds. |
| `docs/figures/<name>-dark.svg` | Generated figure for dark backgrounds. |

Edit the source in draw.io and regenerate the SVG files with

```shell
python docs/figures/build_figures.py [NAME ...]
```

Without arguments, all figures are rebuilt.
The script needs the draw.io desktop application.  Set the `DRAWIO`
environment variable if its executable isn't called `drawio`.
It removes the adaptive colours that draw.io adds to SVG exports, makes
the dark version by swapping the dark and light shades of the palette
(also in embedded icons) and warns about colours that are not in the
palette.

Commit both the source and the generated SVG files.
The figures are not rendered when the documentation is built, so no
extra tools are needed for that.


Colour palette
--------------
The palette has eight colour families, each with a dark, a main and a
light shade.
The main shades are mid-tone with low chroma, such that the figures look
calm while the colours are still easy to tell apart.
SINTEF blue (`#002855`) is the dark shade of the blue family.

| Colour | Dark | Main | Light |
|--------|------|------|-------|
| blue   | <span class="swatch" style="background:#002855"></span>`#002855` | <span class="swatch" style="background:#4872ae"></span>`#4872ae` | <span class="swatch" style="background:#8ca7cc"></span>`#8ca7cc` |
| teal   | <span class="swatch" style="background:#005353"></span>`#005353` | <span class="swatch" style="background:#2a9898"></span>`#2a9898` | <span class="swatch" style="background:#8fc7c6"></span>`#8fc7c6` |
| green  | <span class="swatch" style="background:#345f2b"></span>`#345f2b` | <span class="swatch" style="background:#6da361"></span>`#6da361` | <span class="swatch" style="background:#b1d2aa"></span>`#b1d2aa` |
| ochre  | <span class="swatch" style="background:#7f6e2a"></span>`#7f6e2a` | <span class="swatch" style="background:#c6b05f"></span>`#c6b05f` | <span class="swatch" style="background:#ebdeaf"></span>`#ebdeaf` |
| orange | <span class="swatch" style="background:#804816"></span>`#804816` | <span class="swatch" style="background:#cd854b"></span>`#cd854b` | <span class="swatch" style="background:#f1c3a2"></span>`#f1c3a2` |
| red    | <span class="swatch" style="background:#641922"></span>`#641922` | <span class="swatch" style="background:#b25258"></span>`#b25258` | <span class="swatch" style="background:#d39596"></span>`#d39596` |
| purple | <span class="swatch" style="background:#4d3566"></span>`#4d3566` | <span class="swatch" style="background:#8e70b0"></span>`#8e70b0` | <span class="swatch" style="background:#bdabd4"></span>`#bdabd4` |
| grey   | <span class="swatch" style="background:#44484d"></span>`#44484d` | <span class="swatch" style="background:#81878d"></span>`#81878d` | <span class="swatch" style="background:#b7bbbf"></span>`#b7bbbf` |

The palette is also defined in `build_figures.py`.


### Colour roles
Colours are used by role.  Draw the source with the colours in the
*light version* column; the build script makes the dark version:

| Role | Light version | Dark version |
|------|---------------|--------------|
| Fill | main | main |
| Outlines, arrows and text on the background | dark | light |
| Text on a main fill | `#1e1f24` | `#1e1f24` |
| Items stacked behind others | light | dark |
| Shadow | dark, 25 % opacity | dark, 50 % opacity |

Text on a main fill is near-black in both versions, since neither the
dark nor the light shade has enough contrast against the main shades.
The main shades have a contrast of about 3:1 or more against both white
and the dark background (`#1e1f24`), which is enough for graphical
elements.
Use the ochre and light shades as fills only, not for text or thin
lines on a light background.

Use the draw.io shadow for shapes that should stand out.  The build
script sets its colour and opacity.


### What the colours mean
Use the colours consistently across figures:

| Colour | Used for |
|--------|----------|
| blue   | data models (metadata), the DLite core, applications |
| green  | data instances (immutable instances in transactions are blue), language bindings |
| purple | meta-metadata (entity schema, basic metadata schema), tools, mapping functions |
| orange | storage plugins |
| teal   | protocol plugins, configuration sources |
| ochre  | ontology concepts and mappings |
| red    | mutable instances in transactions |
| grey   | neutral elements: arrows, labels, resources, embedded Python |


Shapes and text
---------------
- **Boxes:** rounded rectangles with a main fill, a dark outline
  (1.5 pt) and a shadow.
- **Frames** that group boxes: rounded rectangles without fill, with a
  dark outline (2 pt) and a bold title in the dark shade.
- **Ontology concepts:** ellipses.
- **Storages and other resources:** cylinders.
- **Many items of the same kind:** a stack of a main box in front of
  boxes with the light shade.
- **Arrows:** 1.5 pt with a filled arrow head.  Use solid arrows for
  the relations a figure is about and dashed arrows for secondary
  relations, like `instanceOf` in the collections figure.  Use open
  arrow heads for `isA` (subclass) relations.
- **Font:** Helvetica, 12–14 pt, in sentence case.  Use Courier New for
  code, IRIs and relation names like `dm:hasUUID`.
- **Labels:** turn off "Formatted Text" (`html=0`), such that draw.io
  exports plain SVG text.


Icons
-----
Icons make the figures quicker to read.  They are monochrome and
coloured with the palette, such that the build script can make the dark
version of them too:

- **On a main fill:** `#1e1f24`, like the text.  Put the icon to the
  left of the label and centre the two together in the box.
- **On the background**, e.g. before a frame title: the dark shade of
  the frame's colour.

The icons are in `docs/figures/src/icons/`:

- `material-*.svg`: [Material Symbols] (outlined style) by Google,
  licensed under Apache 2.0;
- `simple-*.svg`: logos of programming languages from [Simple Icons],
  licensed under CC0.  The logos are trademarks of their owners.

To add an icon in draw.io, set the `fill` attribute of the icon's
`<path>` to a colour of the palette and insert the file with
*Arrange → Insert → Image*.  draw.io embeds it in the source.
Use the same icon for the same thing in all figures:

| Icon | Used for |
|------|----------|
| `data_object` | data instances, storage plugins (parse and serialise) |
| `schema` | data models |
| `account_tree` | entity schema |
| `memory` | the DLite core |
| `database`, `description` | storages, databases and files |
| `sync_alt` | protocol plugins (transfer) |
| `hub` | mappings |
| `functions` | mapping functions |
| `code`, `build` | language bindings, tools |
| `stacks`, `label` | collections and their labels |
| `python`, `c`, `fortran` | programming languages |

Don't rely on colour alone to distinguish things.
The weakest pairs for colour-blind readers are teal/grey and
blue/purple, so use labels, shapes or line styles as well.


Including figures
-----------------
Include both versions in the Markdown source.  The theme shows the one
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

`README.md` is shown both on GitHub and on PyPI.  Use a `<picture>`
element there, with the dark version as a
`(prefers-color-scheme: dark)` source and the light version as the
fallback image.

Small diagrams can also be drawn directly in the Markdown source with
[Mermaid].


[draw.io]: https://app.diagrams.net/
[Mermaid]: https://mermaid.js.org/
[Material Symbols]: https://fonts.google.com/icons
[Simple Icons]: https://simpleicons.org/
