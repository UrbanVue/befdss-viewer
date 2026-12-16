"""De BEFDSS Viewer in QGIS: menu, naast de RibX Viewer, Lambert 72 en signaleringen."""

from __future__ import annotations

from unittest.mock import MagicMock

from tests.befdss_helpers import befdss, inspection, observation
from tests.helpers import write


def _iface():
    iface = MagicMock()
    iface.mainWindow.return_value = None
    return iface


def _menu(iface) -> dict:
    return {
        a.text(): (m, a)
        for m, a in (c.args for c in iface.addPluginToMenu.call_args_list)
    }


def test_befdss_plugin_menu(qgis_app):
    from befdss_viewer import classFactory

    iface = _iface()
    plugin = classFactory(iface)
    plugin.initGui()
    added = _menu(iface)
    assert set(added) == {"BEFDSS openen...", "Waarneming bekijken", "Handleiding"}
    assert added["BEFDSS openen..."][0] == "BEFDSS Viewer & Controle"
    plugin.unload()


def _loaded(tmp_path):
    from befdss_viewer.gui.loader import finish, prepare

    observations = [
        observation("<AEC><AEC_C1_1>A</AEC_C1_1></AEC>", distance="1.00"),
        observation("<BDB>Signalering UrbanVue, niet gekeurd: BBC</BDB>", "2.00"),
    ]
    path = write(tmp_path, befdss(inspection(observations=observations)), "a.xml")
    rf, lines, files = prepare(path, None)
    return finish(rf, lines, {1: "befdss"}, files, None, tmp_path / "a.gpkg")


def _layer(gpkg, name):
    from qgis.core import QgsVectorLayer

    layer = QgsVectorLayer(f"{gpkg}|layername={name}", name, "ogr")
    assert layer.isValid()
    return layer


def test_loader_writes_lambert72(qgis_app, tmp_path):
    result = _loaded(tmp_path)
    for name in ("leidingen", "putten", "waarnemingen"):
        assert _layer(result.gpkg, name).crs().authid() == "EPSG:31370"
    pipe = next(_layer(result.gpkg, "leidingen").getFeatures())
    assert pipe["location_source"] == "befdss"
    rows = [
        (f["code"], f["grp"], f["source"])
        for f in _layer(result.gpkg, "waarnemingen").getFeatures()
    ]
    assert rows == [("AEC", "BD", "inspector"), ("BDB", "BD", "signalering")]


def test_signal_is_diamond_with_legend(qgis_app):
    from qgis.core import QgsSimpleMarkerSymbolLayerBase, QgsVectorLayer

    from befdss_viewer.gui.styles import style_observations

    layer = QgsVectorLayer(
        "Point?crs=EPSG:31370&field=grp:string&field=source:string", "w", "memory"
    )
    style_observations(layer)
    categories = {c.value(): c for c in layer.renderer().categories()}
    signal = categories["BD|signalering"]
    shape = signal.symbol().symbolLayer(0).shape()
    assert QgsSimpleMarkerSymbolLayerBase.encodeShape(shape) == "diamond"
    assert signal.label() == "BD overig (signalering UrbanVue)"
    assert "BD|rio" not in categories


def test_observation_dock_signal_label(qgis_app, tmp_path):
    from befdss_viewer.gui.observation_dock import ObservationDock

    dock = ObservationDock()
    attrs = {"code": "BDB", "pipe_ref": "L1", "source": "signalering"}
    dock.show_feature(attrs, tmp_path)
    assert not dock.rio_label.isHidden()
    assert dock.rio_label.text() == (
        "Signalering UrbanVue, niet gekeurd door een inspecteur"
    )


def test_ask_lookup_text(qgis_app, monkeypatch):
    from qgis.PyQt.QtWidgets import QMessageBox

    from befdss_viewer.gui import loader

    asked = []

    def question(parent, title, text, *args):
        asked.append((title, text))
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(loader.QMessageBox, "question", question)
    assert loader.RibxLoader().ask_lookup(2) is False
    title, text = asked[0]
    assert title == "BEFDSS Viewer & Controle"
    assert text == (
        "2 leidingen zonder bruikbare ligging. Putten opzoeken in de Rioolinventaris "
        "Vlaanderen (alleen straat en plaats worden verstuurd)?"
    )


def test_report_names_plugin(qgis_app, tmp_path):
    from befdss_viewer.core.report import write_report
    from befdss_viewer.plugin import plugin_version

    result = _loaded(tmp_path)
    out = tmp_path / "a_controle.html"
    write_report(result.rf, result.findings, out, plugin_version())
    html = out.read_text(encoding="utf-8")
    assert "Gemaakt met BEFDSS Viewer &amp; Controle versie 0.1.0" in html
    assert "vervangt geen toets tegen het BEFDSS-schema" in html
    assert "BEFDSS 02_01 DP" in html
