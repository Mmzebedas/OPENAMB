# OPENAMB

**Geospatial software engineering · Data integration · Python / QGIS**

OPENAMB is a data-driven QGIS plugin developed during an internship at the **Àrea Metropolitana de Barcelona (AMB)**. It integrates metropolitan cartographic services, address discovery and spatial bookmarking into a single desktop GIS workflow.

The project brings institutional geospatial data directly into the analyst’s workspace, replacing manual service configuration and fragmented catalogue navigation with a unified, multilingual interface.

**60 cartographic products · 13 categories · 3 languages**

## Engineering highlights

| Area | Implementation |
|---|---|
| Software Engineering | Modular Python architecture, PyQGIS integration and Qt-based desktop UI |
| Data Engineering | Validated, versioned catalogue consumed from an FME-generated export |
| API Integration | WMS, WMTS, ArcGIS MapServer and AMB geocoding services |
| Geospatial Computing | Coordinate reference systems, spatial transformations and map interaction |
| Reliability | Network diagnostics, service validation, HTTPS and structured error handling |
| User Experience | Custom toolbar, multilingual search and persistent spatial bookmarks |

## Capabilities

- **Cartographic discovery:** browse products and sheet indexes, inspect metadata and load official map services directly into QGIS.
- **Unified catalogue and search:** filter products across English, Catalan and Spanish, with accent-insensitive matching and support for scale notation.
- **Forward geocoding:** search addresses with autocomplete, locate results and navigate to them on the map.
- **Reverse geocoding:** inspect coordinates and request the nearest address from a selected map location.
- **Spatial bookmarks:** create, name, display, revisit and delete locally stored pins.
- **Data-driven navigation:** generate menus and product information from the catalogue rather than hardcoding individual products in the interface.
- **Geoportal integration:** access original product documentation and download pages through the institutional portal.

## System architecture

```text
Catalogue database
        |
        v
FME extraction and transformation
        |
        v
Versioned catalogue export (TXT / JSON)
        |
        v
Catalogue validation and search
        |
        v
OPENAMB / PyQGIS / Qt
        |------------------|------------------|
        v                  v                  v
Map services         Geocoding APIs      Local pin storage
WMS / WMTS / REST    Forward / reverse    JSON / CRS
        |                  |                  |
        +------------------+------------------+
                           v
                       QGIS canvas
```

The catalogue pipeline separates data maintenance from application logic. Product metadata can be updated through the exported catalogue without rewriting the plugin’s navigation or service-loading code. The plugin consumes the bundled export; database and FME infrastructure are maintained separately.

## Codebase

| Component | Responsibility |
|---|---|
| `plugin.py`, `dialogs.py` | Application lifecycle, toolbar and user interface |
| `catalog.py`, `descriptions.py` | Catalogue validation, metadata and search |
| `services.py`, `layer_loader.py` | Provider URI construction, connectivity and layer loading |
| `geocoder.py`, `geocoder_tools.py` | Geocoding requests, response parsing and map interaction |
| `pins.py`, `pin_manager.py`, `map_markers.py` | Local persistence and spatial visualization |
| `i18n.py`, `compat.py`, `version_info.py` | Localization, compatibility and version tracking |

## Design and implementation

The project combines a modular codebase with a maintainable data model, native QGIS interactions and service-specific adapters.

Engineering decisions include validation of external catalogue data, certificate-verified HTTPS requests, explicit failure handling and atomic writes for local pin storage.

My contribution, within the collaborative AMB internship project, has focused on software implementation, interface design, geocoding integration, spatial bookmarking and the catalogue update workflow using database tooling and FME.

## Getting started

**Requirements:** QGIS 3.28 or later in the 3.x series, an internet connection and access to the relevant AMB services. No additional third-party Python packages are required.

1. Obtain the installable plugin ZIP from an authorized release or package the `open_amb/` directory.
2. In QGIS, open **Plugins → Manage and Install Plugins → Install from ZIP**.
3. Select the ZIP, enable OPENAMB and open its toolbar.

The plugin does not ship credentials. Reverse address lookup requires AMB-authorized access. Saved pins remain in the local QGIS profile; map services and geocoding requests use the relevant AMB endpoints.

## Project information

**Mikel Zeberio Dasca**

Geospatial software development and interface design

Innovation & Artificial Intelligence  
Àrea Metropolitana de Barcelona · 2026

Developed collaboratively within the AMB internship programme. Code licensing is described in `LICENSE`; cartographic data and services remain subject to the applicable AMB terms.
