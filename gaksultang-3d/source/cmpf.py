import cv2,numpy as np
n=cv2.imread('art/neutral.png'); n=cv2.resize(n,(1493,2000),interpolation=cv2.INTER_AREA); a=cv2.imread('front.png',-1).astype(float); k=a[...,3:]/255; f=(a[...,:3]*k+(1-k)*255).astype(np.uint8)
cv2.imwrite('cmp.png',np.hstack([n,f])[:, :]); cv2.imwrite('cmph.png',np.hstack([n[0:780,330:1180],f[0:780,330:1180]]))
