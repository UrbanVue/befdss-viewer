# <img src="befdss_viewer/icon.png" alt="" width="40" align="absmiddle"> BEFDSS Viewer & Controle

![QGIS 3.34+ | 4](https://img.shields.io/badge/QGIS-3.34%2B%20%7C%204-589632?logo=qgis&logoColor=white)
![versie 0.1.0](https://img.shields.io/badge/versie-0.1.0-009688)
![BEFDSS 02_01 | 01_01](https://img.shields.io/badge/BEFDSS-02__01%20%7C%2001__01-1E293B)
![Lambert 72](https://img.shields.io/badge/stelsel-Lambert%2072-2E7D32)
[![licentie MIT](https://img.shields.io/badge/licentie-MIT-FFBA08)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25302233.svg)](https://doi.org/10.5281/zenodo.25302233)

QGIS plugin that puts a BEFDSS sewer inspection file (02_01 and 01_01, the Belgian exchange format) on the
map in Lambert 72 and shows what is missing from the delivery. A pipe without coordinates can be looked up
in the Rioolinventaris Vlaanderen. The interface and the manual are in Dutch.

Een QGIS-plugin die een BEFDSS-bestand van een rioolinspectie in Lambert 72 op de kaart zet en laat zien wat
er aan de levering ontbreekt. Gratis en zonder account, voor QGIS 3.34 en nieuwer (ook QGIS 4).

## Wat de plugin doet

- **BEFDSS openen.** Leidinginspecties met rijdende camera (DP) en zoominspecties vanuit de put (S), versie
  02_01 en 01_01. Leidingen, putten en waarnemingen staan meteen op de kaart, in Lambert 72 (EPSG:31370). De
  plugin bewaart ze als GeoPackage naast het bestand; is die map alleen-lezen, dan vraagt hij om een andere
  map.
- **Ligging uit de Rioolinventaris.** Heeft een leiding geen coördinaten (AAE en AAG), dan kan de plugin de
  putten opzoeken in de Rioolinventaris Vlaanderen van de VMM en de leiding langs de streng tekenen.
- **Waarneming bekijken.** Klik op een punt voor de code met een korte omschrijving, de foto en de film.
  Staat VLC op de computer, dan start de film op het moment van de waarneming.
- **Controle.** Het paneel somt op wat ontbreekt of niet klopt: foto's en films die niet zijn meegeleverd,
  leidingen zonder ligging, te korte inspecties, een zoominspectie die niet de hele leiding ziet en onbekende
  codes. Dubbelklik op een regel en de kaart gaat naar die leiding. Het rapport sla je op als HTML.

De controle is een praktische leveringscheck: wat er is meegeleverd en of het bij elkaar past. Hij vervangt
geen toets tegen het BEFDSS-schema. Een putinspectie (M) of een inventaris (IDP, IDM) opent de plugin niet.

## Installeren

In QGIS: **Plug-ins > Plug-ins beheren en installeren**, zoek bij **Alles** op **BEFDSS** en klik op
**Plug-in installeren**. Een zip-bestand maak je zelf met `python3 scripts/package.py` en installeer je met
**Installeren vanuit ZIP**.

VLC is niet nodig, maar dan opent de film in de standaardspeler en begint hij aan het begin.

## Een Belgische achtergrondkaart

De plugin zet alleen de riolering op de kaart. Een ondergrond voeg je zelf één keer toe als WMTS-verbinding,
met de tegelset **BPL72VL** (Lambert 72, net als de plugin):

| Kaart | Adres |
|-------|-------|
| GRB-basiskaart (ook in grijs), Digitaal Vlaanderen | `https://geo.api.vlaanderen.be/GRB/wmts` |
| Orthofotomozaïek, middenschalig, winter, Digitaal Vlaanderen | `https://geo.api.vlaanderen.be/OMWRGBMRVL/wmts` |

De stappen staan in hoofdstuk 2 van de handleiding.

## Handleiding

De handleiding gaat mee met de plugin: **Plug-ins > BEFDSS Viewer & Controle > Handleiding**, of
`befdss_viewer/handleiding.pdf`. De bron staat in `docs/handleiding/`; alle voorbeelden daarin zijn verzonnen.
Online staan de stappen met schermafdrukken in de blog
[RibX in QGIS: openen, bekijken en controleren](https://urbanvue.nl/ribx-in-qgis/#befdss); de BEFDSS Viewer werkt
op dezelfde manier, en de sectie *BEFDSS in QGIS* zegt wat er voor België anders is.

## Je bestanden

Je bestanden blijven op je eigen computer. Alleen als je ja zegt op de vraag naar de Rioolinventaris gaan de
straat en de plaats van een leiding naar de adreszoeker van Digitaal Vlaanderen
(`geo.api.vlaanderen.be/geolocation`), en kaders in Lambert 72 naar de Rioolinventaris van de VMM
(`rioolinventaris.vmm.be`). Putnummers, de opdrachtgever en het bestand zelf gaan niet over internet.

## Codes

De codes volgen NBN EN 13508-2. De korte omschrijvingen komen uit het GWSW 1.7.0 van Stichting RIONED
(data.gwsw.nl) en staan in `befdss_viewer/core/codes.csv`; de wijzigingen halverwege de leiding (AEA tot en
met AEG) horen bij BEFDSS. Deze plugin is geen product van OCW/BRRC, de VMM of Stichting RIONED.

## Ontwikkelen

`befdss_viewer/core/` importeert nooit `qgis` en is zonder QGIS te testen; `befdss_viewer/gui/` wel.

```bash
python3 -m pytest tests --ignore=tests/gui -q          # kern, zonder QGIS
QT_QPA_PLATFORM=offscreen python3 -m pytest tests -q   # alles, met de Python van QGIS
```

Of in een wegwerpcontainer met QGIS 4 (Qt6), als gewone gebruiker:

```bash
docker run --rm --user $(id -u):$(id -g) -v $PWD:/src:ro -w /src -e QT_QPA_PLATFORM=offscreen \
  -e PYTHONDONTWRITEBYTECODE=1 -e HOME=/tmp qgis/qgis:4.4 python3 -m pytest tests -q -p no:cacheprovider
```

`scripts/handtest.py` doorloopt de handtest in een echte QGIS (uitleg bovenin het script),
`scripts/package.py` maakt de zip en `scripts/maak_iconen.py` tekent de iconen.

## Meldingen

Een fout of een wens: maak een issue aan op GitHub of mail naar info@urbanvue.nl.

## Zie ook

- [RibX Viewer & Controle](https://github.com/UrbanVue/ribx-viewer): dezelfde plugin voor RibX, het
  Nederlandse uitwisselformaat.
- [RIO](https://urbanvue.nl/rio/): AI-rioolinspectie van UrbanVue, van inspectiefilm tot rapport op één
  scherm (in ontwikkeling).

## Licentie

MIT, zie `LICENSE`.

Gemaakt door [UrbanVue](https://urbanvue.nl).
