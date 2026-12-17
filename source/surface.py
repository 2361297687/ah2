"""Tileable worn granite, mossy earth, and baked static occlusion."""
from pathlib import Path
import json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.spatial import cKDTree
out=Path(__file__).resolve().parents[1]/'art'
rng=np.random.default_rng(43)
N=1024
y,x=np.indices((N,N),dtype=np.float32)
def noise(freq):
    a=rng.normal(0,1,(freq,freq))
    return map_coordinates(a,[y*freq/N,x*freq/N],order=1,mode='grid-wrap').astype('f')
def fbm(k):
    return sum(noise(k*2**i)*(.69**i) for i in range(int(np.log2(N/k))+1))
def save(name,data):
    Image.fromarray(np.clip(data,0,255).astype('uint8')).save(out/(name+'.png'))
coarse=fbm(8)
fine=fbm(128)
grain=noise(1024)
rock=fbm(32)
save('grain',np.stack([128+coarse*42,128+fine*49,128+grain*48],2))
def stone():
    # Distort a staggered grid, then erode edges.
    j,i=np.indices((35,22))
    X=(i+(j%2)*.5+rng.uniform(-.22,.22,j.shape))*N/22
    Y=(j+rng.uniform(-.23,.23,j.shape))*N/35
    points=np.c_[X.ravel(),Y.ravel()]%N
    d,idx=cKDTree(points,boxsize=N).query(np.stack([x+1.45*rock+3*coarse,y+1.38*fbm(48)+2*fbm(8)],2),k=2)
    edge=(d[:,:,1]-d[:,:,0])*.5
    r=rng.uniform(.65,1.34,len(points))[idx[:,:,0]]
    rise=np.clip((edge-1.25+.45*fine)/3.7,0,1)
    ht=gaussian_filter(6*rise+.56*fine+1.8*r+rock,.78)
    gy,gx=np.gradient(ht)
    light=(70+rock*7+coarse*8+grain*8+fine*5)*r
    wet=np.maximum(0,fbm(10)-.6)
    l=32+rise*light*.70+(gx-gy)*9+wet*9+fine*6+grain*4
    return np.stack([l*1.04,l,l*.93+wet*10],2)
save("paving",stone())
l=48+coarse*10+fine*11+grain*9+rock*7
moss=np.maximum(0,fbm(6)+.6*coarse)
save("earth",np.stack([l*1.12+moss*3,l+moss*14,l*.88+moss*2],2))

def occlusion():
    mask=np.ones((N,N),dtype='f')
    for X,Y,w,d,a,h in json.loads((out/'walls.json').read_text()):
        r=int((w+d+h+4)*N/80)
        i,j=int((X+40)*N/80),int((40-Y)*N/80)
        sl=np.s_[max(0,j-r):j+r,max(0,i-r):i+r]
        U=x[sl]*80/N-40-X
        V=40-y[sl]*80/N-Y
        for f in [0,.27,.57]:
            A=U-h*f*.8
            B=V+h*f*.48
            dist=np.hypot(np.maximum(0,abs(A*np.cos(a)+B*np.sin(a))-w*.5),np.maximum(0,abs(B*np.cos(a)-A*np.sin(a))-d*.5))
            mask[sl]=np.minimum(mask[sl],(.26+f*.65)+dist*(.83-f*.57))
    save("shade",gaussian_filter(mask,1.7)*255)
if (out/'walls.json').exists(): occlusion()
