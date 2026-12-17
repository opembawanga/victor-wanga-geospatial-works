# Reconstruction Notes and Project Provenance

## Purpose

This document records the methodology, known project parameters, and open verification items governing the **Reconstructed Reference Implementations** in `geospatial-code/`.

## Project Context

- **Project**: GIS and Remote Sensing for Environmental Baseline Assessment: Proposed LAPSSET Oil Refinery, Lamu County, Kenya.
- **Study Area**: Bargoni/Baragoni to Noju, Lamu County.
- **Academic Context**: Completed academic EIA assignment at Pwani University (non-statutory; not a NEMA approval, cadastral survey, or approved project footprint).
- **Author Role**: Group Leader and sole GIS and Remote Sensing Specialist, responsible for Chapter 4: GIS and Remote Sensing Spatial Baseline.

## Documented Project Results (Reference Benchmarks Only)

The figures below are documented project outcomes preserved for context. **None of these values are hardcoded into scripts or forced as analytical outputs.**

- Administrative extent: `604,702.16 ha`
- Sentinel-2 scene count: `145 scenes`, documented analysis window `1 October to 2 December 2026` (**verification flag**: verify year `2026` vs `2025` against original project documentation and image export logs)
- NDVI range: `-0.15 to 0.82`
- NDWI range: `-0.45 to 0.65`
- Dynamic World 2025 mapped area: `604,806.95 ha` (woody cover `94.19%`)
- Copernicus GLO-30 DSM elevation range: `-3.54 to 150.59 m` (mean `24.29 m`, median `21.38 m`, EGM2008 vertical datum)
- Slope between `0` and `2` degrees: `80.724%`
- OpenStreetMap buildings: `39,858`
- OpenStreetMap roads: `7,122 features`, approximately `3,527.60 km`
- HydroRIVERS: `292 features`, approximately `1,315.30 km`
- Global Mangrove Watch 2020: `4,150.88 ha`
- Global Mangrove Watch 2025: `4,242.08 ha`
- WWF/KMFRI/KFS mangrove data: `4,193.41 ha` (`10,147 polygons`)
- Go Blue benthic habitat area: `2,991.89 ha` (`13 of 15 polygons repaired`)

## Why Reconstructed Outputs May Differ

Users re-running these reconstructed scripts should expect modest differences from the documented figures above due to:
1. **Dataset version updates** (e.g., OSM live edits, updated GMW releases, or revised administrative boundary polygons).
2. **Spatial resolution and resampling** (nearest-neighbour vs bilinear resampling, pixel-grid alignment).
3. **Masking and cloud-filtering thresholds** (SCL classes, cloud probability buffers, or coastal ocean masking).
4. **Geometry repair rules** (dissolve order, sliver removal, multipart-to-singlepart conversion, or `makevalid` tolerances).
5. **CRS selection** (equal-area `EPSG:6933` vs UTM `EPSG:32737` vs legacy `EPSG:21037`).
6. **Software version differences** across QGIS 3.34+ and GDAL/PROJ libraries.

## Terrain Model Clarification

- **Copernicus GLO-30 (`GEE_03` / PyQGIS `18`)** is a **Digital Surface Model (DSM)** that includes vegetation canopy and built structures.
- **FABDEM (`GEE_04`)** is a supplementary **bare-earth Digital Terrain Model (DTM)** comparison workflow and is **not** the source of the reported Copernicus GLO-30 elevation and slope figures.
