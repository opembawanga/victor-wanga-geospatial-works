"""
12_GMW_Comparison.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script.
    Documented project benchmark figures (GMW 2020: 4,150.88 ha; GMW 2025:
    4,242.08 ha) are cited solely as context and are NEVER hardcoded as outputs.

Methodological Caution:
    Differences in total mangrove area between reference years do not
    automatically represent real-world ecological gain or loss. Release updates,
    classification revisions, resolution differences, tidal conditions, and
    positional uncertainty can all affect net area totals.

Purpose:
    Compare two extracted GMW reference-year vector layers (or aligned rasters)
    in EPSG:6933, computing persistence, apparent gain, apparent loss, and net
    change, and exporting a comparison output plus CSV summary.

Execution Environment:
    QGIS 3.34 LTR or newer (QGIS Python Console or standalone PyQGIS).

Required Inputs (user-supplied):
    - Two extracted GMW vector layers (.gpkg/.shp) OR two aligned rasters (.tif)
      sharing the same classification meaning.

Expected Outputs:
    - Comparison GeoPackage (vector overlay) or transition GeoTIFF (raster mode).
    - CSV summary of baseline, comparison, persistence, apparent gain/loss, and net change.
"""

import csv
from pathlib import Path

from qgis.core import QgsCoordinateReferenceSystem, QgsVectorLayer
import processing

try:
    from osgeo import gdal
    import numpy as np
except ImportError:
    gdal = None
    np = None

CONFIG = {
    "year_a_label": "2020",
    "year_b_label": "2025",
    "year_a_input": Path("path/to/local/outputs/10_gmw_extraction/gmw_2020_extracted_epsg6933.gpkg"),
    "year_b_input": Path("path/to/local/outputs/10_gmw_extraction/gmw_2025_extracted_epsg6933.gpkg"),
    "output_dir": Path("path/to/local/outputs/12_gmw_comparison"),
    "equal_area_crs": "EPSG:6933",
    "mangrove_value": 1,
    "nodata_value": 255,
}


def dissolve_eq(path: Path, eq_crs: str):
    vl = QgsVectorLayer(str(path), path.stem, "ogr")
    if not vl.isValid() or vl.featureCount() == 0:
        raise ValueError(f"Invalid or empty vector layer: {path}")
    fixed = processing.run("native:fixgeometries", {"INPUT": vl, "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
    reproj = processing.run(
        "native:reprojectlayer",
        {"INPUT": fixed, "TARGET_CRS": QgsCoordinateReferenceSystem(eq_crs), "OUTPUT": "TEMPORARY_OUTPUT"},
    )["OUTPUT"]
    return processing.run("native:dissolve", {"INPUT": reproj, "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]


def layer_area_ha(layer) -> float:
    return sum(f.geometry().area() for f in layer.getFeatures() if f.hasGeometry() and not f.geometry().isEmpty()) / 10000.0


def compare_vectors(cfg: dict, out_dir: Path) -> dict:
    a = dissolve_eq(cfg["year_a_input"], cfg["equal_area_crs"])
    b = dissolve_eq(cfg["year_b_input"], cfg["equal_area_crs"])

    persistence = processing.run(
        "native:intersection", {"INPUT": a, "OVERLAY": b, "OUTPUT": str(out_dir / "gmw_persistence.gpkg")}
    )["OUTPUT"]
    apparent_loss = processing.run(
        "native:difference", {"INPUT": a, "OVERLAY": b, "OUTPUT": str(out_dir / "gmw_apparent_loss.gpkg")}
    )["OUTPUT"]
    apparent_gain = processing.run(
        "native:difference", {"INPUT": b, "OVERLAY": a, "OUTPUT": str(out_dir / "gmw_apparent_gain.gpkg")}
    )["OUTPUT"]

    area_a = layer_area_ha(a)
    area_b = layer_area_ha(b)
    p_ha = layer_area_ha(QgsVectorLayer(str(persistence), "p", "ogr"))
    loss_ha = layer_area_ha(QgsVectorLayer(str(apparent_loss), "l", "ogr"))
    gain_ha = layer_area_ha(QgsVectorLayer(str(apparent_gain), "g", "ogr"))

    return {
        "mode": "vector_overlay",
        "crs": cfg["equal_area_crs"],
        "year_a": cfg["year_a_label"],
        "year_b": cfg["year_b_label"],
        "area_year_a_ha": round(area_a, 2),
        "area_year_b_ha": round(area_b, 2),
        "persistence_ha": round(p_ha, 2),
        "apparent_loss_ha": round(loss_ha, 2),
        "apparent_gain_ha": round(gain_ha, 2),
        "net_change_ha": round(area_b - area_a, 2),
        "caveat": "Apparent change reflects both possible ecological change and dataset/mapping differences.",
    }


def compare_rasters(cfg: dict, out_dir: Path) -> dict:
    if gdal is None or np is None:
        raise ImportError("GDAL (osgeo) and NumPy are required for raster comparison.")
    ds_a = gdal.Open(str(cfg["year_a_input"]))
    ds_b = gdal.Open(str(cfg["year_b_input"]))
    if ds_a is None or ds_b is None:
        raise RuntimeError("Could not open one or both GMW rasters.")
    if (ds_a.RasterXSize, ds_a.RasterYSize) != (ds_b.RasterXSize, ds_b.RasterYSize):
        raise ValueError("Raster dimensions do not match. Align both rasters to the same grid before comparing.")
    if ds_a.GetGeoTransform() != ds_b.GetGeoTransform():
        raise ValueError("Raster geotransforms do not match. Align grids before pixel-by-pixel comparison.")

    arr_a = ds_a.GetRasterBand(1).ReadAsArray()
    arr_b = ds_b.GetRasterBand(1).ReadAsArray()
    gt = ds_a.GetGeoTransform()
    px_ha = abs(gt[1] * gt[5]) / 10000.0
    proj = ds_a.GetProjection()
    ds_a = None
    ds_b = None

    mval = cfg["mangrove_value"]
    nd = cfg["nodata_value"]
    valid = (arr_a != nd) & (arr_b != nd)
    a_m = valid & (arr_a == mval)
    b_m = valid & (arr_b == mval)

    trans = np.full(arr_a.shape, nd, dtype=np.uint8)
    trans[valid & (~a_m) & (~b_m)] = 0  # Non-mangrove
    trans[a_m & b_m] = 1  # Persistence
    trans[a_m & (~b_m)] = 2  # Apparent loss
    trans[(~a_m) & b_m] = 3  # Apparent gain

    out_tif = out_dir / f"gmw_transition_{cfg['year_a_label']}_{cfg['year_b_label']}.tif"
    drv = gdal.GetDriverByName("GTiff")
    out_ds = drv.Create(str(out_tif), trans.shape[1], trans.shape[0], 1, gdal.GDT_Byte)
    out_ds.SetGeoTransform(gt)
    out_ds.SetProjection(proj)
    band = out_ds.GetRasterBand(1)
    band.SetNoDataValue(nd)
    band.WriteArray(trans)
    out_ds = None

    area_a = float(np.count_nonzero(a_m)) * px_ha
    area_b = float(np.count_nonzero(b_m)) * px_ha
    return {
        "mode": "raster_grid_comparison",
        "crs": cfg["equal_area_crs"],
        "year_a": cfg["year_a_label"],
        "year_b": cfg["year_b_label"],
        "area_year_a_ha": round(area_a, 2),
        "area_year_b_ha": round(area_b, 2),
        "persistence_ha": round(float(np.count_nonzero(trans == 1)) * px_ha, 2),
        "apparent_loss_ha": round(float(np.count_nonzero(trans == 2)) * px_ha, 2),
        "apparent_gain_ha": round(float(np.count_nonzero(trans == 3)) * px_ha, 2),
        "net_change_ha": round(area_b - area_a, 2),
        "caveat": "Verify identical classification rules, tidal stage, and release methodology across years.",
    }


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    ext_a = cfg["year_a_input"].suffix.lower()
    ext_b = cfg["year_b_input"].suffix.lower()
    if not cfg["year_a_input"].exists() or not cfg["year_b_input"].exists():
        raise FileNotFoundError("Both year_a_input and year_b_input must exist locally.")

    if ext_a in {".tif", ".tiff"} and ext_b in {".tif", ".tiff"}:
        result = compare_rasters(cfg, out_dir)
    elif ext_a in {".gpkg", ".shp", ".geojson"} and ext_b in {".gpkg", ".shp", ".geojson"}:
        result = compare_vectors(cfg, out_dir)
    else:
        raise ValueError("Provide two matching vector inputs or two aligned raster inputs.")

    out_csv = out_dir / f"gmw_comparison_{cfg['year_a_label']}_{cfg['year_b_label']}.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(result.keys()))
        writer.writeheader()
        writer.writerow(result)

    print(f"[OK] GMW comparison complete. Net apparent change: {result['net_change_ha']:+,.2f} ha")
    print(f"[OK] Saved summary CSV: {out_csv}")


if __name__ == "__main__":
    main(CONFIG)
