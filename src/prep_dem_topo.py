import rasterio,numpy as np
from rasterio.warp import reproject,Resampling,transform_bounds
from rasterio.transform import from_origin
from pyproj import Transformer
T=Transformer.from_crs(4326,32611,always_xy=True)
# extent
W,S,E,N=-118.640,36.385,-118.522,36.495
xs,ys=T.transform([W,E,W,E],[S,S,N,N])
x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
x0,y0=np.floor(x0/100)*100,np.floor(y0/100)*100; x1,y1=np.ceil(x1/100)*100,np.ceil(y1/100)*100
print(x0,y0,x1,y1)
def rep(src,res,out,bands=None,rs=Resampling.bilinear):
    r=rasterio.open(src); w=int((x1-x0)/res); h=int((y1-y0)/res)
    tr=from_origin(x0,y1,res,res); bs=bands or list(range(1,r.count+1))
    dst=np.zeros((len(bs),h,w),np.float32)
    for i,b in enumerate(bs):
        reproject(rasterio.band(r,b),dst[i],dst_transform=tr,dst_crs='EPSG:32611',resampling=rs)
    np.save(out,dst); return dst
d=rep('dl/dem.tif',5,'dem_utm.npy'); print(d.min(),d.max())
rep('dl/topo1988.tif',3,'topo_utm.npy',[1,2,3])
np.save('extent.npy',np.array([x0,y0,x1,y1]))
