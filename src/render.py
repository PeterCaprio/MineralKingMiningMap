"""Render the Mineral King mining wall map (24 x 36 in poster).

usage: python3 src/render.py [dpi] [out.png]
Needs work/dem_utm.npy, work/extent.npy, work/nhd.pkl (see src/prep_data.py).
"""
import sys, os, pickle, textwrap, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from matplotlib.patches import PathPatch, Polygon, Circle, Rectangle
from matplotlib.path import Path
from matplotlib.transforms import Affine2D
import matplotlib.patheffects as pe
from matplotlib.colors import LightSource
from scipy.ndimage import gaussian_filter, map_coordinates
from pyproj import Transformer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sites as S
QA_DIR = os.environ.get("MAP_QA_DIR")  # optional override; a copy of map_qa.py ships in src/
if QA_DIR:
    sys.path.insert(0, QA_DIR)
import map_qa

DPI = int(sys.argv[1]) if len(sys.argv) > 1 else 100
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "out", f"mineral_king_mines_{DPI}dpi.png")
WORK = os.environ.get("MK_WORK", os.path.join(ROOT, "work"))

# ------------------------------------------------------------------ fonts & colours
F = os.path.join(ROOT, "fonts")
def font(name): return FontProperties(fname=os.path.join(F, name))
CG = {w: font(f"cormorant-garamond-latin-{w}-normal.ttf") for w in (400, 500, 600, 700)}
CGI = {w: font(f"cormorant-garamond-latin-{w}-italic.ttf") for w in (400, 500, 600, 700)}
CZ = {w: font(f"cinzel-latin-{w}-normal.ttf") for w in (400, 500, 600, 700)}

PAPER = "#f3ecdf"
INK = "#2f251c"
SEPIA = "#5b4a3a"
GREY = "#7a6e62"
WATER = "#a9c3cc"
WATER_LINE = "#5f8796"
WATER_TEXT = "#3f6673"
RUST = "#a63a1a"          # subject accent: mines
RUST_D = "#7d2a12"
POWER = "#6f8a93"

# ------------------------------------------------------------------ extent / layout
X0, X1, Y0, Y1 = 354300, 361000, 4029200, 4038700
W_IN, H_IN = 24, 36
MAP_W = 17.7
MAP_H = MAP_W * (Y1 - Y0) / (X1 - X0)
MAP_L = (W_IN - MAP_W) / 2
MAP_B = 7.70
SCALE = (X1 - X0) / (MAP_W * 0.0254)          # map scale denominator
PT_PER_M = MAP_W * 72 / (X1 - X0)            # points per metre on the map
RING_M = 150                                  # ring radius in the key (m); each site sets its own

T84 = Transformer.from_crs(4326, 32611, always_xy=True)
TINV = Transformer.from_crs(32611, 4326, always_xy=True)
def utm(lon, lat): return T84.transform(lon, lat)

def halo(w=2.0, a=0.8, c=PAPER):
    return [pe.withStroke(linewidth=w, foreground=c, alpha=a)]

# ------------------------------------------------------------------ data
dem_full = np.load(os.path.join(WORK, "dem_utm.npy"))[0]
ex = np.load(os.path.join(WORK, "extent.npy"))
RES = 5.0
c0 = int((X0 - ex[0]) / RES); c1 = int((X1 - ex[0]) / RES)
r0 = int((ex[3] - Y1) / RES); r1 = int((ex[3] - Y0) / RES)
dem = dem_full[r0:r1, c0:c1].astype(float)
def elev_at(x, y):
    c = (x - ex[0]) / RES; r = (ex[3] - y) / RES
    return float(map_coordinates(dem_full, [[r], [c]], order=1)[0])
FT = 3.28084
nhd = pickle.load(open(os.path.join(WORK, "nhd.pkl"), "rb"))

# mine coordinates
for m in S.MINES:
    if m.get("lonlat"):
        m["xy"] = utm(*m["lonlat"])

# ------------------------------------------------------------------ figure
fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI, facecolor=PAPER)
ax = fig.add_axes([MAP_L / W_IN, MAP_B / H_IN, MAP_W / W_IN, MAP_H / H_IN])
ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_aspect("equal"); ax.set_axis_off()
ax.add_patch(Rectangle((X0, Y0), X1 - X0, Y1 - Y0, fc=PAPER, ec="none", zorder=0))
ren = fig.canvas.get_renderer()
PX = DPI / 72.0           # pixels per point
# layout is computed in pixels at DPI; this keeps those shapes in place when the PDF backend switches to 72 dpi
PX_TR = Affine2D().scale(1 / DPI) + fig.dpi_scale_trans

# ------------------------------------------------------------------ terrain
def hillshade_multi(z, res):
    ls_out = np.zeros_like(z)
    wts = {315: 0.45, 270: 0.2, 0: 0.2, 225: 0.15}
    for az, w in wts.items():
        ls = LightSource(azdeg=az, altdeg=42)
        ls_out += w * ls.hillshade(z, vert_exag=1.4, dx=res, dy=res)
    return ls_out
zs = gaussian_filter(dem, 1.0)
hs = hillshade_multi(zs, RES)
# hypsometric tint, feet: forest valley -> stone -> pale summits (muted)
stops = [(7000, (0.80, 0.80, 0.70)), (8200, (0.85, 0.83, 0.73)), (9400, (0.90, 0.86, 0.78)),
         (10600, (0.93, 0.90, 0.84)), (11600, (0.96, 0.94, 0.90)), (12500, (0.985, 0.975, 0.955))]
zf = zs * FT
tint = np.zeros(zs.shape + (3,))
ev = np.array([s[0] for s in stops]); cols = np.array([s[1] for s in stops])
for k in range(3): tint[..., k] = np.interp(zf, ev, cols[:, k])
paper = np.array(matplotlib.colors.to_rgb(PAPER))

# ---- bedrock geology (Sisson & Moore 2013, USGS OFR 2013-1096), grouped into classes
import geopandas as gpd
from rasterio.features import rasterize
from rasterio.transform import from_origin
GEO_CLASSES = [  # (key, legend label, sub-label, colour, unit symbols)
    ("tc", "Tactite (skarn)", None, "#b8662e", ["tc"]),
    ("m", "Marble", "Thin bands shown as lines", "#a9b3d6", ["m"]),
    ("cs", "Calc-silicate hornfels & schist", "Baked limy siltstone and sandstone", "#b9c99a", ["cs", "qbcs", "ccgl"]),
    ("sed", "Slate, hornfels & metasandstone", "Metamorphosed mud, silt and sand", "#c4b097", ["slp", "slhf", "ss", "vss", "q", "qb"]),
    ("vol", "Metavolcanic rocks", "Rhyolite, dacite & andesite tuffs and flows, Triassic–Cretaceous",
     "#d2a39b", ["Kmrt", "K?vbr", "Kma", "K?smr", "Jmdt", "Trma", "mrd", "ma", "Kf", "KJmt"]),
    ("kcc", "Granodiorite of Castle Creek", "West side of the valley, 98 million years", "#e9d6ba", ["Kcc", "Kap"]),
    ("kcp", "Granite of Coyote Pass", "Sawtooth Peak and the eastern crest, 99–100 million years", "#d3d9de", ["Kcp", "Kmcp"]),
    ("kem", "Quartz diorite of Empire Mountain", "With the Spring Lake granodiorite and gabbro, about 106 million years",
     "#b3b0ab", ["Kem", "Ksl", "Kgb"]),
    ("kwc", "Granodiorite of White Chief Mine", "Oldest here, 135 million years", "#cdbccb", ["Kwc", "Kpy"]),
    ("q", "Glacial deposits, talus & alluvium", "Left unshaded", None, ["Qw", "Qti", "Qrpm", "Qt", "Qal", "Qr", "Qtf", "lake"]),
]
geo = gpd.read_file(os.path.join(WORK, "geo_clip.gpkg"))
gtr = from_origin(X0, Y1, RES, RES)
gid_of = {u: i + 1 for i, c in enumerate(GEO_CLASSES) for u in c[4]}
geo["cls"] = geo["Label"].map(gid_of).fillna(0).astype(int)
gras = rasterize(((g, c) for g, c in zip(geo.geometry, geo["cls"]) if c), out_shape=zs.shape, transform=gtr, fill=0, dtype="uint8")
GEO_ALPHA = 0.62
for i, c in enumerate(GEO_CLASSES):
    if c[3] is None: continue
    m = gras == i + 1
    a = 0.85 if c[0] == "tc" else GEO_ALPHA
    tint[m] = (1 - a) * tint[m] + a * np.array(matplotlib.colors.to_rgb(c[3]))
shade = 0.52 + 0.48 * hs
rgb = tint * shade[..., None]
rgb = 0.22 * paper + 0.78 * rgb
rgb = np.clip(rgb, 0, 1)
ax.imshow(rgb, extent=[X0, X1, Y0, Y1], origin="upper", zorder=1, interpolation="bilinear")

# geologic linework: contacts, faults, thin marble bands
glines = gpd.read_file(os.path.join(WORK, "lines_clip.gpkg"))
def draw_lines(gdf, **kw):
    for geom in gdf.geometry:
        for ln in getattr(geom, "geoms", [geom]):
            xy = np.asarray(ln.coords); ax.plot(xy[:, 0], xy[:, 1], **kw)
draw_lines(glines[glines.GeologicLineType.str.startswith("contact")], color=SEPIA, lw=0.35, alpha=0.45, zorder=2)
draw_lines(glines[glines.GeologicLineType.str.startswith("fault")], color=INK, lw=0.8, alpha=0.7, ls=(0, (5, 2)), zorder=2)
draw_lines(glines[glines.GeologicLineType == "thin marble"], color="#6f7bb0", lw=1.0, alpha=0.9, zorder=2)

# contours (feet)
xs = np.linspace(X0 + RES / 2, X1 - RES / 2, zs.shape[1])
ys = np.linspace(Y1 - RES / 2, Y0 + RES / 2, zs.shape[0])
zc = gaussian_filter(dem, 2.0) * FT
ax.contour(xs, ys, zc, levels=np.arange(7000, 13000, 200), colors=SEPIA, linewidths=0.25, alpha=0.22, zorder=2)
ax.contour(xs, ys, zc, levels=np.arange(7000, 13000, 1000), colors=SEPIA, linewidths=0.55, alpha=0.35, zorder=2)

# ------------------------------------------------------------------ water
nhd["wb"] = [w for w in nhd["wb"] if w["ftype"] in (390, 436)]   # lakes/ponds, reservoirs (drop marsh)
for w in nhd["wb"]:
    for ring in w["rings"]:
        if len(ring) < 3: continue
        ax.add_patch(Polygon(ring, closed=True, fc=WATER, ec=WATER_LINE, lw=0.5, zorder=3))
streams = {}
for f in nhd["fl"]:
    xy = f["xy"]
    if xy[:, 0].max() < X0 - 500 or xy[:, 0].min() > X1 + 500 or xy[:, 1].max() < Y0 - 500 or xy[:, 1].min() > Y1 + 500:
        continue
    main = f["name"] == "East Fork Kaweah River"
    lw = 1.3 if main else (0.75 if f["name"] else 0.45)
    ls = (0, (2, 1.2)) if f["fcode"] == 46003 else "-"
    ax.plot(xy[:, 0], xy[:, 1], color=WATER_LINE, lw=lw, ls=ls, alpha=0.9, zorder=3, solid_capstyle="round")
    if f["name"]: streams.setdefault(f["name"], []).append(xy)

def chain(segs):
    """Join NHD segments of one stream into the longest connected polyline."""
    segs = [np.asarray(x) for x in segs]
    i0 = max(range(len(segs)), key=lambda i: len(segs[i])); line = segs.pop(i0)
    changed = True
    while changed and segs:
        changed = False
        for i, sg in enumerate(segs):
            if np.hypot(*(sg[0] - line[-1])) < 5: line = np.vstack([line, sg[1:]])
            elif np.hypot(*(sg[-1] - line[0])) < 5: line = np.vstack([sg[:-1], line])
            elif np.hypot(*(sg[-1] - line[-1])) < 5: line = np.vstack([line, sg[::-1][1:]])
            elif np.hypot(*(sg[0] - line[0])) < 5: line = np.vstack([sg[::-1][:-1], line])
            else: continue
            segs.pop(i); changed = True; break
    # clip to the map extent (keep the longest inside run)
    ins = (line[:, 0] > X0) & (line[:, 0] < X1) & (line[:, 1] > Y0) & (line[:, 1] < Y1)
    best, cur = (0, 0), None
    for j, v in enumerate(ins):
        if v and cur is None: cur = j
        if (not v or j == len(ins) - 1) and cur is not None:
            end = j + 1 if v else j
            if end - cur > best[1] - best[0]: best = (cur, end)
            cur = None
    return line[best[0]:best[1]]

# ------------------------------------------------------------------ lines: road, trails, tram
import json
TRACED = json.load(open(os.path.join(ROOT, "data", "traced_lines.json")))["lines"]
road = np.array(TRACED["ROAD"])
ax.plot(road[:, 0], road[:, 1], color=INK, lw=3.0, zorder=5, solid_capstyle="round", solid_joinstyle="round")
ax.plot(road[:, 0], road[:, 1], color="#efe3cc", lw=1.6, zorder=5, solid_capstyle="round", solid_joinstyle="round")
for name in S.TRAILS:
    p = np.array(TRACED[name])
    ax.plot(p[:, 0], p[:, 1], color=INK, lw=0.9, ls=(0, (4, 2.2)), alpha=0.85, zorder=5)

mine_xy = {m["name"]: m["xy"] for m in S.MINES}
EMP = np.array(mine_xy["Empire Mine"]); MILL = np.array(S.EMPIRE_MILL)
ax.plot([MILL[0], EMP[0]], [MILL[1], EMP[1]], color=RUST_D, lw=1.4, zorder=6)
v = EMP - MILL; L = np.hypot(*v); u = v / L; nrm = np.array([-u[1], u[0]])
for s in np.arange(60, L - 30, 75):
    c = MILL + u * s; a = c + nrm * 22; b = c - nrm * 22
    ax.plot([a[0], b[0]], [a[1], b[1]], color=RUST_D, lw=1.0, zorder=6)
TRAM_FT = L * FT

# ------------------------------------------------------------------ symbols
placed = []   # display-space boxes (x0,y0,x1,y1)
def reserve_pt(x, y, r_pt):
    px, py = ax.transData.transform((x, y)); r = r_pt * PX
    placed.append((px - r, py - r, px + r, py + r))

def hammers_path():
    """Crossed pick and hammer, unit size (approx -1..1)."""
    v = [(-0.8, -0.8), (0.75, 0.75), (0.8, -0.8), (-0.75, 0.75),
         (0.45, 1.0), (1.0, 0.45),             # hammer head on the NE end
         (-1.05, 0.55), (-0.85, 0.85), (-0.55, 1.05)]   # pick head on the NW end (curved)
    codes = [Path.MOVETO, Path.LINETO, Path.MOVETO, Path.LINETO,
             Path.MOVETO, Path.LINETO,
             Path.MOVETO, Path.CURVE3, Path.CURVE3]
    return Path(v, codes)
HAM = hammers_path()

def draw_mine(x, y, q, size_pt, ring=RING_M):
    fac = size_pt * PX / 2  # half-size in px
    tr = Affine2D().scale(fac).translate(*ax.transData.transform((x, y)))
    lw = 2.4 if q == "topo" else 1.6
    col = RUST if q == "topo" else RUST
    ax.add_patch(PathPatch(HAM, transform=tr + PX_TR, fc="none", ec=PAPER, lw=lw + 2.2, capstyle="round", zorder=8, alpha=0.9))
    ax.add_patch(PathPatch(HAM, transform=tr + PX_TR, fc="none", ec=col, lw=lw, capstyle="round", zorder=9))
    if q != "topo":   # positional-uncertainty ring
        ax.add_patch(Circle((x, y), ring, fc="none", ec=RUST, lw=0.8, ls=(0, (2, 2)), alpha=0.85, zorder=7))
    reserve_pt(x, y, size_pt * 0.62)

for m in S.MINES:
    draw_mine(*m["xy"], m["q"], 15 if m["tier"] == 1 else 11, m.get("ring", RING_M))

# individual workings: small so the mine symbol still leads; shaft = square, tunnel = forked adit mark
ADIT = Path([(0, -1), (0, 0.1), (0, 0.1), (-0.75, 1), (0, 0.1), (0.75, 1)],
            [Path.MOVETO, Path.LINETO, Path.MOVETO, Path.LINETO, Path.MOVETO, Path.LINETO])
def draw_working(axis, kind, x, y):
    if kind == "shaft":
        axis.plot([x], [y], marker="s", ms=3.7, mfc=RUST_D, mec=PAPER, mew=0.5, zorder=8.5)
    else:
        tr = Affine2D().scale(2.5 * PX).translate(*axis.transData.transform((x, y))) + PX_TR
        for c, w in ((PAPER, 2.6), (RUST_D, 1.3)):
            axis.add_patch(PathPatch(ADIT, transform=tr, fc="none", ec=c, lw=w, capstyle="round", zorder=8.5))
for group in S.WORKINGS.values():
    for kind, x, y, _ in group:
        draw_working(ax, kind, x, y); reserve_pt(x, y, 2.6)

def square(x, y, s_pt, fc, ec, z=8, lw=0.8):
    ax.plot([x], [y], marker="s", ms=s_pt, mfc=fc, mec=ec, mew=lw, zorder=z)
    reserve_pt(x, y, s_pt * 0.6)
square(*S.EMPIRE_MILL, 8, INK, PAPER)
square(*S.EMPIRE_MINE_STRUCT, 4.5, INK, PAPER)
square(*S.CRABTREE_CABIN, 6.5, PAPER, INK, lw=1.1)
for k, (x, y) in S.USMM.items():
    ax.plot([x], [y], marker="^", ms=6, mfc=INK, mec=PAPER, mew=0.6, zorder=8); reserve_pt(x, y, 4)
for k, (x, y) in S.DAMS.items():
    ax.plot([x], [y], marker="D", ms=4.2, mfc=POWER, mec=PAPER, mew=0.6, zorder=8); reserve_pt(x, y, 3)
for c in S.CAMPS:
    x, y = c["xy"]
    ax.add_patch(Circle((x, y), 70, fc=INK, ec="none", alpha=0.10, zorder=6))
    ax.plot([x], [y], marker="o", ms=5.2, mfc=PAPER, mec=INK, mew=1.0, zorder=8)
    ax.plot([x], [y], marker="o", ms=1.6, mfc=INK, mec=INK, zorder=8)
    reserve_pt(x, y, 3.5)

# peaks & passes (GNIS); elevation from the 3DEP DEM, rounded
PEAKS = [("Empire Mountain", -118.57721, 36.46728), ("Mineral Peak", -118.56513, 36.44672),
         ("Sawtooth Peak", -118.55550, 36.45516), ("Vandever Mountain", -118.58124, 36.39836),
         ("White Chief Peak", -118.59773, 36.40532), ("Hengst Peak", -118.62173, 36.41042),
         ("Tulare Peak", -118.56344, 36.41202), ("Rainbow Mountain", -118.55015, 36.42378),
         ("Miners Nose", -118.60536, 36.44292), ("Mount Eisen", -118.56851, 36.49828)]
PASSES = [("Timber Gap", -118.59926, 36.46827), ("Sawtooth Pass", -118.56171, 36.45931),
          ("Glacier Pass", -118.56806, 36.46443), ("Farewell Gap", -118.57148, 36.39939),
          ("Franklin Pass", -118.54662, 36.41199)]
def snap_peak(x, y, r=60):
    best = (elev_at(x, y), x, y)
    for dx in range(-r, r + 1, 10):
        for dy in range(-r, r + 1, 10):
            e = elev_at(x + dx, y + dy)
            if e > best[0]: best = (e, x + dx, y + dy)
    return best
peak_pts = []
for n, lo, la in PEAKS:
    x, y = utm(lo, la)
    if not (X0 < x < X1 and Y0 < y < Y1): continue
    e, x, y = snap_peak(x, y)
    peak_pts.append((n, x, y, e * FT))
    ax.plot([x], [y], marker="^", ms=4.0, mfc=SEPIA, mec="none", alpha=0.85, zorder=7); reserve_pt(x, y, 2.6)
pass_pts = []
for n, lo, la in PASSES:
    x, y = utm(lo, la)
    if not (X0 < x < X1 and Y0 < y < Y1): continue
    pass_pts.append((n, x, y, elev_at(x, y) * FT))
    ax.text(x, y, ")(", fontproperties=CG[600], fontsize=7, color=SEPIA, ha="center", va="center",
            zorder=7, gid="qa-skip")
    reserve_pt(x, y, 3)

# ------------------------------------------------------------------ label placement
def box_of(t):
    b = t.get_window_extent(ren)
    pad = 1.2 * PX
    return (b.x0 - pad, b.y0 - pad, b.x1 + pad, b.y1 + pad)
def hits(b):
    for p in placed:
        if b[0] < p[2] and b[2] > p[0] and b[1] < p[3] and b[3] > p[1]: return True
    return False
AXB = ax.get_window_extent(ren)
def inside(b, m=4):
    return b[0] > AXB.x0 + m * PX and b[2] < AXB.x1 - m * PX and b[1] > AXB.y0 + m * PX and b[3] < AXB.y1 - m * PX

CANDS = [(1, 0, "left", "center"), (-1, 0, "right", "center"), (0, 1, "center", "bottom"), (0, -1, "center", "top"),
         (0.75, 0.75, "left", "bottom"), (-0.75, 0.75, "right", "bottom"), (0.75, -0.75, "left", "top"),
         (-0.75, -0.75, "right", "top")]
unlabelled = []
def place(x, y, text, fp, size, color, r_pt, hal=True, z=11, gid=None, prefer=None, far=(1, 1.9, 2.8),
          lines=None, ls=1.08):
    cands = CANDS if prefer is None else [CANDS[i] for i in prefer] + [c for i, c in enumerate(CANDS) if i not in prefer]
    for mul in far:
        for dx, dy, ha, va in cands:
            off = (r_pt * mul + 1.5)
            t = ax.annotate(text, (x, y), xytext=(dx * off, dy * off), textcoords="offset points",
                            ha=ha, va=va, fontproperties=fp, fontsize=size, color=color, zorder=z,
                            linespacing=ls, path_effects=halo() if hal else None, gid=gid,
                            annotation_clip=False)
            b = box_of(t)
            if inside(b) and not hits(b):
                placed.append(b); return t
            t.remove()
    unlabelled.append(text); return None

# 0) scale bar + north arrow cartouche (lower-left of map face), reserved before labels
def map_scalebar():
    px0, py0 = X0 + 180, Y0 + 150
    ax.add_patch(Rectangle((px0 - 80, py0 - 60), 1680, 520, fc=PAPER, ec=INK, lw=0.5, alpha=0.85, zorder=12))
    for i in range(4):
        ax.add_patch(Rectangle((px0 + i * 250, py0 + 230), 250, 32, fc=INK if i % 2 == 0 else PAPER, ec=INK, lw=0.5, zorder=13))
        ax.text(px0 + i * 250, py0 + 290, f"{i * 0.25:g}", fontproperties=CG[500], fontsize=7.5, color=INK, ha="center", va="bottom", zorder=13)
    ax.text(px0 + 1000, py0 + 290, "1 km", fontproperties=CG[500], fontsize=7.5, color=INK, ha="center", va="bottom", zorder=13)
    mi = 1609.344 / 4
    for i in range(3):
        ax.add_patch(Rectangle((px0 + i * mi, py0 + 60), mi, 32, fc=INK if i % 2 == 0 else PAPER, ec=INK, lw=0.5, zorder=13))
        ax.text(px0 + i * mi, py0 + 40, f"{i * 0.25:g}", fontproperties=CG[500], fontsize=7.5, color=INK, ha="center", va="top", zorder=13)
    ax.text(px0 + 3 * mi, py0 + 40, "¾ mi", fontproperties=CG[500], fontsize=7.5, color=INK, ha="center", va="top", zorder=13)
    nx, ny = px0 + 1450, py0 + 40
    ax.add_patch(Polygon([[nx, ny + 300], [nx - 55, ny], [nx, ny + 70], [nx + 55, ny]], closed=True, fc=INK, ec=INK, lw=0.5, zorder=13))
    ax.text(nx, ny + 320, "N", fontproperties=CZ[600], fontsize=10, color=INK, ha="center", va="bottom", zorder=13)
    a = ax.transData.transform((px0 - 80, py0 - 90)); b = ax.transData.transform((px0 + 1620, py0 + 470))
    placed.append((a[0], a[1], b[0], b[1]))
map_scalebar()

def map_geo_legend():
    MI = (X1 - X0) / MAP_W            # metres per inch
    bx0, by1 = X0 + 0.18 * MI, Y1 - 0.18 * MI
    by = {c[0]: c for c in GEO_CLASSES}
    groups = [("MINERAL KING ROOF PENDANT", [by[k] for k in ("tc", "m", "cs", "sed", "vol")]),
              ("SIERRA NEVADA BATHOLITH", [by[k] for k in ("kcc", "kcp", "kem", "kwc")]),
              ("SURFACE & STRUCTURE", [by["q"], ("flt", "Fault", None, None, None)])]
    HEAD, ROW, BARE, GAP = 0.27, 0.40, 0.33, 0.10          # inches
    W_ = 3.95 * MI
    H_ = (0.42 + sum(HEAD + GAP + sum(ROW if r[2] else BARE for r in rs) for _, rs in groups)) * MI
    ax.add_patch(Rectangle((bx0, by1 - H_), W_, H_, fc=PAPER, ec=INK, lw=0.5, alpha=0.9, zorder=12))
    ax.text(bx0 + 0.16 * MI, by1 - 0.14 * MI, "BEDROCK GEOLOGY", fontproperties=CZ[700], fontsize=10, color=INK,
            ha="left", va="top", zorder=13)
    y = by1 - 0.44 * MI
    items = []
    for head, rs in groups:
        items += [("head", head, None, None, None)] + rs + [("gap", None, None, None, None)]
    for key, lab, sub, col, _ in items:
        sx0 = bx0 + 0.16 * MI
        if key == "gap":
            y -= GAP * MI
            continue
        if key == "head":
            ax.text(sx0, y, lab, fontproperties=CG[700], fontsize=8.6, color=SEPIA, ha="left", va="top", zorder=13)
            ax.plot([sx0, bx0 + W_ - 0.16 * MI], [y - 0.17 * MI] * 2, color=SEPIA, lw=0.4, zorder=13)
            y -= HEAD * MI
            continue
        if key == "flt":
            ax.plot([sx0, sx0 + 0.42 * MI], [y - 0.1 * MI] * 2, color=INK, lw=0.8, ls=(0, (5, 2)), zorder=13)
        else:
            fc = col if col else PAPER
            ax.add_patch(Rectangle((sx0, y - 0.22 * MI), 0.42 * MI, 0.24 * MI, fc=fc, ec=SEPIA, lw=0.5,
                                   alpha=0.85 if col else 1, zorder=13))
            if key == "m":
                ax.plot([sx0 + 0.05 * MI, sx0 + 0.37 * MI], [y - 0.1 * MI] * 2, color="#6f7bb0", lw=1.0, zorder=14)
        ax.text(sx0 + 0.55 * MI, y + 0.02 * MI, lab, fontproperties=CG[700] if key == "tc" else CG[600], fontsize=9,
                color=RUST_D if key == "tc" else INK, ha="left", va="top", zorder=13)
        if sub:
            ax.text(sx0 + 0.55 * MI, y - 0.155 * MI, sub, fontproperties=CGI[500], fontsize=7.6, color=SEPIA,
                    ha="left", va="top", zorder=13)
        y -= (ROW if sub else BARE) * MI
    a = ax.transData.transform((bx0, by1 - H_)); b = ax.transData.transform((bx0 + W_, by1))
    placed.append((a[0], a[1], b[0], b[1]))
map_geo_legend()

# 1) subject: mines (tier 1 first)
for m in sorted(S.MINES, key=lambda m: m["tier"]):
    x, y = m["xy"]
    if m["tier"] == 1:
        place(x, y, m["name"], CG[700], 13, RUST_D, 9)
    else:
        place(x, y, m["name"], CGI[600], 10.5, RUST_D, 7)
# 2) mining works
place(*S.EMPIRE_MILL, "Empire Mill\n(ruins, 1879)", CG[600], 9.5, INK, 5, prefer=[1, 5, 7])
mid = (MILL + EMP) / 2
ang = math.degrees(math.atan2(*(ax.transData.transform(EMP) - ax.transData.transform(MILL))[::-1]))
tt = ax.annotate("E M P I R E   T R A M W A Y", mid, xytext=(-8 * math.sin(math.radians(ang)) * 1, 8 * math.cos(math.radians(ang))),
                 textcoords="offset points", rotation=ang, rotation_mode="anchor", ha="center", va="bottom",
                 fontproperties=CG[600], fontsize=7.2, color=RUST_D, zorder=11, path_effects=halo(1.8), annotation_clip=False)
placed.append(box_of(tt))
place(*S.CRABTREE_CABIN, "Crabtree Cabin\n(ruins)", CG[600], 9, INK, 4.5, prefer=[0, 4, 6])
for k, (x, y) in S.USMM.items():
    place(x, y, f"U.S. Mineral\nMonument {k[-1]}", CGI[500], 7.2, INK, 4, prefer=[0, 1])
# 3) camps
for c in S.CAMPS:
    place(*c["xy"], c["name"], CGI[700], 10, INK, 4.5)
# 4) dams
for k, (x, y) in S.DAMS.items():
    place(x, y, "dam", CGI[500], 6.6, POWER, 3, prefer=[1, 3, 0, 2])

# 5) streams: text on path
DEBUG_PL = False
def path_label(line, text, size, fp, color, frac_try=np.linspace(0.08, 0.92, 43), track_pt=0.8, maxturn=55):
    pts = ax.transData.transform(line)
    # resample evenly (2 px) and smooth so glyphs follow the valley, not every meander
    from scipy.ndimage import gaussian_filter1d
    sg = np.hypot(*np.diff(pts, axis=0).T); cm = np.r_[0, np.cumsum(sg)]
    ss_ = np.arange(0, cm[-1], 2.0)
    pts = np.c_[np.interp(ss_, cm, pts[:, 0]), np.interp(ss_, cm, pts[:, 1])]
    sig = size * PX * 1.2 / 2.0
    pts = np.c_[gaussian_filter1d(pts[:, 0], sig, mode="nearest"), gaussian_filter1d(pts[:, 1], sig, mode="nearest")]
    seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.r_[0, np.cumsum(seg)]
    glyphs = []
    for ch in text:
        tp = TextPath((0, 0), ch, size=size, prop=fp) if ch.strip() else None
        adv = (tp.get_extents().width if tp is not None else size * 0.28)
        glyphs.append((ch, tp, adv * PX + track_pt * PX))
    total = sum(g[2] for g in glyphs)
    if total * 1.15 > cum[-1]:
        if DEBUG_PL: print('too short', text, total, cum[-1])
        return False
    cands = []
    for fr in frac_try:
        s0 = fr * cum[-1] - total / 2
        if s0 < 0 or s0 + total > cum[-1]: continue
        ss = np.linspace(s0, s0 + total, 12)
        P = np.c_[np.interp(ss, cum, pts[:, 0]), np.interp(ss, cum, pts[:, 1])]
        d = np.diff(P, axis=0); a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        turn = np.abs(np.diff(a)).max() if len(a) > 1 else 0
        if np.degrees(np.ptp(a)) > maxturn: continue
        cands.append((turn + abs(fr - 0.5) * 0.3, s0))
    if not cands:
        if DEBUG_PL: print('too curvy', text)
        return False
    for _, s0 in sorted(cands):
        res = build_glyphs(pts, cum, s0, total, glyphs, size)
        if res is None: continue
        patches, boxes = res
        for pth in patches:
            ax.add_artist(PathPatch(pth, transform=PX_TR, fc="none", ec=PAPER, lw=1.8, alpha=0.75, zorder=10))
            pp = PathPatch(pth, transform=PX_TR, fc=color, ec="none", zorder=10)
            ax.add_artist(pp); map_qa.add_path_label(pp, text, size)
        placed.extend(boxes)
        return True
    if DEBUG_PL: print('collide', text)
    return False

def build_glyphs(pts, cum, s0, total, glyphs, size):
    # orientation: read left to right
    a_mid = np.arctan2(*(np.interp([s0 + total], cum, pts[:, 1]) - np.interp([s0], cum, pts[:, 1])),
                       *(np.interp([s0 + total], cum, pts[:, 0]) - np.interp([s0], cum, pts[:, 0])))
    pts_use, cum_use = pts, cum
    if np.cos(a_mid) < 0:
        pts_use = pts[::-1]; cum_use = np.r_[0, np.cumsum(np.hypot(*np.diff(pts_use, axis=0).T))]
        s0 = cum_use[-1] - (s0 + total)
    patches, boxes = [], []
    s = s0
    offset = size * 0.35 * PX     # sit slightly to the side of the line
    for ch, tp, adv in glyphs:
        sc = s + adv / 2
        x = np.interp(sc, cum_use, pts_use[:, 0]); y = np.interp(sc, cum_use, pts_use[:, 1])
        x2 = np.interp(sc + 2, cum_use, pts_use[:, 0]); y2 = np.interp(sc + 2, cum_use, pts_use[:, 1])
        x1_ = np.interp(sc - 2, cum_use, pts_use[:, 0]); y1_ = np.interp(sc - 2, cum_use, pts_use[:, 1])
        th = math.atan2(y2 - y1_, x2 - x1_)
        nx, ny = -math.sin(th), math.cos(th)
        if ch.strip():
            ext = tp.get_extents()
            tr = (Affine2D().translate(-ext.x0 - ext.width / 2, 0).scale(PX).rotate(th)
                  .translate(x + nx * offset, y + ny * offset))
            pth = tr.transform_path(tp)
            bb = pth.get_extents()
            boxes.append((bb.x0 - PX, bb.y0 - PX, bb.x1 + PX, bb.y1 + PX))
            patches.append(pth)
        s += adv
    if any(hits(b) or not inside(b) for b in boxes): return None
    return patches, boxes



STREAM_LABELS = [("East Fork Kaweah River", "East Fork Kaweah River", 9.5), ("Monarch Creek", "Monarch Creek", 8),
                 ("Crystal Creek", "Crystal Creek", 8), ("Franklin Creek", "Franklin Creek", 8),
                 ("Eagle Creek", "Eagle Creek", 8), ("Mosquito Creek", "Mosquito Creek", 8),
                 ("Timber Gap Creek", "Timber Gap Creek", 8), ("Mineral Creek", "Mineral Creek", 7.6)]

# 6) peaks, passes
def place_peaks():
    for n, x, y, e in sorted(peak_pts, key=lambda p: -p[3]):
        place(x, y, f"{n}\n{int(round(e, -1)):,} ft", CG[600], 8.6, SEPIA, 3, prefer=[2, 0, 1, 3])
    for n, x, y, e in pass_pts:
        place(x, y, n, CGI[600], 8, SEPIA, 4, prefer=[0, 1, 2, 3])
# 7) lakes
def place_lakes():
    by = {}
    for w in nhd["wb"]:
        if not w["name"]: continue
        for ring in w["rings"]:
            by.setdefault(w["name"], []).append(ring)
    for n, rings in by.items():
        allp = np.vstack(rings); c = allp.mean(0)
        if not (X0 + 100 < c[0] < X1 - 100 and Y0 + 100 < c[1] < Y1 - 100): continue
        r_m = max(np.ptp(allp[:, 0]), np.ptp(allp[:, 1])) / 2
        place(c[0], c[1], n, CGI[600], 8.6, WATER_TEXT, max(3, r_m * PT_PER_M * 0.8), prefer=[0, 1, 2, 3])

place_peaks()
for key, txt, sz in STREAM_LABELS:
    if key in streams:
        ln = chain(streams[key]); ok = False
        for mt, s_ in ((50, sz), (65, sz), (65, sz * 0.9)):
            ok = path_label(ln, txt, s_, CGI[600], WATER_TEXT, maxturn=mt)
            if ok: break
        if not ok: unlabelled.append(txt)
place_lakes()

# 8) area names (last, light)
AREAS = [("CHIHUAHUA BOWL", 358550, 4034330, -12), ("WHITE CHIEF BOWL", 356850, 4030150, 0),
         ("FAREWELL CANYON", 358260, 4031000, -70), 
         ("MINERS RIDGE", 355650, 4031300, 75), ("GREAT WESTERN DIVIDE", 360650, 4033200, 80)]
for n, x, y, rot in AREAS:
    ok = False
    for dx, dy in [(0, 0), (120, 0), (-120, 0), (0, 120), (0, -120), (200, 150), (-200, -150)]:
        t = ax.text(x + dx, y + dy, " ".join(n), fontproperties=CZ[400], fontsize=10.5, color=INK, alpha=0.55,
                    rotation=rot, ha="center", va="center", zorder=9, gid="area", path_effects=halo(1.2, 0.5))
        b = box_of(t)
        # rotated bbox is generous; accept only if clear
        if inside(b) and not hits(b):
            placed.append(b); ok = True; break
        t.remove()
    if not ok: unlabelled.append(n)

# ------------------------------------------------------------------ neatline & graticule ticks
ax.add_patch(Rectangle((X0, Y0), X1 - X0, Y1 - Y0, fc="none", ec=INK, lw=1.2, zorder=20, clip_on=False))
fax = fig.add_axes([0, 0, 1, 1], facecolor="none"); fax.set_xlim(0, W_IN); fax.set_ylim(0, H_IN); fax.set_axis_off()
fax.add_patch(Rectangle((MAP_L - 0.12, MAP_B - 0.12), MAP_W + 0.24, MAP_H + 0.24, fc="none", ec=INK, lw=0.5))
def to_fig(x, y): return MAP_L + (x - X0) / (X1 - X0) * MAP_W, MAP_B + (y - Y0) / (Y1 - Y0) * MAP_H
lo_w, la_s = TINV.transform(X0, Y0); lo_e, la_n = TINV.transform(X1, Y1)
for lon in np.arange(math.ceil(min(lo_w, TINV.transform(X0, Y1)[0]) * 60) / 60, lo_e, 1 / 60):
    for yb, sgn in ((Y0, -1), (Y1, 1)):
        x, _ = T84.transform(lon, TINV.transform(X0, yb)[1])
        if not X0 < x < X1: continue
        fx, fy = to_fig(x, yb)
        fax.plot([fx, fx], [fy, fy + sgn * 0.12], color=INK, lw=0.6)
        d = abs(lon); deg = int(d); mi = round((d - deg) * 60)
        if mi == 60: deg += 1; mi = 0
        fax.text(fx, fy + sgn * 0.2, f"{deg}°{mi:02d}′ W", fontproperties=CG[500], fontsize=7.5, color=SEPIA,
                 ha="center", va="top" if sgn < 0 else "bottom", gid="title")
for lat in np.arange(math.ceil(la_s * 60) / 60, la_n, 1 / 60):
    for xb, sgn in ((X0, -1), (X1, 1)):
        _, y = T84.transform(TINV.transform(xb, Y0)[0], lat)
        if not Y0 < y < Y1: continue
        fx, fy = to_fig(xb, y)
        fax.plot([fx, fx + sgn * 0.12], [fy, fy], color=INK, lw=0.6)
        deg = int(lat); mi = round((lat - deg) * 60)
        fax.text(fx + sgn * 0.2, fy, f"{deg}°{mi:02d}′ N", fontproperties=CG[500], fontsize=7.5, color=SEPIA,
                 ha="right" if sgn < 0 else "left", va="center", rotation=90, rotation_mode="anchor", gid="title")

# ------------------------------------------------------------------ title
TOP = MAP_B + MAP_H
fax.text(W_IN / 2, TOP + 1.55, "M I N E R A L   K I N G", fontproperties=CZ[600], fontsize=66, color=INK,
         ha="center", va="bottom", gid="title")
fax.text(W_IN / 2, TOP + 0.98, "The mines & mining works of the Mineral King silver rush, 1873–1882",
         fontproperties=CGI[500], fontsize=30, color=INK, ha="center", va="bottom", gid="title")
fax.text(W_IN / 2, TOP + 0.55, "East Fork of the Kaweah River  ·  Sequoia National Park  ·  Tulare County, California",
         fontproperties=CG[600], fontsize=16, color=SEPIA, ha="center", va="bottom", gid="title")

# ------------------------------------------------------------------ bottom panel
BL = 1.6
COLS = [BL, BL + 5.3, BL + 10.5, BL + 15.7]
COLW = 4.8
TOPB = MAP_B - 0.55
def head(x, y, s):
    fax.text(x, y, s, fontproperties=CZ[700], fontsize=11.5, color=INK, ha="left", va="top", gid="title")
    fax.plot([x, x + COLW], [y - 0.24, y - 0.24], color=INK, lw=0.5, alpha=0.6)
    return y - 0.36

# legend column
y = head(COLS[0], TOPB, "KEY")
def leg_row(y, draw, label, sub=None):
    draw(COLS[0] + 0.32, y - 0.08)
    fax.text(COLS[0] + 0.78, y, label, fontproperties=CG[600], fontsize=10, color=INK, ha="left", va="top", gid="title")
    yy = y - 0.19
    if sub:
        fax.text(COLS[0] + 0.78, yy, sub, fontproperties=CGI[500], fontsize=8.8, color=SEPIA, ha="left", va="top",
                 linespacing=1.15, gid="title")
        yy -= 0.155 * (sub.count("\n") + 1)
    return yy - 0.07
def d_mine(q, s):
    def f(x, y):
        tr = Affine2D().scale(s * DPI / 72 / 2).translate(*fax.transData.transform((x, y)))
        fax.add_patch(PathPatch(HAM, transform=tr + PX_TR, fc="none", ec=RUST, lw=2.4 if q == "topo" else 1.6, capstyle="round"))
        if q != "topo": fax.add_patch(Circle((x, y), RING_M / (X1 - X0) * MAP_W, fc="none", ec=RUST, lw=0.8, ls=(0, (2, 2))))
    return f
y = leg_row(y, d_mine("topo", 15), "Mine (adit), position from USGS topographic map",
            "Empire, White Chief, Lady Franklin, Chihuahua")
y -= 0.12
y = leg_row(y - 0.08, d_mine("text", 11), "Prospect or minor mine, position approximate",
            "Placed by matching written reports to terrain and\ngeology, chiefly the state surveys of 1919 and 1930.\nThe wider the ring, the looser the fit; it may lie outside.")
y -= 0.05
def d_work(x, yy):
    draw_working(fax, "shaft", x - 0.09, yy); draw_working(fax, "tunnel", x + 0.09, yy)
y = leg_row(y, d_work, "Shaft; tunnel (individual workings)",
            "Drawn where the 1919 report gives enough detail, at four\nof the mines. Positions are not surveyed.")
def d_tram(x, y):
    fax.plot([x - 0.2, x + 0.2], [y, y], color=RUST_D, lw=1.4)
    for k in (-0.12, 0, 0.12): fax.plot([x + k, x + k], [y - 0.045, y + 0.045], color=RUST_D, lw=1.0)
y = leg_row(y, d_tram, f"Aerial tramway, 1879 (line inferred, mine to mill)",
            f"Straight line is {TRAM_FT:,.0f} ft; Goodyear (1888) gives 4,500 ft")
y = leg_row(y, lambda x, yy: fax.plot([x], [yy], marker="s", ms=8, mfc=INK, mec=PAPER), "Mill or mine building (ruins)")
y = leg_row(y, lambda x, yy: fax.plot([x], [yy], marker="s", ms=6.5, mfc=PAPER, mec=INK, mew=1.1), "Cabin ruins")
def d_camp(x, yy):
    fax.plot([x], [yy], marker="o", ms=5.2, mfc=PAPER, mec=INK, mew=1.0); fax.plot([x], [yy], marker="o", ms=1.6, mfc=INK, mec=INK)
y = leg_row(y, d_camp, "Mining-era town or camp, 1874–1880", "Placed from historical accounts; approximate")
y = leg_row(y, lambda x, yy: fax.plot([x], [yy], marker="^", ms=6, mfc=INK, mec=PAPER), "U.S. Mineral Monument",
            "Survey reference for patented mining claims")
def d_road(x, yy):
    fax.plot([x - 0.2, x + 0.2], [yy, yy], color=INK, lw=3.0); fax.plot([x - 0.2, x + 0.2], [yy, yy], color="#efe3cc", lw=1.6)
y = leg_row(y, d_road, "Mineral King Wagon & Toll Road, 1879", "Today's road follows it through the valley")
y = leg_row(y, lambda x, yy: fax.plot([x - 0.2, x + 0.2], [yy, yy], color=INK, lw=0.9, ls=(0, (4, 2.2))),
            "Trail (mine and stock trails of the 1870s)")
y = leg_row(y, lambda x, yy: fax.plot([x], [yy], marker="D", ms=4.2, mfc=POWER, mec=PAPER), "Power company dam, early 1900s",
            "Mt. Whitney Power Co. storage, not mining")

# gazetteer
def elev_ft(xy): return int(round(elev_at(*xy) * FT, -1))
entries = [("MINES & PROSPECTS", None, None)]
for m in S.MINES:
    if m["q"] == "topo": entries.append((f"{m['name']}  {elev_ft(m['xy']):,} ft", m["text"], m["q"]))
entries.append(("MINES PLACED FROM WRITTEN REPORTS", None, None))
for m in S.MINES:
    if m["q"] != "topo":
        entries.append((m["name"] + (f"  reported at {m['ft']} ft" if m.get("ft") else ""), m["text"], m["q"]))
entries.append(("On record, not located", S.UNLOCATED, None))
entries.append(("WORKS & STRUCTURES", None, None))
entries += [
    ("Empire Tramway", f"Wire-rope tram of 1879, some 2,000 ft down to the mill. Lost to snowslides.", "topo"),
    (f"Empire Mill (ruins)  {elev_ft(S.EMPIRE_MILL):,} ft",
     "Fowler's stamp mill (10 stamps, or 15 by one account). Built for free-milling gold, it could not "
     "treat the complex silver-lead-zinc ore, and he went bankrupt.", "topo"),
    (f"Crabtree Cabin (ruins)  {elev_ft(S.CRABTREE_CABIN):,} ft",
     "Perhaps the oldest standing remains in Mineral King.", "topo"),
    ("Mineral King Road", "Built by the Mineral King Wagon & Toll Road Co. for Fowler's mill machinery: begun "
                          "19 March 1879, opened 20 August 1879, by 200–250 men at $26 a month. Deeded to Tulare County in 1884.", "topo"),
]
entries.append(("TOWNS & CAMPS", None, None))
for c in S.CAMPS:
    entries.append((c["name"], c["text"], c["q"]))

body_size = 9.2
def measure_block(lines, x, y):
    tb = fax.text(x, y, "\n".join(lines), fontproperties=CG[500], fontsize=body_size, color=INK, ha="left", va="top",
                  linespacing=1.12, gid="title")
    bb = tb.get_window_extent(ren)
    return tb, bb.width / DPI, bb.height / DPI
def wrap_fit(text, x, y):
    n = int(COLW * 72 / (body_size * 0.40))
    while True:
        lines = textwrap.wrap(text, n)
        tb, w, h = measure_block(lines, x, y)
        if w <= COLW or n < 30: return tb, h
        tb.remove(); n -= 2
col_i = 1; yy = head(COLS[col_i], TOPB, "GAZETTEER")
BOTTOM = 1.0
for title, text, q in entries:
    x = COLS[col_i]
    if text is None:
        if yy - 0.9 < BOTTOM: col_i += 1; yy = TOPB - 0.36; x = COLS[col_i]
        fax.text(x, yy, title, fontproperties=CZ[600], fontsize=9.2, color=RUST_D if "MINES" in title else INK,
                 ha="left", va="top", gid="title")
        yy -= 0.24; continue
    tb, h = wrap_fit(text, x, yy - 0.18)
    if yy - 0.18 - h < BOTTOM:
        tb.remove(); print("col", col_i, "full at", round(yy, 2), "before", title[:25]); col_i += 1; yy = TOPB - 0.36
        if col_i > 3: print("WARNING: gazetteer overflow at", title); break
        x = COLS[col_i]
        tb, h = wrap_fit(text, x, yy - 0.18)
    fax.text(x, yy, title, fontproperties=CG[700], fontsize=10.2, color=RUST_D if q and title.split("  ")[0] in mine_xy else INK,
             ha="left", va="top", gid="title")
    yy -= 0.18 + h + 0.1
print("gazetteer ends col", col_i, "y", round(yy, 2))

# scale bar + north arrow, bottom-right of last column under the gazetteer
sx, sy = COLS[3], 1.12
m_per_in = (X1 - X0) / MAP_W
def sbar(y0, unit_m, n, lab):
    w = unit_m / m_per_in
    for i in range(n):
        fax.add_patch(Rectangle((sx + i * w, y0), w, 0.06, fc=INK if i % 2 == 0 else PAPER, ec=INK, lw=0.5))
        fax.text(sx + i * w, y0 + 0.09, f"{i * unit_m / (1000 if 'km' in lab else 1609.344):g}", fontproperties=CG[500],
                 fontsize=7.5, color=INK, ha="center", va="bottom", gid="title")
    fax.text(sx + n * w, y0 + 0.09, f"{n * unit_m / (1000 if 'km' in lab else 1609.344):g} {lab}", fontproperties=CG[500],
             fontsize=7.5, color=INK, ha="left", va="bottom", gid="title")
# placed later after sources text decides space

# sources footer
src = ("Sources.  Mine positions: USGS USMIN; others placed from "
       "written reports.  Structures, trails, road: traced from USGS Mineral King and Silver City 7.5′ quadrangles (1988).  Terrain: USGS 3DEP 1/3″ DEM.  "
       "Geology: T. W. Sisson & J. G. Moore, USGS OFR 2013-1096, grouped.  Water: USGS National Hydrography Dataset.  Names: USGS GNIS.  History: W. Goodyear, Calif. State Mineralogist 8th Rpt. (1888); W. B. Tucker, "
       "Calif. Mining Bureau 15th Rpt. (1919); H. A. Franke, 26th Rpt. (1930); J. Goodwin (1958); NRHP nomination "
       "(2003); NPS trail notes and Resources Management Plan (1999); L. Di Silvestro, Mineral King Pres. Soc. (2023).")
fax.text(MAP_L, 0.86, "\n".join(textwrap.wrap(src, 225)), fontproperties=CG[500], fontsize=8.6, color=SEPIA, ha="left", va="top",
         linespacing=1.2, gid="title")
fax.text(W_IN - MAP_L, 0.50, f"UTM zone 11N, NAD83  ·  scale 1:{SCALE:,.0f}  ·  contours every 200 ft, heavier every 1,000 ft  ·  "
         "Compiled with Claude Code, December 2026",
         fontproperties=CG[500], fontsize=8.6, color=SEPIA, ha="right", va="top", gid="title")

if __name__ == "__main__":
    pass

def finish():
    # scale bars: put in the legend column bottom if space, else under gazetteer col 3
    global sx
    sx = COLS[0] + 0.2
    pass
finish()

os.makedirs(os.path.dirname(OUT), exist_ok=True)
rep = map_qa.audit(fig, map_ax=ax, profile="poster")
print(rep.summary())
print("unlabelled:", unlabelled)
print("legend bottom y:", round(y, 2))
fig.savefig(OUT, dpi=DPI, facecolor=PAPER)
if os.environ.get("QA_OVERLAY"):
    map_qa.save_overlay(fig, rep, OUT.replace(".png", "_qa.png"))
print("saved", OUT)
