#!/usr/bin/env python3
"""Maak de handleiding befdss_viewer/handleiding.pdf uit de tekst hieronder en de beelden.

De opmaak (huisstijl UrbanVue) komt uit basis_pdf.py naast dit script; de beelden uit
`beelden/` naast dit script (zie README.md hoe je ze opnieuw maakt).

Gebruik: python maak_pdf.py

Exit-codes: 0 gelukt, 30 een beeld of lettertype ontbreekt of schrijven mislukt.
"""

from __future__ import annotations

import importlib.util
import logging
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VERSION = "0.1.0"
DATE = "december 2026"
TITLE = "BEFDSS Viewer & Controle"


def _layout():
    """De opmaak van de RibX-handleiding, met de beelden en de PDF van deze."""
    path = HERE / "basis_pdf.py"
    spec = importlib.util.spec_from_file_location("ribx_maak_pdf", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.IMAGES = HERE / "beelden"
    module.OUT = ROOT / "befdss_viewer" / "handleiding.pdf"
    return module


L = _layout()
p, h1, h2, steps, bullets, url = L.p, L.h1, L.h2, L.steps, L.bullets, L.url
figure, table, box = L.figure, L.table, L.box

log = logging.getLogger("maak_pdf")


def _later_pages(canvas, doc) -> None:
    """Logo rechtsboven, titel linksboven en paginanummer, op elke pagina na de eerste."""
    w, h = L._logo(3)
    canvas.drawImage(
        str(L.LOGO), A4[0] - 2 * cm - w, A4[1] - 1.2 * cm - h, w, h, mask="auto"
    )
    canvas.setFont("Inter", 8)
    canvas.setFillColor(L.MUTED)
    canvas.drawString(2 * cm, A4[1] - 1.2 * cm - h + 2, f"Handleiding {TITLE}")
    L._footer(canvas, doc)


def _step(number: int, text: str) -> Paragraph:
    """Een genummerde stap die na een adres doorloopt."""
    return Paragraph(L._markup(text), L.STYLES["step"], bulletText=f"{number}.")


def _intro() -> list:
    return [
        Spacer(1, 3.2 * cm),
        p(TITLE, "title"),
        Spacer(1, 6),
        p("Handleiding bij de plugin voor QGIS", "subtitle"),
        Spacer(1, 18),
        p(
            "Met deze plugin zet je een BEFDSS-bestand van een rioolinspectie op de "
            "kaart in QGIS, in Lambert 72. Je bekijkt per waarneming de code, de foto en "
            "de film, en je ziet in één lijst wat er aan de levering ontbreekt of niet "
            "klopt. Ontbreekt de ligging van een leiding, dan zoekt de plugin de putten "
            "op in de Rioolinventaris Vlaanderen."
        ),
        figure(
            "waarneming-scherm.png",
            17,
            "De plugin in QGIS: de leidingen op de GRB-basiskaart, rechts een "
            "waarneming met foto, onder de controle.",
        ),
        Spacer(1, 10),
        p(f"Versie {VERSION} · {DATE}", "small"),
        PageBreak(),
        h1("In het kort"),
        p("De plugin doet vier dingen:"),
        *bullets(
            "Hij leest een BEFDSS-bestand van een leidinginspectie: versie 02_01 en "
            "01_01, met rijdende camera (DP) en zoominspectie vanuit de put (S).",
            "Hij zet de leidingen, putten en waarnemingen op de kaart en bewaart ze in "
            "een GeoPackage naast het bestand. Leidingen zonder coördinaten zoekt hij, "
            "als je dat wilt, op in de Rioolinventaris Vlaanderen.",
            "Hij toont per waarneming de code, de gegevens, de foto en de film; met VLC "
            "start de film meteen bij de waarneming.",
            "Hij controleert de levering: ontbrekende foto's en films, de ligging, de "
            "geïnspecteerde lengte en onbekende codes.",
        ),
        Spacer(1, 8),
        box(
            steps(
                f"Kies **Plug-ins > {TITLE} > BEFDSS openen...** en kies het bestand.",
                "Zet **Waarneming bekijken** aan en klik op een punt op de kaart.",
                "Kijk in het paneel **Controle** wat er ontbreekt. Dubbelklik op een "
                "regel en de kaart gaat naar die leiding.",
            ),
            "Zo begin je",
        ),
        Spacer(1, 8),
        h2("Wat je nodig hebt"),
        *bullets(
            "QGIS 3.34 of nieuwer.",
            "Het BEFDSS-bestand met de foto's en films ernaast, in dezelfde map of één "
            "map dieper.",
            "Geen account. Internet is alleen nodig voor de achtergrondkaart en, als je "
            "dat wilt, het opzoeken van putten in de Rioolinventaris.",
        ),
        h2("Inhoud"),
        *steps(
            "Installeren",
            "Een achtergrondkaart van Digitaal Vlaanderen",
            "Een BEFDSS openen",
            "De kaart lezen",
            "Een waarneming bekijken",
            "De controle",
            "Foto's in een andere map, en het rapport",
            "Vragen",
        ),
        PageBreak(),
    ]


def _install() -> list:
    return [
        h1("1. Installeren"),
        h2("Uit een zip-bestand"),
        *steps(
            "Kies **Plug-ins > Plug-ins beheren en installeren** en dan **Installeren "
            "vanuit ZIP**.",
            f"Kies het bestand befdss_viewer-{VERSION}.zip en klik op **Plug-in "
            "installeren**.",
        ),
        h2("Uit de lijst met plug-ins van QGIS"),
        p(
            "Dit werkt zodra de plugin in de lijst van QGIS staat. Tot die tijd gebruik "
            "je het zip-bestand."
        ),
        *steps(
            "Kies **Plug-ins > Plug-ins beheren en installeren**.",
            "Zoek bij **Alles** op **BEFDSS** en klik op **Plug-in installeren**.",
        ),
        p(
            "Daarna staat de plugin in het menu **Plug-ins**, met daaronder ook deze "
            "handleiding. In de werkbalk staan twee knoppen: **BEFDSS openen** (een "
            "leiding met een loep en een Belgische vlag) en **Waarneming bekijken** (een "
            "wijzer op een rode stip)."
        ),
        p(
            "Werk je ook met RibX-bestanden uit Nederland? De RibX Viewer & Controle kan "
            "naast deze plugin staan; elk heeft een eigen menu en eigen panelen."
        ),
        figure("menu.png", 5.2, "Het menu van de plugin onder Plug-ins."),
        figure("knoppen.png", 2.4, "De twee knoppen in de werkbalk."),
        PageBreak(),
    ]


def _background() -> list:
    return [
        h1("2. Een achtergrondkaart van Digitaal Vlaanderen"),
        p(
            "De plugin zet alleen de riolering op de kaart. Een ondergrond voeg je één "
            "keer toe; QGIS onthoudt de verbinding. Neem de tegelset **BPL72VL**: die "
            "is in Lambert 72, net als de plugin, zodat QGIS niets hoeft om te rekenen "
            "en putten en ondergrond precies op elkaar liggen."
        ),
        *steps(
            "Zet het project in Lambert 72: klik rechtsonder in QGIS op de knop met de "
            "EPSG-code en kies **EPSG:31370** (Belge 1972 / Belgian Lambert 72). Open "
            "je eerst de BEFDSS in een leeg project, dan neemt QGIS dat stelsel vanzelf "
            "over.",
            "Klik in het paneel **Browser** met de rechtermuisknop op **WMS/WMTS** en "
            "kies **Nieuwe verbinding**.",
            "Vul een naam in, bijvoorbeeld **GRB Digitaal Vlaanderen**, en bij URL:",
        ),
        url("https://geo.api.vlaanderen.be/GRB/wmts"),
        _step(
            4,
            "Klik op **OK** en klap de verbinding open. Klap **GRB-basiskaart** of "
            "**GRB-basiskaart grijs** open en sleep **BPL72VL** naar de kaart.",
        ),
        _step(5, "Sleep de achtergrondkaart in het paneel **Lagen** naar onderen."),
        figure("wmts-verbinding.png", 9, "De nieuwe verbinding met het GRB."),
        p("Liever een luchtfoto? Maak op dezelfde manier een verbinding met"),
        url("https://geo.api.vlaanderen.be/OMWRGBMRVL/wmts"),
        p(
            "en kies de orthofotomozaïek (middenschalig, winteropnamen), weer met de "
            "tegelset **BPL72VL**."
        ),
        PageBreak(),
    ]


def _open() -> list:
    return [
        h1("3. Een BEFDSS openen"),
        *steps(
            "Klik op **BEFDSS openen** (de knop, of via het menu).",
            "Kies het bestand. Een BEFDSS heet meestal .xml.",
        ),
        p(
            "De plugin leest leidinginspecties met rijdende camera (DP) en "
            "zoominspecties vanuit de put (S), ook samen in één bestand. Hij leest op "
            "de achtergrond; je kunt intussen gewoon doorwerken. Daarna staat in het "
            "paneel **Lagen** een groep met de naam van het bestand, met "
            "**Waarnemingen**, **Putten**, **Leidingen** en de tabel **Controle**. "
            "Bovenaan de kaart verschijnt een regel met de versie en de aantallen, en "
            "onderaan opent het paneel **Controle**."
        ),
        figure(
            "overzicht.png",
            17,
            "Na het openen: de leidingen op de kaart, links de lagen, onder de controle.",
        ),
        p(
            "Een putinspectie (M) of een inventaris (IDP, IDM) opent de plugin niet; "
            "hij zegt dan wat voor bestand het is. Een RibX open je met de RibX Viewer."
        ),
        h2("Waar de gegevens blijven"),
        p(
            "De plugin schrijft een GeoPackage naast het bestand, met dezelfde naam en "
            ".gpkg erachter. Dat bestand open je later weer in QGIS, of in een ander "
            "GIS. Kan de plugin niet in die map schrijven, bijvoorbeeld op een "
            "netwerkschijf zonder schrijfrecht, dan vraagt hij een andere map. Open je "
            "hetzelfde bestand nog een keer, dan vervangt hij de lagen; je krijgt ze "
            "niet dubbel."
        ),
        h2("Leidingen zonder ligging"),
        p(
            "Heeft een leiding geen coördinaten voor de putten (AAE en AAG), dan vraagt "
            "de plugin of hij de putten mag opzoeken in de Rioolinventaris Vlaanderen van "
            "de VMM. Zeg je **Ja**, dan zoekt hij de straat (AAJ) en de plaats (AAN) op "
            "in de adreszoeker van Digitaal Vlaanderen en vraagt hij de putten en "
            "strengen rond die straat op, met kaders in Lambert 72. De putnummers (AAD "
            "en AAF) vergelijkt hij op je eigen computer; ze gaan niet over internet, "
            "net als de opdrachtgever en het bestand zelf."
        ),
        p(
            "Vindt hij beide putten op een afstand die bij de lengte van de leiding "
            "past, dan tekent hij de leiding langs de streng uit de Rioolinventaris. "
            "Kies je **Nee**, of vindt hij de putten niet, dan staat die leiding niet op "
            "de kaart en meldt de controle **Leiding zonder ligging**. De "
            "Rioolinventaris dekt alleen Vlaanderen; de kaart zelf werkt in heel België."
        ),
        figure("rioolinventaris-vraag.png", 9.5, "De vraag over de Rioolinventaris."),
        PageBreak(),
    ]


def _map() -> list:
    return [
        h1("4. De kaart lezen"),
        table(
            [
                ["Laag", "Wat je ziet"],
                [
                    "Leidingen",
                    "Grijs is in orde. Oranje heeft een waarschuwing en rood een fout "
                    "uit de controle.",
                ],
                ["Putten", "Witte cirkel met het putnummer erbij."],
                [
                    "Waarnemingen",
                    "De kleur hoort bij de groep van de code: paars BA (constructie), "
                    "groen BB (werking), blauw BC (inventarisatie), grijs BD (overig, "
                    "ook de AE-codes) en zwart een onbekende code.",
                ],
                [
                    "Vorm",
                    "Een cirkel is een waarneming van de inspecteur. Een ruit is een "
                    "signalering van UrbanVue: AI vond het defect in de film, en een "
                    "inspecteur heeft het nog niet gekeurd.",
                ],
            ],
            [3.2, 13.8],
        ),
        Spacer(1, 6),
        figure(
            "kaart.png",
            13,
            "Leidingen met waarnemingen. L04 is rood (foto ontbreekt). De ruit op L02 "
            "is een signalering van UrbanVue.",
        ),
        p(
            "BEFDSS gebruikt de codes uit NBN EN 13508-2. Bij een waarneming staat onder "
            "de code een korte omschrijving, bijvoorbeeld BBA Wortels. Die omschrijvingen "
            "komen uit het GWSW, het Gegevenswoordenboek Stedelijk Water van Stichting "
            "RIONED (versie 1.7.0), dat dezelfde codes gebruikt. De legenda in het paneel "
            "**Lagen** zegt welke kleur bij welke groep hoort."
        ),
        PageBreak(),
    ]


def _observation() -> list:
    return [
        h1("5. Een waarneming bekijken"),
        *steps(
            "Zet **Waarneming bekijken** aan, met de knop of via het menu.",
            "Klik op een punt op de kaart.",
        ),
        p("Rechts opent het paneel **Waarneming** met:"),
        *bullets(
            "de code met een korte omschrijving, en de leiding;",
            "de kenmerken, maten, klokstand en afstand; bij een doorlopende waarneming "
            "ook tot waar die loopt;",
            "de opmerking, als die er is;",
            "de foto: klik erop om hem groot te openen;",
            "de film met de tellerstand uit het bestand. Staat VLC op je computer, dan "
            "heet de knop **Film openen op** met de tellerstand erachter, en start de "
            "film meteen bij de waarneming. Zonder VLC opent de film in je eigen speler "
            "en zegt het paneel naar welke tellerstand je spoelt.",
        ),
        Table(
            [
                [
                    figure(
                        "waarneming.png",
                        7.6,
                        "Een waarneming van de inspecteur.",
                        trim=True,
                        keep=False,
                    ),
                    figure(
                        "waarneming-signalering.png",
                        7.6,
                        "Een signalering van UrbanVue, nog niet gekeurd.",
                        trim=True,
                        keep=False,
                    ),
                ]
            ],
            colWidths=[8.5 * cm, 8.5 * cm],
            hAlign="LEFT",
            style=TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ]
            ),
        ),
        p(
            "Staat er **Foto ... niet gevonden**, dan noemt het bestand een foto die "
            "niet bij de levering zit. Zie hoofdstuk 7 als de foto's in een andere map "
            "staan."
        ),
        PageBreak(),
    ]


_CHECKS = [
    ["Controle", "Ernst", "Wat het betekent"],
    [
        "Foto ontbreekt",
        "Fout",
        "Het bestand noemt een foto die niet naast het bestand staat (of in de map die "
        "je koos). Een naam zonder extensie telt als gevonden als er precies één beeld "
        "met die naam is (.jpg, .jpeg, .png, .bmp, .tif of .tiff).",
    ],
    ["Film ontbreekt", "Fout", "Hetzelfde voor de film van de leiding (ABS)."],
    [
        "Leiding zonder ligging",
        "Fout",
        "Geen bruikbare coördinaten in het bestand (AAE en AAG) en niet gevonden in de "
        "Rioolinventaris.",
    ],
    [
        "Coördinaat buiten België",
        "Fout",
        "Een coördinaat valt buiten het bereik van Lambert 72.",
    ],
    [
        "Onbekende hoofdcode",
        "Fout",
        "De code staat niet in de lijst van leidingcodes (BAA tot en met BDG, plus AEA "
        "tot en met AEG).",
    ],
    [
        "Doorlopend niet afgesloten",
        "Fout",
        "Een doorlopende waarneming begint (A1) maar eindigt nergens (B1).",
    ],
    [
        "Lengte niet gehaald",
        "Waarschuwing",
        "Minder dan 95 % van de verwachte lengte geïnspecteerd (ABQ, anders de lengte "
        "op de kaart), met de reden als de inspecteur die opgaf. Niet bij een "
        "zoominspectie. De grens van 95 % is een keuze van de plugin; de regel noemt het "
        "percentage, zodat je zelf toetst aan de eis in je bestek.",
    ],
    [
        "Zoominspectie",
        "Melding",
        "Een zoominspectie (S) kijkt vanuit de put maar een stuk de leiding in. De "
        "melding zegt tot waar er gekeken is; de rest van de leiding is niet "
        "beoordeeld.",
    ],
    [
        "Waarneming voorbij de leiding",
        "Waarschuwing",
        "Een waarneming ligt verder dan de leiding op de kaart lang is.",
    ],
    [
        "Put op twee plekken",
        "Waarschuwing",
        "Hetzelfde putnummer ligt in twee inspecties meer dan 1 m uit elkaar.",
    ],
    [
        "Begin- en eindput op dezelfde plek",
        "Waarschuwing",
        "De coördinaten van begin- en eindput liggen vrijwel op elkaar.",
    ],
    [
        "Startpunt tegenstrijdig",
        "Waarschuwing",
        "Het startpunt in de kop (AAB) noemt een andere put dan de beginknoop (BCD).",
    ],
    [
        "Andere versie of tekenset",
        "Melding",
        "Het bestand is geen BEFDSS 02_01, bijvoorbeeld 01_01. Over de tekenset meldt "
        "de plugin niets: BEFDSS schrijft er geen voor.",
    ],
    ["Leeg veld", "Melding", "Een veld in het bestand is leeg."],
    [
        "Twee inspecties van één leiding",
        "Melding",
        "Dezelfde leiding staat twee keer in het bestand.",
    ],
    [
        "Niet getoond",
        "Melding",
        "Wat in het bestand staat maar niet op de kaart komt: putinspecties, "
        "aansluitleidingen en andere inspecties.",
    ],
    [
        "Rioolinventaris niet gebruikt",
        "Melding",
        "Opzoeken in de Rioolinventaris lukte niet of is afgebroken.",
    ],
    [
        "Plaats niet gevonden",
        "Melding",
        "De adreszoeker kent de combinatie van straat en plaats niet; de plugin heeft "
        "op alleen de straat gezocht.",
    ],
]


def _checks() -> list:
    return [
        h1("6. De controle"),
        p(
            "Het paneel **Controle** opent vanzelf na het laden. De eerste regel noemt de "
            "versie met het deel (DP, S of beide), de tekenset en de aantallen. De tweede "
            "regel zegt wat er wel in het bestand staat maar niet op de kaart komt, zoals "
            "putinspecties."
        ),
        p(
            "Deze controle is een praktische leveringscheck en vervangt geen toets tegen "
            "het BEFDSS-schema. Dat staat ook in het paneel en in het rapport."
        ),
        p(
            "Daaronder staan de bevindingen, eerst de fouten, dan de waarschuwingen en de "
            "meldingen. **Dubbelklik op een regel** en de kaart zoomt naar die leiding "
            "en selecteert hem (geel)."
        ),
        figure("controle.png", 17, "Het paneel Controle met de bevindingen."),
        figure(
            "zoom-naar-leiding.png",
            17,
            "Na een dubbelklik op de regel van L04: de kaart staat op de leiding.",
        ),
        PageBreak(),
        h2("Alle controles"),
        table(_CHECKS, [5.0, 2.6, 9.4]),
        PageBreak(),
    ]


def _files_and_report() -> list:
    return [
        h1("7. Foto's in een andere map, en het rapport"),
        h2("Foto's en films in een andere map"),
        p(
            "De plugin zoekt foto's en films naast het bestand en één map dieper. Staan "
            "ze ergens anders, klik dan in het paneel **Controle** op **Map met foto's "
            "kiezen...** en kies de map. De plugin laadt het bestand opnieuw en zoekt "
            "dan ook in die map. Een pad in het bestand, zoals C:\\Fotos\\P_1.jpg, telt "
            "niet mee: de plugin zoekt alleen op de bestandsnaam."
        ),
        h2("Rapport opslaan"),
        p(
            "**Rapport opslaan** schrijft de controle als webpagina naast het bestand, "
            "met _controle.html achter de naam, en opent hem in je browser. Bovenaan "
            "staan het bestand, de versie van de plugin en de datum en tijd. Handig om "
            "mee te sturen naar de inspecteur of de aannemer."
        ),
        figure("rapport.png", 15, "Het rapport in de browser.", trim=True),
        PageBreak(),
    ]


def _questions() -> list:
    return [
        h1("8. Vragen"),
        h2("Ik zie Foto ontbreekt of Film ontbreekt. Wat nu?"),
        p(
            "Het bestand noemt de foto of film, maar die zit niet bij de levering. Vraag "
            "de inspecteur om de ontbrekende bestanden, of kies met **Map met foto's "
            "kiezen...** de map waar ze wel staan."
        ),
        h2("Een leiding staat niet op de kaart."),
        p(
            "Dan heeft het bestand geen bruikbare coördinaten voor die leiding en is hij "
            "ook niet in de Rioolinventaris gevonden. De controle meldt dat als "
            "**Leiding zonder ligging**. Kijk of straat (AAJ), plaats (AAN) en de "
            "putnummers (AAD en AAF) kloppen met de Rioolinventaris."
        ),
        h2("Wat is een signalering van UrbanVue?"),
        p(
            "UrbanVue laat AI de inspectiefilm nakijken. Wat AI vindt, staat als "
            "signalering in het bestand tot een inspecteur het keurt: een ruit op de "
            "kaart, met in het paneel **Signalering UrbanVue, niet gekeurd door een "
            "inspecteur**. Een signalering is een aanwijzing om de film op die plek te "
            "bekijken, geen keuring."
        ),
        h2("Hoe start de film bij de waarneming?"),
        p(
            "Zet VLC op je computer; dat is gratis, via videolan.org. De plugin vindt "
            "VLC vanzelf, op Windows, macOS en Linux."
        ),
        h2("Ik zie geen ondergrond."),
        p("Voeg een achtergrondkaart van Digitaal Vlaanderen toe, zie hoofdstuk 2."),
        h2("Werkt de plugin zonder internet?"),
        p(
            "Ja. Alleen de achtergrondkaart en het opzoeken van putten in de "
            "Rioolinventaris hebben internet nodig."
        ),
        h2("Wat stuurt de plugin naar buiten?"),
        p(
            "Niets, behalve straat en plaats naar de adreszoeker van Digitaal Vlaanderen "
            "en kaders in Lambert 72 naar de Rioolinventaris, als je op die vraag **Ja** "
            "zegt. Putnummers, de opdrachtgever, het bestand, de foto's en de films "
            "blijven op je eigen computer."
        ),
        h2("Kan ik de gegevens in een ander programma gebruiken?"),
        p(
            "Ja. Het GeoPackage naast het bestand is een open formaat. Je opent het ook "
            "in bijvoorbeeld ArcGIS Pro."
        ),
        Spacer(1, 24),
        h1("Over deze plugin"),
        p(
            f"{TITLE} is gratis, werkt op je eigen computer en vraagt geen account. De "
            "plugin is gemaakt door UrbanVue. UrbanVue laat AI defecten herkennen in "
            "inspectiefilms en codeert ze met de codes uit NBN EN 13508-2; een "
            "inspecteur beoordeelt elke waarneming. AI kijkt, de inspecteur beslist. "
            "Meer op urbanvue.nl."
        ),
        p(
            "BEFDSS is een uitwisselformaat van OCW/BRRC; deze plugin is geen product "
            "van OCW/BRRC of de VMM. De putten en strengen komen uit de Rioolinventaris "
            "Vlaanderen van de VMM, de adressen en de ondergrond (GRB) van Digitaal "
            "Vlaanderen. De korte omschrijvingen bij de codes komen uit het GWSW 1.7.0 "
            "van Stichting RIONED, data.gwsw.nl. De voorbeeldgegevens en beelden in deze "
            "handleiding zijn verzonnen.",
            "small",
        ),
    ]


def content() -> list:
    return (
        _intro()
        + _install()
        + _background()
        + _open()
        + _map()
        + _observation()
        + _checks()
        + _files_and_report()
        + _questions()
    )


def build() -> Path:
    L._fonts()
    doc = SimpleDocTemplate(
        str(L.OUT),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2.6 * cm,
        bottomMargin=2 * cm,
        title=f"Handleiding {TITLE}",
        author="UrbanVue",
        subject="Handleiding",
        creator="UrbanVue",
    )
    doc.build(content(), onFirstPage=L._first_page, onLaterPages=_later_pages)
    return L.OUT


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        out = build()
    except OSError as exc:
        log.error("Handleiding maken mislukt: %s", exc)
        return 30
    log.info("%s", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
