"""
13_WWF_Mangroves_Processing.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script.
    The documented benchmark (4,193.41 ha across 10,147 source polygons) is cited
    for contextual reference only and is NEVER hardcoded as an analytical output.

Data & Licensing Note:
    Confirm redistribution and attribution terms for institutional WWF/KMFRI/KFS
    mangrove datasets before sharing derived or source files publicly.

Purpose:
    Load a user-supplied WWF/KMFRI/KFS mangrove polygon layer, inspect fields and
    geometry validity, clip to the Lamu County study-area boundary, calculate
    equal-area extent in EPSG:6933 (reporting both un-dissolved feature sum and
    dissolved net area to flag potential overlaps), and export a GeoPackage plus
    a CSV summary.

Execution Environment:
    QGIS 3.34 LTR or newer (QGIS Python Console or standalone PyQGIS).

Required Inputs (user-supplied):
    - WWF/KMFRI/KFS mangrove polygon vector file.
    - Study-area boundary polygon vector file.

Expected Outputs:
    - Clipped GeoPackage (EPSG:6933) preserving source attributes plus `area_ha`.
    - CSV summary of polygon count, invalid geometry count, and total area.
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
    "wwf_mangroves_file": Path("path/to/local/inputs/wwf_kmfri_kfs_mangroves.gpkg"),
    "study_area_vector": Path("path/to/local/inputs/lamu_county_boundary.gpkg"),
    "output_dir": Path("path/to/local/outputs/13_wwf_mangroves"),
    "equal_area_crs": "EPSG:6933",
}


def load_polygon_layer(path: Path, name: str) -> QgsVectorLayer:
    if not path.exists():
        raise FileNotFoundError(f"Required input not found: {path}")
    layer = QgsVectorLayer(str(path), name, "ogr")
    if not layer.isValid() or layer.featureCount() == 0:
        raise ValueError(f"Invalid or empty vector layer: {path}")
    if not layer.crs().isValid():
        raise ValueError(f"Layer has invalid CRS: {path}")
    if layer.geometryType() != Qgis.GeometryType.Polygon:
        raise ValueError(f"Expected polygon geometry for {name}.")
    return layer


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    mangroves_raw = load_polygon_layer(cfg["wwf_mangroves_file"], "WWF/KMFRI/KFS Mangroves")
    boundary_raw = load_polygon_layer(cfg["study_area_vector"], "Study Area Boundary")

    source_fields = [f.name() for f in mangroves_raw.fields()]
    invalid_count = sum(
        1 for f in mangroves_raw.getFeatures() if f.hasGeometry() and not f.geometry().isGeosValid()
    )
    print(f"[INFO] Source polygons: {mangroves_raw.featureCount():,} | Invalid geometries detected: {invalid_count:,}")
    print(f"[INFO] Source fields ({len(source_fields)}): {source_fields}")

    eq_crs = QgsCoordinateReferenceSystem(cfg["equal_area_crs"])
    boundary_eq = processing.run(
        "native:reprojectlayer",
        {"INPUT": boundary_raw, "TARGET_CRS": eq_crs, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]
    mangroves_fixed = processing.run(
        "native:fixgeometries",
        {"INPUT": mangroves_raw, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]
    mangroves_eq = processing.run(
        "native:reprojectlayer",
        {"INPUT": mangroves_fixed, "TARGET_CRS": eq_crs, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]

    clipped = processing.run(
        "native:clip",
        {"INPUT": mangroves_eq, "OVERLAY": boundary_eq, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]

    if clipped.featureCount() == 0:
        raise ValueError("Clipped WWF/KMFRI/KFS mangrove layer contains zero features inside the study area.")

    clipped.dataProvider().addAttributes([QgsField("area_ha", QVariant.Double)])
    clipped.updateFields()
    area_idx = clipped.fields().indexFromName("area_ha")

    undissolved_m2 = 0.0
    clipped.startEditing()
    for feat in clipped.getFeatures():
        if not feat.hasGeometry() or feat.geometry().isEmpty():
            continue
        a_m2 = feat.geometry().area()
        undissolved_m2 += a_m2
        clipped.changeAttributeValue(feat.id(), area_idx, round(a_m2 / 10000.0, 4))
    clipped.commitChanges()

    dissolved = processing.run(
        "native:dissolve", {"INPUT": clipped, "OUTPUT": "TEMPORARY_OUTPUT"}
    )["OUTPUT"]
    dissolved_m2 = sum(f.geometry().area() for f in dissolved.getFeatures() if f.hasGeometry() and not f.geometry().isEmpty())

    out_gpkg = out_dir / "wwf_kmfri_kfs_mangroves_epsg6933.gpkg"
    processing.run("native:savefeatures", {"INPUT": clipped, "OUTPUT": str(out_gpkg)})

    summary = {
        "source_polygon_count": mangroves_raw.featureCount(),
        "invalid_source_geometries": invalid_count,
        "clipped_polygon_count": clipped.featureCount(),
        "crs": cfg["equal_area_crs"],
        "undissolved_area_ha": round(undissolved_m2 / 10000.0, 2),
        "dissolved_net_area_ha": round(dissolved_m2 / 10000.0, 2),
        "dissolved_net_area_km2": round(dissolved_m2 / 1000000.0, 4),
    }
    out_csv = out_dir / "wwf_mangroves_summary.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(summary.keys()))
        writer.writeheader()
        writer.writerow(summary)

    print(f"[OK] Net dissolved mangrove area: {summary['dissolved_net_area_ha']:,.2f} ha")
    print(f"[OK] Saved GeoPackage: {out_gpkg}")
    print(f"[OK] Saved summary CSV: {out_csv}")


if __name__ == "__main__":
    main(CONFIG)
