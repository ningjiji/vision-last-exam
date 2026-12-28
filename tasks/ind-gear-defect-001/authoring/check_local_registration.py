"""Reviewer spot check. Fit an RGB-only local warp, then check it against source masks.

Example: python check_local_registration.py PATH_TO_TASK PATH_TO_3D_ADAM
Requires numpy, Pillow, scipy. The two arguments can point respectively to the
task root and a dataset root with the mask paths listed in scans.json.
The hand-selected pair of views and local search windows target one particular
crop-boundary case. This does not locate defects automatically.
"""
from pathlib import Path
import sys
import json
import hashlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd

task, raw = map(Path,sys.argv[1:])
views = {v['file']:v for v in json.loads((task/'authoring/scans.json').read_text())['views']}

def red_plane(name):
    p = task / 'environment/assets' / name
    assert hashlib.sha256(p.read_bytes()).hexdigest()==views[name]['sha256']
    return np.asarray(Image.open(p).convert('RGB'))[:,:,0]

def groove_ends(red,box,threshold):
    l,t,r,b = box
    components,n = nd.label(red[t:b,l:r] < threshold, structure=np.ones((3,3)))
    pts=[]
    for j in range(1,n+1):
        yy,xx=np.where(components==j)
        if np.ptp(yy)+1 > 60:
            # Each endpoint is represented by its extreme row and local median x.
            pts.append([(np.median(xx[yy<yy.min()+5])+l,t+yy.min()),
                        (np.median(xx[yy>=yy.max()-4])+l,t+yy.max())])
    assert len(pts)>=4
    return np.reshape(sorted(pts)[-4:],(-1,2))

def local_warp(a,b,threshold):
    source=groove_ends(a,(10,100,80,199),threshold)
    target=groove_ends(b,(154,112,230,222),threshold)
    inp=np.column_stack((source,np.ones(len(source))))
    T=np.linalg.lstsq(inp,target,rcond=None)[0]
    rms=np.sqrt(np.mean(np.sum((inp@T-target)**2,axis=1)))
    return T,rms

def evaluation_mask(name):
    entry=views[name]
    l,t,r,b=entry['crop']
    m=next(m for m in entry['masks'] if m.get('group')==34)
    p=raw / m["path"]
    assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256']
    mask = np.array(Image.open(p).convert('L'))[t:b,l:r] > 127
    assert int(mask.sum())==m['inside']
    return mask

a,b=map(red_plane,['V23.png','V18.png'])
fits={th:local_warp(a,b,th) for th in range(198,225,2)}
source,target=map(evaluation_mask,['V23.png','V18.png'])
yy,xx=np.where(source)
distance = nd.distance_transform_edt(~target)
for th,(T,rms) in fits.items():
    x,y=np.rint(np.column_stack((xx,yy,np.ones(len(xx))))@T).astype(int).T
    print(f'red < {th}    fit RMS {rms:.2f} px    overlap {target[y,x].sum()}/{len(xx)}    max outside {distance[y,x].max():.2f} px')
