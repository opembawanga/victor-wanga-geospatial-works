# Victor Wanga Opemba | Geospatial Works

**Public technical repository for GIS, Remote Sensing, spatial analysis and geospatial workflow documentation.**

- **Portfolio website:** [Victor Wanga Geospatial Portfolio](https://opembawanga.github.io/victor-wanga-geospatial-portfolio/)
- **GitHub profile:** [opembawanga](https://github.com/opembawanga)

Public technical repository presenting reconstructed reference workflows and supporting documentation for Victor Wanga Opemba's GIS and Remote Sensing work, with a primary academic case study based on the LAPSSET Environmental Baseline Assessment.

## 1. Project Overview

This repository organises reproducible geospatial workflows for the **GIS and Remote Sensing for Environmental Baseline Assessment: Proposed LAPSSET Oil Refinery, Lamu County, Kenya** academic EIA Chapter 4 assignment (Bargoni/Baragoni to Noju study area, Pwani University). It is intended as a learning and reproducibility resource for GIS students, researchers, and geospatial analysts.

## 2. Reconstructed Reference Implementation Disclaimer

All **24 scripts** in this repository (20 PyQGIS Python scripts and 4 Google Earth Engine JavaScript files) are **Reconstructed Reference Implementations**. Original production PyQGIS scripts, Google Earth Engine JavaScript files, and archived chat transcripts are unavailable. These scripts were written from documented workflow methods, known datasets, CRS standards, and processing parameters. They are **not** recovered original files and are **not** claimed to reproduce original report tables verbatim.

Academic baseline outputs referenced in documentation are **not** statutory environmental approvals, NEMA determinations, cadastral surveys, or approved project footprints.

## 3. Repository Structure

```text
victor-wanga-geospatial-works/
|
|-- README.md
|
|-- pyqgis/
|   |-- README.md
|   |-- PYQGIS_WORKFLOWS.md
|   |-- 20 Python scripts
|
|-- gee-javascript/
|   |-- README.md
|   |-- GEE_WORKFLOWS.md
|   |-- 4 JavaScript scripts
|
|-- gdal-ogr/
|   |-- README.md
|   |-- GDAL_OGR_WORKFLOWS.md
|
|-- documentation/
    |-- README.md
    |-- DATA_SOURCES.md
    |-- RECONSTRUCTION_NOTES.md
    |-- TESTING_STATUS.md
    |-- WORKFLOW_GUIDE.md
```

## 4. PyQGIS Workflow Index (20 Scripts)

See [PYQGIS_WORKFLOWS.md](pyqgis/PYQGIS_WORKFLOWS.md) for the script index, required inputs, expected outputs, execution environments and limitations.

The 20 scripts cover:

- **01–08:** Administrative Map, Refinery Location, Dynamic World Processing, Land Cover Symbology, Area Statistics, Corrected Mask Statistics, LULC Layout and HydroRIVERS Processing.
- **09–16:** Protected Areas Processing, GMW Extraction, GMW Area Calculations, GMW Comparison, WWF Mangroves Processing, Benthic Habitat Processing, Environmental Sensitivity Layout and GIS Quality Assurance.
- **18–21:** Copernicus DEM GLO-30 DSM and Slope, Sentinel-2 NDVI/NDWI local processing, OSM Settlements and Infrastructure Inventory, and Thematic Print Layout from Selected Layers.

**Note:** Script numbering intentionally retains the original sequence; no script numbered 17 is currently present.
## 5. Google Earth Engine Workflow Index (4 Scripts)

See [GEE_WORKFLOWS.md](gee-javascript/GEE_WORKFLOWS.md) for dataset IDs, formulas, processing methods and export parameters.

- `GEE_01_Sentinel2_NDVI_Composite.js` — Sentinel-2 NDVI using `COPERNICUS/S2_SR_HARMONIZED`.
- `GEE_02_Sentinel2_NDWI_Composite.js` — McFeeters NDWI using `COPERNICUS/S2_SR_HARMONIZED`.
- `GEE_03_Copernicus_GLO30_Terrain_Analysis.js` — Copernicus GLO-30 DSM using `COPERNICUS/DEM/GLO30`.
- `GEE_04_FABDEM_Terrain_Analysis.js` — FABDEM supplementary bare-earth DTM using `projects/sat-io/open-datasets/FABDEM`.

## 6. GDAL/OGR Resources

See [GDAL_OGR_WORKFLOWS.md](gdal-ogr/GDAL_OGR_WORKFLOWS.md) for reference GDAL/OGR command-line workflows, including `ogr2ogr`, `gdalwarp` and `gdaldem`.

No additional scripts were fabricated to pad the folder.

## 7. Software Requirements

- **QGIS 3.34 LTR or newer**, with bundled Python, `qgis.core`, Processing, GDAL/OGR and NumPy.
- **GDAL/OGR 3.6+** for command-line reference workflows.
- **Google Earth Engine** account with Code Editor access: https://code.earthengine.google.com/

## 8. Installation and Execution Instructions

See [WORKFLOW_GUIDE.md](documentation/WORKFLOW_GUIDE.md) for step-by-step instructions covering:

- QGIS Python Console execution.
- Standalone PyQGIS environment considerations.
- Coordinate Reference System selection, including `EPSG:4326`, `EPSG:6933`, `EPSG:32737` and `EPSG:21037`.
- Google Earth Engine Code Editor execution and export tasks.

## 9. Dataset Sourcing and Licensing

Raw third-party datasets are **not** stored in or redistributed through this repository.

See [DATA_SOURCES.md](documentation/DATA_SOURCES.md) for official data links, custodians, licences, attribution requirements and redistribution restrictions, including FABDEM's `CC BY-NC-SA 4.0` licence.

## 10. Testing Limitations

The documented static inspection and syntax checks used Python `3.11.2` with `python3 -m py_compile` and Node.js `v18.20.4` with `node --check`.

These checks do **not** establish successful live execution inside QGIS or Google Earth Engine, nor do they verify exported spatial outputs.

See [TESTING_STATUS.md](documentation/TESTING_STATUS.md) and [RECONSTRUCTION_NOTES.md](documentation/RECONSTRUCTION_NOTES.md) for the testing status and reconstruction limitations.

## 11. Contribution and Reuse Guidance

These reference workflows may be adapted to other study areas by updating the `CONFIG` block in PyQGIS scripts or the `CONFIGURATION` section in Earth Engine scripts with authorised datasets and boundary assets.

Retain attribution for upstream spatial datasets and document modifications, processing assumptions and limitations.

## 12. Portfolio and Repository Scope

This repository is the public location for the technical scripts and workflow documentation described above.

The associated portfolio website presents project context, cartographic outputs, research support and professional information.

- **Portfolio website:** https://opembawanga.github.io/victor-wanga-geospatial-portfolio/
- **GitHub profile:** https://github.com/opembawanga

The portfolio website source is maintained separately from this public technical repository. The website and repository links should be checked against their live destinations after publication.