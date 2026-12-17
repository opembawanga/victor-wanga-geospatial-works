/**
 * Script: GEE_03_Copernicus_GLO30_Terrain_Analysis.js
 * Status: Reconstructed Reference Implementation
 *   (Not a recovered original script; not execution-verified against original report tables.)
 *
 * Purpose:
 *   Clip the Copernicus DEM GLO-30 Digital Surface Model (30 m) and compute terrain
 *   slope (degrees) for Lamu County, Kenya.
 *
 * Environment:
 *   Google Earth Engine Code Editor (JavaScript API): https://code.earthengine.google.com/
 *
 * Official Public Dataset ID:
 *   COPERNICUS/DEM/GLO30
 *   Band: DEM (elevation in metres, EGM2008 vertical datum)
 *
 * Terrain Model Distinction:
 *   Copernicus GLO-30 is a Digital Surface Model (DSM) that includes vegetation canopy
 *   and built-structure heights. It is NOT a bare-earth DTM or engineering flood survey.
 *
 * Export Settings:
 *   CRS: EPSG:32737 (WGS 84 / UTM Zone 37S), Scale: 30 m, Destination: Google Drive.
 *   After clicking Run, open the Earth Engine Code Editor "Tasks" tab and click RUN
 *   for both queued GeoTIFF export tasks.
 *
 * Attribution:
 *   Copernicus DEM GLO-30 (ESA / Airbus); Google Earth Engine.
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

var demCol = ee.ImageCollection('COPERNICUS/DEM/GLO30')
  .select('DEM')
  .filterBounds(aoi);

Map.centerObject(aoi, 9);

demCol.size().evaluate(function(count) {
  print('Copernicus GLO-30 intersecting tiles:', count);
  if (count === 0) {
    print('[ERROR] No Copernicus GLO-30 tiles found for the supplied AOI.');
    return;
  }

  // Preserve source tile projection on mosaic before terrain derivatives
  var nativeProj = demCol.first().projection();
  var dem = demCol.mosaic().setDefaultProjection(nativeProj).clip(aoi);
  var slopeDeg = ee.Terrain.slope(dem).rename('slope_deg').clip(aoi);

  var stats = dem.reduceRegion({
    reducer: ee.Reducer.minMax()
      .combine({ reducer2: ee.Reducer.mean(), sharedInputs: true })
      .combine({ reducer2: ee.Reducer.median(), sharedInputs: true }),
    geometry: aoi,
    scale: EXPORT_SCALE,
    maxPixels: 1e13,
    tileScale: 2
  });
  print('Copernicus GLO-30 DSM Elevation Stats (m, EGM2008):', stats);

  Map.addLayer(
    dem,
    { min: -4, max: 150, palette: ['#f2f4f0', '#c8d6c3', '#8ca88c', '#4f6d5a'] },
    'Copernicus GLO-30 DSM (m)'
  );
  Map.addLayer(
    slopeDeg,
    { min: 0, max: 15, palette: ['#edf8e9', '#bae4b3', '#74c476', '#31a354', '#006d2c'] },
    'Copernicus GLO-30 Slope (deg)'
  );

  Export.image.toDrive({
    image: dem.toFloat(),
    description: 'Lamu_Copernicus_GLO30_DSM_30m',
    folder: EXPORT_FOLDER,
    fileNamePrefix: 'Lamu_Copernicus_GLO30_DSM_30m',
    region: aoi,
    scale: EXPORT_SCALE,
    crs: EXPORT_CRS,
    maxPixels: 1e13
  });

  Export.image.toDrive({
    image: slopeDeg.toFloat(),
    description: 'Lamu_Copernicus_GLO30_Slope_Deg_30m',
    folder: EXPORT_FOLDER,
    fileNamePrefix: 'Lamu_Copernicus_GLO30_Slope_Deg_30m',
    region: aoi,
    scale: EXPORT_SCALE,
    crs: EXPORT_CRS,
    maxPixels: 1e13
  });
  print('[INFO] Two export tasks queued. Open the Tasks tab and click RUN to export to Google Drive.');
});
