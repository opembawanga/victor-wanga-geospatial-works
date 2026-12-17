"""
07_LULC_Layout.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script.

Purpose:
    Load a processed Dynamic World land-cover raster (and optional study-area
    boundary overlay/locator), apply categorical symbology, assemble an A4
    landscape print layout with title, legend, scale bar, north arrow, CRS note,
    and attribution, and export to PDF and PNG.

Execution Environment:
    QGIS 3.34 LTR or newer - QGIS Python Console (Editor).

Required Inputs (user-supplied):
    - Processed Dynamic World discrete raster (values 0-8; GeoTIFF).
    - Optional administrative boundary vector file for overlay/locator context.

Expected Outputs:
    - LULC print layout exported to PDF and PNG, plus optional .qgz project.
"""

from pathlib import Path

from qgis.core import (
    QgsFillSymbol,
    QgsLayoutExporter,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemMap,
    QgsLayoutItemScaleBar,
    QgsLayoutPoint,
    QgsLayoutSize,
    QgsPalettedRasterRenderer,
    QgsPrintLayout,
    QgsProject,
    QgsRasterLayer,
    QgsUnitTypes,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont

DYNAMIC_WORLD_PALETTE = {
    0: ("#419BDF", "Water"),
    1: ("#397D49", "Trees"),
    2: ("#88B053", "Grass"),
    3: ("#7A87C6", "Flooded Vegetation"),
    4: ("#E49635", "Crops"),
    5: ("#DFC35A", "Shrub and Scrub"),
    6: ("#C4281B", "Built"),
    7: ("#A59B8F", "Bare"),
    8: ("#B39FE1", "Snow and Ice (review glint)"),
}

CONFIG = {
    "lulc_raster": Path("path/to/local/outputs/03_dynamic_world/dynamic_world_clipped_epsg6933.tif"),
    "boundary_vector": Path("path/to/local/inputs/lamu_county_boundary.gpkg"),
    "output_dir": Path("path/to/local/outputs/07_lulc_layout"),
    "layout_name": "Lamu_County_LULC_2025_Map",
    "map_title": "Lamu County Land Use and Land Cover (Dynamic World)",
    "map_subtitle": "Proposed LAPSSET Oil Refinery Environmental Baseline Assessment",
    "source_note": "Source: Google/WRI Dynamic World V1 (user-supplied export). Reconstructed reference layout.",
    "export_pdf": True,
    "export_png": True,
    "png_dpi": 300,
    "save_project": True,
}


def apply_dw_style(layer: QgsRasterLayer) -> None:
    classes = [
        QgsPalettedRasterRenderer.Class(cid, QColor(hex_color), label)
        for cid, (hex_color, label) in sorted(DYNAMIC_WORLD_PALETTE.items())
    ]
    layer.setRenderer(QgsPalettedRasterRenderer(layer.dataProvider(), 1, classes))
    layer.triggerRepaint()


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    raster_path: Path = cfg["lulc_raster"]
    if not raster_path.exists():
        raise FileNotFoundError(f"LULC raster not found: {raster_path}")
    lulc = QgsRasterLayer(str(raster_path), "Dynamic World LULC")
    if not lulc.isValid():
        raise ValueError(f"Invalid raster layer: {raster_path}")
    apply_dw_style(lulc)

    project = QgsProject.instance()
    project.setCrs(lulc.crs())
    project.addMapLayer(lulc)

    layers_to_display = [lulc]
    boundary_path: Path = cfg["boundary_vector"]
    if boundary_path and boundary_path.exists():
        b_layer = QgsVectorLayer(str(boundary_path), "Study Area Boundary", "ogr")
        if b_layer.isValid():
            b_symbol = QgsFillSymbol.createSimple(
                {
                    "color": "0,0,0,0",
                    "outline_color": "19,59,85,255",
                    "outline_width": "0.6",
                }
            )
            b_layer.renderer().setSymbol(b_symbol)
            project.addMapLayer(b_layer)
            layers_to_display.insert(0, b_layer)
    else:
        print("[INFO] Optional boundary_vector not found; building layout without boundary overlay.")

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
    map_item.attemptResize(QgsLayoutSize(210, 162, QgsUnitTypes.LayoutMillimeters))
    map_item.setFrameEnabled(True)
    extent = lulc.extent()
    extent.scale(1.08)
    map_item.setExtent(extent)
    map_item.setLayers(layers_to_display)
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
    legend.setTitle("Land Cover Classes")
    legend.setLinkedMap(map_item)
    legend.attemptMove(QgsLayoutPoint(226, 28, QgsUnitTypes.LayoutMillimeters))
    legend.attemptResize(QgsLayoutSize(61, 95, QgsUnitTypes.LayoutMillimeters))
    legend.setFrameEnabled(True)
    layout.addLayoutItem(legend)

    scalebar = QgsLayoutItemScaleBar(layout)
    scalebar.setStyle("Single Box")
    scalebar.setLinkedMap(map_item)
    scalebar.applyDefaultSize()
    scalebar.setUnits(QgsUnitTypes.DistanceKilometers)
    scalebar.setUnitLabel("km")
    scalebar.attemptMove(QgsLayoutPoint(226, 132, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(scalebar)

    north = QgsLayoutItemLabel(layout)
    north.setText("N\n▲")
    north.setHAlign(Qt.AlignHCenter)
    north.setFont(QFont("Sans Serif", 12, QFont.Bold))
    north.attemptMove(QgsLayoutPoint(246, 152, QgsUnitTypes.LayoutMillimeters))
    north.attemptResize(QgsLayoutSize(20, 18, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(north)

    footer = QgsLayoutItemLabel(layout)
    footer.setText(f"CRS: {lulc.crs().authid()} | {cfg['source_note']}")
    footer.setFont(QFont("Sans Serif", 7))
    footer.attemptMove(QgsLayoutPoint(10, 192, QgsUnitTypes.LayoutMillimeters))
    footer.attemptResize(QgsLayoutSize(277, 10, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(footer)

    exporter = QgsLayoutExporter(layout)
    if cfg["export_pdf"]:
        exporter.exportToPdf(str(out_dir / f"{cfg['layout_name']}.pdf"), QgsLayoutExporter.PdfExportSettings())
    if cfg["export_png"]:
        settings = QgsLayoutExporter.ImageExportSettings()
        settings.dpi = cfg["png_dpi"]
        exporter.exportToImage(str(out_dir / f"{cfg['layout_name']}.png"), settings)
    if cfg["save_project"]:
        project.write(str(out_dir / f"{cfg['layout_name']}.qgz"))
    print(f"[OK] LULC layout exported to {out_dir}")


if __name__ == "__main__":
    main(CONFIG)
