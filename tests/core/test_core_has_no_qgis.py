"""De kern moet zonder QGIS te gebruiken zijn."""

from __future__ import annotations

import ast
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "befdss_viewer"
CORE = PLUGIN / "core"


def test_core_has_no_qgis():
    # het profiel hoort bij de kern: de kern leest het
    modules = sorted(CORE.glob("*.py")) + [PLUGIN / "profile.py"]
    assert modules, "geen modules gevonden in befdss_viewer/core"
    for module in modules:
        tree = ast.parse(module.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            for name in names:
                assert not name.startswith("qgis"), f"{module.name} importeert {name}"
