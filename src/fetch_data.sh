#!/usr/bin/env bash
# Download source data into work/dl (not committed). Then run prep_dem_topo.py, extract_nhd.py, trace_lines.py from work/.
set -euo pipefail
mkdir -p work/dl && cd work/dl
S3=https://prd-tnm.s3.amazonaws.com/StagedProducts
curl -sSo dem.tif        "$S3/Elevation/13/TIFF/current/n37w119/USGS_13_n37w119.tif"
curl -sSo topo1988.tif   "$S3/Maps/HistoricalTopo/GeoTIFF/CA/CA_Mineral%20King_292994_1988_24000_geo.tif"
curl -sSo topo_sc.tif    "$S3/Maps/HistoricalTopo/GeoTIFF/CA/CA_Silver%20City_295206_1988_24000_geo.tif"
for h in 18030007 18030001; do
  curl -sSo nhd_$h.zip "$S3/Hydrography/NHD/HU8/Shape/NHD_H_${h}_HU8_Shape.zip"; mkdir -p nhd_$h; unzip -oq nhd_$h.zip -d nhd_$h
done
# Mine records (for reference; values used are copied into src/sites.py)
curl -sSo mrds.xml  "https://mrdata.usgs.gov/services/wfs/mrds?service=WFS&version=1.0.0&request=GetFeature&typeName=mrds&bbox=-118.68,36.40,-118.52,36.50"
curl -sSo usmin.xml "https://mrdata.usgs.gov/services/wfs/usmin?service=WFS&version=1.0.0&request=GetFeature&typeName=points&bbox=-118.68,36.39,-118.52,36.50"

# Bedrock geology: Sisson & Moore (2013), USGS OFR 2013-1096 (file geodatabase)
curl -sSo geo.zip "https://pubs.usgs.gov/of/2013/1096/data/GeologicMapSouthwesternSequoiaNationalParkOFR2013-1096.zip"
unzip -oq geo.zip -d geo
