import sys,numpy as np,pickle
from scipy.ndimage import distance_transform_edt, binary_dilation
from skimage.graph import route_through_array
from skimage.draw import line as dline
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); import sites as S
x0,y0,x1,y1=np.load('extent.npy'); t=np.load('topo_utm.npy'); R=3.0
r,g,b=t; dark=(r<130)&(g<130)&(b<130)&(np.abs(r-b)<50)
def rc(x,y): return int((y1-y)/R), int((x-x0)/R)
def xy(r_,c_): return x0+(c_+.5)*R, y1-(r_+.5)*R
def route(pts, corridor=140, snap=60, mask=None):
    D = dark if mask is None else mask
    pts=np.asarray(pts,float)
    # corridor mask from rough trace
    m=np.zeros(dark.shape,bool)
    for a,bb in zip(pts[:-1],pts[1:]):
        ra,ca=rc(*a); rb,cb=rc(*bb); rr,cc=dline(ra,ca,rb,cb); m[rr,cc]=True
    rmin,rmax=max(0,np.where(m)[0].min()-80),np.where(m)[0].max()+80
    cmin,cmax=max(0,np.where(m)[1].min()-80),np.where(m)[1].max()+80
    sub=(slice(rmin,rmax),slice(cmin,cmax))
    dist=distance_transform_edt(~m[sub])*R
    dk=D[sub]; near=binary_dilation(dk,iterations=1)
    cost=np.where(dk,1.0,np.where(near,3.0,30.0)) + dist/40.0
    cost[dist>corridor]=1e5
    def snap_end(p):
        r_,c_=rc(*p); r_-=rmin; c_-=cmin
        rr,cc=np.where(dk[max(0,r_-20):r_+21,max(0,c_-20):c_+21])
        if len(rr)==0: return r_,c_
        rr=rr+max(0,r_-20); cc=cc+max(0,c_-20); k=np.argmin((rr-r_)**2+(cc-c_)**2); return rr[k],cc[k]
    s=snap_end(pts[0]); e=snap_end(pts[-1])
    path,_=route_through_array(cost,s,e,fully_connected=True,geometric=True)
    P=np.array([xy(p[0]+rmin,p[1]+cmin) for p in path])
    # simplify / smooth
    from scipy.ndimage import gaussian_filter1d
    P=np.c_[gaussian_filter1d(P[:,0],3,mode='nearest'),gaussian_filter1d(P[:,1],3,mode='nearest')]
    return P[::3] if len(P)>6 else P
gray=(r<185)&(g<185)&(b<185)&(np.abs(r-b)<35)&(np.abs(r-g)<35)
out={'ROAD':route(S.ROAD,corridor=90,mask=gray)}
for k,v in S.TRAILS.items():
    out[k]=route(v); print(k,len(out[k]))
pickle.dump(out,open('routed.pkl','wb'))
