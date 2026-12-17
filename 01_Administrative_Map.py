"""
01_Administrative_Map.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods, parameters, and intended outputs. It is NOT a
    recovered original project script and is NOT claimed to reproduce original
    report outputs verbatim.

Purpose:
    Load a user-supplied Lamu County administrative boundary vector layer, validate
    geometry and CRS, optionally reproject to WGS 84 / UTM Zone 37S (EPSG:32737)
    for local cartographic layout, apply administrative symbology, and export a
    print layout (map frame, title, legend, scale bar, north arrow, CRS note, and
    source attribution) to PDF and PNG.

Execution Environment:
    QGIS 3.34 LTR or newer - QGIS Python Console (Editor) recommended for print
    layout rendering. Standalone headless execution is possible only when QGIS
    Python bindings and Qt offscreen platform variables are configured.

Required Inputs (user-supplied; no datasets are bundled in this repository):
    - Administrative boundary vector file (GeoPackage, Shapefile, or GeoJSON).

Expected Outputs (written to CONFIG["output_dir"]):
    - Reprojected/cleaned administrative boundary GeoPackage (optional save).
    - Administrative map PDF and PNG exports.
    - Saved QGIS project file (.qgz) for manual inspection and refinement.
"""

from pathlib import Path
from typing import Optional

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsFillSymbol,
    QgsLayoutExporter,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemMap,
    QgsLayoutItemScaleBar,
    QgsLayoutPoint,
    QgsLayoutSize,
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
    "output_dir": Path("path/to/local/outputs/01_administrative_map"),
    "admin_boundary_file": "lamu_county_boundary.gpkg",
    "target_crs": "EPSG:32737",
    "layout_name": "Lamu_County_Administrative_Map",
    "map_title": "Lamu County Administrative Study Area",
    "map_subtitle": "Proposed LAPSSET Oil Refinery Environmental Baseline Assessment",
    "source_note": "Data Source: User-supplied administrative boundary (e.g., IEBC/KNBS/HDX). Reconstructed reference layout.",
    "export_pdf": True,
    "export_png": True,
    "png_dpi": 300,
    "save_project": True,
}


def validate_vector_layer(path: Path, layer_name: str) -> QgsVectorLayer:
    """Load and validate a vector layer from disk."""
    if not path.exists():
        raise FileNotFoundError(f"Required input file not found: {path}")
    layer = QgsVectorLayer(str(path), layer_name, "ogr")
    if not layer.isValid():
        raise ValueError(f"Failed to load valid vector layer: {path}")
    if layer.featureCount() == 0:
        raise ValueError(f"Vector layer contains zero features: {path}")
    if not layer.crs().isValid():
        raise ValueError(f"Vector layer has an invalid or undefined CRS: {path}")
    empty_geoms = sum(1 for feat in layer.getFeatures() if not feat.hasGeometry() or feat.geometry().isEmpty())
    if empty_geoms > 0:
        print(f"[WARNING] {layer_name}: {empty_geoms} feature(s) have empty or null geometry.")
    print(f"[OK] Loaded '{layer_name}' ({layer.featureCount()} features, CRS: {layer.crs().authid()})")
    return layer


def reproject_if_needed(layer: QgsVectorLayer, target_epsg: str, output_path: Path) -> QgsVectorLayer:
    """Reproject a vector layer to target_epsg when its CRS differs."""
    target_crs = QgsCoordinateReferenceSystem(target_epsg)
    if not target_crs.isValid():
        raise ValueError(f"Invalid target CRS: {target_epsg}")
    if layer.crs().authid() == target_crs.authid():
        print(f"[INFO] Layer '{layer.name()}' is already in {target_epsg}; no reprojection needed.")
        return layer

    print(f"[INFO] Reprojecting '{layer.name()}' from {layer.crs().authid()} to {target_epsg}...")
    result = processing.run(
        "native:reprojectlayer",
        {
            "INPUT": layer,
            "TARGET_CRS": target_crs,
            "OUTPUT": str(output_path),
        },
    )
    reprojected = QgsVectorLayer(result["OUTPUT"], f"{layer.name()}_{target_epsg.replace(':', '_')}", "ogr")
    if not reprojected.isValid():
        raise RuntimeError(f"Reprojected layer failed validation: {output_path}")
    return reprojected


def apply_admin_symbology(layer: QgsVectorLayer) -> None:
    """Apply clean cartographic fill and border styling for administrative boundary."""
    symbol = QgsFillSymbol.createSimple(
        {
            "color": "244,241,234,190",
            "outline_color": "19,59,85,255",
            "outline_width": "0.6",
            "outline_style": "solid",
        }
    )
    layer.renderer().setSymbol(symbol)
    layer.triggerRepaint()


def build_print_layout(
    project: QgsProject,
    layer: QgsVectorLayer,
    layout_name: str,
    title_text: str,
    subtitle_text: str,
    source_note: str,
) -> QgsPrintLayout:
    """Create a landscape A4 print layout with core map elements."""
    manager = project.layoutManager()
    existing = manager.layoutByName(layout_name)
    if existing is not None:
        manager.removeLayout(existing)

    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.setName(layout_name)
    manager.addLayout(layout)

    # Map frame
    map_item = QgsLayoutItemMap(layout)
    map_item.setRect(20, 20, 20, 20)
    map_item.attemptMove(QgsLayoutPoint(10, 26, QgsUnitTypes.LayoutMillimeters))
    map_item.attemptResize(QgsLayoutSize(215, 162, QgsUnitTypes.LayoutMillimeters))
    map_item.setFrameEnabled(True)
    extent = layer.extent()
    extent.scale(1.12)
    map_item.setExtent(extent)
    map_item.setLayers([layer])
    layout.addLayoutItem(map_item)

    # Title label
    title = QgsLayoutItemLabel(layout)
    title.setText(title_text)
    title.setFont(QFont("Sans Serif", 16, QFont.Bold))
    title.attemptMove(QgsLayoutPoint(10, 6, QgsUnitTypes.LayoutMillimeters))
    title.attemptResize(QgsLayoutSize(277, 10, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(title)

    # Subtitle label
    subtitle = QgsLayoutItemLabel(layout)
    subtitle.setText(subtitle_text)
    subtitle.setFont(QFont("Sans Serif", 9))
    subtitle.attemptMove(QgsLayoutPoint(10, 16, QgsUnitTypes.LayoutMillimeters))
    subtitle.attemptResize(QgsLayoutSize(277, 8, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(subtitle)

    # Legend
    legend = QgsLayoutItemLegend(layout)
    legend.setTitle("Legend")
    legend.setLinkedMap(map_item)
    legend.attemptMove(QgsLayoutPoint(232, 30, QgsUnitTypes.LayoutMillimeters))
    legend.attemptResize(QgsLayoutSize(55, 65, QgsUnitTypes.LayoutMillimeters))
    legend.setFrameEnabled(True)
    layout.addLayoutItem(legend)

    # Scale bar
    scalebar = QgsLayoutItemScaleBar(layout)
    scalebar.setStyle("Single Box")
    scalebar.setLinkedMap(map_item)
    scalebar.applyDefaultSize()
    scalebar.setUnits(QgsUnitTypes.DistanceKilometers)
    scalebar.setUnitLabel("km")
    scalebar.attemptMove(QgsLayoutPoint(232, 110, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(scalebar)

    # North arrow placeholder label (users may swap for SVG north arrow)
    north = QgsLayoutItemLabel(layout)
    north.setText("N\n▲")
    north.setHAlign(Qt.AlignHCenter)
    north.setFont(QFont("Sans Serif", 12, QFont.Bold))
    north.attemptMove(QgsLayoutPoint(250, 130, QgsUnitTypes.LayoutMillimeters))
    north.attemptResize(QgsLayoutSize(20, 18, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(north)

    # Metadata and CRS footer
    footer = QgsLayoutItemLabel(layout)
    footer.setText(f"CRS: {layer.crs().authid()} | {source_note}")
    footer.setFont(QFont("Sans Serif", 7))
    footer.attemptMove(QgsLayoutPoint(10, 192, QgsUnitTypes.LayoutMillimeters))
    footer.attemptResize(QgsLayoutSize(277, 10, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(footer)

    return layout


def export_layout(layout: QgsPrintLayout, output_dir: Path, base_name: str, export_pdf: bool, export_png: bool, dpi: int) -> None:
    """Export print layout to PDF and/or PNG."""
    exporter = QgsLayoutExporter(layout)
    if export_pdf:
        pdf_path = output_dir / f"{base_name}.pdf"
        res = exporter.exportToPdf(str(pdf_path), QgsLayoutExporter.PdfExportSettings())
        if res == QgsLayoutExporter.Success:
            print(f"[OK] Exported PDF: {pdf_path}")
        else:
            raise RuntimeError(f"PDF export failed with code {res}")
    if export_png:
        png_path = output_dir / f"{base_name}.png"
        settings = QgsLayoutExporter.ImageExportSettings()
        settings.dpi = dpi
        res = exporter.exportToImage(str(png_path), settings)
        if res == QgsLayoutExporter.Success:
            print(f"[OK] Exported PNG: {png_path}")
        else:
            raise RuntimeError(f"PNG export failed with code {res}")


def main(cfg: dict) -> Optional[Path]:
    """Run the administrative map workflow."""
    output_dir: Path = cfg["output_dir"]
    output_dir.mkdir(parents=True, exist_ok=True)

    admin_path = cfg["input_dir"] / cfg["admin_boundary_file"]
    admin_layer = validate_vector_layer(admin_path, "Lamu County Boundary")

    reproj_path = output_dir / "lamu_county_boundary_utm37s.gpkg"
    admin_utm = reproject_if_needed(admin_layer, cfg["target_crs"], reproj_path)
    apply_admin_symbology(admin_utm)

    project = QgsProject.instance()
    project.setCrs(QgsCoordinateReferenceSystem(cfg["target_crs"]))
    project.addMapLayer(admin_utm)

    layout = build_print_layout(
        project=project,
        layer=admin_utm,
        layout_name=cfg["layout_name"],
        title_text=cfg["map_title"],
        subtitle_text=cfg["map_subtitle"],
        source_note=cfg["source_note"],
    )
    export_layout(layout, output_dir, cfg["layout_name"], cfg["export_pdf"], cfg["export_png"], cfg["png_dpi"])

    if cfg["save_project"]:
        project_path = output_dir / f"{cfg['layout_name']}.qgz"
        project.write(str(project_path))
        print(f"[OK] Saved QGIS project: {project_path}")
        return project_path
    return None


if __name__ == "__main__":
    main(CONFIG)
