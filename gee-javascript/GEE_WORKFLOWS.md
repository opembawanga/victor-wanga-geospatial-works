# Google Earth Engine JavaScript Workflows

## Provenance Status

All four scripts in this folder are **Reconstructed Reference Implementations**. Original Google Earth Engine JavaScript files are unavailable. Exact original SCL cloud-masking thresholds, scene filters, and export settings may differ from these reference scripts.

No authenticated Earth Engine Code Editor execution or Google Drive export verification has been performed in this repository environment.

## Script Reference Table

| File | Dataset ID | Required Bands | Date / Source | Processing Method | Export Products | Limitations |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `GEE_01_Sentinel2_NDVI_Composite.js` | `COPERNICUS/S2_SR_HARMONIZED` | `B4`, `B8`, `SCL` (unscaled) | `2026-10-01` to `2026-12-02` (verify year) | Scene cloud filter (`<80%`), SCL mask (4, 5, 6), scale reflectance only (`0.0001`), median NDVI | `Lamu_S2_NDVI_Median_10m` (`EPSG:32737`, 10 m) | Original SCL thresholds unrecovered; 2026 date flagged |
| `GEE_02_Sentinel2_NDWI_Composite.js` | `COPERNICUS/S2_SR_HARMONIZED` | `B3`, `B8`, `SCL` (unscaled) | `2026-10-01` to `2026-12-02` (verify year) | Same masking/scaling pipeline; McFeeters NDWI `(B3-B8)/(B3+B8)` median | `Lamu_S2_NDWI_Median_10m` (`EPSG:32737`, 10 m) | Distinct from MNDWI/NDMI; sensitive to turbidity & built-up noise |
| `GEE_03_Copernicus_GLO30_Terrain_Analysis.js` | `COPERNICUS/DEM/GLO30` | `DEM` | Global 30 m DSM (EGM2008) | Mosaic + `setDefaultProjection`, clip, `ee.Terrain.slope`, stats | DSM & slope GeoTIFFs (`EPSG:32737`, 30 m) | **DSM** (includes canopy/structures), not bare-earth DTM |
| `GEE_04_FABDEM_Terrain_Analysis.js` | `projects/sat-io/open-datasets/FABDEM` | Elevation band | Community 30 m bare-earth DTM (V1-2) | Mosaic + `setDefaultProjection`, clip, `ee.Terrain.slope`, stats | DTM & slope GeoTIFFs (`EPSG:32737`, 30 m) | Supplementary only; CC BY-NC-SA 4.0; do not replace GLO-30 results |

## Configuration & Execution Instructions

1. Open the [Google Earth Engine Code Editor](https://code.earthengine.google.com/) with an authenticated Earth Engine account.
2. Paste a script's contents into a new editor script.
3. Replace `REPLACE_WITH_YOUR_LAMU_COUNTY_ASSET_ID` with your uploaded Lamu County boundary asset (or leave placeholder to test with the included `FALLBACK_BOUNDS` rectangle covering northern coastal Kenya).
4. Click **Run** to execute empty-collection checks, inspect layers/stats in the **Console** and **Map** panels, then open the **Tasks** tab and click **RUN** to export GeoTIFFs to Google Drive (`LAPSSET_EIA_EXPORTS`).

See `../documentation/TESTING_STATUS.md` for actual verification status.
