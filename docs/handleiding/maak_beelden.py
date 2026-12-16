"""Schermafdrukken voor de BEFDSS-handleiding, gemaakt in een echte QGIS met de voorbeelddata.

Draai in een Xephyr-venster met een eigen profiel, zoals de handtest (uitleg bovenin
scripts/handtest.py), met de BEFDSS Viewer aan:

    HANDLEIDING_BEFDSS=<voorbeeld.xml> HANDLEIDING_UIT=<map> \\
      qgis --nologo --noversioncheck --profiles-path <profielmap> \\
      --code docs/handleiding/maak_beelden.py

Zet het project in Lambert 72 met de GRB-basiskaart grijs van Digitaal Vlaanderen eronder,
laadt de BEFDSS, beantwoordt de vraag naar de Rioolinventaris met Ja (alleen straat en
plaats van de verzonnen voorbeeldstraat gaan naar buiten) en bewaart per onderdeel een PNG
in de uitvoermap. Het rapport komt als HTML naast de BEFDSS. Fouten staan in `log.txt`;
exitcode 0 als alles gelukt is.
"""

import os
import time
import traceback
from pathlib import Path

import qgis.utils
from qgis.core import (
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsFeatureRequest,
    QgsProject,
    QgsRasterLayer,
    QgsRectangle,
)
from qgis.gui import QgsNewHttpConnection
from qgis.PyQt.QtCore import QCoreApplication, QPoint, Qt, QTimer
from qgis.PyQt.QtGui import QColor, QPainter, QPixmap
from qgis.PyQt.QtTest import QTest
from qgis.PyQt.QtWidgets import QApplication, QDockWidget, QLineEdit, QMessageBox

BEFDSS = Path(os.environ["HANDLEIDING_BEFDSS"])
OUT = Path(os.environ["HANDLEIDING_UIT"])
GRB_URL = "https://geo.api.vlaanderen.be/GRB/wmts"
GRB = (
    "contextualWMSLegend=0&crs=EPSG:31370&dpiMode=7&featureCount=10&format=image/png"
    "&layers=grb_bsk_grijs&styles=&tileMatrixSet=BPL72VL"
    f"&url={GRB_URL}?request%3DGetCapabilities%26service%3DWMTS"
)
KEEP_DOCKS = {"Layers", "BefdssObservationDock", "BefdssChecksDock"}


def _wait(done, timeout: float = 180.0) -> bool:
    end = time.time() + timeout
    while not done() and time.time() < end:
        QCoreApplication.processEvents()
        time.sleep(0.02)
    return bool(done())


def _pause(seconds: float) -> None:
    end = time.time() + seconds
    _wait(lambda: time.time() > end, seconds + 1)


def _settle(extra: float = 1.0) -> None:
    """Laat de kaart tekenen, ook de tegels van de achtergrondkaart."""
    canvas = qgis.utils.iface.mapCanvas()
    for _ in range(2):
        canvas.refresh()
        _pause(0.3)
        _wait(lambda: not canvas.isDrawing(), 60.0)
        _pause(extra)


def _save(widget_or_pixmap, name: str) -> None:
    pixmap = widget_or_pixmap
    if not isinstance(pixmap, QPixmap):
        pixmap = widget_or_pixmap.grab()
    pixmap.save(str(OUT / name))


def _answer_lookup() -> None:
    """Bewaar de vraag naar de Rioolinventaris als beeld en antwoord Ja."""
    box = QApplication.activeModalWidget()
    if not isinstance(box, QMessageBox):
        QTimer.singleShot(200, _answer_lookup)
        return
    _save(box, "rioolinventaris-vraag.png")
    box.button(QMessageBox.StandardButton.Yes).click()


def _feature(layer, expression: str):
    return next(layer.getFeatures(QgsFeatureRequest().setFilterExpression(expression)))


def _menu() -> QPixmap:
    """Het submenu van de plugin onder Plugins, als beeld."""
    menu = qgis.utils.iface.pluginMenu()
    for action in menu.actions():
        if action.menu() and "BEFDSS Viewer" in action.text():
            sub = action.menu()
            sub.popup(QPoint(200, 200))
            _pause(0.4)
            pixmap = sub.grab()
            sub.hide()
            return pixmap
    names = [a.text() for a in menu.actions()]
    raise RuntimeError(f"submenu van de plugin niet gevonden in {names}")


def _toolbar(plugin) -> QPixmap:
    """De twee knoppen van de plugin naast elkaar."""
    bar = qgis.utils.iface.pluginToolBar()
    pixmaps = [
        bar.widgetForAction(a).grab()
        for a in (plugin.open_action, plugin.identify_action)
    ]
    width = sum(p.width() for p in pixmaps) + 4
    height = max(p.height() for p in pixmaps)
    out = QPixmap(width, height)
    out.fill(QColor("#f0f0f0"))
    painter = QPainter(out)
    x = 0
    for p in pixmaps:
        painter.drawPixmap(x, 0, p)
        x += p.width() + 4
    painter.end()
    return out


def _connection_dialog() -> None:
    """Het venster voor een nieuwe WMS/WMTS-verbinding, ingevuld voor het GRB."""
    dialog = QgsNewHttpConnection(
        qgis.utils.iface.mainWindow(), QgsNewHttpConnection.ConnectionWms, "WMS"
    )
    fields = {e.objectName(): e for e in dialog.findChildren(QLineEdit)}
    fields["txtName"].setText("GRB Digitaal Vlaanderen")
    fields["txtUrl"].setText(GRB_URL)
    dialog.show()
    _pause(0.5)
    _save(dialog, "wmts-verbinding.png")
    dialog.reject()


def _extent(layer, refs: list[str], margin: float) -> QgsRectangle:
    """Het kader om de leidingen `refs`, met een rand."""
    rect = QgsRectangle()
    rect.setMinimal()
    for ref in refs:
        rect.combineExtentWith(
            _feature(layer, f"\"pipe_ref\" = '{ref}'").geometry().boundingBox()
        )
    rect.grow(margin)
    return rect


def run() -> None:
    iface = qgis.utils.iface
    plugin = qgis.utils.plugins["befdss_viewer"]
    plugin.open_url = lambda url: True
    window = iface.mainWindow()
    window.showNormal()
    window.resize(1400, 860)
    for dock in window.findChildren(QDockWidget):
        if dock.objectName() not in KEEP_DOCKS:
            dock.hide()
    project = QgsProject.instance()
    project.setCrs(QgsCoordinateReferenceSystem("EPSG:31370"))
    background = QgsRasterLayer(GRB, "GRB-basiskaart grijs", "wms")
    if not background.isValid():
        raise RuntimeError("GRB-basiskaart laadt niet")
    project.addMapLayer(background)
    _save(_toolbar(plugin), "knoppen.png")
    _save(_menu(), "menu.png")
    _connection_dialog()

    QTimer.singleShot(300, _answer_lookup)
    plugin.loader.open(BEFDSS)
    if not _wait(lambda: plugin.result is not None and not plugin.loader.busy):
        raise RuntimeError("BEFDSS niet geladen")
    window.resizeDocks([plugin.checks_dock], [250], Qt.Orientation.Vertical)
    iface.layerTreeView().expandAll()
    project.layerTreeRoot().findLayer(background.id()).setExpanded(False)
    _settle(2.0)
    _save(window, "overzicht.png")

    observations = plugin._layer("Waarnemingen")
    plugin._identified(
        _feature(observations, "\"pipe_ref\" = 'L02' AND \"code\" = 'BBA'")
    )
    window.resizeDocks([plugin.observation_dock], [380], Qt.Orientation.Horizontal)
    _settle()
    _save(plugin.observation_dock, "waarneming.png")
    canvas = iface.mapCanvas()
    canvas.setExtent(_extent(plugin._layer("Leidingen"), ["L02", "L03", "L04"], 12))
    _settle(2.0)
    _save(canvas, "kaart.png")
    _save(window, "waarneming-scherm.png")
    plugin._identified(_feature(observations, "\"source\" = 'signalering'"))
    _pause(0.5)
    _save(plugin.observation_dock, "waarneming-signalering.png")

    table = plugin.checks_dock.table
    plugin.checks_dock.setFloating(True)
    plugin.checks_dock.resize(1180, 330)
    _pause(0.5)
    _save(plugin.checks_dock, "controle.png")
    plugin.checks_dock.setFloating(False)
    _pause(0.5)
    row = next(
        r
        for r in range(table.rowCount())
        if table.item(r, 2).text() == "Foto ontbreekt"
    )
    center = table.visualItemRect(table.item(row, 1)).center()
    QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, pos=center)
    QTest.mouseDClick(table.viewport(), Qt.MouseButton.LeftButton, pos=center)
    _settle(2.0)
    _save(window, "zoom-naar-leiding.png")
    plugin.write_report()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    code = 0
    try:
        run()
        (OUT / "log.txt").write_text("gelukt\n", encoding="utf-8")
    except Exception:  # noqa: BLE001 - elke fout naar het logboek
        (OUT / "log.txt").write_text(traceback.format_exc(), encoding="utf-8")
        code = 1
    # Eerst het project sluiten; met lagen in het project crasht QGIS 3.34 bij afsluiten
    QgsProject.instance().setDirty(False)
    qgis.utils.iface.newProject(False)
    QgsApplication.exit(code)


QTimer.singleShot(2000, main)
