"""
Script: 18_Copernicus_DEM_Elevation_Slope_Processing.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script
    and does NOT hardcode reported elevation or slope figures.

Terrain Model Distinction:
    Copernicus GLO-30 is a Digital Surface Model (DSM) that includes vegetation
    canopy and built-structure heights. It is NOT a bare-earth DTM. Keep FABDEM
    (see GEE_04_FABDEM_Terrain_Analysis.js) as a separate supplementary workflow;
    do NOT substitute FABDEM for reported Copernicus GLO-30 results.

Purpose:
    Validate a user-supplied Copernicus GLO-30 DSM GeoTIFF (readability, CRS,
    dimensions, band count, NoData), optionally clip to a study-area boundary,
    reproject to EPSG:32737 using bilinear resampling (preserving 30 m nominal
    resolution), derive slope in degrees, report elevation and slope statistics,
    and write processing metadata JSON.

Execution Environment:
    QGIS 3.34 LTR+ Python Console (qgis.core, processing, GDAL provider).
    Standalone PyQGIS requires QGIS_PREFIX_PATH and processing initialisation.

Required Inputs (user-supplied):
    - copernicus_glo30_raw.tif (Copernicus GLO-30 DSM, EGM2008 vertical datum)
    - lamu_county_boundary.gpkg (optional polygon boundary for clipping)

Expected Outputs (in CONFIG["output_dir"]):
    - lamu_dem_epsg32737.tif (reprojected DSM GeoTIFF)
    - lamu_slope_degrees.tif (slope raster in degrees, EPSG:32737)
    - terrain_processing_metadata.json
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
except ImportError:
    gdal = None

CONFIG = {
    "input_dir": Path("path/to/local/inputs"),
    "output_dir": Path("path/to/local/outputs/18_copernicus_dem"),
    "dem_filename": "copernicus_glo30_raw.tif",
    "aoi_filename": "lamu_county_boundary.gpkg",
    "clip_to_aoi": True,
    "target_crs": "EPSG:32737",
    "target_resolution_m": 30.0,
    "nodata_value": -9999.0,
}


def inspect_raster_metadata(path: Path) -> dict:
    """Validate raster layer readability, CRS, dimensions, bands, and NoData."""
    if not path.exists():
        raise FileNotFoundError(f"DEM input file not found: {path}")
    layer = QgsRasterLayer(str(path), "Raw_DEM")
    if not layer.isValid():
        raise ValueError(f"Invalid DEM raster: {path}")
    if not layer.crs().isValid():
        raise ValueError(f"DEM raster has missing or invalid CRS: {path}")
    if layer.bandCount() < 1:
        raise ValueError(f"DEM raster contains zero readable bands: {path}")

    nodata_val = None
    if gdal is not None:
        ds = gdal.Open(str(path))
        if ds is not None:
            nodata_val = ds.GetRasterBand(1).GetNoDataValue()
            ds = None
    info = {
        "crs": layer.crs().authid(),
        "width": layer.width(),
        "height": layer.height(),
        "band_count": layer.bandCount(),
        "pixel_size_x": layer.rasterUnitsPerPixelX(),
        "pixel_size_y": layer.rasterUnitsPerPixelY(),
        "source_nodata": nodata_val,
    }
    print(f"[OK] Validated DEM ({info['width']}x{info['height']}, {info['band_count']} band, CRS: {info['crs']}, NoData: {nodata_val})")
    return info


def run_terrain_workflow(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    dem_path = cfg["input_dir"] / cfg["dem_filename"]
    source_meta = inspect_raster_metadata(dem_path)

    working_dem = str(dem_path)
    if cfg["clip_to_aoi"]:
        aoi_path = cfg["input_dir"] / cfg["aoi_filename"]
        if not aoi_path.exists():
            raise FileNotFoundError(f"AOI boundary not found (set clip_to_aoi=False to skip): {aoi_path}")
        aoi_layer = QgsVectorLayer(str(aoi_path), "AOI_Boundary", "ogr")
        if not aoi_layer.isValid() or aoi_layer.featureCount() == 0:
            raise ValueError(f"Invalid or empty AOI boundary: {aoi_path}")
        clipped_path = out_dir / "lamu_dem_clipped.tif"
        processing.run(
            "gdal:cliprasterbymasklayer",
            {
                "INPUT": working_dem,
                "MASK": str(aoi_path),
                "NODATA": cfg["nodata_value"],
                "CROP_TO_CUTLINE": True,
                "KEEP_RESOLUTION": True,
                "OUTPUT": str(clipped_path),
            },
        )
        working_dem = str(clipped_path)

    target_crs = QgsCoordinateReferenceSystem(cfg["target_crs"])
    if not target_crs.isValid():
        raise ValueError(f"Invalid target CRS: {cfg['target_crs']}")

    reproj_dem = out_dir / "lamu_dem_epsg32737.tif"
    processing.run(
        "gdal:warpreproject",
        {
            "INPUT": working_dem,
            "TARGET_CRS": target_crs,
            "RESAMPLING": 1,  # Bilinear appropriate for continuous elevation surface
            "NODATA": cfg["nodata_value"],
            "TARGET_RESOLUTION": cfg["target_resolution_m"],
            "OUTPUT": str(reproj_dem),
        },
    )

    slope_out = out_dir / "lamu_slope_degrees.tif"
    processing.run(
        "gdal:slope",
        {
            "INPUT": str(reproj_dem),
            "BAND": 1,
            "SCALE": 1.0,
            "AS_PERCENT": False,
            "COMPUTE_EDGES": True,
            "OUTPUT": str(slope_out),
        },
    )

    out_dem_layer = QgsRasterLayer(str(reproj_dem), "DEM_32737")
    out_slope_layer = QgsRasterLayer(str(slope_out), "Slope_Deg")
    if not out_dem_layer.isValid() or not out_slope_layer.isValid():
        raise RuntimeError("One or more generated terrain rasters failed validation.")

    dem_stats = out_dem_layer.dataProvider().bandStatistics(1, QgsRasterBandStats.All)
    slope_stats = out_slope_layer.dataProvider().bandStatistics(1, QgsRasterBandStats.All)

    metadata = {
        "script": "18_Copernicus_DEM_Elevation_Slope_Processing.py",
        "provenance": "Reconstructed Reference Implementation",
        "terrain_model": "Copernicus GLO-30 DSM (NOT bare-earth DTM; includes canopy/structures)",
        "source_metadata": source_meta,
        "target_crs": cfg["target_crs"],
        "resampling": "bilinear",
        "target_resolution_m": cfg["target_resolution_m"],
        "elevation_stats_m": {
            "min": round(dem_stats.minimumValue, 2),
            "max": round(dem_stats.maximumValue, 2),
            "mean": round(dem_stats.mean, 2),
        },
        "slope_stats_deg": {
            "min": round(slope_stats.minimumValue, 2),
            "max": round(slope_stats.maximumValue, 2),
            "mean": round(slope_stats.mean, 2),
        },
        "outputs": {
            "elevation_tif": str(reproj_dem),
            "slope_tif": str(slope_out),
        },
    }
    meta_path = out_dir / "terrain_processing_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(
        f"[OK] Elevation (DSM): min={dem_stats.minimumValue:.2f} m, "
        f"max={dem_stats.maximumValue:.2f} m, mean={dem_stats.mean:.2f} m"
    )
    print(
        f"[OK] Slope: min={slope_stats.minimumValue:.2f} deg, "
        f"max={slope_stats.maximumValue:.2f} deg, mean={slope_stats.mean:.2f} deg"
    )
    print(f"[OK] Saved metadata: {meta_path}")


if __name__ == "__main__":
    run_terrain_workflow(CONFIG)
