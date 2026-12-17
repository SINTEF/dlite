#!/usr/bin/env python3
"""Write versions.json for the version switcher in the documentation.

Usage:

    docs_versions.py SITE_DIR SITE_URL

SITE_DIR is a checkout of the gh-pages branch, with the documentation of
each release in `versions/<tag>/` and of the master branch in `latest/`.
SITE_URL is the URL that the site is published at.

The file is written to SITE_DIR/versions.json in the format that
pydata-sphinx-theme expects, see
https://pydata-sphinx-theme.readthedocs.io/en/stable/user_guide/version-dropdown.html

Only the standard library is used.
"""

import json
import re
import sys
from pathlib import Path


def version_key(version):
    """Sort key for version strings like "v0.5.52"."""
    return [int(n) for n in re.findall(r"\d+", version)]


def main(site_dir, site_url):
    site_dir = Path(site_dir)
    site_url = site_url.rstrip("/")
    versions_dir = site_dir / "versions"
    versions = sorted(
        (p.name for p in versions_dir.iterdir() if p.is_dir())
        if versions_dir.exists()
        else [],
        key=version_key,
        reverse=True,
    )
    entries = [
        {
            "name": "latest (master)",
            "version": "latest",
            "url": f"{site_url}/latest/",
        }
    ]
    for i, version in enumerate(versions):
        entry = {"version": version, "url": f"{site_url}/versions/{version}/"}
        if i == 0:
            entry["name"] = f"{version} (stable)"
            entry["preferred"] = True
        entries.append(entry)
    (site_dir / "versions.json").write_text(
        json.dumps(entries, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
