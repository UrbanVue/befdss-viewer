"""De zip van de BEFDSS Viewer, met het eigen profiel."""

from __future__ import annotations

import os
import zipfile

from tests.test_package import ROOT, _package


def test_befdss_zip(tmp_path):
    package = _package()
    out = package.build(ROOT / "befdss_viewer", tmp_path)
    assert out == tmp_path / "befdss_viewer-0.1.0.zip"
    archive = zipfile.ZipFile(out)
    names = archive.namelist()
    assert {name.split("/")[0] for name in names} == {"befdss_viewer"}
    model = (ROOT / "befdss_viewer" / "core" / "model.py").read_bytes()
    assert archive.read("befdss_viewer/core/model.py") == model
    assert b'FORMAT = "befdss"' in archive.read("befdss_viewer/profile.py")
    for needed in ("__init__.py", "metadata.txt", "LICENSE", "icon.png", "plugin.py"):
        assert f"befdss_viewer/{needed}" in names
    assert "befdss_viewer/icons/waarneming.png" in names
    assert "befdss_viewer/gui/loader.py" in names
    assert not [n for n in names if "__pycache__" in n or n.endswith(".pyc")]


def test_build_follows_linked_folder(tmp_path):
    package = _package()
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "a.py").write_text("x = 1\n")
    plugin = tmp_path / "src" / "demo"
    plugin.mkdir(parents=True)
    (plugin / "metadata.txt").write_text("[general]\nversion=1.0.0\n")
    os.symlink(shared, plugin / "core")
    out = package.build(plugin, tmp_path / "dist")
    assert out.name == "demo-1.0.0.zip"
    assert zipfile.ZipFile(out).read("demo/core/a.py") == b"x = 1\n"


def test_main_builds_chosen_plugin(tmp_path):
    package = _package()
    package.DIST = tmp_path
    assert package.main(["--plugin", "befdss_viewer"]) == 0
    assert (tmp_path / "befdss_viewer-0.1.0.zip").is_file()
