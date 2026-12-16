"""Bouwstenen voor synthetische BEFDSS-bestanden (02_01 en 01_01) in de tests."""

from __future__ import annotations

NS = "http://www.brrc.be"
XSI = "http://www.w3.org/2001/XMLSchema-instance"

DEFAULT_FIELDS = {
    "AAA": "L1",
    "AAB": "P1",
    "AAD": "P1",
    "AAF": "P2",
    "ABS": "film.mpg",
}
DEFAULT_COORDS = {"AAE": (150000.0, 200000.0), "AAG": (150030.0, 200040.0)}
_POSITIONING = ("AAA", "AAB", "AAC", "AAD", "AAE", "AAF", "AAG")


def _element(tag: str, text: str) -> str:
    """Een element; lege tekst geeft een leeg element."""
    if text == "":
        return f"<{tag}/>"
    return f"<{tag}>{text}</{tag}>"


def _position(tag: str, value) -> str:
    """Een coördinaat als X_POSITION en Y_POSITION; tekst blijft tekst."""
    x, y = value
    return f"<{tag}><X_POSITION>{x}</X_POSITION><Y_POSITION>{y}</Y_POSITION></{tag}>"


def observation(
    code_xml: str,
    distance="0.00",
    photo=None,
    video="00:00:10",
    continuous=None,
    joint=None,
    idnr="INSPECTION_IDNR",
) -> str:
    """Een waarneming; `distance=None` laat LONGITUDINAL_LOCATION weg (mag in S).

    `continuous` is een paar (TYPE, CODE), bijvoorbeeld ("A", "01").
    """
    parts = ["<OBSERVATION_IDNR>1</OBSERVATION_IDNR>", f"<{idnr}>1</{idnr}>"]
    if distance is not None:
        parts.append(_element("LONGITUDINAL_LOCATION", distance))
    if continuous is not None:
        kind, code = continuous
        parts.append(
            f"<CONTINUOUS_DEFECT><TYPE>{kind}</TYPE><CODE>{code}</CODE>"
            "</CONTINUOUS_DEFECT>"
        )
    if joint is not None:
        parts.append(_element("JOINT", joint))
    if photo is not None:
        parts.append(_element("PHOTO_REF", photo))
    if video is not None:
        parts.append(_element("VIDEO_REF", video))
    parts.append(code_xml)
    inner = "".join(parts)
    tag = "DIRECT_OPTICAL_PIPELINE_OBSERVATION"
    return f"<{tag}>{inner}</{tag}>"


def inspection(
    fields=None,
    coords=None,
    observations=(),
    stationary=False,
    idnr="INSPECTION_IDNR",
    extra_xml="",
) -> str:
    """Een leidinginspectie (DP, of S met `stationary`) als tekst."""
    fields = DEFAULT_FIELDS if fields is None else fields
    coords = DEFAULT_COORDS if coords is None else coords
    positioning = []
    for tag in _POSITIONING:
        if tag in fields:
            positioning.append(_element(tag, fields[tag]))
        if tag in coords:
            positioning.append(_position(tag, coords[tag]))
    parts = [f"<{idnr}>1</{idnr}>"]
    parts.append(
        "<FULL_POSITIONING_FINDING>"
        + "".join(positioning)
        + "</FULL_POSITIONING_FINDING>"
    )
    parts += [_element(t, v) for t, v in fields.items() if t not in _POSITIONING]
    parts.append(extra_xml)
    parts += list(observations)
    kind = "STATIONARY" if stationary else "DIRECT"
    tag = f"{kind}_OPTICAL_PIPELINE_INSPECTION"
    return f"<{tag}>" + "".join(parts) + f"</{tag}>"


def befdss(
    *inspections: str,
    version="02_01",
    part="DP",
    schema=True,
    encoding="utf-8",
    root="INSPECTION",
    group="PIPELINE",
) -> bytes:
    """Een heel BEFDSS-bestand als bytes in de gevraagde tekenset."""
    location = (
        f' xmlns:xsi="{XSI}" xsi:schemaLocation="{NS} BEFDSS_{version}_{part}.xsd"'
        if schema
        else ""
    )
    head = f'<?xml version="1.0" encoding="{encoding}"?>\n'
    body = f'<{root} xmlns="{NS}"{location}><{group}>'
    body += "".join(inspections) + f"</{group}></{root}>"
    return (head + body).encode(encoding)
