# Open AMB — QGIS plugin

Browse the catalogue of the **Barcelona Metropolitan Area (AMB) Cartography Geoportal**, load its products into QGIS
from the official AMB geoservices (WMTS/WMS/ArcGIS MapServer), find addresses and coordinates, and keep your own
places. Map data is never copied: it is streamed from the AMB servers.

> **Status: 1.7.0, experimental.** Authorship and contact e-mail are still to be confirmed. The plugin has been checked
> with automated tests that do not need QGIS; the latest versions have **not** yet been tested inside QGIS by the team.
> The logo is a graphic proposal of this project, not an official AMB logo.

## Features

* **Toolbar** with a drop-down menu (category → product, with the sheet index under each product), a combined
  *catalogue and search* window, an address-search tool, a click-on-map tool, a pin manager and help.
* **Catalogue** of the 13 categories and 60 products of the Geoportal in **English, Catalan and Spanish**, with the
  Geoportal's **description** of each product (59 of 60 so far), links to its specification, legend and availability
  documents, and the attribution declared by the Geoportal. Descriptions are reduced to a safe subset of HTML (no
  links, images or scripts) before they are shown.
* **Search** by product name (insensitive to accents and scale notation: `1:1.000`, `1000`, `topografic`).
* **Pre-flight check** before loading (GetCapabilities plus a real tile) with understandable error messages, and a
  connection-diagnostics dialog for HTTPS certificate problems. **Certificate verification is never disabled.**
* **Address search** (AMB geocoder): suggestions while typing, a pin on the map and zoom to the result.
* **Click on map**: shows the address and coordinates of the clicked point (reverse geocoding).
* **Pin manager**: save an address or a clicked point with a name, go to it, delete it. Saved pins are drawn on the map
  with their name. They are stored only in a small file in your own QGIS profile and are never sent anywhere.
* **Geoportal link**: the logo in the toolbar opens the AMB Cartography Geoportal in your browser.

## Requirements and restrictions

* QGIS 3.28 or later (QGIS 4 / Qt6 compatibility is **not declared** because it has not been tested).
* Internet connection. No external Python dependencies and no account required.
* Street search needs no key; the click-on-map address lookup needs an AMB client key (see *Configuration*).
* Coverage: Barcelona Metropolitan Area only.
* Interface in English, Catalan and Spanish; it follows the QGIS language and can be changed in Help (English is the
  fallback).

## Installation

*Plugins → Manage and Install Plugins → Install from ZIP* and choose the ZIP built with
`python3 tools/build_zip.py` (or the one attached to a release).

## Usage

* Load a product: toolbar menu → category → product, or the catalogue window → **Load**. Layers go to the *Open AMB*
  group.
* Address search and click-on-map are on/off tools; starting one stops the other. The map pin disappears when the tool
  is switched off or another plugin tool is chosen.
* Pins: *Add pin* in the address window or in the click result, or the pin-manager button.

## Configuration

* **Geocoder key**: the plugin ships no key (`geocoder.DEFAULT_KEY` is empty; the release build refuses otherwise).
  Product layers need no credentials and street search needs no key. The click-on-map address lookup does: the
  service answers "Client no autoritzat" without one (checked 2026-12-07). The Help window has no key field: the key
  has to be decided by AMB (see the release checklist).
* **Catalogue**: `open_amb/data/FME prueva local.txt` is bundled and refreshed on every release; the build refuses an invalid
  catalogue.

## Privacy

The plugin sends no usage statistics. It contacts only the AMB services you use (geoservices, geocoder) and opens the
Geoportal in your browser when you click the logo.

## Data and licence

* Plugin code: **GPL-2.0-or-later** (see `LICENSE`).
* Map data: © Àrea Metropolitana de Barcelona, **CC-BY 4.0** as declared by the service (`AccessConstraints` of the WMS).
  Terms of other products have not been verified.

## Development

```
python3 -m unittest discover -s tests -v   # none of the tests needs QGIS
python3 tools/build_zip.py                 # installable ZIP in dist/ (--draft for an internal build)
python3 tools/diagnose_tls.py ide.amb.cat  # standalone TLS diagnostics (not part of the plugin)
python3 tools/check_services.py            # which listed services answer over verified https (needs network)
python3 tools/build_catalog.py <Productos.JSON> <previous catalog.txt> --team-verified -o open_amb/data/catalog.txt
```

Code style: PEP 8 with a 120-column limit (`setup.cfg`); check with `pycodestyle` and `pyflakes`.
The catalogue is data (`open_amb/data/FME prueva local.txt`); a product becomes loadable only when a person marks it
`verified` and gives it `sources`. Design notes (in Catalan): `docs/LLEGEIX-ME.md`. Optional folders: `db/` (PostgreSQL
catalogue proposal) `report_server/` and `future/report_client/` (statistics, not used in this version); none is needed to use the plugin.
