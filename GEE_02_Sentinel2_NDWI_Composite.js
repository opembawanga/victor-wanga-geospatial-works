/**
 * Script: GEE_02_Sentinel2_NDWI_Composite.js
 * Status: Reconstructed Reference Implementation
 *   (Not a recovered original script; not execution-verified against original report tables.)
 *
 * Purpose:
 *   Generate a 10 m median Sentinel-2 Level-2A McFeeters NDWI composite for Lamu County, Kenya.
 *
 * Environment:
 *   Google Earth Engine Code Editor (JavaScript API): https://code.earthengine.google.com/
 *
 * Official Public Dataset ID:
 *   COPERNICUS/S2_SR_HARMONIZED
 *   Catalog: https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED
 *
 * Required Bands:
 *   B3 (Green, 10 m), B8 (NIR, 10 m), SCL (Scene Classification Layer, 20 m, unscaled)
 *
 * Index Formula & Distinction:
 *   McFeeters (1996) NDWI = (B3 - B8) / (B3 + B8)  [Green vs NIR; open water sensitivity]
 *   Distinct from:
 *     - Xu (2006) MNDWI = (B3 - B11) / (B3 + B11)  [Green vs SWIR; suppresses built-up noise]
 *     - Gao (1996) NDMI = (B8 - B11) / (B8 + B11)  [NIR vs SWIR; vegetation moisture]
 *
 * Documented Date Window:
 *   2026-10-01 to 2026-12-02 (FLAGGED FOR VERIFICATION: confirm exact acquisition year
 *   against original project records before interpreting or reproducing results).
 *
 * Export Settings:
 *   CRS: EPSG:32737 (WGS 84 / UTM Zone 37S), Scale: 10 m, Destination: Google Drive.
 *   After clicking Run, open the Earth Engine Code Editor "Tasks" tab and click RUN.
 *
 * Attribution:
 *   Contains modified Copernicus Sentinel data (ESA); processed in Google Earth Engine.
 *
 * Limitations:
 *   McFeeters NDWI can confuse built-up surfaces, wet soils, or turbid coastal water
 *   with open water. Exact original SCL thresholds were not recovered from the archive.
 */

// --- CONFIGURATION ---
var AOI_MODE = 'asset';
var AOI_ASSET_ID = 'REPLACE_WITH_YOUR_LAMU_COUNTY_ASSET_ID'; // e.g., users/<username>/lamu_county
var FALLBACK_BOUNDS = ee.Geometry.Rectangle([40.0, -2.6, 41.6, -1.6]);

var START_DATE = '2026-10-01'; // Verify year against original project documentation
var END_DATE = '2026-12-02';
var MAX_CLOUDY_PIXEL_PCT = 80;

var EXPORT_CRS = 'EPSG:32737';
var EXPORT_SCALE = 10;
var EXPORT_FOLDER = 'LAPSSET_EIA_EXPORTS';
var EXPORT_PREFIX = 'Lamu_S2_NDWI_Median_10m';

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

function maskAndScaleS2(image) {
  var scl = image.select('SCL');
  var validMask = scl.eq(4).or(scl.eq(5)).or(scl.eq(6));
  // Scale reflectance bands only; never scale SCL
  var scaledBands = image.select(['B3', 'B8']).multiply(0.0001).updateMask(validMask);
  return scaledBands.copyProperties(image, ['system:time_start', 'system:index']);
}

function addMcFeetersNDWI(image) {
  var ndwi = image.normalizedDifference(['B3', 'B8']).rename('NDWI');
  return image.addBands(ndwi);
}

var s2Collection = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi)
  .filterDate(START_DATE, END_DATE)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', MAX_CLOUDY_PIXEL_PCT))
  .map(maskAndScaleS2)
  .map(addMcFeetersNDWI);

var ndwiVis = {
  min: -0.45,
  max: 0.65,
  palette: ['#f7fbff', '#c6dbef', '#6baed6', '#2171b5', '#08306b']
};

Map.centerObject(aoi, 9);

s2Collection.size().evaluate(function(count) {
  print('Filtered Sentinel-2 scene count:', count);
  if (count === 0) {
    print('[ERROR] Zero Sentinel-2 scenes matched your filters. Check AOI, date range, or MAX_CLOUDY_PIXEL_PCT.');
    return;
  }

  var ndwiMedian = s2Collection.select('NDWI').median().clip(aoi);
  Map.addLayer(ndwiMedian, ndwiVis, 'Lamu Median McFeeters NDWI (Reconstructed)');

  Export.image.toDrive({
    image: ndwiMedian.toFloat(),
    description: 'Lamu_County_Sentinel2_NDWI_Median',
    folder: EXPORT_FOLDER,
    fileNamePrefix: EXPORT_PREFIX,
    region: aoi,
    scale: EXPORT_SCALE,
    crs: EXPORT_CRS,
    maxPixels: 1e13
  });
  print('[INFO] Export task queued. Open the Tasks tab and click RUN to export GeoTIFF to Google Drive.');
});
