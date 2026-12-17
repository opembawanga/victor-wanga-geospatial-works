"""
11_GMW_Area_Calculations.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script
    and does NOT hardcode reported mangrove areas.

Purpose:
    Calculate Global Mangrove Watch (GMW) mangrove area in hectares and square
    kilometres from an extracted raster or vector layer using an equal-area CRS
    (EPSG:6933). Vector layers are repaired and dissolved before area calculation
    to avoid double-counting overlapping polygons.

Execution Environment:
    QGIS 3.34 LTR or newer (QGIS Python Console or standalone PyQGIS with GDAL/NumPy).

Required Inputs (user-supplied):
    - Extracted GMW raster (.tif) or polygon vector (.gpkg/.shp) for a target year.

Expected Outputs:
    - CSV summary with year, input mode, count (pixels or polygons), area (ha, km2),
      and valid-data coverage notes.
"""

import csv
from pathlib import Path

from qgis.core import QgsCoordinateReferenceSystem, QgsRasterLayer, QgsVectorLayer
import processing

try:
    from osgeo import gdal
    import numpy as np
except ImportError as exc:
    raise ImportError("GDAL (osgeo) and NumPy are required (bundled with QGIS).") from exc

CONFIG = {
    "gmw_layer": Path("path/to/local/outputs/10_gmw_extraction/gmw_2020_extracted_epsg6933.gpkg"),
    "output_dir": Path("path/to/local/outputs/11_gmw_area"),
    "reference_year": "2020",
    "equal_area_crs": "EPSG:6933",
    "mangrove_pixel_value": 1,
    "nodata_value": 255,
}


def calculate_raster_area(raster_path: Path, mangrove_val: int, nodata_val: int) -> dict:
    ql = QgsRasterLayer(str(raster_path), "GMW Raster")
    if not ql.isValid():
        raise ValueError(f"Invalid raster: {raster_path}")
    ds = gdal.Open(str(raster_path))
    arr = ds.GetRasterBand(1).ReadAsArray()
    gt = ds.GetGeoTransform()
    pixel_area_m2 = abs(gt[1] * gt[5])
    ds = None

    mangrove_pixels = int(np.count_nonzero(arr == mangrove_val))
    valid_pixels = int(np.count_nonzero(arr != nodata_val))
    area_ha = (mangrove_pixels * pixel_area_m2) / 10000.0
    valid_ha = (valid_pixels * pixel_area_m2) / 10000.0
    return {
        "mode": "raster",
        "crs": ql.crs().authid(),
        "feature_or_pixel_count": mangrove_pixels,
        "mangrove_area_ha": round(area_ha, 2),
        "mangrove_area_km2": round(area_ha / 100.0, 4),
        "valid_extent_ha": round(valid_ha, 2),
        "overlap_handling": "Discrete pixel grid (no double-counting)",
    }


def calculate_vector_area(vector_path: Path, equal_area_crs: str) -> dict:
    vl = QgsVectorLayer(str(vector_path), "GMW Vector", "ogr")
    if not vl.isValid() or vl.featureCount() == 0:
        raise ValueError(f"Invalid or empty vector: {vector_path}")
    raw_count = vl.featureCount()

    fixed = processing.run(
        "native:fixgeometries", {"INPUT": vl, "OUTPUT": "TEMPORARY_OUTPUT"}
    )["OUTPUT"]
    eq = processing.run(
        "native:reprojectlayer",
        {"INPUT": fixed, "TARGET_CRS": QgsCoordinateReferenceSystem(equal_area_crs), "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]
    # Dissolve avoids double-counting any overlapping mangrove polygons
    dissolved = processing.run(
        "native:dissolve", {"INPUT": eq, "OUTPUT": "TEMPORARY_OUTPUT"}
    )["OUTPUT"]
    area_m2 = sum(f.geometry().area() for f in dissolved.getFeatures() if f.hasGeometry() and not f.geometry().isEmpty())
    area_ha = area_m2 / 10000.0
    return {
        "mode": "vector",
        "crs": equal_area_crs,
        "feature_or_pixel_count": raw_count,
        "mangrove_area_ha": round(area_ha, 2),
        "mangrove_area_km2": round(area_ha / 100.0, 4),
        "valid_extent_ha": "",
        "overlap_handling": "fixgeometries + dissolve prior to area sum",
    }


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    gmw_path: Path = cfg["gmw_layer"]
    if not gmw_path.exists():
        raise FileNotFoundError(f"GMW input not found: {gmw_path}")

    ext = gmw_path.suffix.lower()
    if ext in {".tif", ".tiff", ".img", ".vrt"}:
        stats = calculate_raster_area(gmw_path, cfg["mangrove_pixel_value"], cfg["nodata_value"])
    elif ext in {".gpkg", ".shp", ".geojson", ".json"}:
        stats = calculate_vector_area(gmw_path, cfg["equal_area_crs"])
    else:
        raise ValueError(f"Unsupported file extension: {ext}")

    stats["reference_year"] = str(cfg["reference_year"])
    out_csv = out_dir / f"gmw_{cfg['reference_year']}_area_summary.csv"
    fieldnames = [
        "reference_year",
        "mode",
        "crs",
        "feature_or_pixel_count",
        "mangrove_area_ha",
        "mangrove_area_km2",
        "valid_extent_ha",
        "overlap_handling",
    ]
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerow(stats)

    print(f"[OK] GMW {cfg['reference_year']} area: {stats['mangrove_area_ha']:,.2f} ha ({stats['crs']})")
    print(f"[OK] Saved area summary CSV: {out_csv}")


if __name__ == "__main__":
    main(CONFIG)
