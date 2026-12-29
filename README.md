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
| Prospects (16 markers) | Comanche, Dolly Varden, McGinnis Group, Empire Extension North, White Horse, Young America, Lady Emma, Annie Fox, Lion's Nest, Cherokee, Franklin Fair, Silver King & Silver Queen, Silver Lake & Dry Bone, Lady Alice, White Chief Discovery, Black Wolf | Written descriptions in Tucker (1919) and Franke (1930); White Chief Discovery from the founding claims' order (Di Silvestro 2023) and Black Wolf from the park's 1999 Resources Management Plan. Matched to elevation, landmark, section lines and rock contact. Approximate; the dashed ring widens as the fit gets looser |
| Individual workings (18: 16 shafts, 2 tunnels) | Four at the Empire, three at White Chief, three at the Lady Franklin, eight at the McGinnis Group | Distances and depths in Tucker (1919, pp. 950-954), fitted to lidar elevations and mapped rock contacts. Not surveyed. Three (Empire's north shaft, White Chief's 100 ft shaft, McGinnis's Bessie V. shaft) have a direction or vein but no distance; see `WORKINGS` in `src/sites.py` |
| Works | Empire tramway (straight line from mine to mill, inferred), Empire Mill ruins, mine building, Crabtree Cabin ruins, U.S. Mineral Monuments 1 and 2 | Read off the 1988 topo |
| Towns and camps | Beulah, Harry's Bend (Dog Town), Mineral King (Ford's Camp), Harmonville, New England Tunnel camp | Placed from written histories; approximate |
| Lines | 1879 Mineral King Wagon & Toll Road, 8 mining-era trails | Least-cost traces of the 1988 topo linework (`data/traced_lines.json`) |
| Bedrock geology | Tactite (skarn), marble, calc-silicate hornfels, slate/metasandstone, metavolcanics (Mineral King roof pendant); four plutons (Sierra Nevada batholith); contacts and faults | T. W. Sisson & J. G. Moore (2013), USGS OFR 2013-1096, 1:24,000. About 40 map units grouped into ten classes in `src/render.py` (`GEO_CLASSES`) |
| Context | Mt. Whitney Power Co. dams (early 1900s, not mining), peaks, passes, lakes, streams | Topo, GNIS, NHD, 3DEP |

These are on record but not mapped, because no position fits the description: Crystal,
Franklin Canon Iron, Sequoia Silver-Lead, Monarch, Bearhive, Black Wolf and Kaweah Molybdenum
(all listed on the poster), plus the New England Tunnel & Smelting Co. smelters, Sunny Point camp,
and the MRDS Visalia Land & Investment Co. uranium prospect west of the map.

USGS MRDS points are no longer used: they conflict with the state reports' elevations, by up to
2,000 ft for Annie Fox. The reports conflict with each other too: Franke puts Annie Fox at about
8,000 ft in Sec. 23, where the limestone-slate contact is all above 8,500 ft.

State reports: [Tucker 1919](https://archive.org/stream/reportofstatemin15cali/reportofstatemin15cali_djvu.txt),
[Franke 1930](https://archive.org/stream/chapterofreporto26cali/chapterofreporto26cali_djvu.txt).

## Rebuild

```bash
src/fetch_data.sh                      # downloads into work/dl
cd work && python3 ../src/prep_dem_topo.py && python3 ../src/extract_nhd.py && cd ..
python3 src/clip_geology.py work/dl/geo/GeologicMapSouthwesternSequoiaNationalParkOFR2013-1096.gdb
python3 src/render.py 300 out/mineral_king_mines_24x36_300dpi.png
python3 src/render.py 300 out/mineral_king_mines_24x36.pdf
```

`src/trace_lines.py` re-traces the road and trails from the topo. It writes `work/routed.pkl`,
which was converted to `data/traced_lines.json`. `src/render.py` runs the label QA
(`src/map_qa.py`) on every render: no overlapping text, sizes within poster limits.

Fonts: Cinzel and Cormorant Garamond (SIL Open Font License), bundled in `fonts/`.
