/**
 * Script: GEE_04_FABDEM_Terrain_Analysis.js
 * Status: Reconstructed Reference Implementation (Supplementary Terrain Comparison Only)
 *   (Did NOT generate the principal LAPSSET report terrain tables; not execution-verified.)
 *
 * Purpose:
 *   Load FABDEM (Forest And Buildings removed Copernicus DEM) as a supplementary
 *   bare-earth Digital Terrain Model (DTM) comparison workflow for Lamu County, Kenya.
 *
 * Environment:
 *   Google Earth Engine Code Editor (JavaScript API): https://code.earthengine.google.com/
 *
 * Public / Community Dataset ID:
 *   projects/sat-io/open-datasets/FABDEM
 *   Catalog: https://gee-community-catalog.org/projects/fabdem/
 *
 * Terrain Model Distinction:
 *   FABDEM removes tree-canopy and building-height biases from Copernicus GLO-30.
 *   Because of that removal, FABDEM elevations in forested coastal zones are typically
 *   lower than Copernicus GLO-30 DSM values. Do NOT substitute FABDEM outputs for
 *   reported Copernicus GLO-30 results.
 *
 * Attribution & Licence:
 *   Hawker et al. (2022), FABDEM V1-2, University of Bristol (CC BY-NC-SA 4.0).
 *   Non-commercial and ShareAlike licence; verify terms before redistribution.
 */

// --- CONFIGURATION ---
var AOI_MODE = 'asset';
var AOI_ASSET_ID = 'REPLACE_WITH_YOUR_LAMU_COUNTY_ASSET_ID';
var FALLBACK_BOUNDS = ee.Geometry.Rectangle([40.0, -2.6, 41.6, -1.6]);

var EXPORT_CRS = 'EPSG:32737';
var EXPORT_SCALE = 30;
var EXPORT_FOLDER = 'LAPSSET_EIA_EXPORTS';

function getStudyArea() {
  if (AOI_MODE === 'asset') {
    if (AOI_ASSET_ID.indexOf('REPLACE_WITH_') === 0) {
      print('[WARNING] Replace AOI_ASSET_ID with your uploaded boundary asset. Falling back to FALLBACK_BOUNDS.');
      return FALLBACK_BOUNDS;
    }
    return ee.FeatureCollection(AOI_ASSET_ID).geometry();
  }
  return FALLBACK_BOUNDS;
}

var aoi = getStudyArea();

var fabCol = ee.ImageCollection('projects/sat-io/open-datasets/FABDEM')
  .filterBounds(aoi);

Map.centerObject(aoi, 9);

fabCol.size().evaluate(function(count) {
  print('FABDEM intersecting tiles:', count);
  if (count === 0) {
    print('[ERROR] No FABDEM tiles found for the supplied AOI.');
    return;
  }

  var nativeProj = fabCol.first().projection();
  var fabdem = fabCol.mosaic().setDefaultProjection(nativeProj).clip(aoi);
  var fabSlope = ee.Terrain.slope(fabdem).rename('fabdem_slope_deg').clip(aoi);

  var stats = fabdem.reduceRegion({
    reducer: ee.Reducer.minMax()
      .combine({ reducer2: ee.Reducer.mean(), sharedInputs: true }),
    geometry: aoi,
    scale: EXPORT_SCALE,
    maxPixels: 1e13,
    tileScale: 2
  });
  print('FABDEM Bare-Earth DTM Elevation Stats (m, supplementary):', stats);

  Map.addLayer(
    fabdem,
    { min: -4, max: 150, palette: ['#f6f1e7', '#d9cbb3', '#a68a64', '#6b4f35'] },
    'FABDEM Bare-Earth DTM (m)'
  );
  Map.addLayer(
    fabSlope,
    { min: 0, max: 15, palette: ['#f7fcf5', '#c7e9c0', '#74c476', '#238b45', '#00441b'] },
    'FABDEM Slope (deg)'
  );

  Export.image.toDrive({
    image: fabdem.toFloat(),
    description: 'Lamu_FABDEM_DTM_30m',
    folder: EXPORT_FOLDER,
    fileNamePrefix: 'Lamu_FABDEM_DTM_30m',
    region: aoi,
    scale: EXPORT_SCALE,
    crs: EXPORT_CRS,
    maxPixels: 1e13
  });

  Export.image.toDrive({
    image: fabSlope.toFloat(),
    description: 'Lamu_FABDEM_Slope_Deg_30m',
    folder: EXPORT_FOLDER,
    fileNamePrefix: 'Lamu_FABDEM_Slope_Deg_30m',
    region: aoi,
    scale: EXPORT_SCALE,
    crs: EXPORT_CRS,
    maxPixels: 1e13
  });
  print('[INFO] Two export tasks queued. Open the Tasks tab and click RUN to export to Google Drive.');
});
