"""Opzoeken van ligging in de Rioolinventaris Vlaanderen, met een nep-fetch."""

from __future__ import annotations

import urllib.parse

import pytest

from befdss_viewer.core.geometry import line_length
from befdss_viewer.core.lookup import LookupFailed
from befdss_viewer.core.model import Inspection
from befdss_viewer.core.vlaanderen import (
    GEOLOCATION,
    WFS,
    Manhole,
    locate,
    manholes_near,
    places,
    sewer_between,
)

ME1 = (157086.40, 189642.60)
ME2 = (157093.32, 189598.83)
STREET_XY = (157090.0, 189620.0)


def _point(name, xy, code):
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": list(xy)},
        "properties": {"id_gp": name, "vmm_code": code, "pnt_type": "Inspectieput"},
    }


def _sewer(begin, end, coords):
    return {
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": coords},
        "properties": {"begin_p": begin, "eind_p": end, "vmm_code": "S1"},
    }


def _place(xy):
    return {"Location": {"X_Lambert72": xy[0], "Y_Lambert72": xy[1]}}


class FakeFetch:
    """Antwoordt op de vraag (q) aan de adreszoeker en op de laag van de WFS.

    `places` is per vraag een lijst plekken; een vraag die er niet in staat geeft
    niets. `fail_on` is een vraag waarop de dienst faalt.
    """

    def __init__(self, places=None, points=(), sewers=(), fail_on=None):
        self.places = places or {}
        self.points = list(points)
        self.sewers = list(sewers)
        self.fail_on = fail_on
        self.urls: list[str] = []

    def __call__(self, url: str) -> dict:
        self.urls.append(url)
        params = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        if url.startswith(GEOLOCATION):
            if params["q"] == self.fail_on:
                raise LookupFailed("time-out")
            found = self.places.get(params["q"], [])
            return {"LocationResult": [_place(xy) for xy in found]}
        assert url.startswith(WFS)
        if params["typeNames"] == "publiek:v_punt_publiek":
            return {"features": self.points}
        return {"features": self.sewers}


def _insp(number=1, node1="ME1", node2="ME2", street="Kerkstraat", place="Mechelen"):
    header = {"AAA": f"{node1}-{node2}", "AAM": "Opdrachtgever X"}
    if street is not None:
        header["AAJ"] = street
    if place is not None:
        header["AAN"] = place
    return Inspection(
        number=number,
        pipe_ref=header["AAA"],
        node1=node1,
        node2=node2,
        expected_length=43.55,
        authority=header["AAM"],
        header=header,
    )


def _fetch(**kwargs):
    defaults = {
        "places": {"Kerkstraat, Mechelen": [STREET_XY]},
        "points": [_point("ME1", ME1, "V1"), _point("ME2", ME2, "V2")],
    }
    return FakeFetch(**{**defaults, **kwargs})


def test_places_reads_lambert72():
    fetch = _fetch()
    assert places("Kerkstraat, Mechelen", fetch) == [STREET_XY]
    params = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(fetch.urls[0]).query))
    assert params == {"q": "Kerkstraat, Mechelen", "c": "25"}


def test_manholes_near_asks_box_in_lambert72():
    fetch = _fetch()
    found = manholes_near(STREET_XY, fetch)
    assert found[0] == Manhole("ME1", ME1[0], ME1[1], "V1")
    params = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(fetch.urls[0]).query))
    assert params["bbox"] == "156740.00,189270.00,157440.00,189970.00,EPSG:31370"
    assert (params["srsName"], params["outputFormat"]) == (
        "EPSG:31370",
        "application/json",
    )


def test_sewer_between_turns_to_first_manhole():
    middle = [157090.0, 189620.0]
    fetch = _fetch(sewers=[_sewer("V2", "V1", [list(ME2), middle, list(ME1)])])
    a, b = Manhole("ME1", *ME1, "V1"), Manhole("ME2", *ME2, "V2")
    assert sewer_between(a, b, fetch) == [ME1, tuple(middle), ME2]


def test_finds_pair_and_sewer():
    middle = [157091.0, 189620.0]
    fetch = _fetch(sewers=[_sewer("V2", "V1", [list(ME2), middle, list(ME1)])])
    lines, notes = locate([_insp()], fetch)
    assert lines == {1: [ME1, tuple(middle), ME2]}
    assert notes == []


def test_straight_line_without_sewer():
    lines, _ = locate([_insp()], _fetch())
    assert lines == {1: [ME1, ME2]}
    assert line_length(lines[1]) == pytest.approx(44.31, abs=0.01)


def test_falls_back_to_street_only():
    fetch = _fetch(places={"Kerkstraat": [STREET_XY]})
    lines, notes = locate([_insp()], fetch)
    assert 1 in lines
    assert notes == [
        "Kerkstraat, Mechelen: plaats niet gevonden in de adreszoeker; "
        "gezocht op alleen de straat"
    ]


def test_skips_inspection_without_street():
    fetch = _fetch()
    lines, notes = locate([_insp(street=None)], fetch)
    assert (lines, notes, fetch.urls) == ({}, [], [])


def test_never_sends_manhole_names():
    fetch = _fetch()
    locate([_insp()], fetch)
    sent = " ".join(urllib.parse.unquote_plus(url) for url in fetch.urls)
    assert fetch.urls
    for secret in ("ME1", "ME2", "Opdrachtgever"):
        assert secret not in sent


def test_rejects_pair_far_from_expected_length():
    insp = _insp()
    insp.expected_length = 10.0
    lines, _ = locate([insp], _fetch())
    assert lines == {}


def test_keeps_partial_on_error():
    fetch = _fetch(
        places={"Kerkstraat, Mechelen": [STREET_XY]}, fail_on="Dorpsstraat, Mechelen"
    )
    second = _insp(number=2, node1="ME3", node2="ME4", street="Dorpsstraat")
    with pytest.raises(LookupFailed) as exc:
        locate([_insp(), second], fetch)
    assert exc.value.partial == {1: [ME1, ME2]}


def test_case_insensitive_name():
    lines, _ = locate([_insp(node1="me1")], _fetch())
    assert lines == {1: [ME1, ME2]}


def test_one_query_per_street():
    fetch = _fetch()
    lines, _ = locate([_insp(1), _insp(2, node1="ME2", node2="ME1")], fetch)
    assert lines == {1: [ME1, ME2], 2: [ME2, ME1]}
    assert sum(url.startswith(GEOLOCATION) for url in fetch.urls) == 1
