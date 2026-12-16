"""De controle met het profiel van de BEFDSS Viewer."""

from __future__ import annotations

import time

from befdss_viewer.core.befdss import read_befdss
from befdss_viewer.core.checks import (
    build_file_index,
    check_files,
    find_file,
    run_checks,
)
from befdss_viewer.core.geometry import ribx_line
from befdss_viewer.core.report import not_shown_line, summary_line
from tests.befdss_helpers import DEFAULT_FIELDS, befdss, inspection, observation
from tests.helpers import write


def _checks(tmp_path, data: bytes, files=None, **kwargs):
    rf = read_befdss(write(tmp_path, data, "a.xml"))
    lines = {insp.number: ribx_line(insp) for insp in rf.inspections}
    findings = run_checks(rf, files or {}, lines, **kwargs)
    return rf, findings


def _by_check(findings, check: str) -> list[str]:
    return [f.message for f in findings if f.check == check]


def test_zoom_inspection_gives_notice_not_length_warning(tmp_path):
    observations = [
        observation("<BDB>vanuit de put</BDB>", distance="0.00"),
        observation("<BDB>wortels</BDB>", distance="8.78"),
    ]
    data = befdss(inspection(observations=observations, stationary=True), part="S")
    _, findings = _checks(tmp_path, data)
    assert _by_check(findings, "Lengte niet gehaald") == []
    assert _by_check(findings, "Zoominspectie") == [
        "bekeken tot 8,8 van 50,0 m; de rest van de leiding is niet beoordeeld"
    ]
    assert [f.severity for f in findings if f.check == "Zoominspectie"] == ["melding"]


def test_dp_keeps_length_warning(tmp_path):
    data = befdss(inspection(observations=[observation("<BDB>x</BDB>", "8.78")]))
    _, findings = _checks(tmp_path, data)
    assert _by_check(findings, "Lengte niet gehaald")
    assert _by_check(findings, "Zoominspectie") == []


def test_ae_codes_known_bxa_unknown(tmp_path):
    observations = [
        observation("<AEC><AEC_C1_1>A</AEC_C1_1></AEC>"),
        observation("<BXA/>"),
    ]
    _, findings = _checks(tmp_path, befdss(inspection(observations=observations)))
    assert _by_check(findings, "Onbekende hoofdcode") == [
        "BXA staat niet in de lijst van leidingcodes (1 keer)"
    ]


def test_photo_without_extension_found(tmp_path):
    (tmp_path / "P_1.JPG").write_bytes(b"jpg")
    (tmp_path / "film.mpg").write_bytes(b"mpg")
    data = befdss(inspection(observations=[observation("<BDB>x</BDB>", photo="P_1")]))
    rf = read_befdss(write(tmp_path, data, "a.xml"))
    assert check_files(rf, build_file_index(tmp_path, None)) == []


def test_photo_stem_ambiguous_is_missing(tmp_path):
    (tmp_path / "P_1.jpg").write_bytes(b"jpg")
    (tmp_path / "P_1.png").write_bytes(b"png")
    (tmp_path / "film.mpg").write_bytes(b"mpg")
    data = befdss(inspection(observations=[observation("<BDB>x</BDB>", photo="P_1")]))
    rf = read_befdss(write(tmp_path, data, "a.xml"))
    findings = check_files(rf, build_file_index(tmp_path, None))
    assert _by_check(findings, "Foto ontbreekt") == [
        "P_1 niet gevonden naast het BEFDSS-bestand"
    ]


def test_files_found_with_spaces(tmp_path):
    (tmp_path / "a  b.mp4").write_bytes(b"mp4")
    (tmp_path / "F 1.jpg").write_bytes(b"jpg")
    fields = {**DEFAULT_FIELDS, "ABS": "C:\\Films\\a  b.mp4"}
    obs = observation("<BDB>x</BDB>", photo="F 1.jpg")
    rf = read_befdss(write(tmp_path, befdss(inspection(fields, None, [obs])), "a.xml"))
    assert check_files(rf, build_file_index(tmp_path, None)) == []


def test_messages_name_the_file(tmp_path):
    data = befdss(inspection(observations=[observation("<BDB>x</BDB>", photo="a.jpg")]))
    rf = read_befdss(write(tmp_path, data, "a.xml"))
    assert _by_check(check_files(rf, {}), "Foto ontbreekt") == [
        "a.jpg niet gevonden naast het BEFDSS-bestand"
    ]


def test_version_notice_only_for_01_01(tmp_path):
    _, findings = _checks(tmp_path, befdss(inspection()))
    assert _by_check(findings, "Andere versie of tekenset") == []
    _, findings = _checks(tmp_path, befdss(inspection(), version="01_01"))
    assert _by_check(findings, "Andere versie of tekenset") == [
        "BEFDSS 01_01; de controle volgt 02_01"
    ]


def test_latin1_read_without_notice(tmp_path):
    fields = {**DEFAULT_FIELDS, "AAJ": "Kerkstraat é"}
    data = befdss(inspection(fields=fields), encoding="iso-8859-1")
    rf, findings = _checks(tmp_path, data)
    assert rf.inspections[0].header["AAJ"] == "Kerkstraat é"
    assert _by_check(findings, "Andere versie of tekenset") == []


def test_outside_belgium_for_lambert_2008(tmp_path):
    coords = {"AAE": (650000.0, 680000.0), "AAG": (650030.0, 680040.0)}
    _, findings = _checks(tmp_path, befdss(inspection(coords=coords)))
    assert _by_check(findings, "Coördinaat buiten België") == [
        "AAE, AAG buiten het bereik van Lambert 72"
    ]


def test_lookup_note_names_rioolinventaris(tmp_path):
    _, findings = _checks(
        tmp_path, befdss(inspection()), lookup_note="Rioolinventaris niet bereikbaar"
    )
    assert _by_check(findings, "Rioolinventaris niet gebruikt") == [
        "Rioolinventaris niet bereikbaar"
    ]


def test_summary_line(tmp_path):
    observations = [observation("<BDB>a</BDB>"), observation("<BDB>b</BDB>")]
    rf, _ = _checks(tmp_path, befdss(inspection(observations=observations)))
    assert summary_line(rf) == "BEFDSS 02_01 DP (utf-8) · 1 leiding · 2 waarnemingen"


def test_manhole_inspection_not_shown(tmp_path):
    data = befdss(inspection()).replace(
        b"</PIPELINE>",
        b"</PIPELINE><MANHOLE><DIRECT_OPTICAL_MANHOLE_INSPECTION/></MANHOLE>",
    )
    rf, _ = _checks(tmp_path, data)
    assert not_shown_line(rf) == "Niet getoond: 1 putinspectie"


def test_photo_stems_found_quickly(tmp_path):
    # Een grote levering zonder extensies in PHOTO_REF, zoals het officiële voorbeeld
    for i in range(2000):
        (tmp_path / f"P_{i:05d}.jpg").write_bytes(b"")
    files = build_file_index(tmp_path, None)
    start = time.perf_counter()
    found = [find_file(files, f"P_{i:05d}") for i in range(2000)]
    assert time.perf_counter() - start < 1.0
    assert found[7] == tmp_path / "P_00007.jpg" and None not in found
