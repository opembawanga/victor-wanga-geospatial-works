# Google Earth Engine JavaScript Workflows

This directory contains four reconstructed Google Earth Engine JavaScript reference implementations for the LAPSSET environmental baseline study.

## Scripts

| Script | Purpose |
|---|---|
| GEE_01 | Sentinel-2 NDVI composite |
| GEE_02 | Sentinel-2 McFeeters NDWI composite |
| GEE_03 | Copernicus GLO-30 Digital Surface Model and slope |
| GEE_04 | FABDEM bare-earth terrain and slope comparison |

## Documentation

See [GEE_WORKFLOWS.md](GEE_WORKFLOWS.md) for dataset identifiers, processing methods, configuration instructions, export products and limitations.

## Execution

Run scripts in the authenticated Google Earth Engine Code Editor:

https://code.earthengine.google.com/

Review the study-area configuration, date ranges, cloud masking and export settings before execution.

## Verification

These are reconstructed reference implementations. Static syntax checks do not establish successful execution or export in Earth Engine. See [TESTING_STATUS.md](../documentation/TESTING_STATUS.md).

Workflow 17 is intentionally omitted.
