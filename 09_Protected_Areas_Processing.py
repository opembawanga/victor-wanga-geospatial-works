"""
09_Protected_Areas_Processing.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script.

Purpose:
    Load a user-supplied protected-areas vector dataset (for example, WDPA where
    licensing and access permit), validate geometry, CRS, and available attributes,
    clip/intersect with the Lamu County study-area boundary, calculate intersecting
    areas in an equal-area CRS (EPSG:6933), preserve source attributes, and export
    a processed GeoPackage plus a CSV summary.

Data & Licensing Note:
    Respect WDPA / UNEP-WCMC terms of use. Do not redistribute restricted source
    protected-area layers inside public repositories.

Execution Environment:
    QGIS 3.34 LTR or newer (QGIS Python Console or standalone PyQGIS).

Required Inputs (user-supplied):
    - Protected areas polygon vector file (Shapefile or GeoPackage).
    - Study-area boundary polygon vector file.

Expected Outputs:
    - Intersected protected-areas GeoPackage (EPSG:6933) when intersections exist.
    - CSV summary of intersecting protected areas (writes header-only CSV with
      status log if zero features intersect).
"""

import csv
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
    "protected_areas_file": Path("path/to/local/inputs/wdpa_kenya_polygons.gpkg"),
    "study_area_vector": Path("path/to/local/inputs/lamu_county_boundary.gpkg"),
    "output_dir": Path("path/to/local/outputs/09_protected_areas"),
    "equal_area_crs": "EPSG:6933",
    "preferred_attributes": ["WDPAID", "NAME", "ORIG_NAME", "DESIG", "DESIG_ENG", "IUCN_CAT", "STATUS", "REP_AREA"],
}


def load_polygon_layer(path: Path, name: str) -> QgsVectorLayer:
    if not path.exists():
        raise FileNotFoundError(f"Required input not found: {path}")
    layer = QgsVectorLayer(str(path), name, "ogr")
    if not layer.isValid() or layer.featureCount() == 0:
        raise ValueError(f"Invalid or empty vector layer: {path}")
    if not layer.crs().isValid():
        raise ValueError(f"Layer CRS is invalid or missing: {path}")
    if layer.geometryType() != Qgis.GeometryType.Polygon:
        raise ValueError(f"Expected polygon layer for {name}, got geometry type {layer.geometryType()}")
    return layer


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    pa_raw = load_polygon_layer(cfg["protected_areas_file"], "Protected Areas")
    boundary_raw = load_polygon_layer(cfg["study_area_vector"], "Study Area Boundary")

    available_fields = [f.name() for f in pa_raw.fields()]
    present_fields = [f for f in cfg["preferred_attributes"] if f in available_fields]
    missing_fields = [f for f in cfg["preferred_attributes"] if f not in available_fields]
    print(f"[INFO] Available preferred fields: {present_fields}")
    if missing_fields:
        print(f"[INFO] Preferred fields not present (skipped safely): {missing_fields}")

    eq_crs = QgsCoordinateReferenceSystem(cfg["equal_area_crs"])
    boundary_eq = processing.run(
        "native:reprojectlayer",
        {"INPUT": boundary_raw, "TARGET_CRS": eq_crs, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]
    pa_eq = processing.run(
        "native:reprojectlayer",
        {"INPUT": pa_raw, "TARGET_CRS": eq_crs, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]

    clipped = processing.run(
        "native:clip",
        {"INPUT": pa_eq, "OVERLAY": boundary_eq, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]

    out_csv = out_dir / "protected_areas_summary.csv"
    name_field = next((f for f in ("NAME", "ORIG_NAME") if f in available_fields), None)
    id_field = "WDPAID" if "WDPAID" in available_fields else None
    desig_field = next((f for f in ("DESIG_ENG", "DESIG") if f in available_fields), None)
    iucn_field = "IUCN_CAT" if "IUCN_CAT" in available_fields else None

    if clipped.featureCount() == 0:
        print("[INFO] Zero protected-area polygons intersect the supplied study area.")
        with out_csv.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["source_id", "name", "designation", "iucn_cat", "area_in_study_ha", "area_in_study_km2"])
        print(f"[OK] Wrote empty-intersection summary CSV: {out_csv}")
        return

    clipped.dataProvider().addAttributes([QgsField("study_area_ha", QVariant.Double)])
    clipped.updateFields()
    area_idx = clipped.fields().indexFromName("study_area_ha")

    rows = []
    total_ha = 0.0
    clipped.startEditing()
    for feat in clipped.getFeatures():
        if not feat.hasGeometry() or feat.geometry().isEmpty():
            continue
        area_ha = feat.geometry().area() / 10000.0
        clipped.changeAttributeValue(feat.id(), area_idx, round(area_ha, 2))
        total_ha += area_ha
        rows.append(
            {
                "source_id": feat[id_field] if id_field else feat.id(),
                "name": feat[name_field] if name_field else "Unnamed",
                "designation": feat[desig_field] if desig_field else "",
                "iucn_cat": feat[iucn_field] if iucn_field else "",
                "area_in_study_ha": round(area_ha, 2),
                "area_in_study_km2": round(area_ha / 100.0, 4),
            }
        )
    clipped.commitChanges()

    out_gpkg = out_dir / "protected_areas_study_area_epsg6933.gpkg"
    processing.run("native:savefeatures", {"INPUT": clipped, "OUTPUT": str(out_gpkg)})

    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["source_id", "name", "designation", "iucn_cat", "area_in_study_ha", "area_in_study_km2"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"[OK] Intersecting features: {len(rows)} | Sum of clipped areas (un-dissolved): {total_ha:,.2f} ha")
    print("[NOTE] If protected-area polygons overlap each other, dissolve prior to quoting net protected area.")
    print(f"[OK] Saved GeoPackage: {out_gpkg}")
    print(f"[OK] Saved summary CSV: {out_csv}")


if __name__ == "__main__":
    main(CONFIG)
