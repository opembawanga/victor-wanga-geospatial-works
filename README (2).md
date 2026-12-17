# PyQGIS Automation Scripts

## Provenance Statement

All scripts under `pyqgis/scripts/` are **Reconstructed Reference Implementations** written from documented LAPSSET GIS and Remote Sensing workflows, known datasets, CRS standards, and processing parameters. They are **not** recovered original production scripts and are **not** claimed to reproduce original report tables verbatim.

Workflow number `17` is intentionally omitted because no documented workflow carries that number.

## Reconstructed Workflows: Batch 2 (Scripts 01 to 08)

| # | Script | Purpose | Required Inputs | Expected Outputs | Environment |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 01 | `01_Administrative_Map.py` | Lamu County administrative study-area map layout | Administrative boundary vector | Reprojected GeoPackage (if needed), PDF, PNG, `.qgz` | QGIS Python Console |
| 02 | `02_Refinery_Location.py` | Contextual map of proposed refinery location (non-statutory) | Admin boundary + refinery point/polygon layer | Reprojected GeoPackages, PDF, PNG, `.qgz` | QGIS Python Console |
| 03 | `03_Dynamic_World_Processing.py` | Clip Dynamic World V1 raster, warp to `EPSG:6933`, compute class stats | Dynamic World raster (0 to 8) + boundary vector | Clipped `EPSG:6933` GeoTIFF + CSV statistics | Console / Standalone |
| 04 | `04_Land_Cover_Symbology.py` | Apply official Dynamic World V1 categorical palette without altering values | Processed Dynamic World GeoTIFF | `.qml` style file + optional `.qgz` | QGIS Python Console |
| 05 | `05_Area_Statistics.py` | Compute class areas (ha, km2) and compare against boundary extent | Land-cover raster + boundary vector | Area statistics CSV | Console / Standalone |
| 06 | `06_Corrected_Mask_Statistics.py` | Enforce fresh mask, separate NoData/invalid pixels, assert 100% valid share | Land-cover raster + boundary vector | Masked `EPSG:6933` GeoTIFF + corrected CSV | Console / Standalone |
| 07 | `07_LULC_Layout.py` | Export publication-style A4 landscape LULC map layout | Processed Dynamic World raster + optional boundary | PDF, PNG, optional `.qgz` | QGIS Python Console |
| 08 | `08_HydroRIVERS_Processing.py` | Clip HydroRIVERS v1.0, check fields, compute lengths in `EPSG:32737` | HydroRIVERS line vector + boundary vector | Clipped GeoPackage (`calc_len_km`) + summary CSV | Console / Standalone |

## Reconstructed Workflows: Batch 3 (Scripts 09 to 16)

| # | Script | Purpose | Required Inputs | Expected Outputs | Environment |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 09 | `09_Protected_Areas_Processing.py` | Intersect protected-area polygons (e.g., WDPA) with study area in `EPSG:6933` | Protected-areas polygon + boundary vector | Intersected GeoPackage + summary CSV (handles empty intersections) | Console / Standalone |
| 10 | `10_GMW_Extraction.py` | Extract GMW raster or vector data for configurable reference years (2020, 2025) | GMW raster/vector + boundary vector | Clipped `EPSG:6933` layer + provenance JSON | Console / Standalone |
| 11 | `11_GMW_Area_Calculations.py` | Compute GMW mangrove area (ha, km2) with dissolve/pixel overlap safeguards | Extracted GMW raster or vector | Area summary CSV | Console / Standalone |
| 12 | `12_GMW_Comparison.py` | Compare two GMW years (vector overlay or aligned raster grid) with caveats | Two extracted GMW layers (matching mode) | Persistence/gain/loss layer + comparison CSV | Console / Standalone |
| 13 | `13_WWF_Mangroves_Processing.py` | Repair/clip WWF/KMFRI/KFS mangroves and compute dissolved & undissolved area | WWF/KMFRI/KFS polygon + boundary vector | Clipped GeoPackage + summary CSV | Console / Standalone |
| 14 | `14_Benthic_Habitat_Processing.py` | Conditionally repair invalid polygons, clip benthic habitats, summarise by class | Benthic polygon + boundary vector | Repaired/clipped GeoPackage + class CSV | Console / Standalone |
| 15 | `15_Environmental_Sensitivity_Layout.py` | Transparent baseline feature overlay map (no invented weights/scores) with disclaimer | Required boundary + optional baseline layers | PDF, PNG, optional `.qgz` | QGIS Python Console |
| 16 | `16_GIS_Quality_Assurance.py` | Read-only QA audit of vector/raster CRS, geometry, fields, IDs, and NoData | Configured list of datasets | `qa_report.json` + `qa_report.csv` | Console / Standalone |

## Additional Workflows: Batch 4 Audited (Scripts 18 to 21)

| # | Script | Purpose | Required Inputs | Expected Outputs | Environment | Known Limitations |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 18 | `18_Copernicus_DEM_Elevation_Slope_Processing.py` | Clip/reproject Copernicus GLO-30 DSM to `EPSG:32737`, compute slope & stats | Copernicus GLO-30 DSM GeoTIFF + optional AOI | Reprojected DSM, slope GeoTIFF, metadata JSON | QGIS Python Console / Standalone | DSM includes canopy/structures (not bare-earth DTM; keep FABDEM separate) |
| 19 | `19_Sentinel2_NDVI_NDWI_GEE_Processing.py` | Local post-processing (`exports` mode) or local band math (`bands` mode) for NDVI/NDWI | GEE exports OR local B03/B04/B08 GeoTIFFs + AOI | Clipped `EPSG:32737` NDVI/NDWI GeoTIFFs + metadata JSON | QGIS Python Console / Standalone | Cloud masking is done in GEE scripts, not here; 2026 date flagged for verification |
| 20 | `20_OSM_Settlements_Infrastructure_Inventory.py` | Validate, repair, clip & summarise optional OSM buildings/roads/places | AOI + optional OSM GeoPackages | Cleaned GeoPackages + inventory & road-class CSVs | QGIS Python Console / Standalone | Crowd-sourced data; not guaranteed complete |
| 21 | `21_Thematic_Print_Layout_From_Selected_Layers.py` | Export A4 landscape PDF/PNG from checked/visible QGIS layers with north arrow & dynamic CRS | Active QGIS project with checked valid layers | PDF and PNG exports (source `.qgz` unchanged) | QGIS Python Console | Requires open QGIS project GUI |

See `../documentation/TESTING_STATUS.md` for actual verification status across all scripts.
