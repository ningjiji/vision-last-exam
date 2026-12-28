"""Test four possible rotational offsets of a wheel visible in two views.
Run: python rim.py PATH_TO_TASK. Requires numpy and opencv-python-headless.

This exploratory example uses manually read hole centers in two known views.
The analyst had access to the audit. Only the program's alignment and ranking
are RGB-only. The final comparison uses the audit's annotated test landmarks.
This assumes near-planarity of the upper rim and does not cover the inner face.
"""
import numpy as np
import cv2
import json
import sys
from pathlib import Path

base=Path(sys.argv[1])
p=base/'environment/assets'
A=cv2.imread(str(p/'V21.png'),0)
B=cv2.imread(str(p/'V37.png'),0)
a=np.float32([[182,71],[422,175],[293,405],[46,288]])
b=np.float32([[350,14],[459,238],[195,344],[100,110]])
# Ring sampled inside its silhouette in V21, excluding reference holes.
y,x=np.indices(A.shape)
r=np.hypot((x-237)/215,(y-237)/194)
keep=(r>.835)&(r<.978)
for xx,yy in a: keep&=(np.hypot(x-xx,y-yy)>13)
def dark(img):
    residual=cv2.GaussianBlur(img.astype(float),(0,0),8)-img
    return cv2.GaussianBlur(np.maximum(0,residual),(0,0),2)
M,N=dark(A),dark(B)
pts=np.float32(np.stack((x[keep],y[keep]),axis=-1)).reshape(-1,1,2)
def rank(a,b):
    H=[cv2.getPerspectiveTransform(a,np.roll(b,j,axis=0)) for j in range(4)]
    uv=np.array([cv2.perspectiveTransform(pts,h)[:,0,:] for h in H])
    common=((uv>=2)&(uv<np.array([B.shape[1],B.shape[0]])-2)).all(axis=(0,2))
    vals=cv2.remap(N,uv,None,cv2.INTER_LINEAR)[:,common]
    scores=np.corrcoef(np.vstack((M[keep][common],vals)))[0,1:]
    return H,scores
H,scores=rank(a,b)
print('Correlation in cyclic order:',np.round(scores,4))
best=np.argmax(scores)
print('Best cyclic shift:',best)
rng=np.random.default_rng(2026)
for eps in (1.,2.):
    n=0
    for _ in range(100):
        jitter=lambda q:q+rng.uniform(-eps,eps,size=q.shape).astype('float32')
        n+=np.argmax(rank(jitter(a),jitter(b))[1])==best
    print(f'Winner unchanged for ±{eps} px coordinate perturbations: {n}/100')
def marks(view):
    data=json.loads((base/'authoring/scans.json').read_text())
    return {m['group']:m['xy'] for v in data['views'] if v['file']==view for m in v['masks'] if m['inside']}
V,W=marks('V21.png'),marks('V37.png')
for i in sorted(V.keys()&W.keys()):
    xx,yy=V[i]
    f=np.array([xx,yy,1.])
    err=[np.linalg.norm((h@f)[:2]/(h@f)[-1]-W[i]) for h in H]
    print('site',i,'rim' if .8<r[yy,xx]<1.05 else 'interior','errors by cyclic shift (px)',np.round(err,1))

# A common hub center below the rim estimates the parallax direction.
# Under a weak perspective approximation, depth shifts along that direction,
# while the component transverse to it should agree across views.
h=H[best]
def project(xy):
    z=h@np.array([*xy,1.])
    return z[:2]/z[2]
e=np.array([284.,216.])-project([243.,276.])
e/=np.linalg.norm(e)
basepoints=np.array([project(xy) for xy in V.values()])
delta=np.array(list(W.values()))[None]-basepoints[:,None]
cost=np.abs(delta@np.array([-e[1],e[0]]))
print('Mutual nearest points transverse to parallax (audit candidates)')
for i,j in enumerate(cost.argmin(axis=1)):
    if i==cost[:,j].argmin():
        print('source',list(V)[i],'target',list(W)[j],'residual px',round(cost[i,j],3))
