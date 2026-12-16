"""BEFDSS Viewer & Controle: QGIS-plugin voor BEFDSS-bestanden (DP en S)."""

from __future__ import annotations


def classFactory(iface):  # noqa: N802 - naam die QGIS verwacht
    """Startpunt voor QGIS; importeert de plugin pas hier, zodat de kern zonder QGIS
    werkt."""
    from .plugin import RibxViewerPlugin

    return RibxViewerPlugin(iface)
