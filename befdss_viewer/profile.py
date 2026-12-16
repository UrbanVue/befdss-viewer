"""Wat de BEFDSS Viewer anders doet dan de RibX Viewer.

Naam, bestand, stelsel (Lambert 72), opzoeking (Rioolinventaris Vlaanderen) en de
teksten die daarbij horen. De modules in `core/` en `gui/` lezen ze met
`from ..profile import ...`. Alleen constanten.
"""

from __future__ import annotations

FORMAT = "befdss"
"""Welke lezer en welke opzoeking (zie `gui/loader.py`)."""

TITLE = "BEFDSS Viewer & Controle"
FILE_NAME = "BEFDSS"
FILE_THE = "het BEFDSS-bestand"
FILE_A = "een BEFDSS-bestand"
OPEN_LABEL = "BEFDSS openen..."
# Linux kijkt naar hoofdletters; daarom beide schrijfwijzen en Alle bestanden
FILE_FILTER = "BEFDSS (*.xml *.XML);;Alle bestanden (*)"
DOCK_PREFIX = "Befdss"

CRS = "EPSG:31370"
CRS_NAME = "Lambert 72"
AREA_NAME = "België"
# Gebied van gebruik van EPSG:31370, afgerond
AREA_X = (17_000.0, 298_000.0)
AREA_Y = (20_000.0, 246_000.0)

VERSION = "BEFDSS 02_01"
VERSION_SHORT = "02_01"
# BEFDSS schrijft geen tekenset voor
REQUIRES_UTF8 = False

FILE_SOURCE = "befdss"
LOOKUP_NAME = "Rioolinventaris"
LOOKUP_SOURCE = "rioolinventaris"
LOOKUP_QUESTION = (
    "Putten opzoeken in de Rioolinventaris Vlaanderen "
    "(alleen straat en plaats worden verstuurd)?"
)
LOOKUP_NOTE_CHECK = "Plaats niet gevonden"
NO_LOCATION = (
    "geen bruikbare ligging in het bestand (AAE en AAG) en niet uit de "
    "Rioolinventaris"
)

SCOPE_NOTE = (
    "Deze controle is een praktische leveringscheck en vervangt geen toets tegen "
    "het BEFDSS-schema."
)

# Gelijk aan befdss.SIGNAL_SOURCE
SIGNAL_SOURCE = "signalering"
SIGNAL_LABEL = "Signalering UrbanVue, niet gekeurd door een inspecteur"
SIGNAL_LEGEND = "signalering UrbanVue"

# Wijzigingen halverwege de leiding (AEA tot en met AEG) staan niet in het GWSW maar
# horen bij BEFDSS; een meting (BXA) kent BEFDSS niet
EXTRA_CODES = frozenset({"AEA", "AEB", "AEC", "AED", "AEE", "AEF", "AEG"})
DROPPED_CODES = frozenset({"BXA"})
GROUP_ALIASES = {"AE": "BD"}
# In het officiële voorbeeld staat PHOTO_REF zonder extensie
PHOTO_STEM_MATCH = True
NOT_SHOWN_ALWAYS = frozenset({"putinspectie"})
