#!/usr/bin/env python3
"""Maak de zip voor het QGIS-register: dist/befdss_viewer-<versie>.zip.

De versie komt uit befdss_viewer/metadata.txt. De zip bevat precies één map
befdss_viewer/, met de inhoud van gelinkte mappen en bestanden, zonder __pycache__,
.pyc, GeoPackages, systeembestanden (.DS_Store, Thumbs.db) en kopieën van editors. Een
binair bestand (.exe, .dll, .so, .pyd, .dylib) stopt het bouwen: het register weigert
die.

Exit-codes: 0 gelukt, 30 metadata.txt of versie ontbreekt, of een binair bestand.
"""

from __future__ import annotations

import argparse
import configparser
import logging
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "befdss_viewer"
DIST = ROOT / "dist"
PLUGINS = ("befdss_viewer",)

_SKIP_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}
_SKIP_SUFFIXES = {".pyc", ".gpkg", ".orig", ".rej", ".swp", ".bak"}
_BINARY_SUFFIXES = {".exe", ".dll", ".so", ".pyd", ".dylib"}

log = logging.getLogger("package")


class PackageError(Exception):
    """Het pakket kan zo niet naar het register."""


def version(plugin: Path = PLUGIN) -> str:
    """Versie uit metadata.txt."""
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(plugin / "metadata.txt", encoding="utf-8")
    return parser.get("general", "version")


def _included(path: Path) -> bool:
    """Waar als het bestand in het pakket hoort."""
    if not path.is_file() or "__pycache__" in path.parts:
        return False
    if path.name in _SKIP_NAMES or path.name.endswith("~"):
        return False
    return path.suffix.lower() not in _SKIP_SUFFIXES


def _walk(plugin: Path) -> list[Path]:
    """Alle bestanden onder de pluginmap; links naar mappen worden gevolgd."""
    paths = []
    for folder, _dirs, names in os.walk(plugin, followlinks=True):
        paths += [Path(folder) / name for name in names]
    return sorted(paths)


def build(plugin: Path = PLUGIN, dist: Path = DIST) -> Path:
    """Schrijf de zip en geef het pad.

    Raises:
        PackageError: Er staat een binair bestand in de pluginmap.
    """
    files = [path for path in _walk(plugin) if _included(path)]
    binaries = [p.name for p in files if p.suffix.lower() in _BINARY_SUFFIXES]
    if binaries:
        raise PackageError(f"binaire bestanden: {', '.join(binaries)}")
    dist.mkdir(parents=True, exist_ok=True)
    out = dist / f"{plugin.name}-{version(plugin)}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(plugin.parent).as_posix())
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Maak de zip voor het QGIS-register.")
    parser.add_argument("--plugin", choices=PLUGINS, default=PLUGINS[0])
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        out = build(ROOT / args.plugin, DIST)
    except (OSError, configparser.Error, PackageError) as exc:
        log.error("Pakket maken mislukt: %s", exc)
        return 30
    log.info("%s", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
