"""
03_Dynamic_World_Processing.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script
    and does NOT hardcode or fabricate reported Dynamic World statistics.

Purpose:
    Load a user-supplied Dynamic World V1 discrete land-cover raster (integer
    class values 0-8), validate its CRS, clip to the study-area boundary, warp
    to an equal-area CRS (EPSG:6933) for unbiased area statistics, preserve class
    IDs and official Dynamic World labels, and export the clipped raster plus a
    CSV summary table.

Execution Environment:
    QGIS 3.34 LTR or newer - QGIS Python Console or standalone PyQGIS environment
    with GDAL Processing provider enabled.

Required Inputs (user-supplied):
    - Dynamic World V1 single-band integer raster (values 0 to 8; GeoTIFF).
    - Study-area boundary vector file.

Expected Outputs:
    - Clipped and reprojected Dynamic World GeoTIFF (EPSG:6933).
    - CSV summary of pixel counts, areas (ha, km2), and class labels.
"""

import csv
from pathlib import Path

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsRasterLayer,
    QgsVectorLayer,
)
import processing

try:
    from osgeo import gdal
    import numpy as np
except ImportError as exc:
    raise ImportError("This script requires GDAL (osgeo) and NumPy bundled with QGIS.") from exc

# Official Google / WRI Dynamic World V1 class definitions
DYNAMIC_WORLD_CLASSES = {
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
    "input_dir": Path("path/to/local/inputs"),
    "output_dir": Path("path/to/local/outputs/03_dynamic_world"),
    "dynamic_world_raster": "dynamic_world_lamu_2025.tif",
    "study_area_vector": "lamu_county_boundary.gpkg",
    "equal_area_crs": "EPSG:6933",
    "nodata_value": 255,
    "target_resolution_m": 10.0,
}


def validate_inputs(raster_path: Path, vector_path: Path) -> tuple:
    if not raster_path.exists():
        raise FileNotFoundError(f"Dynamic World raster not found: {raster_path}")
    if not vector_path.exists():
        raise FileNotFoundError(f"Study-area boundary not found: {vector_path}")

    raster = QgsRasterLayer(str(raster_path), "Dynamic World Raw")
    vector = QgsVectorLayer(str(vector_path), "Study Area", "ogr")
    if not raster.isValid():
        raise ValueError(f"Invalid raster layer: {raster_path}")
    if not vector.isValid() or vector.featureCount() == 0:
        raise ValueError(f"Invalid or empty vector layer: {vector_path}")
    if not raster.crs().isValid() or not vector.crs().isValid():
        raise ValueError("Both raster and vector inputs must have valid CRS definitions.")
    return raster, vector


def clip_and_reproject_raster(
    raster_path: Path,
    vector_path: Path,
    output_raster: Path,
    target_crs: str,
    nodata_value: int,
    resolution_m: float,
) -> Path:
    """Clip Dynamic World raster to study boundary and warp to equal-area CRS using nearest neighbour."""
    clipped = processing.run(
        "gdal:cliprasterbymasklayer",
        {
            "INPUT": str(raster_path),
            "MASK": str(vector_path),
            "NODATA": nodata_value,
            "CROP_TO_CUTLINE": True,
            "KEEP_RESOLUTION": True,
            "OUTPUT": "TEMPORARY_OUTPUT",
        },
    )["OUTPUT"]

    processing.run(
        "gdal:warpreproject",
        {
            "INPUT": clipped,
            "TARGET_CRS": QgsCoordinateReferenceSystem(target_crs),
            "RESAMPLING": 0,  # Nearest neighbour preserves discrete class IDs
            "NODATA": nodata_value,
            "TARGET_RESOLUTION": resolution_m,
            "DATA_TYPE": 1,  # Byte
            "OUTPUT": str(output_raster),
        },
    )
    if not output_raster.exists():
        raise RuntimeError(f"Expected warped output not created: {output_raster}")
    return output_raster


def compute_class_statistics(raster_path: Path, nodata_value: int, out_csv: Path) -> None:
    """Compute pixel counts and areas (ha, km2) for each Dynamic World class present."""
    ds = gdal.Open(str(raster_path))
    if ds is None:
        raise RuntimeError(f"GDAL could not open raster: {raster_path}")
    band = ds.GetRasterBand(1)
    arr = band.ReadAsArray()
    gt = ds.GetGeoTransform()
    pixel_area_m2 = abs(gt[1] * gt[5])
    ds = None

    valid_mask = (arr != nodata_value) & np.isin(arr, list(DYNAMIC_WORLD_CLASSES.keys()))
    valid_pixels = int(np.count_nonzero(valid_mask))
    if valid_pixels == 0:
        raise ValueError("No valid Dynamic World pixels (0-8) found inside the clipped extent.")

    unique_ids, counts = np.unique(arr[valid_mask], return_counts=True)
    rows = []
    for class_id, count in zip(unique_ids.tolist(), counts.tolist()):
        area_ha = (count * pixel_area_m2) / 10000.0
        area_km2 = area_ha / 100.0
        pct = (count / valid_pixels) * 100.0
        rows.append(
            {
                "class_id": class_id,
                "class_label": DYNAMIC_WORLD_CLASSES[class_id],
                "pixel_count": count,
                "area_ha": round(area_ha, 2),
                "area_km2": round(area_km2, 4),
                "percent_of_valid": round(pct, 4),
            }
        )

    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["class_id", "class_label", "pixel_count", "area_ha", "area_km2", "percent_of_valid"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"[OK] Wrote Dynamic World statistics for {len(rows)} observed classes to {out_csv}")
    print(f"[NOTE] Note any coastal 'Snow and Ice' (class 8) pixels as potential sun-glint/bright-sand artefacts.")


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    raster_path = cfg["input_dir"] / cfg["dynamic_world_raster"]
    vector_path = cfg["input_dir"] / cfg["study_area_vector"]
    validate_inputs(raster_path, vector_path)

    warped_path = out_dir / "dynamic_world_clipped_epsg6933.tif"
    clip_and_reproject_raster(
        raster_path=raster_path,
        vector_path=vector_path,
        output_raster=warped_path,
        target_crs=cfg["equal_area_crs"],
        nodata_value=cfg["nodata_value"],
        resolution_m=cfg["target_resolution_m"],
    )
    csv_path = out_dir / "dynamic_world_class_statistics.csv"
    compute_class_statistics(warped_path, cfg["nodata_value"], csv_path)
    print(f"[OK] Clipped raster saved: {warped_path}")


if __name__ == "__main__":
    main(CONFIG)
