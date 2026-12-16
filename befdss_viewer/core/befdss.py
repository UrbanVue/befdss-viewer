"""Lezer van BEFDSS 02_01 en 01_01, leidinginspecties DP en S, naar het gedeelde model.

BEFDSS (Belgian Exchange Format for Drain and Sewer Systems) is van OCW/BRRC. Een
bestand begint met `INSPECTION`, daarin `PIPELINE` met per leiding een
`DIRECT_OPTICAL_PIPELINE_INSPECTION` (DP) of `STATIONARY_OPTICAL_PIPELINE_INSPECTION`
(S, zoominspectie vanuit de put). De kopvelden heten naar NBN EN 13508-2 (AAA, AAB,
...), de putten staan met hun coördinaten in `FULL_POSITIONING_FINDING`, elke
waarneming heeft één code-element (BAA tot en met BDG, en AEA tot en met AEG).

Lezen gaat streamend, zoals bij RibX, en eerst door `_check_prolog` (zie reader.py).
"""

from __future__ import annotations

import logging
import re

# Zie reader.py: geen externe entiteiten, en _check_prolog weigert elke DOCTYPE
import xml.etree.ElementTree as ET  # nosec B405
from pathlib import Path

from .checks import dutch_number
from .model import Inspection, Observation, ReadError, RibxFile
from .reader import (
    _check_prolog,
    _encoding,
    _file_name,
    _local,
    _number,
    _set_until,
    _text,
)

log = logging.getLogger(__name__)

SIGNAL_MARK = "Signalering UrbanVue"
"""Begin van de opmerking bij een waarneming van het detectiemodel van UrbanVue."""
# Een BEFDSS uit het detectiemodel van UrbanVue zet bij elke waarneming een commentaar
# dat met deze tekst begint; de lezer bewaart het als attribuut met deze sleutel
MODEL_MARK = "UrbanVue-model"
_MODEL_NOTE = "{urn:urbanvue}model"
SIGNAL_SOURCE = "signalering"

_PARTS = {
    "DIRECT_OPTICAL_PIPELINE_INSPECTION": "DP",
    "STATIONARY_OPTICAL_PIPELINE_INSPECTION": "S",
}
_INVENTORY = {"PIPELINE_INVENTORY_DATA", "MANHOLE_INVENTORY_DATA"}
_SCHEMA = re.compile(r"BEFDSS_(\d{2}_\d{2})_([A-Z]+)\.xsd")
_SCHEMA_LOCATION = "{http://www.w3.org/2001/XMLSchema-instance}schemaLocation"
_IDNR = {"INSPECTION_IDNR", "PIPELINE_IDNR"}
_CODE = re.compile(r"[AB][A-Z]{2}")
_CHAR = re.compile(r"[A-Z]{3}_C([12])_\d+")
_QUANT = re.compile(r"[A-Z]{3}_Q([12])_\d+")
_REMARKS = {"COMMENT", "ADE"}
_UNITS = {
    "VALUE_MM": " mm",
    "VALUE_MM_DECIMAL": " mm",
    "VALUE_LESS_THEN_1000_MM": " mm",
    "VALUE_PERCENTAGE": " %",
    "VALUE_DEGREES": "°",
    "VALUE_TEMPERATURE_CELCIUS": " °C",
    "VALUE_PPM": " ppm",
    "VALUE_NUMBER": "",
}


class BefdssError(ReadError):
    """Het bestand is geen leesbaar BEFDSS-bestand; het bericht is voor de gebruiker."""


def _leaves(elem: ET.Element) -> list[tuple[str, str]]:
    """(naam, tekst) van elk blad met tekst onder `elem`, in volgorde."""
    leaves = []
    for item in elem.iter():
        text = _text(item)
        if len(item) == 0 and text is not None:
            leaves.append((_local(item.tag), text))
    return leaves


def _flatten(elem: ET.Element) -> tuple[str | None, str | None]:
    """Een veld met kinderen als (code, toelichting).

    `<CODE_WITH_GENERAL_REMARK>Z</...><ADE>tekst</ADE>` wordt ("Z", "tekst"); andere
    bladen worden met een komma aan elkaar gezet ("V_001, Labo X").
    """
    leaves = _leaves(elem)
    remark = next((text for name, text in leaves if name in _REMARKS), None)
    code = ", ".join(text for name, text in leaves if name not in _REMARKS)
    return code or None, remark


def _xy(elem: ET.Element) -> tuple[float, float] | None:
    """Een punt uit X_POSITION en Y_POSITION (komma of punt als decimaalteken)."""
    values = {_local(child.tag): _number(child.text) for child in elem}
    x, y = values.get("X_POSITION"), values.get("Y_POSITION")
    return (x, y) if x is not None and y is not None else None


def _quantity(elem: ET.Element) -> str | None:
    """Een kwantificering als tekst, met eenheid: '150 mm', '2,8°', of een punt."""
    if len(elem) == 0:
        return _text(elem)
    xy = _xy(elem)
    if xy is not None:
        return f"{dutch_number(xy[0], 2)}; {dutch_number(xy[1], 2)}"
    for name, text in _leaves(elem):
        if name in _UNITS:
            return text.replace(".", ",") + _UNITS[name]
        return text
    return None


def _continuous(elem: ET.Element) -> str | None:
    """TYPE en CODE als 'A1'; een voorloopnul valt weg zoals in RibX."""
    values = {_local(child.tag): _text(child) for child in elem}
    kind, code = values.get("TYPE"), values.get("CODE")
    if not kind or not code:
        return None
    return f"{kind}{int(code)}" if code.isdigit() else f"{kind}{code}"


def _read_observation(elem: ET.Element, insp: Inspection) -> None:
    """Lees één `*_OBSERVATION` met zijn code-element."""
    fields: dict[str, str] = {}
    code_elem: ET.Element | None = None
    continuous = None
    for child in elem:
        tag = _local(child.tag)
        if code_elem is None and _CODE.fullmatch(tag):
            code_elem = child
        elif tag == "CONTINUOUS_DEFECT":
            continuous = _continuous(child)
        elif (text := _text(child)) is None:
            insp.empty_fields.append(tag)
        else:
            fields[tag] = text
    chars: dict[str, str | None] = {}
    quants: dict[str, str | None] = {}
    clocks: dict[str, str | None] = {}
    remark = None
    model_note = elem.get(_MODEL_NOTE)
    if code_elem is not None:
        remark = _text(code_elem) if len(code_elem) == 0 else None
        for part in code_elem:
            name = _local(part.tag)
            if match := _CHAR.fullmatch(name):
                value, note = (_text(part), None) if len(part) == 0 else _flatten(part)
                chars[match.group(1)] = value
                remark = remark or note
            elif match := _QUANT.fullmatch(name):
                quants[match.group(1)] = _quantity(part)
            elif name in ("CL1", "CL2"):
                clocks[name] = _text(part)
            elif name in _REMARKS:
                remark = remark or _text(part)
    insp.observations.append(
        Observation(
            index=len(insp.observations),
            code=_local(code_elem.tag) if code_elem is not None else "",
            char1=chars.get("1"),
            char2=chars.get("2"),
            quant1=quants.get("1"),
            quant2=quants.get("2"),
            remark=remark or model_note,
            clock1=clocks.get("CL1"),
            clock2=clocks.get("CL2"),
            distance=_number(fields.get("LONGITUDINAL_LOCATION")),
            continuous=continuous,
            joint=fields.get("JOINT"),
            photo=_file_name(fields.get("PHOTO_REF")),
            video_time=fields.get("VIDEO_REF"),
            source=(
                SIGNAL_SOURCE
                if model_note or (remark and remark.startswith(SIGNAL_MARK))
                else "inspector"
            ),
        )
    )


def _read_header_field(elem: ET.Element, insp: Inspection) -> None:
    tag = _local(elem.tag)
    if tag == "AAE":
        insp.node1_xy = _xy(elem)
        return
    if tag == "AAG":
        insp.node2_xy = _xy(elem)
        return
    if tag == "AAC":
        # De plaats van de beginput; de ligging komt uit AAE en AAG
        return
    if len(elem):
        code, remark = _flatten(elem)
        text = f"{code} ({remark})" if code and remark else code or remark
    else:
        text = _text(elem)
    if text is None:
        insp.empty_fields.append(tag)
    else:
        insp.header[tag] = text


def _read_inspection(elem: ET.Element, number: int) -> Inspection:
    """Lees één leidinginspectie (DP of S): de kop en de waarnemingen."""
    insp = Inspection(number=number, stationary=_PARTS[_local(elem.tag)] == "S")
    for child in elem:
        tag = _local(child.tag)
        if tag.endswith("_OBSERVATION"):
            _read_observation(child, insp)
        elif tag == "FULL_POSITIONING_FINDING":
            for item in child:
                _read_header_field(item, insp)
        elif tag not in _IDNR:
            _read_header_field(child, insp)
    h = insp.header
    insp.pipe_ref = h.get("AAA")
    insp.start_node = h.get("AAB")
    insp.node1 = h.get("AAD")
    insp.node2 = h.get("AAF")
    insp.expected_length = _number(h.get("ABQ"))
    insp.video_file = _file_name(h.get("ABS"))
    insp.authority = h.get("AAM")
    insp.is_connection = "AAT" in h or "AAV" in h
    for obs in insp.observations:
        obs.video = insp.video_file
    _set_until(insp.observations)
    return insp


def _check_root(tag: str) -> None:
    if tag == "DATA":
        raise BefdssError("Geen BEFDSS: dit is een RibX; open het met de RibX Viewer.")
    if tag in _INVENTORY:
        raise BefdssError(
            "Geen leidinginspectie: een inventaris (IDP of IDM) leest de plugin niet."
        )
    if tag != "INSPECTION":
        raise BefdssError(f"Geen BEFDSS: het bestand begint met <{tag}>.")


def _check_found(rf: RibxFile) -> None:
    """Een bestand met alleen andere inspecties dan DP en S is geen leidinginspectie."""
    if rf.inspections or not rf.other_activities:
        return
    if all("MANHOLE" in tag for tag in rf.other_activities):
        raise BefdssError(
            "Geen leidinginspectie: een putinspectie (M) leest de plugin niet."
        )
    raise BefdssError("Geen leidinginspectie: alleen DP en S leest de plugin.")


def read_befdss(path: Path) -> RibxFile:
    """Lees een BEFDSS-bestand (02_01 of 01_01, DP en S).

    Args:
        path: Pad naar het bestand.

    Returns:
        Het ingelezen bestand; `version` is "BEFDSS 02_01" of "BEFDSS 01_01", `part`
        het deel ("DP", "S" of "DP en S").

    Raises:
        BefdssError: Het bestand is niet te openen, geen XML of geen leidinginspectie.
    """
    path = Path(path)
    schema = None
    parts: dict[str, None] = {}
    old_structure = False
    try:
        _check_prolog(path, "BEFDSS", BefdssError)
        rf = RibxFile(path=path, encoding=_encoding(path))
        depth = 0
        group: ET.Element | None = None
        current: ET.Element | None = None
        # Het bestand is eerst door _check_prolog gegaan (zie de import van ET)
        events = ET.iterparse(path, events=("start", "end", "comment"))  # nosec B314
        for event, elem in events:
            if event == "comment":
                text = (elem.text or "").strip()
                if depth == 4 and current is not None and text.startswith(MODEL_MARK):
                    current.set(_MODEL_NOTE, text)
                continue
            if event == "start":
                depth += 1
                if depth == 1:
                    _check_root(_local(elem.tag))
                    schema = _SCHEMA.search(elem.get(_SCHEMA_LOCATION, ""))
                elif depth == 2:
                    group = elem
                elif depth == 4:
                    current = elem
                continue
            depth -= 1
            if depth != 2:
                continue
            tag = _local(elem.tag)
            if tag in _PARTS:
                parts[_PARTS[tag]] = None
                old_structure |= elem.find("{*}PIPELINE_IDNR") is not None
                rf.inspections.append(_read_inspection(elem, len(rf.inspections) + 1))
            elif tag.endswith("_INSPECTION"):
                rf.other_activities[tag] = rf.other_activities.get(tag, 0) + 1
            if group is not None:
                group.clear()
    except ET.ParseError as exc:
        line, column = exc.position
        raise BefdssError(f"Geen leesbare XML (regel {line}, kolom {column}).") from exc
    except OSError as exc:
        raise BefdssError(
            f"Kan het bestand niet openen: {exc.strerror or exc}."
        ) from exc
    _check_found(rf)
    if schema:
        rf.version, rf.part = f"BEFDSS {schema.group(1)}", schema.group(2)
    else:
        rf.version = "BEFDSS 01_01" if old_structure else "BEFDSS 02_01"
        rf.part = " en ".join(p for p in ("DP", "S") if p in parts) or None
    log.debug("%s: %d inspecties gelezen", path.name, len(rf.inspections))
    return rf
