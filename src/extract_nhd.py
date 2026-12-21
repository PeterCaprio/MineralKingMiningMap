"""Extract NHD flowlines and waterbodies around Mineral King into work/nhd.pkl (UTM 11N). Run from work/."""
import shapefile, numpy as np, pickle
from pyproj import Transformer
T = Transformer.from_crs(4269, 32611, always_xy=True)
def inb(bb): return not (bb[2] < -118.66 or bb[0] > -118.50 or bb[3] < 36.37 or bb[1] > 36.51)
fl, wb = [], []
for h in ['18030007', '18030001']:
    r = shapefile.Reader(f'dl/nhd_{h}/Shape/NHDFlowline.shp'); names = [f[0] for f in r.fields][1:]
    for sr in r.iterShapeRecords():
        if not inb(sr.shape.bbox): continue
        rec = dict(zip(names, sr.record))
        if rec['ftype'] not in (460, 558): continue
        p = np.array(sr.shape.points); X, Y = T.transform(p[:, 0], p[:, 1])
        fl.append(dict(name=rec['gnis_name'], fcode=rec['fcode'], ftype=rec['ftype'], xy=np.c_[X, Y]))
    r = shapefile.Reader(f'dl/nhd_{h}/Shape/NHDWaterbody.shp'); names = [f[0] for f in r.fields][1:]
    for sr in r.iterShapeRecords():
        if not inb(sr.shape.bbox): continue
        rec = dict(zip(names, sr.record)); p = np.array(sr.shape.points); X, Y = T.transform(p[:, 0], p[:, 1])
        parts = list(sr.shape.parts) + [len(p)]
        wb.append(dict(name=rec['gnis_name'], ftype=rec['ftype'], rings=[np.c_[X[a:b], Y[a:b]] for a, b in zip(parts[:-1], parts[1:])]))
pickle.dump(dict(fl=fl, wb=wb), open('nhd.pkl', 'wb'))
