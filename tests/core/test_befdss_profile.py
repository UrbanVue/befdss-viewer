"""Het profiel van de BEFDSS Viewer, en dat de modules het lezen."""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_befdss_profile_values():
    from befdss_viewer import profile

    assert (profile.FORMAT, profile.CRS, profile.LOOKUP_NAME) == (
        "befdss",
        "EPSG:31370",
        "Rioolinventaris",
    )
    assert profile.TITLE == "BEFDSS Viewer & Controle"


def test_known_codes_follow_profile():
    from befdss_viewer.core import checks

    assert "AEA" in checks.known_codes() and "BXA" not in checks.known_codes()


def test_signal_source_matches_reader():
    from befdss_viewer import profile
    from befdss_viewer.core.befdss import SIGNAL_SOURCE

    assert profile.SIGNAL_SOURCE == SIGNAL_SOURCE


def test_befdss_profile_has_no_qgis():
    for module in (ROOT / "befdss_viewer" / "profile.py",):
        tree = ast.parse(module.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            assert not any(n.startswith("qgis") for n in names), module.name
