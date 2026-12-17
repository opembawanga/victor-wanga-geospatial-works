"""
04_Land_Cover_Symbology.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script.

Purpose:
    Apply a consistent, official Dynamic World V1 categorical colour scheme to a
    processed land-cover raster without altering underlying pixel values, then
    save a reusable QGIS Layer Style (.qml) file and optional .qgz project.

Execution Environment:
    QGIS 3.34 LTR or newer - QGIS Python Console (Editor).

Required Inputs (user-supplied):
    - Processed Dynamic World discrete raster (values 0-8; GeoTIFF).

Expected Outputs:
    - QGIS layer style file (.qml) preserving class IDs and labels.
    - Optional QGIS project (.qgz) with styled raster loaded.
"""

from pathlib import Path

from qgis.core import (
    QgsPalettedRasterRenderer,
    QgsProject,
    QgsRasterLayer,
)
from qgis.PyQt.QtGui import QColor

# Official Dynamic World V1 palette (hex codes) and human-readable labels
DYNAMIC_WORLD_PALETTE = {
    0: ("#419BDF", "Water"),
    1: ("#397D49", "Trees"),
    2: ("#88B053", "Grass"),
    3: ("#7A87C6", "Flooded Vegetation"),
    4: ("#E49635", "Crops"),
    5: ("#DFC35A", "Shrub and Scrub"),
    6: ("#C4281B", "Built"),
    7: ("#A59B8F", "Bare"),
    8: ("#B39FE1", "Snow and Ice (review coastal glint)"),
}

CONFIG = {
    "input_raster": Path("path/to/local/outputs/03_dynamic_world/dynamic_world_clipped_epsg6933.tif"),
    "output_dir": Path("path/to/local/outputs/04_land_cover_symbology"),
    "style_filename": "dynamic_world_v1_style.qml",
    "save_project": True,
    "project_filename": "dynamic_world_styled.qgz",
}


def load_raster(path: Path) -> QgsRasterLayer:
    if not path.exists():
        raise FileNotFoundError(f"Processed land-cover raster not found: {path}")
    layer = QgsRasterLayer(str(path), "Dynamic World Land Cover")
    if not layer.isValid():
        raise ValueError(f"Invalid raster layer: {path}")
    if layer.bandCount() < 1:
        raise ValueError(f"Raster has no readable bands: {path}")
    print(f"[OK] Loaded raster '{layer.name()}' ({layer.width()}x{layer.height()}, CRS: {layer.crs().authid()})")
    return layer


def apply_paletted_symbology(layer: QgsRasterLayer, palette: dict) -> None:
    """Apply exact discrete paletted renderer without modifying raster cell values."""
    classes = [
        QgsPalettedRasterRenderer.Class(class_id, QColor(hex_color), label)
        for class_id, (hex_color, label) in sorted(palette.items())
    ]
    renderer = QgsPalettedRasterRenderer(layer.dataProvider(), 1, classes)
    layer.setRenderer(renderer)
    layer.triggerRepaint()
    print(f"[OK] Applied categorical paletted symbology for {len(classes)} classes.")


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    layer = load_raster(cfg["input_raster"])
    apply_paletted_symbology(layer, DYNAMIC_WORLD_PALETTE)

    qml_path = out_dir / cfg["style_filename"]
    message, success = layer.saveNamedStyle(str(qml_path))
    if not success:
        raise RuntimeError(f"Failed to save QML style to {qml_path}: {message}")
    print(f"[OK] Saved QML style file: {qml_path}")

    if cfg["save_project"]:
        project = QgsProject.instance()
        project.addMapLayer(layer)
        proj_path = out_dir / cfg["project_filename"]
        project.write(str(proj_path))
        print(f"[OK] Saved QGIS project: {proj_path}")


if __name__ == "__main__":
    main(CONFIG)
