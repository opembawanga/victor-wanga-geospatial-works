/**
 * Script: GEE_01_Sentinel2_NDVI_Composite.js
 * Status: Reconstructed Reference Implementation
 *   (Not a recovered original script; not execution-verified against original report tables.)
 *
 * Purpose:
 *   Generate a 10 m median Sentinel-2 Level-2A NDVI composite for Lamu County, Kenya.
 *
 * Environment:
 *   Google Earth Engine Code Editor (JavaScript API): https://code.earthengine.google.com/
 *
 * Official Public Dataset ID:
 *   COPERNICUS/S2_SR_HARMONIZED
 *   Catalog: https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED
 *
 * Required Bands:
 *   B8 (NIR, 10 m), B4 (Red, 10 m), SCL (Scene Classification Layer, 20 m, unscaled)
 *
 * Index Formula:
 *   NDVI = (B8 - B4) / (B8 + B4)
 *
 * Documented Date Window:
 *   2026-10-01 to 2026-12-02 (FLAGGED FOR VERIFICATION: confirm exact acquisition year
 *   against original project records before interpreting or reproducing results).
 *
 * Export Settings:
 *   CRS: EPSG:32737 (WGS 84 / UTM Zone 37S), Scale: 10 m, Destination: Google Drive.
 *   After clicking Run, open the Earth Engine Code Editor "Tasks" tab and click RUN
 *   next to the queued export task to write the GeoTIFF to Google Drive.
 *
 * Attribution:
 *   Contains modified Copernicus Sentinel data (ESA); processed in Google Earth Engine.
 *
 * Limitations:
 *   Exact original SCL thresholds and scene cloud-percentage filters were not recovered.
 *   Reflectance bands are divided by 10000; SCL is never scaled.
 */

// --- CONFIGURATION ---
// AOI_MODE options: 'asset' (your uploaded asset), 'geometry' (custom polygon), or 'drawn' (variable named geometry)
var AOI_MODE = 'asset';
var AOI_ASSET_ID = 'REPLACE_WITH_YOUR_LAMU_COUNTY_ASSET_ID'; // e.g., users/<username>/lamu_county

// Placeholder bounding polygon covering northern Kenya coast (replace with verified county boundary)
var FALLBACK_BOUNDS = ee.Geometry.Rectangle([40.0, -2.6, 41.6, -1.6]);

var START_DATE = '2026-10-01'; // Verify year against original project documentation
var END_DATE = '2026-12-02';
var MAX_CLOUDY_PIXEL_PCT = 80; // Scene-level metadata pre-filter

var EXPORT_CRS = 'EPSG:32737';
var EXPORT_SCALE = 10;
var EXPORT_FOLDER = 'LAPSSET_EIA_EXPORTS';
var EXPORT_PREFIX = 'Lamu_S2_NDVI_Median_10m';

// Resolve study-area geometry without assuming private assets exist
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

/**
 * Mask clouds/shadows using Sentinel-2 Scene Classification Layer (SCL).
 * Keeps classes: 4 (Vegetation), 5 (Not Vegetated), 6 (Water).
 * Scales reflectance bands (B4, B8) only; SCL remains unscaled.
 */
function maskAndScaleS2(image) {
  var scl = image.select('SCL');
  var validMask = scl.eq(4).or(scl.eq(5)).or(scl.eq(6));
  var scaledBands = image.select(['B4', 'B8']).multiply(0.0001).updateMask(validMask);
  return scaledBands.copyProperties(image, ['system:time_start', 'system:index']);
}

function addNDVI(image) {
  var ndvi = image.normalizedDifference(['B8', 'B4']).rename('NDVI');
  return image.addBands(ndvi);
}

var s2Collection = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi)
  .filterDate(START_DATE, END_DATE)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', MAX_CLOUDY_PIXEL_PCT))
  .map(maskAndScaleS2)
  .map(addNDVI);

var ndviVis = {
  min: -0.15,
  max: 0.82,
  palette: ['#8c510a', '#d8b365', '#f6e8c3', '#c7eae5', '#5ab4ac', '#1b7837']
};

Map.centerObject(aoi, 9);

// Guard against empty image collections before compositing or queuing exports
s2Collection.size().evaluate(function(count) {
  print('Filtered Sentinel-2 scene count:', count);
  if (count === 0) {
    print('[ERROR] Zero Sentinel-2 scenes matched your filters. Check AOI, date range, or MAX_CLOUDY_PIXEL_PCT.');
    return;
  }

  var ndviMedian = s2Collection.select('NDVI').median().clip(aoi);
  Map.addLayer(ndviMedian, ndviVis, 'Lamu Median NDVI (Reconstructed)');

  // Queue export task (user must click RUN in the Code Editor Tasks tab)
  Export.image.toDrive({
    image: ndviMedian.toFloat(),
    description: 'Lamu_County_Sentinel2_NDVI_Median',
    folder: EXPORT_FOLDER,
    fileNamePrefix: EXPORT_PREFIX,
    region: aoi,
    scale: EXPORT_SCALE,
    crs: EXPORT_CRS,
    maxPixels: 1e13
  });
  print('[INFO] Export task queued. Open the Tasks tab and click RUN to export GeoTIFF to Google Drive.');
});
