"""
05_Area_Statistics.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script
    and does NOT hardcode reported area figures.

Purpose:
    Calculate land-cover class areas (hectares and km2) and percentages inside a
    study-area boundary using an equal-area CRS (EPSG:6933). Clearly distinguishes
    total study-area polygon extent from valid classified raster area, reporting
    NoData and unclassified pixel coverage separately.

Execution Environment:
    QGIS 3.34 LTR or newer (QGIS Python Console or standalone PyQGIS with GDAL/NumPy).

Required Inputs (user-supplied):
    - Discrete land-cover raster (e.g., Dynamic World V1 values 0-8).
    - Study-area boundary vector file.

Expected Outputs:
    - CSV table of class areas, percentages of valid classified area, and coverage metadata.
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

CLASS_LABELS = {
    0: "Water",
    1: "Trees",
    2: "Grass",
    3: "Flooded Vegetation",
    4: "Crops",
    5: "Shrub and Scrub",
    6: "Built",
    7: "Bare",
    8: "Snow and Ice",
}

CONFIG = {
    "land_cover_raster": Path("path/to/local/outputs/03_dynamic_world/dynamic_world_clipped_epsg6933.tif"),
    "study_area_vector": Path("path/to/local/inputs/lamu_county_boundary.gpkg"),
    "output_dir": Path("path/to/local/outputs/05_area_statistics"),
    "equal_area_crs": "EPSG:6933",
    "nodata_value": 255,
    "output_csv": "land_cover_area_statistics.csv",
}


def compute_boundary_area_ha(vector_path: Path, equal_area_crs: str) -> float:
    """Reproject boundary to equal-area CRS and sum valid polygon areas in hectares."""
    layer = QgsVectorLayer(str(vector_path), "Study Area", "ogr")
    if not layer.isValid() or layer.featureCount() == 0:
        raise ValueError(f"Invalid or empty study-area boundary: {vector_path}")
    reproj = processing.run(
        "native:reprojectlayer",
        {
            "INPUT": layer,
            "TARGET_CRS": QgsCoordinateReferenceSystem(equal_area_crs),
            "OUTPUT": "TEMPORARY_OUTPUT",
        },
    )["OUTPUT"]
    area_m2 = sum(f.geometry().area() for f in reproj.getFeatures() if f.hasGeometry() and not f.geometry().isEmpty())
    return area_m2 / 10000.0


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    raster_path: Path = cfg["land_cover_raster"]
    vector_path: Path = cfg["study_area_vector"]
    if not raster_path.exists():
        raise FileNotFoundError(f"Land-cover raster not found: {raster_path}")
    if not vector_path.exists():
        raise FileNotFoundError(f"Study-area vector not found: {vector_path}")

    qlayer = QgsRasterLayer(str(raster_path), "Land Cover")
    if not qlayer.isValid():
        raise ValueError(f"Invalid raster layer: {raster_path}")
    if qlayer.crs().authid() != cfg["equal_area_crs"]:
        print(
            f"[WARNING] Raster CRS is {qlayer.crs().authid()}, expected {cfg['equal_area_crs']} "
            "for unbiased equal-area statistics. Reproject before trusting pixel areas."
        )

    boundary_area_ha = compute_boundary_area_ha(vector_path, cfg["equal_area_crs"])

    ds = gdal.Open(str(raster_path))
    if ds is None:
        raise RuntimeError(f"GDAL could not open raster: {raster_path}")
    arr = ds.GetRasterBand(1).ReadAsArray()
    gt = ds.GetGeoTransform()
    pixel_area_m2 = abs(gt[1] * gt[5])
    ds = None

    nodata_val = cfg["nodata_value"]
    total_pixels = arr.size
    nodata_pixels = int(np.count_nonzero(arr == nodata_val))
    valid_class_mask = (arr != nodata_val) & np.isin(arr, list(CLASS_LABELS.keys()))
    valid_pixels = int(np.count_nonzero(valid_class_mask))
    unclassified_pixels = total_pixels - nodata_pixels - valid_pixels

    if valid_pixels == 0:
        raise ValueError("No valid classified pixels found in raster.")

    valid_area_ha = (valid_pixels * pixel_area_m2) / 10000.0
    rows = []
    unique_ids, counts = np.unique(arr[valid_class_mask], return_counts=True)
    for cid, cnt in zip(unique_ids.tolist(), counts.tolist()):
        area_ha = (cnt * pixel_area_m2) / 10000.0
        rows.append(
            {
                "class_id": cid,
                "class_label": CLASS_LABELS[cid],
                "pixel_count": cnt,
                "area_ha": round(area_ha, 2),
                "area_km2": round(area_ha / 100.0, 4),
                "pct_of_valid_classified": round((cnt / valid_pixels) * 100.0, 4),
                "pct_of_boundary_extent": round((area_ha / boundary_area_ha) * 100.0, 4) if boundary_area_ha else "",
            }
        )

    out_csv = out_dir / cfg["output_csv"]
    fieldnames = [
        "class_id",
        "class_label",
        "pixel_count",
        "area_ha",
        "area_km2",
        "pct_of_valid_classified",
        "pct_of_boundary_extent",
    ]
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"[INFO] Study-area boundary extent ({cfg['equal_area_crs']}): {boundary_area_ha:,.2f} ha")
    print(f"[INFO] Valid classified raster area: {valid_area_ha:,.2f} ha ({valid_pixels:,} pixels)")
    print(f"[INFO] NoData pixels: {nodata_pixels:,} | Unclassified non-NoData pixels: {unclassified_pixels:,}")
    print(f"[OK] Saved area statistics CSV: {out_csv}")


if __name__ == "__main__":
    main(CONFIG)
