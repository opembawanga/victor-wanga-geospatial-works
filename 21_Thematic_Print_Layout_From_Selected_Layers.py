"""
Script: 21_Thematic_Print_Layout_From_Selected_Layers.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script.

Purpose:
    Generate a configurable A4 landscape QGIS Print Layout (PDF and PNG exports)
    from currently checked/visible layers in the active QGIS project, using their
    combined extent, dynamic project CRS readout, title, legend, scale bar (km),
    north arrow, and source attribution. Does NOT overwrite the source .qgz project.

Execution Environment:
    QGIS 3.34 LTR+ Python Console (requires an open QGIS project with loaded layers).

Expected Outputs (in CONFIG["output_dir"]):
    - <layout_name>.pdf (if export_pdf is True)
    - <layout_name>.png (if export_png is True)
"""

from pathlib import Path

from qgis.core import (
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
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QFont

CONFIG = {
    "output_dir": Path("path/to/local/outputs/21_thematic_layout"),
    "layout_name": "Reconstructed_Thematic_Map",
    "map_title": "THEMATIC MAP TITLE",
    "source_attribution": "Sources: Specify datasets & epochs | Author: Victor Wanga Opemba",
    "export_pdf": True,
    "export_png": True,
    "png_dpi": 300,
    "use_visible_layers_only": True,
}


def get_target_layers(project: QgsProject, visible_only: bool) -> list:
    """Return valid renderable layers from the active project layer tree."""
    root = project.layerTreeRoot()
    if visible_only:
        checked = root.checkedLayers()
        layers = [lyr for lyr in checked if lyr is not None and lyr.isValid()]
    else:
        layers = [lyr for lyr in project.mapLayers().values() if lyr is not None and lyr.isValid()]
    if not layers:
        raise RuntimeError("No valid visible/loaded layers found in the active QGIS project.")
    return layers


def build_print_layout(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    project = QgsProject.instance()
    layers = get_target_layers(project, cfg["use_visible_layers_only"])

    # Combine extents across all selected layers
    combined_extent = layers[0].extent()
    for lyr in layers[1:]:
        ext = lyr.extent()
        if not ext.isNull() and not ext.isEmpty():
            combined_extent.combineExtentWith(ext)
    combined_extent.scale(1.08)

    crs_authid = project.crs().authid() if project.crs().isValid() else "Undefined CRS"
    manager = project.layoutManager()
    existing = manager.layoutByName(cfg["layout_name"])
    if existing is not None:
        manager.removeLayout(existing)

    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.setName(cfg["layout_name"])
    manager.addLayout(layout)

    # Map frame
    map_item = QgsLayoutItemMap(layout)
    map_item.setRect(20, 20, 20, 20)
    map_item.attemptMove(QgsLayoutPoint(10, 24, QgsUnitTypes.LayoutMillimeters))
    map_item.attemptResize(QgsLayoutSize(210, 162, QgsUnitTypes.LayoutMillimeters))
    map_item.setExtent(combined_extent)
    map_item.setLayers(layers)
    map_item.setFrameEnabled(True)
    layout.addLayoutItem(map_item)

    # Title label
    title = QgsLayoutItemLabel(layout)
    title.setText(cfg["map_title"])
    title.setFont(QFont("Sans Serif", 15, QFont.Bold))
    title.attemptMove(QgsLayoutPoint(10, 6, QgsUnitTypes.LayoutMillimeters))
    title.attemptResize(QgsLayoutSize(277, 14, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(title)

    # Legend
    legend = QgsLayoutItemLegend(layout)
    legend.setLinkedMap(map_item)
    legend.setTitle("Legend")
    legend.attemptMove(QgsLayoutPoint(226, 24, QgsUnitTypes.LayoutMillimeters))
    legend.attemptResize(QgsLayoutSize(61, 96, QgsUnitTypes.LayoutMillimeters))
    legend.setFrameEnabled(True)
    layout.addLayoutItem(legend)

    # Scale bar (km)
    scalebar = QgsLayoutItemScaleBar(layout)
    scalebar.setStyle("Single Box")
    scalebar.setLinkedMap(map_item)
    scalebar.applyDefaultSize()
    scalebar.setUnits(QgsUnitTypes.DistanceKilometers)
    scalebar.setUnitLabel("km")
    scalebar.attemptMove(QgsLayoutPoint(226, 128, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(scalebar)

    # North arrow
    north = QgsLayoutItemLabel(layout)
    north.setText("N\n▲")
    north.setHAlign(Qt.AlignHCenter)
    north.setFont(QFont("Sans Serif", 12, QFont.Bold))
    north.attemptMove(QgsLayoutPoint(246, 150, QgsUnitTypes.LayoutMillimeters))
    north.attemptResize(QgsLayoutSize(20, 18, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(north)

    # Footer with dynamic CRS readout
    footer = QgsLayoutItemLabel(layout)
    footer.setText(f"CRS: {crs_authid} | {cfg['source_attribution']}")
    footer.setFont(QFont("Sans Serif", 7))
    footer.attemptMove(QgsLayoutPoint(10, 192, QgsUnitTypes.LayoutMillimeters))
    footer.attemptResize(QgsLayoutSize(277, 10, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(footer)

    exporter = QgsLayoutExporter(layout)
    if cfg["export_pdf"]:
        pdf_path = out_dir / f"{cfg['layout_name']}.pdf"
        res = exporter.exportToPdf(str(pdf_path), QgsLayoutExporter.PdfExportSettings())
        if res != QgsLayoutExporter.Success:
            raise RuntimeError(f"PDF export failed with code: {res}")
        print(f"[OK] Exported PDF: {pdf_path}")

    if cfg["export_png"]:
        png_path = out_dir / f"{cfg['layout_name']}.png"
        settings = QgsLayoutExporter.ImageExportSettings()
        settings.dpi = cfg["png_dpi"]
        res = exporter.exportToImage(str(png_path), settings)
        if res != QgsLayoutExporter.Success:
            raise RuntimeError(f"PNG export failed with code: {res}")
        print(f"[OK] Exported PNG: {png_path}")

    print("[INFO] Active QGIS project was NOT overwritten.")


if __name__ == "__main__":
    build_print_layout(CONFIG)
