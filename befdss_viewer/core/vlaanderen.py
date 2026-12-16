"""Ontbrekende ligging opzoeken in de Rioolinventaris Vlaanderen (VMM), in Lambert 72.

Werkwijze (keuze UrbanVue): de straat (AAJ) en de plaats
(AAN) gaan naar de adreszoeker van Digitaal Vlaanderen; rond elke gevonden plek vraagt
de plugin de putten in een kader van 350 m op bij de WFS van de VMM, en koppelt die
hier, op de eigen computer, aan de putnummers (AAD en AAF). De streng tussen twee
putten komt uit dezelfde WFS.

Naar buiten gaan dus alleen straat, plaats en kaders in Lambert 72; nooit een
putnummer, de leiding (AAA), de opdrachtgever (AAM) of een bestand. De
Rioolinventaris-dienst van Digitaal Vlaanderen (versie 2023) gebruikt de plugin niet:
die gaf in een proef van UrbanVue een verkeerde streng.
"""

from __future__ import annotations

import math
import urllib.parse
from dataclasses import dataclass

from .geometry import MIN_PIPE_M, line_length
from .lookup import Fetch, LookupFailed, length_fits
from .model import Inspection, Line
from .pdok import _lines

GEOLOCATION = "https://geo.api.vlaanderen.be/geolocation/v4/Location"
WFS = "https://rioolinventaris.vmm.be/geoserver/publiek/wfs"
SEARCH_RADIUS_M = 350.0
MAX_PLACES = 25
BOX_MARGIN_M = 5.0
_CRS = "EPSG:31370"
_MANHOLES = "publiek:v_punt_publiek"
_SEWERS = "publiek:v_streng_publiek"


@dataclass(frozen=True)
class Manhole:
    """Een put uit de Rioolinventaris: putnummer van de beheerder en code van de VMM."""

    name: str
    x: float
    y: float
    vmm_code: str


def places(query: str, fetch: Fetch) -> list[tuple[float, float]]:
    """De plekken (Lambert 72) die de adreszoeker bij een straat en plaats vindt."""
    url = f"{GEOLOCATION}?{urllib.parse.urlencode({'q': query, 'c': MAX_PLACES})}"
    found = []
    for item in fetch(url).get("LocationResult") or []:
        location = item.get("Location") or {}
        try:
            found.append(
                (float(location["X_Lambert72"]), float(location["Y_Lambert72"]))
            )
        except (KeyError, TypeError, ValueError):
            continue
    return found


def _features(layer: str, box: tuple[float, ...], fetch: Fetch) -> list[dict]:
    """De objecten van een laag binnen een kader in Lambert 72."""
    query = urllib.parse.urlencode(
        {
            "service": "WFS",
            "version": "2.0.0",
            "request": "GetFeature",
            "typeNames": layer,
            "outputFormat": "application/json",
            "srsName": _CRS,
            "bbox": ",".join(f"{v:.2f}" for v in box) + f",{_CRS}",
        }
    )
    return fetch(f"{WFS}?{query}").get("features") or []


def manholes_near(xy: tuple[float, float], fetch: Fetch) -> list[Manhole]:
    """De putten binnen 350 m (een vierkant kader) rond een plek."""
    x, y = xy
    r = SEARCH_RADIUS_M
    found = []
    for feature in _features(_MANHOLES, (x - r, y - r, x + r, y + r), fetch):
        props = feature.get("properties") or {}
        coords = (feature.get("geometry") or {}).get("coordinates") or []
        if coords and isinstance(coords[0], list):
            coords = coords[0]  # MultiPoint
        try:
            px, py = float(coords[0]), float(coords[1])
        except (IndexError, TypeError, ValueError):
            continue
        name = props.get("id_gp")
        if name:
            found.append(Manhole(str(name), px, py, str(props.get("vmm_code") or "")))
    return found


def sewer_between(a: Manhole, b: Manhole, fetch: Fetch) -> Line | None:
    """De vorm van de streng die put a met put b verbindt, vanaf a.

    Returns:
        De lijn, of None als de Rioolinventaris er geen kent.
    """
    if not a.vmm_code or not b.vmm_code:
        return None
    m = BOX_MARGIN_M
    box = (
        min(a.x, b.x) - m,
        min(a.y, b.y) - m,
        max(a.x, b.x) + m,
        max(a.y, b.y) + m,
    )
    for feature in _features(_SEWERS, box, fetch):
        props = feature.get("properties") or {}
        begin, end = props.get("begin_p"), props.get("eind_p")
        lines = _lines(feature.get("geometry") or {})
        if {begin, end} != {a.vmm_code, b.vmm_code} or not lines or len(lines[0]) < 2:
            continue
        line = lines[0]
        return line if begin == a.vmm_code else line[::-1]
    return None


def _distance(a: Manhole, b: Manhole) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


def _pair(
    insp: Inspection, candidates: dict[str, list[Manhole]]
) -> tuple[Manhole, Manhole] | None:
    """Het paar putten voor AAD en AAF dat het best bij de verwachte lengte past.

    Een putnummer telt eerst precies, anders zonder verschil in hoofdletters.
    """

    def matches(name: str) -> list[Manhole]:
        found = candidates.get(name.lower(), [])
        return [m for m in found if m.name == name] or found

    expected = insp.expected_length
    pairs = [
        (a, b)
        for a in matches(insp.node1 or "")
        for b in matches(insp.node2 or "")
        if a.vmm_code != b.vmm_code and length_fits(_distance(a, b), expected)
    ]
    if not pairs:
        return None
    return min(pairs, key=lambda ab: abs(_distance(*ab) - (expected or 0.0)))


def _locate_street(
    street: str,
    place: str | None,
    group: list[Inspection],
    fetch: Fetch,
    lines: dict[int, Line],
    notes: list[str],
) -> None:
    """Zoek de leidingen van één straat, plek voor plek, tot alle gevonden zijn."""
    found = places(f"{street}, {place}" if place else street, fetch)
    if not found and place:
        found = places(street, fetch)
        notes.append(
            f"{street}, {place}: plaats niet gevonden in de adreszoeker; "
            "gezocht op alleen de straat"
        )
    candidates: dict[str, list[Manhole]] = {}
    seen: set[tuple[str, float, float]] = set()
    pending = list(group)
    for xy in found[:MAX_PLACES]:
        for manhole in manholes_near(xy, fetch):
            key = (manhole.name, manhole.x, manhole.y)
            if key not in seen:
                seen.add(key)
                candidates.setdefault(manhole.name.lower(), []).append(manhole)
        for insp in list(pending):
            pair = _pair(insp, candidates)
            if pair is None:
                continue
            pending.remove(insp)
            a, b = pair
            line = sewer_between(a, b, fetch) or [(a.x, a.y), (b.x, b.y)]
            if line_length(line) >= MIN_PIPE_M:
                lines[insp.number] = line
        if not pending:
            break


def locate(
    inspections: list[Inspection], fetch: Fetch
) -> tuple[dict[int, Line], list[str]]:
    """Zoek de ligging van leidingen via straat, plaats en hun putten (AAD en AAF).

    Returns:
        Per inspectienummer de gevonden lijn, van AAD naar AAF; leidingen zonder
        bruikbare uitkomst ontbreken. Daarnaast de meldingen (plaats niet gevonden).

    Raises:
        LookupFailed: De dienst gaf geen antwoord (of `LookupCancelled`); `partial`
            bevat de lijnen die al gevonden waren.
    """
    streets: dict[tuple[str, str | None], list[Inspection]] = {}
    for insp in inspections:
        street = (insp.header.get("AAJ") or "").strip()
        if not street or not insp.node1 or not insp.node2:
            continue
        place = (insp.header.get("AAN") or "").strip() or None
        streets.setdefault((street, place), []).append(insp)
    lines: dict[int, Line] = {}
    notes: list[str] = []
    try:
        for (street, place), group in streets.items():
            _locate_street(street, place, group, fetch, lines, notes)
    except LookupFailed as exc:
        raise type(exc)(str(exc), partial=lines) from exc
    return lines, list(dict.fromkeys(notes))
