"""De BEFDSS-lezer: DP en S, 02_01 en 01_01, naar het gedeelde model."""

from __future__ import annotations

import pytest

from befdss_viewer.core.befdss import BefdssError, read_befdss
from tests.befdss_helpers import DEFAULT_FIELDS, befdss, inspection, observation
from tests.helpers import ribx, write, zb_a


def _read(tmp_path, data: bytes):
    return read_befdss(write(tmp_path, data, "a.xml"))


def _one_observation(tmp_path, code_xml: str, **kwargs):
    rf = _read(
        tmp_path, befdss(inspection(observations=[observation(code_xml, **kwargs)]))
    )
    return rf.inspections[0].observations[0]


def test_reads_dp_header_and_coordinates(tmp_path):
    rf = _read(tmp_path, befdss(inspection()))
    insp = rf.inspections[0]
    assert (rf.version, rf.part) == ("BEFDSS 02_01", "DP")
    assert (insp.pipe_ref, insp.start_node, insp.node1, insp.node2) == (
        "L1",
        "P1",
        "P1",
        "P2",
    )
    assert insp.node1_xy == (150000.0, 200000.0)
    assert insp.node2_xy == (150030.0, 200040.0)
    assert insp.video_file == "film.mpg"
    assert insp.number == 1
    assert not insp.stationary


def test_stationary_without_distance(tmp_path):
    obs = observation("<BDB>vanuit de put</BDB>", distance=None)
    rf = _read(
        tmp_path, befdss(inspection(observations=[obs], stationary=True), part="S")
    )
    insp = rf.inspections[0]
    assert rf.part == "S"
    assert insp.stationary
    assert insp.observations[0].distance is None


def test_version_01_01_from_structure(tmp_path):
    obs = observation("<BDB>start</BDB>", idnr="PIPELINE_IDNR")
    data = befdss(inspection(observations=[obs], idnr="PIPELINE_IDNR"), schema=False)
    rf = _read(tmp_path, data)
    assert (rf.version, rf.part) == ("BEFDSS 01_01", "DP")
    assert len(rf.inspections[0].observations) == 1


def test_version_02_01_without_schema(tmp_path):
    assert _read(tmp_path, befdss(inspection(), schema=False)).version == "BEFDSS 02_01"


def test_version_from_windows_schema_path(tmp_path):
    data = befdss(inspection()).replace(
        b"http://www.brrc.be BEFDSS_02_01_DP.xsd",
        b"http://www.brrc.be\nC:\\Users\\fp\\BEFDSS_01_01\\BEFDSS_01_01_DP.xsd",
    )
    assert _read(tmp_path, data).version == "BEFDSS 01_01"


def test_observation_fields(tmp_path):
    code = (
        "<BCA><BCA_C1_1>E</BCA_C1_1><BCA_C2_1>A</BCA_C2_1>"
        "<BCA_Q1_1><VALUE_MM>150</VALUE_MM></BCA_Q1_1><CL1>2</CL1></BCA>"
    )
    obs = _one_observation(tmp_path, code, distance="0.90", photo="F1.jpg")
    assert (obs.code, obs.char1, obs.char2) == ("BCA", "E", "A")
    assert (obs.quant1, obs.clock1, obs.distance) == ("150 mm", "2", 0.9)
    assert (obs.photo, obs.video, obs.video_time) == ("F1.jpg", "film.mpg", "00:00:10")
    assert obs.source == "inspector"


@pytest.mark.parametrize(
    ("code", "quant1", "quant2"),
    [
        (
            "<BAA><BAA_C1_1>A</BAA_C1_1><BAA_Q1_1>"
            "<VALUE_PERCENTAGE>40</VALUE_PERCENTAGE></BAA_Q1_1></BAA>",
            "40 %",
            None,
        ),
        (
            "<BAJ><BAJ_C1_1>C</BAJ_C1_1><BAJ_Q1_3><VALUE_DEGREES>2.8</VALUE_DEGREES>"
            "</BAJ_Q1_3></BAJ>",
            "2,8°",
            None,
        ),
        (
            "<BAB><BAB_C1_1>A</BAB_C1_1><BAB_Q1_2>"
            "<VALUE_MM_DECIMAL>0.5</VALUE_MM_DECIMAL></BAB_Q1_2></BAB>",
            "0,5 mm",
            None,
        ),
        (
            "<BCD><BCD_C1_1>A</BCD_C1_1><BCD_Q1_2>node-nr1</BCD_Q1_2><BCD_Q2_2>"
            "<X_POSITION>218104.200000</X_POSITION>"
            "<Y_POSITION>180422.50000</Y_POSITION></BCD_Q2_2></BCD>",
            "node-nr1",
            "218.104,20; 180.422,50",
        ),
    ],
)
def test_units_and_coordinate(tmp_path, code, quant1, quant2):
    obs = _one_observation(tmp_path, code)
    assert (obs.quant1, obs.quant2) == (quant1, quant2)


def test_general_remark_and_signal(tmp_path):
    signal = observation("<BDB>Signalering UrbanVue, niet gekeurd: BBC</BDB>")
    start = observation("<BDB>start</BDB>")
    rf = _read(tmp_path, befdss(inspection(observations=[signal, start])))
    first, second = rf.inspections[0].observations
    assert (first.code, first.remark) == (
        "BDB",
        "Signalering UrbanVue, niet gekeurd: BBC",
    )
    assert first.source == "signalering"
    assert (second.remark, second.source) == ("start", "inspector")


def test_model_comment_is_signal(tmp_path):
    note = "UrbanVue-model: aansluiting, score 0.75; vaste waarde: BCA_C1_1"
    model = observation(f"<!-- {note} --><BCA><BCA_C1_1>G</BCA_C1_1></BCA>")
    own = observation("<!-- UrbanVue-model: wortels --><BDB>eigen tekst</BDB>")
    other = observation("<!-- iets anders --><BDB>x</BDB>")
    rf = _read(tmp_path, befdss(inspection(observations=[model, own, other])))
    first, second, third = rf.inspections[0].observations
    assert (first.code, first.char1, first.remark) == ("BCA", "G", note)
    assert first.source == "signalering"
    assert (second.remark, second.source) == ("eigen tekst", "signalering")
    assert (third.remark, third.source) == ("x", "inspector")


def test_code_with_comment(tmp_path):
    code = (
        "<BDC><BDC_C1_2><CODE_WITH_COMMENT>Z</CODE_WITH_COMMENT>"
        "<COMMENT>loopt vast</COMMENT></BDC_C1_2></BDC>"
    )
    obs = _one_observation(tmp_path, code)
    assert (obs.code, obs.char1, obs.remark) == ("BDC", "Z", "loopt vast")


def test_continuous_leading_zero(tmp_path):
    code = "<BBA><BBA_C1_1>A</BBA_C1_1></BBA>"
    begin = observation(code, distance="6.20", continuous=("A", "01"))
    end = observation(code, distance="9.20", continuous=("B", "01"))
    rf = _read(tmp_path, befdss(inspection(observations=[begin, end])))
    first, second = rf.inspections[0].observations
    assert (first.continuous, second.continuous) == ("A1", "B1")
    assert first.until == 9.2


def test_header_code_fields_flattened(tmp_path):
    extra = (
        "<AAL><AAL_CODE1_3><CODE_WITH_GENERAL_REMARK>Z</CODE_WITH_GENERAL_REMARK>"
        "<ADE>tekst</ADE></AAL_CODE1_3></AAL>"
        "<ABH><NAME_INSPECTOR>V_001</NAME_INSPECTOR>"
        "<NAME_INSPECTORS_COMPANY>Labo X</NAME_INSPECTORS_COMPANY></ABH>"
        "<ACA><ACA_CODE1_1>A</ACA_CODE1_1></ACA>"
        "<AAJ/>"
    )
    fields = {**DEFAULT_FIELDS, "AAM": "Gemeente X", "ABQ": "30.50", "AAT": "1"}
    insp = _read(
        tmp_path, befdss(inspection(fields=fields, extra_xml=extra))
    ).inspections[0]
    assert insp.header["AAL"] == "Z (tekst)"
    assert insp.header["ABH"] == "V_001, Labo X"
    assert insp.header["ACA"] == "A"
    assert "AAJ" in insp.empty_fields
    assert (insp.authority, insp.expected_length) == ("Gemeente X", 30.5)
    assert insp.is_connection


def test_more_inspections(tmp_path):
    data = befdss(inspection(), inspection(stationary=True), schema=False)
    rf = _read(tmp_path, data)
    assert [i.number for i in rf.inspections] == [1, 2]
    assert rf.part == "DP en S"


def test_paths_and_spaces(tmp_path):
    fields = {**DEFAULT_FIELDS, "ABS": "a  b.mp4"}
    coords = {"AAE": ("157093,32", "189598,83"), "AAG": (150030.0, 200040.0)}
    observations = [
        observation("<BDB>x</BDB>", photo="C:\\Fotos\\P_1.jpg"),
        observation("<BDB>y</BDB>", photo="P_2"),
    ]
    data = befdss(inspection(fields=fields, coords=coords, observations=observations))
    insp = _read(tmp_path, data).inspections[0]
    assert insp.video_file == "a  b.mp4"
    assert insp.node1_xy == (157093.32, 189598.83)
    assert [o.photo for o in insp.observations] == ["P_1.jpg", "P_2"]


def test_unknown_code_kept(tmp_path):
    assert _one_observation(tmp_path, "<BAX/>").code == "BAX"


def test_rejects_ribx(tmp_path):
    with pytest.raises(BefdssError) as exc:
        read_befdss(write(tmp_path, ribx(zb_a())))
    assert (
        str(exc.value) == "Geen BEFDSS: dit is een RibX; open het met de RibX Viewer."
    )


@pytest.mark.parametrize(
    ("kwargs", "body", "message"),
    [
        (
            {"root": "PIPELINE_INVENTORY_DATA"},
            "",
            "Geen leidinginspectie: een inventaris (IDP of IDM) leest de plugin niet.",
        ),
        (
            {"group": "MANHOLE"},
            "<DIRECT_OPTICAL_MANHOLE_INSPECTION/>",
            "Geen leidinginspectie: een putinspectie (M) leest de plugin niet.",
        ),
        (
            {},
            "<INDIRECT_OPTICAL_PIPELINE_INSPECTION/>",
            "Geen leidinginspectie: alleen DP en S leest de plugin.",
        ),
        ({"root": "ANDERS"}, "", "Geen BEFDSS: het bestand begint met <ANDERS>."),
    ],
)
def test_rejects_other_parts(tmp_path, kwargs, body, message):
    with pytest.raises(BefdssError) as exc:
        _read(tmp_path, befdss(body, **kwargs))
    assert str(exc.value) == message


def test_other_inspection_counted_next_to_dp(tmp_path):
    data = befdss(inspection(), "<INDIRECT_OPTICAL_PIPELINE_INSPECTION/>")
    rf = _read(tmp_path, data)
    assert len(rf.inspections) == 1
    assert rf.other_activities == {"INDIRECT_OPTICAL_PIPELINE_INSPECTION": 1}


def test_empty_doctype_and_bad_xml(tmp_path):
    with pytest.raises(BefdssError, match="^Het bestand is leeg.$"):
        _read(tmp_path, b"")
    doctype = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><INSPECTION/>'
    with pytest.raises(BefdssError) as exc:
        _read(tmp_path, doctype)
    assert str(exc.value) == (
        "Geen BEFDSS: het bestand bevat een DOCTYPE, dat leest de plugin niet."
    )
    with pytest.raises(BefdssError, match=r"^Geen leesbare XML \(regel"):
        _read(tmp_path, b"<INSPECTION><PIPELINE></INSPECTION>")
