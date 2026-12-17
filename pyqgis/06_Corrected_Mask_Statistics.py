"""
06_Corrected_Mask_Statistics.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script
    and does NOT assume outputs must match previously reported project tables.

Difference Between Script 05 and Script 06:
    - Script 05 computes class statistics directly from an already-clipped raster,
      reporting boundary extent separately for reference.
    - Script 06 explicitly enforces a fresh study-area polygon mask, separates
      NoData, invalid/out-of-range, and valid class pixels BEFORE calculating
      denominators, and runs integrity assertions so percentages sum to 100.0%
      without double-counting edge pixels or mixing denominators.

Execution Environment:
    QGIS 3.34 LTR or newer (QGIS Python Console or standalone PyQGIS with GDAL/NumPy).

Required Inputs (user-supplied):
    - Land-cover raster (GeoTIFF, integer classes 0-8).
    - Study-area boundary vector file.

Expected Outputs:
    - Masked equal-area land-cover raster (EPSG:6933).
    - Corrected CSV statistics table with separate excluded/NoData accounting.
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
    "land_cover_raster": Path("path/to/local/inputs/dynamic_world_lamu_2025.tif"),
    "study_area_vector": Path("path/to/local/inputs/lamu_county_boundary.gpkg"),
    "output_dir": Path("path/to/local/outputs/06_corrected_mask_statistics"),
    "equal_area_crs": "EPSG:6933",
    "nodata_value": 255,
    "target_resolution_m": 10.0,
    "output_csv": "corrected_mask_land_cover_statistics.csv",
}


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    raster_path: Path = cfg["land_cover_raster"]
    vector_path: Path = cfg["study_area_vector"]
    if not raster_path.exists() or not vector_path.exists():
        raise FileNotFoundError("Ensure both land_cover_raster and study_area_vector exist locally.")

    mask_layer = QgsVectorLayer(str(vector_path), "Mask", "ogr")
    if not mask_layer.isValid() or mask_layer.featureCount() == 0:
        raise ValueError(f"Invalid or empty mask polygon: {vector_path}")

    # Step 1: Fix geometry and reproject mask to equal-area CRS
    fixed_mask = processing.run(
        "native:fixgeometries",
        {"INPUT": mask_layer, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]
    mask_eq = processing.run(
        "native:reprojectlayer",
        {
            "INPUT": fixed_mask,
            "TARGET_CRS": QgsCoordinateReferenceSystem(cfg["equal_area_crs"]),
            "OUTPUT": str(out_dir / "study_area_mask_epsg6933.gpkg"),
        },
    )["OUTPUT"]

    # Step 2: Reproject raster with nearest neighbour to match equal-area CRS
    warped = processing.run(
        "gdal:warpreproject",
        {
            "INPUT": str(raster_path),
            "TARGET_CRS": QgsCoordinateReferenceSystem(cfg["equal_area_crs"]),
            "RESAMPLING": 0,
            "NODATA": cfg["nodata_value"],
            "TARGET_RESOLUTION": cfg["target_resolution_m"],
            "DATA_TYPE": 1,
            "OUTPUT": "TEMPORARY_OUTPUT",
        },
    )["OUTPUT"]

    # Step 3: Apply strict polygon mask
    masked_tif = out_dir / "land_cover_masked_epsg6933.tif"
    processing.run(
        "gdal:cliprasterbymasklayer",
        {
            "INPUT": warped,
            "MASK": mask_eq,
            "NODATA": cfg["nodata_value"],
            "CROP_TO_CUTLINE": True,
            "KEEP_RESOLUTION": True,
            "OUTPUT": str(masked_tif),
        },
    )

    # Step 4: Separate valid, NoData, and out-of-range pixels
    ds = gdal.Open(str(masked_tif))
    if ds is None:
        raise RuntimeError(f"Unable to open masked raster: {masked_tif}")
    arr = ds.GetRasterBand(1).ReadAsArray()
    gt = ds.GetGeoTransform()
    pixel_area_m2 = abs(gt[1] * gt[5])
    ds = None

    nodata_val = cfg["nodata_value"]
    is_nodata = arr == nodata_val
    is_valid_class = (~is_nodata) & np.isin(arr, list(CLASS_LABELS.keys()))
    is_invalid_value = (~is_nodata) & (~is_valid_class)

    valid_pixels = int(np.count_nonzero(is_valid_class))
    nodata_pixels = int(np.count_nonzero(is_nodata))
    invalid_pixels = int(np.count_nonzero(is_invalid_value))

    assert valid_pixels + nodata_pixels + invalid_pixels == arr.size, "Pixel accounting mismatch!"
    if valid_pixels == 0:
        raise ValueError("Zero valid land-cover pixels remained after masking.")

    rows = []
    pct_sum = 0.0
    unique_ids, counts = np.unique(arr[is_valid_class], return_counts=True)
    for cid, cnt in zip(unique_ids.tolist(), counts.tolist()):
        area_ha = (cnt * pixel_area_m2) / 10000.0
        pct = (cnt / valid_pixels) * 100.0
        pct_sum += pct
        rows.append(
            {
                "category": "valid_class",
                "class_id": cid,
                "class_label": CLASS_LABELS[cid],
                "pixel_count": cnt,
                "area_ha": round(area_ha, 2),
                "area_km2": round(area_ha / 100.0, 4),
                "pct_of_valid_area": round(pct, 4),
            }
        )

    # Append excluded accounting rows with blank percentage so they never inflate valid totals
    for cat, label, cnt in [
        ("excluded_nodata", "Outside Mask / NoData", nodata_pixels),
        ("excluded_invalid", "Invalid / Out-of-Range Code", invalid_pixels),
    ]:
        area_ha = (cnt * pixel_area_m2) / 10000.0
        rows.append(
            {
                "category": cat,
                "class_id": "",
                "class_label": label,
                "pixel_count": cnt,
                "area_ha": round(area_ha, 2),
                "area_km2": round(area_ha / 100.0, 4),
                "pct_of_valid_area": "",
            }
        )

    out_csv = out_dir / cfg["output_csv"]
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["category", "class_id", "class_label", "pixel_count", "area_ha", "area_km2", "pct_of_valid_area"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"[CHECK] Sum of valid class percentages: {pct_sum:.6f}% (expected ~100.0%)")
    print(f"[OK] Saved corrected masked raster: {masked_tif}")
    print(f"[OK] Saved corrected statistics CSV: {out_csv}")


if __name__ == "__main__":
    main(CONFIG)
