# Workflow and Execution Guide

This guide covers software requirements, coordinate reference system (CRS) conventions, and execution instructions for the **Reconstructed Reference Implementations** in `geospatial-code/`.

## Software Requirements

- **QGIS**: 3.34 LTR or newer (tested target environment for PyQGIS API compatibility; bundled Python 3 and GDAL/OGR Processing provider).
- **GDAL/OGR**: 3.6 or newer (bundled with QGIS 3.34+; also usable from OSGeo4W Shell or Linux CLI).
- **Google Earth Engine**: Registered Earth Engine account with access to the web Code Editor (`https://code.earthengine.google.com/`). No private asset IDs are assumed.

## Documented Coordinate Reference Systems (CRS)

Use the CRS appropriate to each spatial operation rather than applying one projection indiscriminately:

| EPSG Code | Name / Type | Primary Use in LAPSSET Workflows |
| :--- | :--- | :--- |
| `EPSG:4326` | WGS 84 (Geographic) | Data ingestion, GPS/GeoJSON interchange, web mapping, and GEE default geometry definitions |
| `EPSG:6933` | WGS 84 / NSIDC EASE-Grid 2.0 Global (Equal Area) | Equal-area land cover, administrative extent, mangrove, and benthic habitat area calculations (hectares) |
| `EPSG:32737` | WGS 84 / UTM Zone 37S (Conformal / Projected) | Local cartographic layouts, graticules, slope/terrain rasters, road/river length calculations (km), and metric buffering in Lamu County |
| `EPSG:21037` | Arc 1960 / UTM Zone 37S (Legacy Kenyan Datum) | Interoperability with legacy Kenyan topographic maps and national cadastral/institutional reference layers (requires explicit datum transformation) |

## Running PyQGIS Scripts

### Option A: QGIS Python Console (Recommended for Layout Scripts)
1. Open QGIS 3.34 LTR or newer.
2. Go to **Plugins > Python Console** and click the **Show Editor** icon.
3. Open the target `.py` file from `pyqgis/scripts/`.
4. Edit the `CONFIG` block at the top of the script to point to your local input and output directories. No machine-specific paths are hardcoded.
5. Click **Run Script** and review console logs and validation summaries.

### Option B: Standalone PyQGIS Environment (OSGeo4W / Linux)
Headless scripts that do not require an open QGIS GUI can be run from an environment where `QGIS_PREFIX_PATH` and `PYTHONPATH` are configured (for example, `python3-qgis` on Linux or OSGeo4W Shell on Windows). Scripts initialise `QgsApplication` only when run outside an active QGIS session.

## Running Google Earth Engine Scripts

1. Open the [Earth Engine Code Editor](https://code.earthengine.google.com/).
2. Paste the contents of a `.js` file from `gee-javascript/`.
3. Replace the default placeholder study-area geometry with your own uploaded asset (or draw a polygon in the Code Editor and name it `studyArea`).
4. Review the date range and cloud-filtering parameters (note the Sentinel-2 2026 verification flag documented in `RECONSTRUCTION_NOTES.md`).
5. Click **Run** to inspect layers and run the generated **Tasks** tab entries to export GeoTIFFs to Google Drive.
