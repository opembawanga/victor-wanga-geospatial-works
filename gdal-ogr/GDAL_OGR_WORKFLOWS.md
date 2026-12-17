# GDAL / OGR Processing Documentation

No standalone `.sh` or `.py` GDAL scripts are fabricated here. Standard GDAL/OGR command-line equivalents used conceptually across the LAPSSET and coastal GIS workflows are documented below for reference (requires GDAL 3.6+):

## Common Commands

```bash
# Reproject vector boundary to equal-area EPSG:6933 for area calculation
ogr2ogr -t_srs EPSG:6933 lamu_county_6933.gpkg lamu_county_raw.gpkg

# Reproject raster to WGS 84 / UTM Zone 37S (EPSG:32737) at 30 m
gdalwarp -t_srs EPSG:32737 -tr 30 30 -r bilinear input_dem.tif dem_32737.tif

# Clip raster to county polygon cutline
gdalwarp -cutline lamu_county_32737.gpkg -crop_to_cutline dem_32737.tif dem_clipped.tif

# Derive slope in degrees
gdaldem slope dem_clipped.tif slope_degrees.tif -compute_edges
```

Always inspect CRS metadata with `gdalinfo` / `ogrinfo` before and after transformations.
