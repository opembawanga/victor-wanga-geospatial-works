# Victor Wanga Opemba | Geospatial Works

**Public technical repository for GIS, Remote Sensing, spatial analysis and geospatial workflow documentation.**

- **Portfolio website:** [https://opembawanga.github.io/victor-wanga-geospatial-portfolio/](https://opembawanga.github.io/victor-wanga-geospatial-portfolio/)
- **GitHub profile:** [https://github.com/opembawanga](https://github.com/opembawanga)

Public technical repository presenting reconstructed reference workflows and supporting documentation for Victor Wanga Opemba's GIS and Remote Sensing work, with a primary academic case study based on the LAPSSET Environmental Baseline Assessment.

## 1. Project Overview

This directory organises reproducible geospatial workflows for the **GIS and Remote Sensing for Environmental Baseline Assessment: Proposed LAPSSET Oil Refinery, Lamu County, Kenya** academic EIA Chapter 4 assignment (Bargoni/Baragoni to Noju study area, Pwani University). It is intended as a learning and reproducibility resource for GIS students, researchers, and geospatial analysts.

## 2. Reconstructed Reference Implementation Disclaimer

All **24 scripts** in this repository (20 PyQGIS Python scripts and 4 Google Earth Engine JavaScript files) are **Reconstructed Reference Implementations**. Original production PyQGIS scripts, Google Earth Engine JavaScript files, and archived chat transcripts are unavailable. These scripts were written from documented workflow methods, known datasets, CRS standards, and processing parameters. They are **not** recovered original files and are **not** claimed to reproduce original report tables verbatim.

Academic baseline outputs referenced in documentation are **not** statutory environmental approvals, NEMA determinations, cadastral surveys, or approved project footprints.

## 3. Repository Structure

```text
victor-wanga-geospatial-works/
  README.md
  gee-javascript/
    README.md
    GEE_01_Sentinel2_NDVI_Composite.js
    GEE_02_Sentinel2_NDWI_Composite.js
    GEE_03_Copernicus_GLO30_Terrain_Analysis.js
    GEE_04_FABDEM_Terrain_Analysis.js
  pyqgis/
    README.md
    scripts/
      01_Administrative_Map.py
      02_Refinery_Location.py
      03_Dynamic_World_Processing.py
      04_Land_Cover_Symbology.py
      05_Area_Statistics.py
      06_Corrected_Mask_Statistics.py
      07_LULC_Layout.py
      08_HydroRIVERS_Processing.py
      09_Protected_Areas_Processing.py
      10_GMW_Extraction.py
      11_GMW_Area_Calculations.py
      12_GMW_Comparison.py
      13_WWF_Mangroves_Processing.py
      14_Benthic_Habitat_Processing.py
      15_Environmental_Sensitivity_Layout.py
      16_GIS_Quality_Assurance.py
      18_Copernicus_DEM_Elevation_Slope_Processing.py
      19_Sentinel2_NDVI_NDWI_GEE_Processing.py
      20_OSM_Settlements_Infrastructure_Inventory.py
      21_Thematic_Print_Layout_From_Selected_Layers.py
  gdal-ogr/
    README.md
  documentation/
    DATA_SOURCES.md
    WORKFLOW_GUIDE.md
    TESTING_STATUS.md
    RECONSTRUCTION_NOTES.md
```

Workflow number `17` is intentionally omitted because no documented workflow carries that number.

## 4. PyQGIS Workflow Index (20 Scripts)

See [pyqgis/README.md](pyqgis/README.md) for inputs, outputs, and execution notes:
- **01 to 08:** Administrative Map, Refinery Location, Dynamic World Processing, Land Cover Symbology, Area Statistics, Corrected Mask Statistics, LULC Layout, HydroRIVERS Processing.
- **09 to 16:** Protected Areas Processing, GMW Extraction, GMW Area Calculations, GMW Comparison, WWF Mangroves Processing, Benthic Habitat Processing, Environmental Sensitivity Layout (baseline feature overlay with no invented weights), GIS Quality Assurance (read-only audit).
- **18 to 21:** Copernicus DEM GLO-30 DSM & Slope, Sentinel-2 NDVI/NDWI local processing (`exports` and `bands` modes), OSM Settlements & Infrastructure Inventory, Thematic Print Layout from visible QGIS layers.

## 5. Google Earth Engine Workflow Index (4 Scripts)

See [gee-javascript/README.md](gee-javascript/README.md) for dataset IDs, formulas, and export parameters:
- `GEE_01_Sentinel2_NDVI_Composite.js` (`COPERNICUS/S2_SR_HARMONIZED`)
- `GEE_02_Sentinel2_NDWI_Composite.js` (`COPERNICUS/S2_SR_HARMONIZED`, McFeeters NDWI)
- `GEE_03_Copernicus_GLO30_Terrain_Analysis.js` (`COPERNICUS/DEM/GLO30` DSM)
- `GEE_04_FABDEM_Terrain_Analysis.js` (`projects/sat-io/open-datasets/FABDEM` supplementary bare-earth DTM)

## 6. GDAL/OGR Resources

See [gdal-ogr/README.md](gdal-ogr/README.md) for reference GDAL/OGR CLI commands (`ogr2ogr`, `gdalwarp`, `gdaldem`). No extra scripts were fabricated to pad the folder.

## 7. Software Requirements

- **QGIS 3.34 LTR or newer** (bundled Python 3, `qgis.core`, `processing`, GDAL/OGR, NumPy).
- **GDAL/OGR 3.6+** for CLI reference commands.
- **Google Earth Engine** account with Code Editor access (`https://code.earthengine.google.com/`).

## 8. Installation and Execution Instructions

See [documentation/WORKFLOW_GUIDE.md](documentation/WORKFLOW_GUIDE.md) for step-by-step instructions covering QGIS Python Console execution, standalone PyQGIS considerations, CRS selection (`EPSG:4326`, `EPSG:6933`, `EPSG:32737`, `EPSG:21037`), and Earth Engine Code Editor export tasks.

## 9. Dataset Sourcing and Licensing

Raw third-party datasets are **not** stored in or redistributed through this repository. See [documentation/DATA_SOURCES.md](documentation/DATA_SOURCES.md) for official links, custodians, licences (including FABDEM `CC BY-NC-SA 4.0`), attribution, and redistribution restrictions.

## 10. Testing Limitations

All 24 scripts passed static inspection and syntax checks (`python3 -m py_compile` on Python `3.11.2`; `node --check` on Node.js `v18.20.4`), **not** live execution inside QGIS or Google Earth Engine. See [documentation/TESTING_STATUS.md](documentation/TESTING_STATUS.md) and [documentation/RECONSTRUCTION_NOTES.md](documentation/RECONSTRUCTION_NOTES.md).

## 11. Contribution and Reuse Guidance

You are welcome to adapt these reference scripts to other study areas by updating the `CONFIG` block (PyQGIS) or `CONFIGURATION` section (Earth Engine) with your own authorised datasets and boundary assets. Retain attribution for all upstream spatial datasets and clearly document any modifications.


## 12. Portfolio and Repository Scope

This repository is the public location for the technical scripts and workflow documentation described above. The associated portfolio website presents project context, cartographic outputs, research support and professional information.

- **Portfolio website:** https://opembawanga.github.io/victor-wanga-geospatial-portfolio/
- **GitHub profile:** https://github.com/opembawanga

The portfolio website source is maintained separately from this public technical repository. The website and repository links should be checked against their live destinations after publication.
