"""
02_Refinery_Location.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods, parameters, and intended outputs. It is NOT a
    recovered original project script, does NOT embed project coordinates, and
    does NOT represent an approved refinery footprint or cadastral survey.

Purpose:
    Load a user-supplied Lamu County administrative boundary and a user-supplied
    proposed refinery location layer (point or polygon), validate geometry and CRS
    compatibility, reproject to EPSG:32737, apply distinguishable symbology, and
    export a contextual print layout to PDF and PNG.

Execution Environment:
    QGIS 3.34 LTR or newer - QGIS Python Console (Editor).

Required Inputs (user-supplied):
    - Administrative boundary vector file.
    - Proposed refinery location vector file (point or polygon).

Expected Outputs:
    - Reprojected layers (when CRS conversion is required).
    - Print layout exported to PDF and PNG, plus optional .qgz project.
"""

from pathlib import Path

from qgis.core import (
    Qgis,
    QgsCoordinateReferenceSystem,
    QgsFillSymbol,
    QgsLayoutExporter,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemMap,
    QgsLayoutItemScaleBar,
    QgsLayoutPoint,
    QgsLayoutSize,
    QgsMarkerSymbol,
    QgsPrintLayout,
    QgsProject,
    QgsUnitTypes,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QFont
import processing

CONFIG = {
    "input_dir": Path("path/to/local/inputs"),
    "output_dir": Path("path/to/local/outputs/02_refinery_location"),
    "admin_boundary_file": "lamu_county_boundary.gpkg",
    "refinery_layer_file": "proposed_refinery_site.gpkg",
    "target_crs": "EPSG:32737",
    "layout_name": "LAPSSET_Refinery_Location_Map",
    "map_title": "Proposed LAPSSET Refinery Location Context",
    "map_subtitle": "Academic EIA Chapter 4 Baseline (Non-Statutory Reference Representation)",
    "source_note": "Sources: User-supplied administrative boundary and indicative study location. Not an approved footprint.",
    "export_pdf": True,
    "export_png": True,
    "png_dpi": 300,
    "save_project": True,
}


def load_valid_vector(path: Path, name: str) -> QgsVectorLayer:
    """Load and validate a vector layer."""
    if not path.exists():
        raise FileNotFoundError(f"Required input file not found: {path}")
    layer = QgsVectorLayer(str(path), name, "ogr")
    if not layer.isValid():
        raise ValueError(f"Invalid vector layer: {path}")
    if layer.featureCount() == 0:
        raise ValueError(f"Layer contains no features: {path}")
    if not layer.crs().isValid():
        raise ValueError(f"Layer CRS is invalid or missing: {path}")
    empty_count = sum(1 for f in layer.getFeatures() if not f.hasGeometry() or f.geometry().isEmpty())
    if empty_count:
        print(f"[WARNING] {name}: {empty_count} feature(s) have empty geometry.")
    print(f"[OK] Loaded '{name}' ({layer.featureCount()} features, CRS: {layer.crs().authid()})")
    return layer


def ensure_crs(layer: QgsVectorLayer, target_epsg: str, out_path: Path) -> QgsVectorLayer:
    """Reproject a layer if its CRS does not match target_epsg."""
    target_crs = QgsCoordinateReferenceSystem(target_epsg)
    if layer.crs().authid() == target_crs.authid():
        return layer
    result = processing.run(
        "native:reprojectlayer",
        {"INPUT": layer, "TARGET_CRS": target_crs, "OUTPUT": str(out_path)},
    )
    reproj = QgsVectorLayer(result["OUTPUT"], layer.name(), "ogr")
    if not reproj.isValid():
        raise RuntimeError(f"Failed to validate reprojected layer: {out_path}")
    return reproj


def style_admin(layer: QgsVectorLayer) -> None:
    symbol = QgsFillSymbol.createSimple(
        {
            "color": "244,241,234,180",
            "outline_color": "19,59,85,255",
            "outline_width": "0.5",
        }
    )
    layer.renderer().setSymbol(symbol)
    layer.triggerRepaint()


def style_refinery(layer: QgsVectorLayer) -> None:
    """Apply high-contrast symbology for point or polygon refinery locations."""
    geom_type = layer.geometryType()
    if geom_type == Qgis.GeometryType.Polygon:
        symbol = QgsFillSymbol.createSimple(
            {
                "color": "196,69,54,140",
                "outline_color": "110,24,15,255",
                "outline_width": "0.8",
            }
        )
    elif geom_type == Qgis.GeometryType.Point:
        symbol = QgsMarkerSymbol.createSimple(
            {
                "name": "triangle",
                "color": "196,69,54,255",
                "outline_color": "255,255,255,255",
                "size": "4.5",
            }
        )
    else:
        raise ValueError(f"Expected point or polygon geometry for refinery layer, got type {geom_type}")
    layer.renderer().setSymbol(symbol)
    layer.triggerRepaint()


def build_layout(project: QgsProject, admin_layer: QgsVectorLayer, refinery_layer: QgsVectorLayer, cfg: dict) -> QgsPrintLayout:
    manager = project.layoutManager()
    old = manager.layoutByName(cfg["layout_name"])
    if old is not None:
        manager.removeLayout(old)

    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.setName(cfg["layout_name"])
    manager.addLayout(layout)

    map_item = QgsLayoutItemMap(layout)
    map_item.setRect(20, 20, 20, 20)
    map_item.attemptMove(QgsLayoutPoint(10, 26, QgsUnitTypes.LayoutMillimeters))
    map_item.attemptResize(QgsLayoutSize(215, 162, QgsUnitTypes.LayoutMillimeters))
    map_item.setFrameEnabled(True)
    extent = admin_layer.extent()
    extent.combineExtentWith(refinery_layer.extent())
    extent.scale(1.12)
    map_item.setExtent(extent)
    map_item.setLayers([refinery_layer, admin_layer])
    layout.addLayoutItem(map_item)

    title = QgsLayoutItemLabel(layout)
    title.setText(cfg["map_title"])
    title.setFont(QFont("Sans Serif", 15, QFont.Bold))
    title.attemptMove(QgsLayoutPoint(10, 6, QgsUnitTypes.LayoutMillimeters))
    title.attemptResize(QgsLayoutSize(277, 10, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(title)

    subtitle = QgsLayoutItemLabel(layout)
    subtitle.setText(cfg["map_subtitle"])
    subtitle.setFont(QFont("Sans Serif", 9))
    subtitle.attemptMove(QgsLayoutPoint(10, 16, QgsUnitTypes.LayoutMillimeters))
    subtitle.attemptResize(QgsLayoutSize(277, 8, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(subtitle)

    legend = QgsLayoutItemLegend(layout)
    legend.setTitle("Legend")
    legend.setLinkedMap(map_item)
    legend.attemptMove(QgsLayoutPoint(232, 30, QgsUnitTypes.LayoutMillimeters))
    legend.attemptResize(QgsLayoutSize(55, 70, QgsUnitTypes.LayoutMillimeters))
    legend.setFrameEnabled(True)
    layout.addLayoutItem(legend)

    scalebar = QgsLayoutItemScaleBar(layout)
    scalebar.setStyle("Single Box")
    scalebar.setLinkedMap(map_item)
    scalebar.applyDefaultSize()
    scalebar.setUnits(QgsUnitTypes.DistanceKilometers)
    scalebar.setUnitLabel("km")
    scalebar.attemptMove(QgsLayoutPoint(232, 112, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(scalebar)

    north = QgsLayoutItemLabel(layout)
    north.setText("N\n▲")
    north.setHAlign(Qt.AlignHCenter)
    north.setFont(QFont("Sans Serif", 12, QFont.Bold))
    north.attemptMove(QgsLayoutPoint(250, 132, QgsUnitTypes.LayoutMillimeters))
    north.attemptResize(QgsLayoutSize(20, 18, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(north)

    footer = QgsLayoutItemLabel(layout)
    footer.setText(f"CRS: {cfg['target_crs']} | {cfg['source_note']}")
    footer.setFont(QFont("Sans Serif", 7))
    footer.attemptMove(QgsLayoutPoint(10, 192, QgsUnitTypes.LayoutMillimeters))
    footer.attemptResize(QgsLayoutSize(277, 10, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(footer)

    return layout


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    admin_raw = load_valid_vector(cfg["input_dir"] / cfg["admin_boundary_file"], "Lamu County Boundary")
    refinery_raw = load_valid_vector(cfg["input_dir"] / cfg["refinery_layer_file"], "Proposed Refinery Location")

    admin_utm = ensure_crs(admin_raw, cfg["target_crs"], out_dir / "admin_utm37s.gpkg")
    refinery_utm = ensure_crs(refinery_raw, cfg["target_crs"], out_dir / "refinery_utm37s.gpkg")

    style_admin(admin_utm)
    style_refinery(refinery_utm)

    project = QgsProject.instance()
    project.setCrs(QgsCoordinateReferenceSystem(cfg["target_crs"]))
    project.addMapLayer(admin_utm)
    project.addMapLayer(refinery_utm)

    layout = build_layout(project, admin_utm, refinery_utm, cfg)
    exporter = QgsLayoutExporter(layout)
    if cfg["export_pdf"]:
        exporter.exportToPdf(str(out_dir / f"{cfg['layout_name']}.pdf"), QgsLayoutExporter.PdfExportSettings())
    if cfg["export_png"]:
        settings = QgsLayoutExporter.ImageExportSettings()
        settings.dpi = cfg["png_dpi"]
        exporter.exportToImage(str(out_dir / f"{cfg['layout_name']}.png"), settings)
    if cfg["save_project"]:
        project.write(str(out_dir / f"{cfg['layout_name']}.qgz"))
    print("[OK] Completed refinery location map workflow.")


if __name__ == "__main__":
    main(CONFIG)
