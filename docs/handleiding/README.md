# Handleiding BEFDSS Viewer

Bron van `befdss_viewer/handleiding.pdf`, die met de plugin meegaat (menu *Handleiding*). Opgebouwd zoals
de handleiding van de RibX Viewer; de tekenfuncties van de demo en de opmaak van de PDF komen uit een kopie van
die scripts (`basis_demo.py` en `basis_pdf.py`).

| Bestand | Waarvoor |
|---------|----------|
| `maak_demo.py` | Verzonnen voorbeelddata: een BEFDSS 02_01 met zeven leidingen langs de Molenstraat in Zulte (hartlijn uit het Wegenregister van Digitaal Vlaanderen), getekende rioolbeelden en korte films. Elke leiding laat iets anders zien (zie de docstring). |
| `maak_beelden.py` | Schermafdrukken in een echte QGIS met die data, in Lambert 72 op de GRB-basiskaart grijs (tegelset BPL72VL). |
| `beelden/` | De schermafdrukken die in de PDF staan. |
| `maak_pdf.py` | De tekst van de handleiding; schrijft de PDF in UrbanVue-huisstijl. |
| `basis_demo.py`, `basis_pdf.py` | Kopie van de scripts van de RibX-handleiding: tekenfuncties en opmaak. Niet zelf draaien. |

Alles in de handleiding is verzonnen: putnummers (VB01 tot VB08), leidingen, waarnemingen en beelden. Alleen
de straat is echt, zodat de ondergrond klopt. Gebruik nooit klantdata, want de PDF gaat met de plugin naar
buiten.

## Alleen de tekst aangepast

```bash
~/dev/venv/bin/python docs/handleiding/maak_pdf.py
```

## Ook de beelden opnieuw

Nodig als er iets verandert in wat de gebruiker ziet. Draait QGIS in een Xephyr-venster met een eigen profiel,
zoals de handtest (uitleg bovenin `scripts/handtest.py`), met in `profiles/default/python/plugins/` een link
`befdss_viewer` naar die map in de repo, onder `[PythonPlugins]` `befdss_viewer=true`, en de taal op
Nederlands (`[locale]` `userLocale=nl` en `overrideFlag=true` in `profiles/default/QGIS/QGIS3.ini`).

`maak_beelden.py` beantwoordt de vraag naar de Rioolinventaris met Ja; dan gaan straat en plaats van de
voorbeeldstraat naar de adreszoeker en kaders naar de VMM. De verzonnen putten worden daar niet gevonden, dus L06
blijft zonder ligging. De achtergrondkaart komt live van Digitaal Vlaanderen.

```bash
~/dev/venv/bin/python docs/handleiding/maak_demo.py      # naar build/handleiding/demo
Xephyr :99 -screen 1600x1000 -no-host-grab &
DISPLAY=:99 QT_QPA_PLATFORM=xcb HANDLEIDING_BEFDSS=$PWD/build/handleiding/demo/voorbeeld.xml \
  HANDLEIDING_UIT=$PWD/docs/handleiding/beelden \
  qgis --nologo --noversioncheck --profiles-path <profielmap> --code docs/handleiding/maak_beelden.py
google-chrome --headless=new --hide-scrollbars --window-size=1000,520 \
  --screenshot=$PWD/docs/handleiding/beelden/rapport.png \
  "file://$PWD/build/handleiding/demo/voorbeeld_controle.html"
~/dev/venv/bin/python docs/handleiding/maak_pdf.py
```

`maak_beelden.py` schrijft `log.txt` in de uitvoermap (gelukt of de fout) en sluit QGIS af; exitcode 0 als
alles gelukt is. Haal `log.txt` daarna weg, die hoort niet in git.

Controleer de PDF voor je hem commit: geen em-dash, geen paden of servernamen van deze machine, geen klantnamen,
geen link naar een website van GWSW (de bron data.gwsw.nl staat er wel in).

```bash
pdftotext befdss_viewer/handleiding.pdf - | \
  grep -inP '\x{2014}|~/|/home/|uv-server|server-[12]|(?<!data\.)gwsw\.nl'
# geen uitvoer = in orde
```
