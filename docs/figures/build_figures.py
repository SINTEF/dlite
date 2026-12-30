#!/usr/bin/env python3
"""Build the light and dark SVG versions of the documentation figures.

Each figure has one editable source, `src/<name>.drawio`, drawn with the
light version of the palette below.  This script exports it with the
draw.io command-line interface and writes:

- `<name>-light.svg`: for light backgrounds;
- `<name>-dark.svg`: for dark backgrounds.

Usage:

    python docs/figures/build_figures.py [NAME ...]

Without arguments, all figures are built.  Set the DRAWIO environment
variable if the draw.io executable is not called `drawio`.

Palette
-------
Eight colour families, each with a dark, a main and a light shade.

Colour roles in the source (light version) and how they are mapped in
the dark version:

| Role                        | Light version  | Dark version   |
|-----------------------------|----------------|----------------|
| Fill                        | main           | main           |
| Outline, arrows, text on the background | dark | light      |
| Text on a main fill         | #1e1f24        | #1e1f24        |
| Stack (items behind)        | light          | dark           |
| Shadow                      | dark, 25 %     | dark, 50 %     |

Hence, the dark version is made by swapping the dark and light shades.
Use only the colours of the palette and TEXT_ON_FILL in the sources;
the script warns about other colours.

Icons are embedded as SVG images (`data:image/svg+xml` URIs) coloured
with the same palette.  Their colours are swapped and checked too.  The
icons used are in `src/icons/`.
"""

import base64
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FIGDIR = Path(__file__).resolve().parent
SRCDIR = FIGDIR / "src"

#: Palette: family -> (dark, main, light)
PALETTE = {
    "blue": ("#002855", "#4872ae", "#8ca7cc"),
    "teal": ("#005353", "#2a9898", "#8fc7c6"),
    "green": ("#345f2b", "#6da361", "#b1d2aa"),
    "ochre": ("#7f6e2a", "#c6b05f", "#ebdeaf"),
    "orange": ("#804816", "#cd854b", "#f1c3a2"),
    "red": ("#641922", "#b25258", "#d39596"),
    "purple": ("#4d3566", "#8e70b0", "#bdabd4"),
    "grey": ("#44484d", "#81878d", "#b7bbbf"),
}

#: Colour of text on a main fill, in both versions
TEXT_ON_FILL = "#1e1f24"

#: Shadow colour (SINTEF blue) and opacity in the two versions
SHADOW_RGB = "0, 40, 85"
SHADOW_OPACITY = {"light": 0.25, "dark": 0.5}

ALLOWED = {c for shades in PALETTE.values() for c in shades} | {
    TEXT_ON_FILL,
    "#ffffff",
}
DARK_MAP = {}
for _dark, _main, _light in PALETTE.values():
    DARK_MAP[_dark] = _light
    DARK_MAP[_light] = _dark

HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
IMAGE_RE = re.compile(r"data:image/svg\+xml;base64,([A-Za-z0-9+/=]+)")


def export_svg(src, dst):
    """Export draw.io file `src` to SVG file `dst`."""
    drawio = os.environ.get("DRAWIO", "drawio")
    cmd = [drawio, "--export", "--format", "svg", "--output", str(dst), str(src)]
    if sys.platform.startswith("linux"):
        cmd.insert(1, "--no-sandbox")
    subprocess.run(cmd, check=True, capture_output=True)


def clean_svg(svg):
    """Remove the adaptive colours draw.io adds to SVG exports.

    draw.io adds CSS `light-dark()` colours that override the colour
    attributes.  Remove them, such that the colours in the source are
    used.
    """
    # Inline style declarations with light-dark() colours
    svg = re.sub(r"[\w-]+:\s*light-dark\((?:[^()]|\([^()]*\))*\);?\s*", "", svg)
    svg = svg.replace("color-scheme: light dark;", "")
    svg = re.sub(r'\s*style="\s*"', "", svg)
    return svg


def set_shadow(svg, version):
    """Set the colour and opacity of the shadows."""
    shadow = f"rgba({SHADOW_RGB}, {SHADOW_OPACITY[version]})"
    return re.sub(
        r"drop-shadow\((?:[^()]|\([^()]*\))*?(\s+-?[\d.]+px\s+-?[\d.]+px"
        r"\s+-?[\d.]+px)\)",
        lambda m: f"drop-shadow({shadow}{m.group(1)})",
        svg,
    )


def embedded_svgs(svg):
    """Return the decoded SVG images embedded in `svg`."""
    return [base64.b64decode(b).decode() for b in IMAGE_RE.findall(svg)]


def to_dark(svg):
    """Return the dark version of `svg` by swapping dark and light shades.

    Embedded SVG images are converted too.
    """

    def swap(text):
        return HEX_RE.sub(
            lambda m: DARK_MAP.get(m.group(0).lower(), m.group(0)), text
        )

    def swap_image(match):
        image = swap(base64.b64decode(match.group(1)).decode())
        return "data:image/svg+xml;base64," + base64.b64encode(
            image.encode()
        ).decode("ascii")

    return swap(IMAGE_RE.sub(swap_image, svg))


def check_colours(name, svg):
    """Warn about colours that are not in the palette."""
    texts = [svg, *embedded_svgs(svg)]
    unknown = {c.lower() for t in texts for c in HEX_RE.findall(t)} - ALLOWED
    if unknown:
        print(
            f"warning: {name} uses colours not in the palette: "
            f"{', '.join(sorted(unknown))}",
            file=sys.stderr,
        )


def build(src):
    """Build the light and dark SVG of draw.io file `src`."""
    name = src.stem
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir) / f"{name}.svg"
        export_svg(src, tmp)
        svg = clean_svg(tmp.read_text(encoding="utf-8"))
    check_colours(name, svg)
    light = set_shadow(svg, "light")
    dark = set_shadow(to_dark(svg), "dark")
    (FIGDIR / f"{name}-light.svg").write_text(light, encoding="utf-8")
    (FIGDIR / f"{name}-dark.svg").write_text(dark, encoding="utf-8")
    print(f"{src.relative_to(FIGDIR)} -> {name}-light.svg, {name}-dark.svg")


def main(names):
    """Build the figures with the given names, or all figures."""
    sources = (
        [SRCDIR / f"{n}.drawio" for n in names]
        if names
        else sorted(SRCDIR.glob("*.drawio"))
    )
    for src in sources:
        if not src.exists():
            sys.exit(f"no such figure source: {src}")
        build(src)


if __name__ == "__main__":
    main(sys.argv[1:])
