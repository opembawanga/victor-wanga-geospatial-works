"""
15_Environmental_Sensitivity_Layout.py
Status: Reconstructed Reference Implementation
Project: LAPSSET Oil Refinery Environmental Baseline Assessment, Lamu County, Kenya
Author Role: Group Leader & Sole GIS and Remote Sensing Specialist (Chapter 4 Baseline)

Provenance Note:
    This file is a Reconstructed Reference Implementation written from documented
    LAPSSET GIS workflow methods. It is NOT a recovered original project script.

CRITICAL METHODOLOGICAL REQUIREMENT:
    This script does NOT invent an environmental sensitivity index, weighting
    system, vulnerability score, or risk classification. It produces a transparent
    thematic overlay of user-supplied baseline environmental and infrastructure
    features (labeled as an environmental baseline / sensitivity-context map).

Execution Environment:
    QGIS 3.34 LTR or newer - QGIS Python Console (Editor).

Required Inputs (user-supplied; optional missing layers are omitted with warnings):
    - Study-area boundary (required).
    - Optional layers: mangroves, protected areas, benthic habitats, hydrography,
      settlements, roads/infrastructure, proposed refinery location.

Expected Outputs:
    - A4 landscape PDF and PNG map layout with required academic disclaimer.
    - Optional QGIS project file (.qgz).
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
    QgsLineSymbol,
    QgsMarkerSymbol,
    QgsPrintLayout,
    QgsProject,
    QgsUnitTypes,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QFont

DISCLAIMER = (
    "Academic spatial baseline output. Not a statutory environmental approval, "
    "NEMA determination, cadastral survey or approved project footprint."
)

CONFIG = {
    "output_dir": Path("path/to/local/outputs/15_environmental_sensitivity_layout"),
    "target_crs": "EPSG:32737",
    "layout_name": "Lamu_Environmental_Baseline_Context_Map",
    "map_title": "Lamu County Environmental Baseline & Sensitivity-Context Overlay",
    "map_subtitle": "Thematic feature overlay (no weighted sensitivity scoring applied)",
    "source_note": "Sources: User-supplied baseline layers (admin, mangroves, benthic, protected areas, HydroRIVERS, OSM).",
    "export_pdf": True,
    "export_png": True,
    "png_dpi": 300,
    "save_project": True,
    # Listed from bottom drawing order to top drawing order
    "layers": [
        {
            "name": "Study Area Boundary",
            "path": Path("path/to/local/inputs/lamu_county_boundary.gpkg"),
            "required": True,
            "style": {"color": "244,241,234,180", "outline_color": "19,59,85,255", "outline_width": "0.5"},
        },
        {
            "name": "Protected Areas",
            "path": Path("path/to/local/outputs/09_protected_areas/protected_areas_study_area_epsg6933.gpkg"),
            "required": False,
            "style": {"color": "144,190,109,90", "outline_color": "45,106,79,255", "outline_width": "0.4"},
        },
        {
            "name": "Benthic Habitats",
            "path": Path("path/to/local/outputs/14_benthic_habitats/benthic_habitats_epsg6933.gpkg"),
            "required": False,
            "style": {"color": "32,155,147,120", "outline_color": "21,127,122,255", "outline_width": "0.3"},
        },
        {
            "name": "Mangroves",
            "path": Path("path/to/local/outputs/13_wwf_mangroves/wwf_kmfri_kfs_mangroves_epsg6933.gpkg"),
            "required": False,
            "style": {"color": "45,106,79,190", "outline_color": "27,67,50,255", "outline_width": "0.2"},
        },
        {
            "name": "HydroRIVERS",
            "path": Path("path/to/local/outputs/08_hydrorivers/lamu_hydrorivers_utm37s.gpkg"),
            "required": False,
            "style": {"line_color": "43,122,184,255", "line_width": "0.35"},
        },
        {
            "name": "Settlements / Infrastructure",
            "path": Path("path/to/local/inputs/osm_settlements.gpkg"),
            "required": False,
            "style": {"name": "circle", "color": "140,98,57,220", "outline_color": "255,255,255,255", "size": "2.2"},
        },
        {
            "name": "Proposed Refinery Location (Indicative)",
            "path": Path("path/to/local/inputs/proposed_refinery_site.gpkg"),
            "required": False,
            "style": {"color": "196,69,54,150", "outline_color": "110,24,15,255", "outline_width": "0.8"},
        },
    ],
}


def apply_style(layer: QgsVectorLayer, style_props: dict) -> None:
    gtype = layer.geometryType()
    if gtype == Qgis.GeometryType.Polygon:
        symbol = QgsFillSymbol.createSimple(style_props)
    elif gtype == Qgis.GeometryType.Line:
        symbol = QgsLineSymbol.createSimple(style_props)
    elif gtype == Qgis.GeometryType.Point:
        symbol = QgsMarkerSymbol.createSimple(style_props)
    else:
        return
    layer.renderer().setSymbol(symbol)
    layer.triggerRepaint()


def main(cfg: dict) -> None:
    out_dir: Path = cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    project = QgsProject.instance()
    target_crs = QgsCoordinateReferenceSystem(cfg["target_crs"])
    project.setCrs(target_crs)

    loaded_bottom_to_top = []
    for entry in cfg["layers"]:
        p: Path = entry["path"]
        if not p.exists():
            if entry["required"]:
                raise FileNotFoundError(f"Required base layer not found: {p}")
            print(f"[WARNING] Optional layer missing, skipping: {entry['name']} ({p})")
            continue
        layer = QgsVectorLayer(str(p), entry["name"], "ogr")
        if not layer.isValid() or layer.featureCount() == 0:
            if entry["required"]:
                raise ValueError(f"Required base layer invalid or empty: {p}")
            print(f"[WARNING] Optional layer invalid or empty, skipping: {entry['name']}")
            continue
        apply_style(layer, entry["style"])
        project.addMapLayer(layer)
        loaded_bottom_to_top.append(layer)
        print(f"[OK] Loaded '{entry['name']}' ({layer.featureCount()} features, CRS: {layer.crs().authid()})")

    if not loaded_bottom_to_top:
        raise RuntimeError("No valid layers loaded for layout.")

    # Layout item map draws first item in list on top
    draw_order_top_to_bottom = list(reversed(loaded_bottom_to_top))
    extent_layer = loaded_bottom_to_top[0]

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
    map_item.attemptResize(QgsLayoutSize(208, 156, QgsUnitTypes.LayoutMillimeters))
    map_item.setFrameEnabled(True)
    map_item.setCrs(target_crs)
    extent = extent_layer.extent()
    extent.scale(1.1)
    map_item.setExtent(extent)
    map_item.setLayers(draw_order_top_to_bottom)
    layout.addLayoutItem(map_item)

    title = QgsLayoutItemLabel(layout)
    title.setText(cfg["map_title"])
    title.setFont(QFont("Sans Serif", 14, QFont.Bold))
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
    legend.setTitle("Baseline Features")
    legend.setLinkedMap(map_item)
    legend.attemptMove(QgsLayoutPoint(224, 26, QgsUnitTypes.LayoutMillimeters))
    legend.attemptResize(QgsLayoutSize(63, 102, QgsUnitTypes.LayoutMillimeters))
    legend.setFrameEnabled(True)
    layout.addLayoutItem(legend)

    scalebar = QgsLayoutItemScaleBar(layout)
    scalebar.setStyle("Single Box")
    scalebar.setLinkedMap(map_item)
    scalebar.applyDefaultSize()
    scalebar.setUnits(QgsUnitTypes.DistanceKilometers)
    scalebar.setUnitLabel("km")
    scalebar.attemptMove(QgsLayoutPoint(224, 134, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(scalebar)

    north = QgsLayoutItemLabel(layout)
    north.setText("N\n▲")
    north.setHAlign(Qt.AlignHCenter)
    north.setFont(QFont("Sans Serif", 12, QFont.Bold))
    north.attemptMove(QgsLayoutPoint(246, 152, QgsUnitTypes.LayoutMillimeters))
    north.attemptResize(QgsLayoutSize(20, 18, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(north)

    disclaimer_label = QgsLayoutItemLabel(layout)
    disclaimer_label.setText(DISCLAIMER)
    disclaimer_label.setFont(QFont("Sans Serif", 7, QFont.Bold))
    disclaimer_label.attemptMove(QgsLayoutPoint(10, 185, QgsUnitTypes.LayoutMillimeters))
    disclaimer_label.attemptResize(QgsLayoutSize(277, 6, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(disclaimer_label)

    footer = QgsLayoutItemLabel(layout)
    footer.setText(f"CRS: {cfg['target_crs']} | {cfg['source_note']}")
    footer.setFont(QFont("Sans Serif", 6.5))
    footer.attemptMove(QgsLayoutPoint(10, 192, QgsUnitTypes.LayoutMillimeters))
    footer.attemptResize(QgsLayoutSize(277, 8, QgsUnitTypes.LayoutMillimeters))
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
    print(f"[OK] Environmental baseline context layout exported to {out_dir}")


if __name__ == "__main__":
    main(CONFIG)
