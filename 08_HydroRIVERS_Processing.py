"""
08_HydroRIVERS_Processing.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script
    and does NOT hardcode reported feature counts or river lengths.

Purpose:
    Load a user-supplied HydroRIVERS v1.0 vector line dataset, validate geometry
    and attribute availability (e.g., HYRIV_ID, ORD_STRA, LENGTH_KM), clip to the
    study-area boundary, reproject to WGS 84 / UTM Zone 37S (EPSG:32737) for
    metric length calculation, and export both the clipped GeoPackage and a CSV
    summary table.

Execution Environment:
    QGIS 3.34 LTR or newer (QGIS Python Console or standalone PyQGIS).

Required Inputs (user-supplied):
    - HydroRIVERS v1.0 vector file (Shapefile or GeoPackage).
    - Study-area boundary vector file.

Expected Outputs:
    - Clipped and reprojected HydroRIVERS GeoPackage (EPSG:32737) with `calc_len_km`.
    - CSV summary table of feature counts and calculated length (km) by stream order
      (when `ORD_STRA` is present; otherwise overall totals).
"""

import csv
from collections import defaultdict
from pathlib import Path

from qgis.core import (
    Qgis,
    QgsCoordinateReferenceSystem,
    QgsField,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import QVariant
import processing

CONFIG = {
    "hydrorivers_file": Path("path/to/local/inputs/HydroRIVERS_v10_af.shp"),
    "study_area_vector": Path("path/to/local/inputs/lamu_county_boundary.gpkg"),
    "output_dir": Path("path/to/local/outputs/08_hydrorivers"),
    "length_crs": "EPSG:32737",
    "preferred_attributes": ["HYRIV_ID", "MAIN_RIV", "ORD_STRA", "ORD_CLAS", "DIS_AV_CMS", "LENGTH_KM"],
}


def validate_layer(path: Path, name: str) -> QgsVectorLayer:
    if not path.exists():
        raise FileNotFoundError(f"Required input not found: {path}")
    layer = QgsVectorLayer(str(path), name, "ogr")
    if not layer.isValid() or layer.featureCount() == 0:
        raise ValueError(f"Invalid or empty vector layer: {path}")
    if not layer.crs().isValid():
        raise ValueError(f"Layer has invalid CRS: {path}")
    return layer


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    rivers_raw = validate_layer(cfg["hydrorivers_file"], "HydroRIVERS Raw")
    boundary_raw = validate_layer(cfg["study_area_vector"], "Study Area Boundary")

    if rivers_raw.geometryType() != Qgis.GeometryType.Line:
        raise ValueError("HydroRIVERS input must be a line geometry layer.")

    available_fields = [f.name() for f in rivers_raw.fields()]
    present_preferred = [f for f in cfg["preferred_attributes"] if f in available_fields]
    missing_preferred = [f for f in cfg["preferred_attributes"] if f not in available_fields]
    print(f"[INFO] Available preferred HydroRIVERS fields: {present_preferred}")
    if missing_preferred:
        print(f"[WARNING] Preferred fields absent in input (skipped safely): {missing_preferred}")

    # Reproject both to UTM 37S prior to clipping and length calculations
    target_crs = QgsCoordinateReferenceSystem(cfg["length_crs"])
    boundary_utm = processing.run(
        "native:reprojectlayer",
        {"INPUT": boundary_raw, "TARGET_CRS": target_crs, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]
    rivers_utm = processing.run(
        "native:reprojectlayer",
        {"INPUT": rivers_raw, "TARGET_CRS": target_crs, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]

    clipped = processing.run(
        "native:clip",
        {"INPUT": rivers_utm, "OVERLAY": boundary_utm, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]

    if clipped.featureCount() == 0:
        raise ValueError("Clipped HydroRIVERS layer returned zero features inside the study area.")

    # Add calculated metric length field in km
    clipped.dataProvider().addAttributes([QgsField("calc_len_km", QVariant.Double)])
    clipped.updateFields()
    len_idx = clipped.fields().indexFromName("calc_len_km")

    has_strahler = "ORD_STRA" in [f.name() for f in clipped.fields()]
    by_order = defaultdict(lambda: {"count": 0, "length_km": 0.0})
    total_count = 0
    total_km = 0.0

    clipped.startEditing()
    for feat in clipped.getFeatures():
        if not feat.hasGeometry() or feat.geometry().isEmpty():
            continue
        length_km = feat.geometry().length() / 1000.0
        clipped.changeAttributeValue(feat.id(), len_idx, round(length_km, 4))
        total_count += 1
        total_km += length_km
        key = str(feat["ORD_STRA"]) if has_strahler else "ALL"
        by_order[key]["count"] += 1
        by_order[key]["length_km"] += length_km
    clipped.commitChanges()

    out_gpkg = out_dir / "lamu_hydrorivers_utm37s.gpkg"
    # Use Processing Save Vector Features for clean GeoPackage export in QGIS 3.34+
    processing.run(
        "native:savefeatures",
        {"INPUT": clipped, "OUTPUT": str(out_gpkg)},
    )

    out_csv = out_dir / "hydrorivers_length_summary.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["strahler_order", "feature_count", "calculated_length_km"])
        writer.writeheader()
        for order_key in sorted(by_order.keys()):
            writer.writerow(
                {
                    "strahler_order": order_key,
                    "feature_count": by_order[order_key]["count"],
                    "calculated_length_km": round(by_order[order_key]["length_km"], 2),
                }
            )
        writer.writerow(
            {
                "strahler_order": "TOTAL",
                "feature_count": total_count,
                "calculated_length_km": round(total_km, 2),
            }
        )

    print(f"[OK] Clipped HydroRIVERS: {total_count} features, {total_km:,.2f} km ({cfg['length_crs']})")
    print(f"[OK] Saved GeoPackage: {out_gpkg}")
    print(f"[OK] Saved summary CSV: {out_csv}")


if __name__ == "__main__":
    main(CONFIG)
