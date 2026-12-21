"""Clip Sisson & Moore (2013) USGS OFR 2013-1096 geology to the map box (EPSG:32611).
Usage: python3 src/clip_geology.py PATH/TO/GeologicMap...OFR2013-1096.gdb  (writes into $MK_WORK)"""
import os, sys
import geopandas as gpd
from shapely.geometry import box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.environ.get("MK_WORK", os.path.join(ROOT, "work"))
X0, X1, Y0, Y1 = 354300, 361000, 4029200, 4038700
gdb = sys.argv[1]
clip = box(X0, Y0, X1, Y1)
for layer, out in [("Geology_polys", "geo_clip"), ("Geology_lines", "lines_clip"), ("Structure_lines", "struct_clip")]:
    g = gpd.read_file(gdb, layer=layer).to_crs(32611)
    g = gpd.clip(g, clip)
    g.to_file(os.path.join(WORK, out + ".gpkg"), driver="GPKG")
    print(layer, len(g))
