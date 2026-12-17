"""
10_GMW_Extraction.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script
    and does NOT bundle or fabricate Global Mangrove Watch datasets.

Purpose:
    Extract user-supplied Global Mangrove Watch (GMW) data (raster GeoTIFF or
    vector polygon file) for a configurable reference year (e.g., 2020 or 2025)
    by clipping/masking to the Lamu County study-area boundary while preserving
    original classification values and logging dataset provenance.

Execution Environment:
    QGIS 3.34 LTR or newer (QGIS Python Console or standalone PyQGIS with GDAL).

Required Inputs (user-supplied):
    - GMW raster (.tif) or vector (.gpkg/.shp) dataset for a target year.
    - Study-area boundary polygon vector file.

Expected Outputs:
    - Extracted GMW dataset clipped to study area in configurable output_dir.
    - Metadata provenance JSON file recording year, CRS, and input format.
"""

import json
from pathlib import Path

from qgis.core import QgsCoordinateReferenceSystem, QgsRasterLayer, QgsVectorLayer
import processing

CONFIG = {
    "gmw_input": Path("path/to/local/inputs/gmw_v3_2020_vec.gpkg"),
    "study_area_vector": Path("path/to/local/inputs/lamu_county_boundary.gpkg"),
    "output_dir": Path("path/to/local/outputs/10_gmw_extraction"),
    "reference_year": "2020",
    "dataset_release": "Global Mangrove Watch (specify exact version, e.g., v3 / v4)",
    "target_crs": "EPSG:6933",
    "raster_nodata": 255,
}


def detect_mode(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in {".tif", ".tiff", ".img", ".vrt"}:
        return "raster"
    if ext in {".gpkg", ".shp", ".geojson", ".json"}:
        return "vector"
    raise ValueError(f"Unsupported GMW file extension '{ext}'. Provide raster (.tif) or vector (.gpkg/.shp/.geojson).")


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    gmw_path: Path = cfg["gmw_input"]
    boundary_path: Path = cfg["study_area_vector"]
    if not gmw_path.exists():
        raise FileNotFoundError(f"GMW input file not found: {gmw_path}")
    if not boundary_path.exists():
        raise FileNotFoundError(f"Study-area boundary not found: {boundary_path}")

    mode = detect_mode(gmw_path)
    boundary = QgsVectorLayer(str(boundary_path), "Study Area", "ogr")
    if not boundary.isValid() or boundary.featureCount() == 0:
        raise ValueError(f"Invalid or empty study-area boundary: {boundary_path}")

    target_crs = QgsCoordinateReferenceSystem(cfg["target_crs"])
    year = str(cfg["reference_year"])

    if mode == "raster":
        raster = QgsRasterLayer(str(gmw_path), f"GMW_{year}")
        if not raster.isValid() or not raster.crs().isValid():
            raise ValueError(f"Invalid GMW raster or CRS: {gmw_path}")
        source_crs = raster.crs().authid()

        out_path = out_dir / f"gmw_{year}_extracted_epsg6933.tif"
        clipped = processing.run(
            "gdal:cliprasterbymasklayer",
            {
                "INPUT": str(gmw_path),
                "MASK": str(boundary_path),
                "NODATA": cfg["raster_nodata"],
                "CROP_TO_CUTLINE": True,
                "KEEP_RESOLUTION": True,
                "OUTPUT": "TEMPORARY_OUTPUT",
            },
        )["OUTPUT"]
        processing.run(
            "gdal:warpreproject",
            {
                "INPUT": clipped,
                "TARGET_CRS": target_crs,
                "RESAMPLING": 0,  # Nearest neighbour preserves original class values
                "NODATA": cfg["raster_nodata"],
                "OUTPUT": str(out_path),
            },
        )
    else:
        vec = QgsVectorLayer(str(gmw_path), f"GMW_{year}", "ogr")
        if not vec.isValid() or not vec.crs().isValid():
            raise ValueError(f"Invalid GMW vector or CRS: {gmw_path}")
        source_crs = vec.crs().authid()

        boundary_eq = processing.run(
            "native:reprojectlayer",
            {"INPUT": boundary, "TARGET_CRS": target_crs, "OUTPUT": "TEMPORARY_OUTPUT"},
        )["OUTPUT"]
        vec_eq = processing.run(
            "native:reprojectlayer",
            {"INPUT": vec, "TARGET_CRS": target_crs, "OUTPUT": "TEMPORARY_OUTPUT"},
        )["OUTPUT"]

        out_path = out_dir / f"gmw_{year}_extracted_epsg6933.gpkg"
        processing.run(
            "native:clip",
            {"INPUT": vec_eq, "OVERLAY": boundary_eq, "OUTPUT": str(out_path)},
        )

    metadata = {
        "script": "10_GMW_Extraction.py",
        "provenance": "Reconstructed Reference Implementation",
        "reference_year": year,
        "dataset_release": cfg["dataset_release"],
        "input_mode": mode,
        "source_crs": source_crs,
        "output_crs": cfg["target_crs"],
        "output_file": str(out_path),
    }
    meta_path = out_dir / f"gmw_{year}_extraction_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"[OK] Extracted GMW ({year}, {mode}) to: {out_path}")
    print(f"[OK] Saved provenance metadata: {meta_path}")


if __name__ == "__main__":
    main(CONFIG)
