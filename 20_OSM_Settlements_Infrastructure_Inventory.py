"""
Script: 20_OSM_Settlements_Infrastructure_Inventory.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script
    and does NOT hardcode reported OSM feature counts or road lengths.

Completeness Disclaimer:
    OpenStreetMap is a crowd-sourced dataset. Outputs reflect only mapped features
    present in the supplied extract and must not be assumed to represent a
    complete infrastructure inventory.
    Attribution: (c) OpenStreetMap contributors (ODbL).

Purpose:
    Validate, repair, clip, and reproject user-supplied OpenStreetMap buildings,
    roads, and settlements/places layers to EPSG:32737, safely handling missing
    optional layers or tags, preserving existing OSM attributes, calculating road
    lengths (km) with empty-geometry guards, and exporting GeoPackages plus a CSV
    inventory summary.

Execution Environment:
    QGIS 3.34 LTR+ Python Console (qgis.core, processing).

Required Inputs (user-supplied):
    - lamu_county_boundary.gpkg (required polygon AOI)
    - Optional OSM extracts: osm_buildings.gpkg, osm_roads.gpkg, osm_places.gpkg

Expected Outputs:
    - Cleaned, clipped GeoPackage layers (EPSG:32737).
    - osm_inventory_summary.csv (and road breakdown by class if tag exists).
"""

import csv
from collections import defaultdict
from pathlib import Path

from qgis.core import Qgis, QgsCoordinateReferenceSystem, QgsVectorLayer
import processing

CONFIG = {
    "input_dir": Path("path/to/local/osm_extracts"),
    "output_dir": Path("path/to/local/outputs/20_osm_inventory"),
    "aoi_filename": "lamu_county_boundary.gpkg",
    "target_crs": "EPSG:32737",
    "layers": [
        {"key": "buildings", "filename": "osm_buildings.gpkg", "expected_geom": Qgis.GeometryType.Polygon},
        {"key": "roads", "filename": "osm_roads.gpkg", "expected_geom": Qgis.GeometryType.Line},
        {"key": "places", "filename": "osm_places.gpkg", "expected_geom": Qgis.GeometryType.Point},
    ],
    "road_class_candidates": ["fclass", "highway", "type"],
}


def clip_fix_reproject(input_path: Path, name: str, aoi_layer: QgsVectorLayer, target_crs: str, out_dir: Path) -> QgsVectorLayer:
    layer = QgsVectorLayer(str(input_path), name, "ogr")
    if not layer.isValid() or not layer.crs().isValid():
        raise ValueError(f"Invalid vector layer or CRS: {input_path}")

    crs_obj = QgsCoordinateReferenceSystem(target_crs)
    fixed = processing.run(
        "native:fixgeometries",
        {"INPUT": layer, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]
    clipped = processing.run(
        "native:clip",
        {"INPUT": fixed, "OVERLAY": aoi_layer, "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]

    out_path = out_dir / f"osm_{name}_epsg32737.gpkg"
    processing.run(
        "native:reprojectlayer",
        {"INPUT": clipped, "TARGET_CRS": crs_obj, "OUTPUT": str(out_path)},
    )
    result = QgsVectorLayer(str(out_path), name, "ogr")
    if not result.isValid():
        raise RuntimeError(f"Processed OSM output failed validation: {out_path}")
    return result


def run_osm_inventory(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    aoi_path = cfg["input_dir"] / cfg["aoi_filename"]
    if not aoi_path.exists():
        raise FileNotFoundError(f"AOI boundary not found: {aoi_path}")
    aoi_layer = QgsVectorLayer(str(aoi_path), "AOI", "ogr")
    if not aoi_layer.isValid() or aoi_layer.featureCount() == 0 or not aoi_layer.crs().isValid():
        raise ValueError(f"Invalid, empty, or undefined-CRS AOI boundary: {aoi_path}")

    summary_rows = []
    road_class_rows = []

    for entry in cfg["layers"]:
        path = cfg["input_dir"] / entry["filename"]
        if not path.exists():
            print(f"[WARNING] Optional OSM layer not found, skipping: {entry['key']} ({path})")
            summary_rows.append(
                {
                    "layer": entry["key"],
                    "status": "SKIPPED_MISSING",
                    "feature_count": 0,
                    "empty_geometries": 0,
                    "total_length_km": "",
                    "available_tags": "",
                }
            )
            continue

        processed = clip_fix_reproject(path, entry["key"], aoi_layer, cfg["target_crs"], out_dir)
        if processed.geometryType() != entry["expected_geom"]:
            print(f"[WARNING] Geometry mismatch for '{entry['key']}' (check source extract).")

        fields = [f.name() for f in processed.fields()]
        empty_count = sum(1 for f in processed.getFeatures() if not f.hasGeometry() or f.geometry().isEmpty())
        total_len_km = ""

        if entry["key"] == "roads" and processed.geometryType() == Qgis.GeometryType.Line:
            class_field = next((c for c in cfg["road_class_candidates"] if c in fields), None)
            by_class = defaultdict(lambda: {"count": 0, "km": 0.0})
            total_m = 0.0
            for feat in processed.getFeatures():
                if not feat.hasGeometry() or feat.geometry().isEmpty():
                    continue
                seg_m = feat.geometry().length()
                total_m += seg_m
                rclass = str(feat[class_field]) if class_field and feat[class_field] is not None else "unclassified"
                by_class[rclass]["count"] += 1
                by_class[rclass]["km"] += seg_m / 1000.0
            total_len_km = round(total_m / 1000.0, 2)
            for k in sorted(by_class.keys()):
                road_class_rows.append(
                    {"road_class": k, "feature_count": by_class[k]["count"], "length_km": round(by_class[k]["km"], 2)}
                )

        summary_rows.append(
            {
                "layer": entry["key"],
                "status": "OK",
                "feature_count": processed.featureCount(),
                "empty_geometries": empty_count,
                "total_length_km": total_len_km,
                "available_tags": ";".join(fields[:20]),
            }
        )
        print(f"[OK] {entry['key']}: {processed.featureCount()} features (empty={empty_count})")

    out_csv = out_dir / "osm_inventory_summary.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["layer", "status", "feature_count", "empty_geometries", "total_length_km", "available_tags"],
        )
        writer.writeheader()
        writer.writerows(summary_rows)
    print(f"[OK] Saved inventory summary: {out_csv}")

    if road_class_rows:
        rc_csv = out_dir / "osm_roads_by_class.csv"
        with rc_csv.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=["road_class", "feature_count", "length_km"])
            writer.writeheader()
            writer.writerows(road_class_rows)
        print(f"[OK] Saved road breakdown CSV: {rc_csv}")


if __name__ == "__main__":
    run_osm_inventory(CONFIG)
