# 원화 부품 → 3D 표면에 입힐 그림 + 위치표(art.json)
import sys,json; from gridlib import *
D='tex/'; J={}
def nearest(rgb,ok):
    dst,l=cv2.distanceTransformWithLabels((~ok).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.nonzero(ok); m=np.zeros(l.max()+1,int); m[l[ok]]=ys*rgb.shape[1]+xs; return rgb.reshape(-1,3)[m[l]]
def far(rgb,ok,fill,a=3,b=12):   # 멀리 번진 곳은 기본 옷감으로
    t=np.clip((cv2.distanceTransform((~ok).astype(np.uint8),cv2.DIST_L2,5)-a)/(b-a),0,1)[...,None]; return (rgb*(1-t)+fill*t).clip(0,255).astype(np.uint8)
cl=cv2.imread('tex/cloth.png'); cl=np.tile(cl,(3,2,1))[:2401,:1792]
yy,xx=np.mgrid[0:2401,0:1792]; X=xx/TK-754; Z=712-yy/TK
def save(n,rgb,x0,x1,z1,z0,a=None,s=1):
    X0,X1,Y0,Y1=[int(round(v)) for v in((x0+754)*TK,(x1+754)*TK,(712-z1)*TK,(712-z0)*TK)]; Y1=min(Y1,2401); c=rgb[Y0:Y1,X0:X1]
    if a is not None: c=np.dstack([c,a[Y0:Y1,X0:X1]])
    if s!=1: c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(D+n+'.png',c); J[n]=[X0/TK-754,(X1)/TK-754,712-Y0/TK,712-Y1/TK]
def dk(p,k): return (p[...,:3].max(2)<105)&(p[...,3]>0)&~er(p[...,3],k)   # 가장자리 먹선
def er(a,k): return cv2.erode((a>200).astype(np.uint8),cv2.getStructuringElement(2,(k,k)))>0
# 후드 아래 경계
HB=dict(L=[(-560,-330),(-462,-325),(-440,-312),(-400,-306),(-350,-305),(-320,-306),(-290,-318),(-262,-338),(-235,-366),(-205,-392),(-178,-409),(-88,-424),(0,-430)],R=[(0,-425),(96,-418),(175,-406),(205,-392),(235,-362),(262,-338),(285,-318),(310,-311),(350,-310),(395,-314),(430,-332),(440,-352),(560,-352)])
for k in 'LR':
    p=d['jacket'+k]; hb=np.interp(X,[q[0] for q in HB[k]],[q[1] for q in HB[k]]); ok=er(p[...,3],7)&~dk(p,17)&(er(p[...,3],15)|(np.abs(X)<180)); x0,x1=(-540,-60) if k=='L' else(60,540)
    h=ok&(Z>hb+8); save('hood'+k,far(nearest(p[...,:3],h),h,cl),x0,x1,-90,-440)
    # 재킷 앞판: 후드 밑은 아래 색으로, 바깥 윤곽 먹선 제거
    j=ok&(Z<hb-9); rgb=nearest(p[...,:3],j); out=np.abs(X)>300; rgb=np.where(out[...,None]&(Z<-330)[...,None],far(rgb,j,cl),rgb); save('jack'+k,rgb,x0,x1,-240,-1274)
# 셔츠: 가장자리 검은 채움은 유지
p=d['shirt']; save('shirtA',nearest(p[...,:3],er(p[...,3],5)),-330,330,0,-1262)
# 후드 안감: 검은 채움을 빨강으로
p=d['hoodBack']; r=p[...,2].astype(int); g=p[...,1].astype(int); ok=er(p[...,3],15)&(r>90)&(r-g>60)&(p[...,0]<100); rr=nearest(p[...,:3],ok); save('hoodI',far(rr,ok,cv2.GaussianBlur(rr,(0,0),22),2,26),-400,420,70,-260)
# 소매: 재킷에 가려진 쪽은 옷감 무늬로
cl=cv2.imread('tex/cloth.png'); cl=np.tile(cl,(3,2,1))[:2401,:1792]
IN=dict(L=[(-300,-425),(-350,-420),(-500,-415),(-700,-418),(-850,-418),(-930,-398),(-1000,-408),(-1035,-425),(-1060,-420),(-1100,-415),(-1160,-432),(-1230,-458),(-1290,-462)],R=[(-300,345),(-350,380),(-440,425),(-500,408),(-620,418),(-700,438),(-800,440),(-950,466),(-1020,478),(-1050,420),(-1100,415),(-1160,432),(-1230,452),(-1290,462)])
for k in 'LR':
    p=d['arm'+k]; s=-1 if k=='L' else 1; q=IN[k][::-1]; b=np.interp(Z,[v[0] for v in q],[v[1] for v in q]); vis=(er(p[...,3],13)|(er(p[...,3],5)&(Z>-420)))&~dk(p,17)&(s*X>s*b+4)&(Z<-318)
    rgb=nearest(p[...,:3],vis).astype(float); rgb=far(rgb,vis|(s*X<s*b+20)|(Z>-400),cl); red=(rgb[...,2]-rgb[...,1]>70)&(Z<-715)&(Z>-860)
    # 빨간 띠: 같은 높이로 이어 붙임
    g=np.clip((s*b+6-s*X)/10,0,1)[...,None]*(Z<-300)[...,None]*(1-cv2.GaussianBlur(red.astype(np.float32),(0,0),1.5))[...,None]; rgb=rgb*(1-g)+cl*g
    save('arm'+k,rgb.clip(0,255).astype(np.uint8),*((-740,-280) if k=='L' else (280,740)),-200,-1288)
# 앞머리: 알파 포함. 더듬이 두 가닥은 3D로 따로
p=d['hairFront'].copy(); a=p[...,3].astype(np.uint8);
STR=[[(-60,300),(-50,253),(-40,232),(-25,216),(-24,225),(-10,210),(12,203),(47,192),(30,212),(20,232),(17,245),(17,300)],[(-80,300),(-78,280),(-58,235),(-26,196),(-23,210),(-24,226),(-42,240),(-50,253),(-55,300)],[(-39,185),(-26,195),(-11,211),(-24,199)],[(-27,197),(-10,190),(-24,194)],[(20,300),(24,252),(37,228),(43,300)],[(76,302),(95,275),(113,252),(131,234),(123,252),(106,273),(88,302)],[(152,222),(140,182),(126,160),(110,148),(128,155),(142,172),(152,190),(166,215)],[(152,190),(142,150),(116,125),(140,138),(158,152),(176,165),(176,205)],[(-163,222),(-155,192),(-140,167),(-118,150),(-140,156),(-158,172),(-169,190),(-184,215)],[(-170,190),(-150,155),(-140,141),(-121,128),(-109,130),(-130,125.5),(-160,135),(-172,143),(-189,158),(-190,195)],[(-152,295),(-152,262),(-135,206),(-146,228),(-156,262),(-161,295)]]
neu=cv2.imread('art/neutral.png'); sm=np.zeros(a.shape,np.uint8)
for q in STR: cv2.fillPoly(sm,[np.array([((x+754)*TK*16,(712-z)*TK*16) for x,z in q],np.int32)],255,cv2.LINE_AA,4)
sm=cv2.dilate(sm,np.ones((2,2),np.uint8)); w_=(sm/255.)[...,None]; p[...,:3]=np.where((a<150)[...,None]&(w_>.2),neu,p[...,:3]); hok=er(p[...,3],3)|(sm>60); a=np.maximum(a,sm)
m=np.zeros(a.shape,np.uint8); P=[(-250,700),(-250,560),(-228,560),(-178,616),(-112,622),(-100,602),(-90,594),(-66,602),(-60,630),(-30,658),(40,652),(72,622),(120,622),(120,700)]; cv2.fillPoly(m,[np.array([((x+754)*TK,(712-z)*TK) for x,z in P],np.int32)],1)
big=p; a=np.where((m>0),0,a); n,l,st,_=cv2.connectedComponentsWithStats((a>90).astype(np.uint8)); a=np.where(l==1+st[1:,4].argmax(),a,0).astype(np.uint8)
WG=[[(-181,224),(-168,222),(-161,232),(-140,241),(-140,225),(-158,217),(-142,199),(-161,213),(-175,202),(-166,217)],[(170,234),(150,240),(134,244),(134,233),(148,230),(145,221),(137,205),(153,218)]]; wm=np.zeros(a.shape,np.uint8)
for q in WG: cv2.fillPoly(wm,[np.array([((x+754)*TK*16,(712-z)*TK*16) for x,z in q],np.int32)],255,cv2.LINE_AA,4)
# (눈꼬리 자리는 도려내지 않음: 엔진이 속눈썹을 앞머리 위로 보여 줌)
save('hairF',nearest(p[...,:3],hok),-400,370,640,30,a,2)
# 더듬이
q=d['hairFront']; save('ahoge',nearest(q[...,:3],er(q[...,3],5)&(q[...,:3].max(2)>178)),-250,110,700,540,s=2)
# 얼굴 색 (눈·코 없는 원화 얼굴)
q=d['face']; fo=er(q[...,3],19); save('faceA',cv2.GaussianBlur(nearest(q[...,:3],fo),(0,0),1.2),-200,200,470,-20)
# 목 (턱 그림자 포함)
nm=np.zeros(q.shape[:2],np.uint8); cv2.fillPoly(nm,[np.array([((x+754)*TK,(712-z)*TK) for x,z in [(-68,24),(-64,-16),(0,-22),(60,-16),(104,-6),(104,46),(62,18),(24,-10),(0,-19),(-22,-15),(-44,5)]],np.int32)],1)
save('neckA',cv2.GaussianBlur(nearest(neu[...,:3],nm>0),(0,0),2),-90,120,170,-150)
# 뒷머리 색 참고 + 끈·참·핀 윤곽
def card(n,pad=6):
    p=d[n]; a=(p[...,3]>120).astype(np.uint8); ys,xs=np.nonzero(a); c=max(cv2.findContours(a,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); c=cv2.approxPolyDP(c,1.3,True)[:,0]; x0,x1,z1,z0=xs.min()/TK-754-pad,xs.max()/TK-754+pad,712-ys.min()/TK+pad,712-ys.max()/TK-pad; save(n,nearest(p[...,:3],p[...,3]>200),x0,x1,z1,z0,s=2); J[n].append([[float(x/TK-754),float(712-y/TK)] for x,y in c])
for n in('tagL1','tagL2','tagR','cordL','cordR','charm','pin'): card(n)
for k,b in(('L',(-250,-60,-25,-250)),('R',(55,270,-25,-250))): p=d['phone'+k]; save('phone'+k,nearest(p[...,:3],er(p[...,3],5)),*b,s=2)
json.dump(J,open('art.json','w'))
print({k:cv2.imread(D+k+'.png',-1).shape for k in J})
