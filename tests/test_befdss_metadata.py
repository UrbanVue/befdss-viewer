"""metadata.txt van de BEFDSS Viewer: wat het QGIS-register vraagt."""

from __future__ import annotations

import configparser
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "befdss_viewer"
REPO = "https://github.com/UrbanVue/befdss-viewer"
REQUIRED = [
    "name",
    "qgisMinimumVersion",
    "qgisMaximumVersion",
    "description",
    "about",
    "version",
    "author",
    "email",
    "homepage",
    "repository",
    "tracker",
    "tags",
    "icon",
    "experimental",
    "changelog",
]


def _meta() -> configparser.SectionProxy:
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(PLUGIN / "metadata.txt", encoding="utf-8")
    return parser["general"]


def test_metadata_complete():
    meta = _meta()
    for key in REQUIRED:
        assert meta.get(key), key
    assert meta["name"] == "BEFDSS Viewer & Controle"
    assert meta["version"] == "0.1.0"
    assert (meta["qgisMinimumVersion"], meta["qgisMaximumVersion"]) == ("3.34", "4.99")
    assert (meta["author"], meta["email"]) == ("UrbanVue", "info@urbanvue.nl")
    assert meta["homepage"] == "https://urbanvue.nl/ribx-in-qgis/"
    assert meta["repository"] == REPO
    assert meta["tracker"] == f"{REPO}/issues"
    assert not meta.getboolean("experimental")
    assert (PLUGIN / meta["icon"]).is_file()
    assert meta["changelog"].strip().startswith("0.1.0")


def test_about_names_the_lookup_and_no_em_dash():
    meta = _meta()
    assert "Rioolinventaris" in meta["about"] and "Rioolinventaris" in meta["about[nl]"]
    assert "BEFDSS" in meta["description"] and "BEFDSS" in meta["description[nl]"]
    for key, value in meta.items():
        assert "\u2014" not in value, key


def test_tags():
    tags = [tag.strip() for tag in _meta()["tags"].split(",")]
    assert tags[0] == "befdss" and "vlaanderen" in tags and "urbanvue" in tags


def test_manual_is_own_pdf():
    manual = PLUGIN / "handleiding.pdf"
    assert manual.is_file() and not manual.is_symlink()
    assert b"BEFDSS Viewer" in manual.read_bytes()
