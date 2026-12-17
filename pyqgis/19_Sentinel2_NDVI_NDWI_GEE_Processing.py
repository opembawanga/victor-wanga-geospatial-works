"""
Script: 19_Sentinel2_NDVI_NDWI_GEE_Processing.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script.
    Documented analysis period: 1 October to 2 December 2026 (flagged for
    verification against original project records; do not silently alter).

Workflow Distinction:
    This script handles LOCAL raster post-processing of either:
      (a) Pre-computed cloud-masked Sentinel-2 NDVI/NDWI exports from Google
          Earth Engine (see gee-javascript/GEE_01 & GEE_02), OR
      (b) Individual local reflectance bands (B03 Green, B04 Red, B08 NIR) when
          mode="bands" is configured.
    Direct cloud-masking of raw Sentinel-2 image collections is performed in the
    separate Google Earth Engine JavaScript workflows, not in this local script.

Execution Environment:
    QGIS 3.34 LTR+ Python Console (qgis.core, processing, GDAL/NumPy).

Required Inputs (user-supplied):
    - mode="exports": NDVI & NDWI GeoTIFFs exported from GEE, plus AOI boundary.
    - mode="bands":   Single-band GeoTIFFs for B03 (Green), B04 (Red), B08 (NIR),
                      plus AOI boundary.

Expected Outputs:
    - Clipped EPSG:32737 NDVI and NDWI GeoTIFFs.
    - spectral_processing_metadata.json with alignment checks and summary stats.
"""

import json
from pathlib import Path

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsRasterBandStats,
    QgsRasterLayer,
    QgsVectorLayer,
)
import processing

try:
    from osgeo import gdal
    import numpy as np
except ImportError:
    gdal = None
    np = None

CONFIG = {
    "mode": "exports",  # "exports" (from GEE) or "bands" (local B03, B04, B08)
    "input_dir": Path("path/to/local/gee_exports"),
    "output_dir": Path("path/to/local/outputs/19_sentinel2_indices"),
    "aoi_filename": "lamu_county_boundary.gpkg",
    "ndvi_export_file": "Lamu_S2_NDVI_Median_10m.tif",
    "ndwi_export_file": "Lamu_S2_NDWI_Median_10m.tif",
    "band_green_b03": "S2_B03_Green_10m.tif",
    "band_red_b04": "S2_B04_Red_10m.tif",
    "band_nir_b08": "S2_B08_NIR_10m.tif",
    "target_crs": "EPSG:32737",
    "nodata_value": -9999.0,
    "analysis_period_note": "1 October to 2 December 2026 (verify year against project archive)",
}


def validate_raster(path: Path, label: str) -> QgsRasterLayer:
    if not path.exists():
        raise FileNotFoundError(f"Required {label} raster not found: {path}")
    layer = QgsRasterLayer(str(path), label)
    if not layer.isValid():
        raise ValueError(f"Invalid {label} raster: {path}")
    if not layer.crs().isValid():
        raise ValueError(f"{label} raster has missing or invalid CRS: {path}")
    if layer.bandCount() < 1:
        raise ValueError(f"{label} raster has no readable bands: {path}")
    return layer


def check_alignment(layer_a: QgsRasterLayer, layer_b: QgsRasterLayer, label_a: str, label_b: str) -> dict:
    """Compare CRS, dimensions, and pixel resolution between two rasters."""
    aligned = (
        layer_a.crs().authid() == layer_b.crs().authid()
        and layer_a.width() == layer_b.width()
        and layer_a.height() == layer_b.height()
        and abs(layer_a.rasterUnitsPerPixelX() - layer_b.rasterUnitsPerPixelX()) < 1e-6
        and abs(layer_a.rasterUnitsPerPixelY() - layer_b.rasterUnitsPerPixelY()) < 1e-6
    )
    if not aligned:
        print(f"[WARNING] {label_a} and {label_b} are not identically aligned (check CRS/dimensions/resolution).")
    return {
        "aligned": aligned,
        label_a: {"crs": layer_a.crs().authid(), "dims": f"{layer_a.width()}x{layer_a.height()}"},
        label_b: {"crs": layer_b.crs().authid(), "dims": f"{layer_b.width()}x{layer_b.height()}"},
    }


def compute_normalized_difference(num_path: Path, den_path: Path, out_path: Path, nodata_val: float) -> None:
    """Compute (num - den) / (num + den) safely using NumPy/GDAL with NoData handling."""
    if gdal is None or np is None:
        raise ImportError("GDAL (osgeo) and NumPy are required for mode='bands'.")
    ds_n = gdal.Open(str(num_path))
    ds_d = gdal.Open(str(den_path))
    if ds_n is None or ds_d is None:
        raise RuntimeError("Could not open input band GeoTIFFs.")
    if (ds_n.RasterXSize, ds_n.RasterYSize) != (ds_d.RasterXSize, ds_d.RasterYSize):
        raise ValueError("Input bands have different pixel dimensions; align before computing index.")

    a_n = ds_n.GetRasterBand(1).ReadAsArray().astype(np.float32)
    a_d = ds_d.GetRasterBand(1).ReadAsArray().astype(np.float32)
    nd_n = ds_n.GetRasterBand(1).GetNoDataValue()
    nd_d = ds_d.GetRasterBand(1).GetNoDataValue()

    valid = np.isfinite(a_n) & np.isfinite(a_d) & ((a_n + a_d) != 0)
    if nd_n is not None:
        valid &= a_n != nd_n
    if nd_d is not None:
        valid &= a_d != nd_d

    out = np.full(a_n.shape, nodata_val, dtype=np.float32)
    out[valid] = (a_n[valid] - a_d[valid]) / (a_n[valid] + a_d[valid])

    drv = gdal.GetDriverByName("GTiff")
    out_ds = drv.Create(str(out_path), ds_n.RasterXSize, ds_n.RasterYSize, 1, gdal.GDT_Float32)
    out_ds.SetGeoTransform(ds_n.GetGeoTransform())
    out_ds.SetProjection(ds_n.GetProjection())
    band = out_ds.GetRasterBand(1)
    band.SetNoDataValue(nodata_val)
    band.WriteArray(out)
    out_ds = None
    ds_n = None
    ds_d = None


def clip_and_reproject(raster_path: Path, aoi_path: Path, out_path: Path, target_crs: str, nodata_val: float) -> dict:
    clipped = processing.run(
        "gdal:cliprasterbymasklayer",
        {
            "INPUT": str(raster_path),
            "MASK": str(aoi_path),
            "NODATA": nodata_val,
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
            "RESAMPLING": 1,  # Bilinear for continuous spectral indices
            "NODATA": nodata_val,
            "OUTPUT": str(out_path),
        },
    )
    out_layer = QgsRasterLayer(str(out_path), out_path.stem)
    if not out_layer.isValid():
        raise RuntimeError(f"Output index raster failed validation: {out_path}")
    stats = out_layer.dataProvider().bandStatistics(1, QgsRasterBandStats.All)
    print(f"[OK] {out_path.name}: min={stats.minimumValue:.3f}, max={stats.maximumValue:.3f}, mean={stats.mean:.3f}")
    return {
        "min": round(stats.minimumValue, 4),
        "max": round(stats.maximumValue, 4),
        "mean": round(stats.mean, 4),
        "output_crs": out_layer.crs().authid(),
        "path": str(out_path),
    }


def run_spectral_workflow(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    aoi_path = cfg["input_dir"] / cfg["aoi_filename"]
    if not aoi_path.exists():
        raise FileNotFoundError(f"AOI boundary not found: {aoi_path}")
    aoi_layer = QgsVectorLayer(str(aoi_path), "AOI", "ogr")
    if not aoi_layer.isValid() or aoi_layer.featureCount() == 0:
        raise ValueError(f"Invalid or empty AOI boundary: {aoi_path}")

    if cfg["mode"] == "exports":
        ndvi_src = cfg["input_dir"] / cfg["ndvi_export_file"]
        ndwi_src = cfg["input_dir"] / cfg["ndwi_export_file"]
        l_ndvi = validate_raster(ndvi_src, "NDVI Export")
        l_ndwi = validate_raster(ndwi_src, "NDWI Export")
        align_info = check_alignment(l_ndvi, l_ndwi, "NDVI", "NDWI")
    elif cfg["mode"] == "bands":
        b03 = cfg["input_dir"] / cfg["band_green_b03"]
        b04 = cfg["input_dir"] / cfg["band_red_b04"]
        b08 = cfg["input_dir"] / cfg["band_nir_b08"]
        l03 = validate_raster(b03, "B03 Green")
        l04 = validate_raster(b04, "B04 Red")
        l08 = validate_raster(b08, "B08 NIR")
        align_info = {
            "b03_vs_b08": check_alignment(l03, l08, "B03", "B08"),
            "b04_vs_b08": check_alignment(l04, l08, "B04", "B08"),
        }
        ndvi_src = out_dir / "raw_ndvi_from_bands.tif"
        ndwi_src = out_dir / "raw_ndwi_from_bands.tif"
        # NDVI = (NIR - Red) / (NIR + Red) | NDWI (McFeeters) = (Green - NIR) / (Green + NIR)
        compute_normalized_difference(b08, b04, ndvi_src, cfg["nodata_value"])
        compute_normalized_difference(b03, b08, ndwi_src, cfg["nodata_value"])
    else:
        raise ValueError(f"Invalid mode '{cfg['mode']}'. Choose 'exports' or 'bands'.")

    ndvi_stats = clip_and_reproject(ndvi_src, aoi_path, out_dir / "Lamu_NDVI_epsg32737.tif", cfg["target_crs"], cfg["nodata_value"])
    ndwi_stats = clip_and_reproject(ndwi_src, aoi_path, out_dir / "Lamu_NDWI_epsg32737.tif", cfg["target_crs"], cfg["nodata_value"])

    metadata = {
        "script": "19_Sentinel2_NDVI_NDWI_GEE_Processing.py",
        "provenance": "Reconstructed Reference Implementation",
        "mode": cfg["mode"],
        "analysis_period_note": cfg["analysis_period_note"],
        "alignment_check": align_info,
        "ndvi": ndvi_stats,
        "ndwi": ndwi_stats,
    }
    meta_path = out_dir / "spectral_processing_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"[OK] Saved metadata: {meta_path}")


if __name__ == "__main__":
    run_spectral_workflow(CONFIG)
