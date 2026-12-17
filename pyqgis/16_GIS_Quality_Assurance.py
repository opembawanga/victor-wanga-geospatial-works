"""
16_GIS_Quality_Assurance.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script.

Purpose:
    Reusable, read-only GIS Quality Assurance (QA) auditor for project vector and
    raster datasets. Reports missing files, CRS definitions, geometry validity,
    empty geometries, expected geometry types, missing required fields, duplicate
    IDs, null values, raster dimensions, band counts, pixel sizes, and NoData
    values into structured JSON and CSV reports.

Read-Only Guarantee:
    This script NEVER modifies, repairs, or overwrites source datasets. It
    continues inspecting remaining datasets even if an individual input fails.

Execution Environment:
    QGIS 3.34 LTR or newer (QGIS Python Console or standalone PyQGIS with GDAL).

Required Inputs (user-supplied):
    - Configurable list of vector/raster entries in CONFIG["datasets"].

Expected Outputs:
    - qa_report.json and qa_report.csv in CONFIG["output_dir"].
"""

import csv
import json
from pathlib import Path

from qgis.core import Qgis, QgsRasterLayer, QgsVectorLayer

try:
    from osgeo import gdal
except ImportError:
    gdal = None

GEOM_TYPE_MAP = {
    "point": Qgis.GeometryType.Point,
    "line": Qgis.GeometryType.Line,
    "polygon": Qgis.GeometryType.Polygon,
}

CONFIG = {
    "output_dir": Path("path/to/local/outputs/16_gis_qa"),
    "datasets": [
        {
            "name": "Lamu County Boundary",
            "path": Path("path/to/local/inputs/lamu_county_boundary.gpkg"),
            "type": "vector",
            "expected_geometry": "polygon",
            "required_fields": [],
            "unique_id_field": None,
        },
        {
            "name": "HydroRIVERS Clipped",
            "path": Path("path/to/local/outputs/08_hydrorivers/lamu_hydrorivers_utm37s.gpkg"),
            "type": "vector",
            "expected_geometry": "line",
            "required_fields": ["HYRIV_ID", "calc_len_km"],
            "unique_id_field": "HYRIV_ID",
        },
        {
            "name": "Dynamic World Clipped",
            "path": Path("path/to/local/outputs/03_dynamic_world/dynamic_world_clipped_epsg6933.tif"),
            "type": "raster",
        },
    ],
}


def inspect_vector(entry: dict) -> dict:
    p: Path = entry["path"]
    errors = []
    warnings = []
    record = {
        "name": entry["name"],
        "path": str(p),
        "type": "vector",
        "status": "PASS",
        "crs": "",
        "feature_or_dims": "",
        "extent": "",
        "errors": errors,
        "warnings": warnings,
    }

    if not p.exists():
        errors.append("File not found")
        record["status"] = "ERROR"
        return record

    layer = QgsVectorLayer(str(p), entry["name"], "ogr")
    if not layer.isValid():
        errors.append("Layer failed to load as valid vector")
        record["status"] = "ERROR"
        return record

    record["crs"] = layer.crs().authid() if layer.crs().isValid() else "INVALID"
    if not layer.crs().isValid():
        errors.append("Missing or invalid CRS definition")

    count = layer.featureCount()
    record["feature_or_dims"] = f"{count} features"
    ext = layer.extent()
    record["extent"] = f"{ext.xMinimum():.4f},{ext.yMinimum():.4f},{ext.xMaximum():.4f},{ext.yMaximum():.4f}"
    if count == 0:
        warnings.append("Layer contains zero features")

    expected_geom = entry.get("expected_geometry")
    if expected_geom and expected_geom.lower() in GEOM_TYPE_MAP:
        if layer.geometryType() != GEOM_TYPE_MAP[expected_geom.lower()]:
            errors.append(f"Geometry type mismatch (expected {expected_geom})")

    fields = [f.name() for f in layer.fields()]
    req_fields = entry.get("required_fields") or []
    missing_fields = [rf for rf in req_fields if rf not in fields]
    if missing_fields:
        errors.append(f"Missing required fields: {missing_fields}")

    uid_field = entry.get("unique_id_field")
    if uid_field and uid_field not in fields:
        warnings.append(f"Unique ID field '{uid_field}' not present")

    empty_geoms = 0
    invalid_geoms = 0
    null_req_counts = {rf: 0 for rf in req_fields if rf in fields}
    seen_ids = set()
    duplicate_ids = 0

    for feat in layer.getFeatures():
        if not feat.hasGeometry() or feat.geometry().isEmpty():
            empty_geoms += 1
        elif not feat.geometry().isGeosValid():
            invalid_geoms += 1
        for rf in null_req_counts:
            if feat[rf] is None or str(feat[rf]).strip() == "":
                null_req_counts[rf] += 1
        if uid_field and uid_field in fields:
            val = feat[uid_field]
            if val in seen_ids:
                duplicate_ids += 1
            else:
                seen_ids.add(val)

    if empty_geoms:
        warnings.append(f"{empty_geoms} empty geometry feature(s)")
    if invalid_geoms:
        warnings.append(f"{invalid_geoms} invalid GEOS geometry feature(s)")
    if duplicate_ids:
        warnings.append(f"{duplicate_ids} duplicate value(s) in '{uid_field}'")
    for rf, ncount in null_req_counts.items():
        if ncount:
            warnings.append(f"{ncount} null/blank value(s) in required field '{rf}'")

    if errors:
        record["status"] = "ERROR"
    elif warnings:
        record["status"] = "WARNING"
    return record


def inspect_raster(entry: dict) -> dict:
    p: Path = entry["path"]
    errors = []
    warnings = []
    record = {
        "name": entry["name"],
        "path": str(p),
        "type": "raster",
        "status": "PASS",
        "crs": "",
        "feature_or_dims": "",
        "extent": "",
        "errors": errors,
        "warnings": warnings,
    }

    if not p.exists():
        errors.append("File not found")
        record["status"] = "ERROR"
        return record

    layer = QgsRasterLayer(str(p), entry["name"])
    if not layer.isValid():
        errors.append("Layer failed to load as valid raster")
        record["status"] = "ERROR"
        return record

    record["crs"] = layer.crs().authid() if layer.crs().isValid() else "INVALID"
    if not layer.crs().isValid():
        errors.append("Missing or invalid CRS definition")

    px_x = layer.rasterUnitsPerPixelX()
    px_y = layer.rasterUnitsPerPixelY()
    record["feature_or_dims"] = f"{layer.width()}x{layer.height()}, {layer.bandCount()} band(s), px={px_x:.3f}x{px_y:.3f}"
    ext = layer.extent()
    record["extent"] = f"{ext.xMinimum():.4f},{ext.yMinimum():.4f},{ext.xMaximum():.4f},{ext.yMaximum():.4f}"

    if gdal is not None:
        ds = gdal.Open(str(p))
        if ds is not None:
            nodata = ds.GetRasterBand(1).GetNoDataValue()
            if nodata is None:
                warnings.append("Band 1 has no defined NoData value")
            ds = None
    else:
        warnings.append("GDAL (osgeo) unavailable; skipped NoData metadata inspection")

    if errors:
        record["status"] = "ERROR"
    elif warnings:
        record["status"] = "WARNING"
    return record


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for entry in cfg["datasets"]:
        try:
            if entry["type"] == "vector":
                rec = inspect_vector(entry)
            elif entry["type"] == "raster":
                rec = inspect_raster(entry)
            else:
                rec = {
                    "name": entry.get("name", "Unknown"),
                    "path": str(entry.get("path", "")),
                    "type": entry.get("type", "unknown"),
                    "status": "ERROR",
                    "crs": "",
                    "feature_or_dims": "",
                    "extent": "",
                    "errors": [f"Unsupported dataset type: {entry.get('type')}"],
                    "warnings": [],
                }
        except Exception as exc:
            rec = {
                "name": entry.get("name", "Unknown"),
                "path": str(entry.get("path", "")),
                "type": entry.get("type", "unknown"),
                "status": "ERROR",
                "crs": "",
                "feature_or_dims": "",
                "extent": "",
                "errors": [f"Unexpected exception: {exc}"],
                "warnings": [],
            }
        results.append(rec)
        print(f"[{rec['status']}] {rec['name']} | errors={len(rec['errors'])} warnings={len(rec['warnings'])}")

    json_path = out_dir / "qa_report.json"
    json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    csv_path = out_dir / "qa_report.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["name", "type", "status", "crs", "feature_or_dims", "extent", "errors", "warnings", "path"],
        )
        writer.writeheader()
        for r in results:
            row = dict(r)
            row["errors"] = "; ".join(r["errors"])
            row["warnings"] = "; ".join(r["warnings"])
            writer.writerow(row)

    print(f"[OK] Saved QA JSON report: {json_path}")
    print(f"[OK] Saved QA CSV report: {csv_path}")


if __name__ == "__main__":
    main(CONFIG)
