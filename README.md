# Mineral King Mining Map

A 24 × 36 in wall map of the mines, prospects and mining works of the Mineral King
silver rush (1873–1882), Sequoia National Park, Tulare County, California.

![preview](out/preview.jpg)

- `out/mineral_king_mines_24x36.pdf`: print file (vector text and lines, 300 dpi terrain)
- `out/mineral_king_mines_24x36_300dpi.png`: 7200 × 10800 raster
- `out/preview.jpg`: small preview

## What is on it

| Class | Features | Position source |
|---|---|---|
| Mines (adits) | Empire, White Chief, Lady Franklin, Chihuahua | USGS USMIN, digitised from the 1988 Mineral King 7.5′ quad. Good to about ±30 m |
| Prospects | Comanche, Lion's Nest, Annie Fox, White Horse, Young America | USGS MRDS, or Tucker (1919) text for Comanche. Approximate; drawn with a dashed ring |
| Works | Empire tramway (straight line from mine to mill, inferred), Empire Mill ruins, mine building, Crabtree Cabin ruins, U.S. Mineral Monuments 1 and 2 | Read off the 1988 topo |
| Towns and camps | Beulah, Harry's Bend (Dog Town), Mineral King (Ford's Camp), Harmonville, New England Tunnel camp | Placed from written histories; approximate |
| Lines | 1879 Mineral King Wagon & Toll Road, 8 mining-era trails | Least-cost traces of the 1988 topo linework (`data/traced_lines.json`) |
| Bedrock geology | Tactite (skarn), marble, calc-silicate hornfels, slate/metasandstone, metavolcanics, granitic rocks; contacts and faults | T. W. Sisson & J. G. Moore (2013), USGS OFR 2013-1096, 1:24,000. About 40 map units grouped into seven classes in `src/render.py` (`GEO_CLASSES`) |
| Context | Mt. Whitney Power Co. dams (early 1900s, not mining), peaks, passes, lakes, streams | Topo, GNIS, NHD, 3DEP |

These are mentioned in the sources but left off the map because no reliable location was found:
the New England Tunnel & Smelting Co. smelters, the Black Wolf lode, the Silver Lake and
McGuinnis claims, Sunny Point camp, and the MRDS Visalia Land & Investment Co. uranium
prospect, which lies west of the map.

## Rebuild

```bash
src/fetch_data.sh                      # downloads into work/dl
cd work && python3 ../src/prep_dem_topo.py && python3 ../src/extract_nhd.py && cd ..
python3 src/clip_geology.py work/dl/geo/GeologicMapSouthwesternSequoiaNationalParkOFR2013-1096.gdb
python3 src/render.py 300 out/mineral_king_mines_24x36_300dpi.png
```

`src/trace_lines.py` re-traces the road and trails from the topo. It writes `work/routed.pkl`,
which was converted to `data/traced_lines.json`. `src/render.py` runs the label QA
(`src/map_qa.py`) on every render: no overlapping text, sizes within poster limits.

Fonts: Cinzel and Cormorant Garamond (SIL Open Font License), bundled in `fonts/`.
