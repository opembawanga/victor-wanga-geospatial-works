"""
14_Benthic_Habitat_Processing.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script.
    Documented project context (Go Blue benchmark: 2,991.89 ha; 13 of 15 polygons
    repaired) is informational only and is NEVER hardcoded or forced.

Data & Licensing Note:
    Respect Go Blue project licensing and redistribution conditions. Do not commit
    restricted source benthic habitat layers to public repositories.

Purpose:
    Load a user-supplied benthic habitat polygon dataset, inspect geometry
    validity, run `native:fixgeometries` only when invalid geometries are detected,
    clip to the study-area boundary, calculate equal-area statistics in EPSG:6933
    (grouped by habitat class field when available), and export a processed
    GeoPackage plus a CSV summary.

Execution Environment:
    QGIS 3.34 LTR or newer (QGIS Python Console or standalone PyQGIS).

Required Inputs (user-supplied):
    - Benthic habitat polygon vector file.
    - Study-area boundary polygon vector file.

Expected Outputs:
    - Processed GeoPackage (EPSG:6933) with repaired geometries (if needed) and `area_ha`.
    - CSV summary by habitat class (or total if no class field is available).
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
    "benthic_file": Path("path/to/local/inputs/goblue_benthic_habitats.gpkg"),
    "study_area_vector": Path("path/to/local/inputs/lamu_county_boundary.gpkg"),
    "output_dir": Path("path/to/local/outputs/14_benthic_habitats"),
    "equal_area_crs": "EPSG:6933",
    "candidate_class_fields": ["habitat", "HABITAT", "class", "CLASS", "benthic", "TYPE", "Label"],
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

    benthic_raw = load_polygon_layer(cfg["benthic_file"], "Benthic Habitats")
    boundary_raw = load_polygon_layer(cfg["study_area_vector"], "Study Area Boundary")

    total_source = benthic_raw.featureCount()
    invalid_count = sum(
        1 for f in benthic_raw.getFeatures() if f.hasGeometry() and not f.geometry().isGeosValid()
    )
    print(f"[INFO] Source polygons: {total_source} | Invalid geometries detected: {invalid_count}")

    if invalid_count > 0:
        print(f"[INFO] Running native:fixgeometries on {invalid_count} invalid polygon(s)...")
        working = processing.run(
            "native:fixgeometries",
            {"INPUT": benthic_raw, "OUTPUT": "TEMPORARY_OUTPUT"},
        )["OUTPUT"]
        repair_method = f"native:fixgeometries applied ({invalid_count} of {total_source} source polygons flagged invalid)"
    else:
        working = benthic_raw
        repair_method = "None required (all source geometries valid)"

    eq_crs = QgsCoordinateReferenceSystem(cfg["equal_area_crs"])
    boundary_eq = processing.run(
        "native:reprojectlayer",
        {"INPUT": boundary_raw, "TARGET_CRS": eq_crs, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]
    working_eq = processing.run(
        "native:reprojectlayer",
        {"INPUT": working, "TARGET_CRS": eq_crs, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]

    clipped = processing.run(
        "native:clip",
        {"INPUT": working_eq, "OVERLAY": boundary_eq, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]

    if clipped.featureCount() == 0:
        raise ValueError("Clipped benthic habitat layer contains zero features inside the study area.")

    fields = [f.name() for f in clipped.fields()]
    class_field = next((c for c in cfg["candidate_class_fields"] if c in fields), None)
    print(f"[INFO] Selected habitat class field: {class_field if class_field else 'None (reporting total only)'}")

    clipped.dataProvider().addAttributes([QgsField("area_ha", QVariant.Double)])
    clipped.updateFields()
    area_idx = clipped.fields().indexFromName("area_ha")

    grouped = defaultdict(lambda: {"count": 0, "area_ha": 0.0})
    total_ha = 0.0
    clipped.startEditing()
    for feat in clipped.getFeatures():
        if not feat.hasGeometry() or feat.geometry().isEmpty():
            continue
        a_ha = feat.geometry().area() / 10000.0
        clipped.changeAttributeValue(feat.id(), area_idx, round(a_ha, 4))
        label = str(feat[class_field]) if class_field else "ALL_BENTHIC_HABITATS"
        grouped[label]["count"] += 1
        grouped[label]["area_ha"] += a_ha
        total_ha += a_ha
    clipped.commitChanges()

    out_gpkg = out_dir / "benthic_habitats_epsg6933.gpkg"
    processing.run("native:savefeatures", {"INPUT": clipped, "OUTPUT": str(out_gpkg)})

    out_csv = out_dir / "benthic_habitat_summary.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["habitat_class", "feature_count", "area_ha", "area_km2", "repair_note"])
        writer.writeheader()
        for k in sorted(grouped.keys()):
            a_ha = grouped[k]["area_ha"]
            writer.writerow(
                {
                    "habitat_class": k,
                    "feature_count": grouped[k]["count"],
                    "area_ha": round(a_ha, 2),
                    "area_km2": round(a_ha / 100.0, 4),
                    "repair_note": repair_method,
                }
            )
        writer.writerow(
            {
                "habitat_class": "TOTAL",
                "feature_count": sum(v["count"] for v in grouped.values()),
                "area_ha": round(total_ha, 2),
                "area_km2": round(total_ha / 100.0, 4),
                "repair_note": repair_method,
            }
        )

    print(f"[OK] Benthic habitat total area: {total_ha:,.2f} ha ({cfg['equal_area_crs']})")
    print(f"[OK] Saved GeoPackage: {out_gpkg}")
    print(f"[OK] Saved summary CSV: {out_csv}")


if __name__ == "__main__":
    main(CONFIG)
