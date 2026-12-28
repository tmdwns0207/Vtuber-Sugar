import cv2,numpy as np,sys
D=sys.argv[1]+'/d3/'; L=[]
for i in range(8):
    a=cv2.imread(D+f'r_{i}.png',-1).astype(float); k=a[...,3:]/255; L.append((a[...,:3]*k+(1-k)*np.array([235,240,235])).clip(0,255).astype(np.uint8))   # 미리 곱한 알파
cv2.imwrite(D+'sheet.png',np.vstack([np.hstack(L[:4]),np.hstack(L[4:])]))
L=[]
for i in range(8):
    a=cv2.imread(D+f'r_c{i}.png',-1).astype(float); k=a[...,3:]/255; L.append((a[...,:3]*k+(1-k)*np.array([235,240,235])).clip(0,255).astype(np.uint8))
cv2.imwrite(D+'close.png',np.vstack([np.hstack(L[:4]),np.hstack(L[4:])]))
