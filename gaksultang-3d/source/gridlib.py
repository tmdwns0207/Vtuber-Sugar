import numpy as np,cv2
TK=1.2003; d=dict(np.load('art/parts.npz')); LOW=np.load('art/low.npz')
for k,x in(('L',0),('R',1056)):
    a=LOW[k]; p=np.zeros((2401,1792,4),np.uint8); p[600:2401,x:x+736]=a; d['arm'+k]=p
def grid(img,x0,x1,z1,z0,s,fn,st=50):
    X0=(x0+754)*TK;X1=(x1+754)*TK;Y0=(712-z1)*TK;Y1=(712-z0)*TK
    c=img[int(Y0):int(Y1),int(X0):int(X1)]; c=cv2.resize(c,None,fx=s/TK,fy=s/TK,interpolation=cv2.INTER_AREA).copy()
    for x in range(-900,900,st):
        if x0<x<x1: X=int((x-x0)*s); cv2.line(c,(X,0),(X,c.shape[0]),(200,120,0) if x%100 else (0,140,0),1); cv2.putText(c,str(x),(X+2,11),0,.4,(0,0,220),1)
    for z in range(-1600,700,st):
        if z0<z<z1: Y=int((z1-z)*s); cv2.line(c,(0,Y),(c.shape[1],Y),(200,120,0) if z%100 else (0,140,0),1); cv2.putText(c,str(z),(1,Y-2),0,.4,(220,0,0),1)
    if fn: cv2.imwrite(fn,c)
    return c
def comp(L):
    c=np.full((2401,1792,3),(150,220,150),float)
    for k in L: p=d[k].astype(float); a=p[...,3:]/255; c=c*(1-a)+p[...,:3]*a
    return c.astype(np.uint8)
