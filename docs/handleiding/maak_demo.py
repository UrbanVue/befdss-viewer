#!/usr/bin/env python3
"""Maak de verzonnen voorbeelddata voor de BEFDSS-handleiding: bestand, foto's, films.

Alles is verzonnen: putnummers, leidingen, waarnemingen en beelden. De leidingen liggen
langs een gewone woonstraat in Vlaanderen (Molenstraat, Zulte), zodat de GRB-basiskaart
er iets onder laat zien. De foto's zijn getekend, met dezelfde functies als de
RibX-handleiding (basis_demo.py naast dit script).

Elke leiding laat iets anders zien:

    L01  in orde, met een foto en een film
    L02  doorlopende waarneming en een signalering van UrbanVue (ruit op de kaart)
    L03  zoominspectie (S): maar een stuk bekeken, de melding Zoominspectie
    L04  foto ontbreekt (rood)
    L05  onbekende code (tikfout BAX) en film ontbreekt (rood)
    L06  zonder coördinaten: de vraag naar de Rioolinventaris, putten niet gevonden
    L07  in orde

Gebruik: python maak_demo.py [uitvoermap]   (standaard build/handleiding/demo)

Exit-codes: 0 gelukt, 30 schrijven mislukt.
"""

from __future__ import annotations

import importlib.util
import logging
import math
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "build" / "handleiding" / "demo"
STREET_NAME, PLACE = "Molenstraat", "Zulte"
# Hartlijn van de straat in Lambert 72 (EPSG:31370), uit het Wegenregister van
# Digitaal Vlaanderen, vereenvoudigd; de adreszoeker geeft alleen een punt per straat
STREET = [
    (86352.0, 180464.0),
    (86371.7, 180571.5),
    (86381.5, 180609.6),
    (86392.2, 180677.0),
    (86412.6, 180779.8),
]
# Putten op afstand langs de straat (m), zoals in de RibX-handleiding
CHAINAGE = [0.0, 45.0, 90.0, 126.2, 167.0, 208.3, 253.0, 298.4]
SIGNAL = "Signalering UrbanVue, niet gekeurd door een inspecteur"

log = logging.getLogger("maak_demo")


def _ribx_demo():
    """De tekenfuncties van de RibX-handleiding (draw_pipe, add_overlay, write_film)."""
    path = Path(__file__).resolve().parent / "basis_demo.py"
    spec = importlib.util.spec_from_file_location("ribx_maak_demo", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _point_at(distance: float) -> tuple[float, float]:
    """Punt op de hartlijn op de gegeven afstand vanaf het begin."""
    for (x1, y1), (x2, y2) in zip(STREET, STREET[1:]):
        length = math.hypot(x2 - x1, y2 - y1)
        if distance <= length + 1e-6:
            t = distance / length
            return round(x1 + t * (x2 - x1), 2), round(y1 + t * (y2 - y1), 2)
        distance -= length
    return STREET[-1]


# Waarnemingen per leiding: (code, afstand, inhoud van het code-element,
# doorlopend (TYPE, CODE) of None, foto-soort of None)
PIPES = [
    {
        "film": "L01.mp4",
        "obs": [
            ("BCD", 0.0, "", None, None),
            (
                "BAB",
                8.3,
                "<C1>A</C1><C2>A</C2><CL1>11</CL1><CL2>01</CL2>",
                None,
                "scheur",
            ),
            (
                "BCA",
                21.4,
                "<C1>A</C1><Q1>MM:150</Q1><CL1>03</CL1>",
                None,
                "aansluiting",
            ),
            ("BCE", None, "", None, None),
        ],
    },
    {
        "film": "L02.mp4",
        "obs": [
            ("BCD", 0.0, "", None, None),
            ("BBA", 12.4, "<C1>B</C1><C2>A</C2><CL1>12</CL1>", ("A", "1"), "wortels"),
            ("BBA", 16.9, "<C1>B</C1><C2>A</C2><CL1>12</CL1>", ("B", "1"), None),
            (
                "BDB",
                30.2,
                f"{SIGNAL}: BAF oppervlakteschade. Aantasting van de wand op 9 uur.",
                None,
                "aantasting",
            ),
            ("BCE", None, "", None, None),
        ],
    },
    {
        "film": "L03.mp4",
        "stationary": True,
        "obs": [
            ("BCD", 0.0, "", None, None),
            (
                "BBC",
                9.5,
                "<C1>A</C1><Q1>PERCENTAGE:10</Q1><CL1>06</CL1>",
                None,
                "afzetting",
            ),
        ],
    },
    {
        "film": "L04.mp4",
        "obs": [
            ("BCD", 0.0, "", None, None),
            ("BAB", 18.0, "<C1>B</C1><C2>A</C2><CL1>02</CL1>", None, "ontbreekt"),
            ("BCE", None, "", None, None),
        ],
    },
    {
        "film": "L05.mp4",
        "film_missing": True,
        "obs": [
            ("BCD", 0.0, "", None, None),
            ("BAX", 22.6, "<CL1>04</CL1>", None, "buis"),
            ("BCE", None, "", None, None),
        ],
    },
    {
        "film": "L06.mp4",
        "no_coords": True,
        "obs": [
            ("BCD", 0.0, "", None, None),
            ("BAJ", 2.4, "<C1>A</C1><Q1>MM:20</Q1>", None, None),
            ("BCE", None, "", None, None),
        ],
    },
    {
        "film": "L07.mp4",
        "obs": [
            ("BCD", 0.0, "", None, None),
            ("BAJ", 24.0, "<C1>A</C1><Q1>MM:15</Q1>", None, "verbinding"),
            ("BCE", None, "", None, None),
        ],
    },
]


def _xml(tag: str, text: object) -> str:
    return f"<{tag}>{text}</{tag}>"


def _position(tag: str, xy: tuple[float, float]) -> str:
    return (
        f"<{tag}><X_POSITION>{xy[0]:.2f}</X_POSITION>"
        f"<Y_POSITION>{xy[1]:.2f}</Y_POSITION></{tag}>"
    )


def _code(code: str, inner: str, node: str | None) -> str:
    """Het code-element: <C1> wordt <CODE_C1_1>, <Q1>MM:150</Q1> een maat in mm."""
    if code in ("BCD", "BCE"):
        return _xml(code, _xml(f"{code}_C1_1", "A") + _xml(f"{code}_Q1_1", node))
    if not inner.startswith("<"):
        return _xml(code, inner)
    parts = []
    for tag, value in _tags(inner):
        if tag.startswith("C") and tag[1:].isdigit():
            parts.append(_xml(f"{code}_{tag}_1", value))
        elif tag.startswith("Q"):
            unit, number = value.split(":")
            parts.append(_xml(f"{code}_{tag}_1", _xml(f"VALUE_{unit}", number)))
        else:
            parts.append(_xml(tag, value))
    return _xml(code, "".join(parts))


def _tags(inner: str) -> list[tuple[str, str]]:
    """'<C1>A</C1><CL1>11</CL1>' wordt [('C1', 'A'), ('CL1', '11')]."""
    out = []
    while inner:
        tag = inner[1 : inner.index(">")]
        end = f"</{tag}>"
        value = inner[len(tag) + 2 : inner.index(end)]
        out.append((tag, value))
        inner = inner[inner.index(end) + len(end) :]
    return out


def build_befdss() -> tuple[str, list[tuple[str, str, str, float, str]]]:
    """De BEFDSS als tekst plus de foto's: (naam, soort, kop, afstand, code)."""
    blocks = []
    photos = []
    for i, pipe in enumerate(PIPES):
        ref = f"L{i + 1:02d}"
        node1, node2 = f"VB{i + 1:02d}", f"VB{i + 2:02d}"
        xy1, xy2 = _point_at(CHAINAGE[i]), _point_at(CHAINAGE[i + 1])
        length = math.hypot(xy2[0] - xy1[0], xy2[1] - xy1[1])
        positioning = [_xml("AAA", ref), _xml("AAB", node1), _xml("AAD", node1)]
        if not pipe.get("no_coords"):
            positioning.append(_position("AAE", xy1))
        positioning.append(_xml("AAF", node2))
        if not pipe.get("no_coords"):
            positioning.append(_position("AAG", xy2))
        parts = [
            _xml("INSPECTION_IDNR", i + 1),
            _xml("FULL_POSITIONING_FINDING", "".join(positioning)),
            _xml("AAJ", STREET_NAME),
            _xml("AAN", PLACE),
            _xml("ABQ", f"{length:.2f}"),
            _xml("ABS", pipe["film"]),
        ]
        for number, (code, distance, inner, continuous, kind) in enumerate(
            pipe["obs"], start=1
        ):
            distance = round(length, 2) if distance is None else distance
            obs = [
                _xml("OBSERVATION_IDNR", number),
                _xml("INSPECTION_IDNR", i + 1),
                _xml("LONGITUDINAL_LOCATION", f"{distance:.2f}"),
            ]
            if continuous:
                obs.append(
                    _xml(
                        "CONTINUOUS_DEFECT",
                        _xml("TYPE", continuous[0]) + _xml("CODE", continuous[1]),
                    )
                )
            if kind:
                suffix = "_signalering" if inner.startswith(SIGNAL) else ""
                name = f"{ref}{suffix}_{number}.jpg"
                obs.append(_xml("PHOTO_REF", name))
                photos.append((name, kind, f"{ref}  {node1} > {node2}", distance, code))
            seconds = int(distance * 3)
            obs.append(_xml("VIDEO_REF", f"00:{seconds // 60:02d}:{seconds % 60:02d}"))
            node = node1 if code == "BCD" else node2
            obs.append(_code(code, inner, node))
            parts.append(_xml("DIRECT_OPTICAL_PIPELINE_OBSERVATION", "".join(obs)))
        kind = "STATIONARY" if pipe.get("stationary") else "DIRECT"
        blocks.append(_xml(f"{kind}_OPTICAL_PIPELINE_INSPECTION", "".join(parts)))
    text = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<INSPECTION xmlns="http://www.brrc.be"><PIPELINE>\n'
        + "\n".join(blocks)
        + "\n</PIPELINE></INSPECTION>\n"
    )
    return text, photos


def build(out: Path) -> Path:
    """Schrijf BEFDSS, foto's en films naar `out` en geef het pad van de BEFDSS."""
    demo = _ribx_demo()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    text, photos = build_befdss()
    path = out / "voorbeeld.xml"
    path.write_text(text, encoding="utf-8")
    for seed, (name, kind, top, distance, code) in enumerate(photos):
        if kind == "ontbreekt":
            continue
        img = demo.add_overlay(demo.draw_pipe(kind, seed), top, distance, code)
        img.save(out / name, quality=88)
    first_photo = out / photos[0][0]
    for pipe in PIPES:
        if not pipe.get("film_missing"):
            demo.write_film(first_photo, out / pipe["film"])
    return path


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    try:
        path = build(out)
    except (OSError, subprocess.CalledProcessError) as exc:
        log.error("Voorbeelddata maken mislukt: %s", exc)
        return 30
    log.info("%s", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
