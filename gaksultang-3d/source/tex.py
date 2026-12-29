import cv2,numpy as np,sys
D=sys.argv[1]+'/d3/tex/'; hexc=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)],float)
def save(n,a): cv2.imwrite(D+n,np.clip(a[...,[2,1,0]+([3] if a.shape[2]==4 else [])],0,255).astype(np.uint8))
def ramp(t,st):
    st=[(p,hexc(c)) for p,c in st]; return np.stack([np.interp(t,[p for p,_ in st],[c[i] for _,c in st]) for i in range(3)],-1)
mix=lambda a,b,t:a+(b-a)*np.clip(t,0,1)[...,None]
def crv(P,n=40):
    P=np.array(P,float); t=np.linspace(0,len(P)-1,n); i=np.minimum(t.astype(int),len(P)-2); u=(t-i)[:,None]; g=lambda k:P[np.clip(k,0,len(P)-1)]; a,b,c,d=g(i-1),g(i),g(i+1),g(i+2); return .5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(3*b-a-3*c+d)*u**3)
# 얼굴: 가로 = 각도 -95..95, 세로 = z 480..-20
H,W=1024,1024; yy,xx=np.mgrid[0:H,0:W]; ph=(xx/W-.5)*190; z=480-yy/H*500; x=np.sin(np.radians(np.clip(ph,-90,90)))*184
f=np.ones((H,W,3))*hexc('#fff0ec'); g=lambda cx,cz,rx,rz,p=1:np.exp(-(((x-cx)/rx)**2+((z-cz)/rz)**2)**p)
for s in(-1,1):
    f=mix(f,hexc('#fbb9b8'),g(s*118,158,48,26)*.55); f=mix(f,hexc('#f3a7a6'),g(s*140,232,36,18)*.35)
f=mix(f,hexc('#f6c9c6'),np.clip((np.abs(ph)-52)/40,0,1)*.55); f=mix(f,hexc('#ffffff'),g(-10,150,9,10,3)); f=mix(f,hexc('#f3b7b2'),g(1,60,15,5)*.6)
f=mix(f,hexc('#f2b8b8'),np.clip((34-z)/50,0,1)*.4)

import os,json
CT=np.array([float(v) for v in re.search(r"CT=np.array\(\[(.*?)\]",open('p1_head.py',encoding='utf8').read()).group(1).split(',')]) if (re:=__import__('re')) else 0
CZ=452-8*np.arange(len(CT)); lo=np.interp(z,CZ[::-1],CT[::-1]); up=198*np.sqrt(np.clip(1-((np.maximum(z,330)-330)/262)**2,1e-6,1)); k=np.clip((z-215)/105,0,1); k=k*k*(3-2*k); Wz=lo*(1-k)+up*k
if os.path.exists(D+'faceA.png'):
    J=json.load(open('art.json'))['faceA']; A=cv2.imread(D+'faceA.png')[...,::-1]; mx=(np.sin(np.radians(np.clip(ph,-90,90)))*Wz-J[0])/(J[1]-J[0])*A.shape[1]; my=(J[2]-z)/(J[2]-J[3])*A.shape[0]; P=cv2.remap(A,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(float); f=mix(P,hexc('#f7d5d3'),np.clip((np.abs(ph)-66)/26,0,1)*.45)
# 얼굴 굴곡 음영: 콧날 옆, 코밑, 아랫입술 밑, 눈두덩, 볼에서 턱으로 넘어가는 옆면
xw=np.sin(np.radians(np.clip(ph,-90,90)))*Wz; e=lambda cx,cz,rx,rz:np.exp(-((xw-cx)/rx)**2-((z-cz)/rz)**2)
f=mix(f,hexc('#eeb0ae'),np.clip(e(15,150,6,22)*.55+e(0,121,12,5)*.55+e(0,53,17,5)*.5+(e(-62,240,24,14)+e(62,240,24,14))*.35,0,1)); sd=np.clip((np.abs(ph)-44)/34,0,1)*np.clip((150-z+(np.abs(ph)-60)*1.6)/70,0,1); f=mix(f,hexc('#f0b9b6'),sd*.55); f=mix(f,hexc('#fffaf7'),(e(-88,142,24,16)+e(88,142,24,16))*.35+e(2,72,12,4)*.5+e(0,14,18,10)*.35)
f=mix(f,hexc('#ecb4b5'),np.clip((np.abs(ph)-87)/4,0,1)*np.clip((125-z)/40,0,1)); save('face.png',f); q=np.linspace(0,1,256)[:,None]*np.ones((1,8)); save('ink.png',ramp(q,[(0,'#1d0f16'),(.3,'#33222b'),(.62,'#57434c'),(.85,'#2c1820'),(1,'#1a0a10')]))
# 눈동자 (정사각, 반지름 = 0.48)
N=512; yy,xx=np.mgrid[0:N,0:N]; u=(xx/N-.5)/.48; v=(yy/N-.5)/.48; r=np.hypot(u,v); a=np.arctan2(v,u)
c=ramp((v+1)/2,[(0,'#2c0b16'),(.3,'#5a1424'),(.46,'#a8202e'),(.66,'#df3b40'),(.86,'#f3807a'),(1,'#f9aea2')])
c=mix(c,hexc('#ffd6c8'),(np.sin(a*30)>.3)*((r>.5)&(r<.85)&(v>0))*.05); c=mix(c,hexc('#ffd6c8'),np.clip(1-np.hypot(u,v-.72)/.62,0,1)*.7)
ring=np.hypot((u-.02)/.38,(v+.02)/.46); c=mix(c,hexc('#46081a'),np.clip(1-np.abs(ring-1)/.16,0,1)*.5); c=mix(c,hexc('#5c0a1a'),(ring<1)*np.clip(.75-.35*(v+.5),0,1))
c=mix(c,hexc('#2a0710'),np.clip((1-np.hypot((u-.02)/.16,(v+.0)/.34))*12,0,1)); c=mix(c,hexc('#2c0a16'),np.clip((1-np.hypot(u/1.1,(v+.98)/.86))*7,0,1)*.62)
c=mix(c,hexc('#43101d'),np.clip((r-.93)*30,0,1))
for hx,hy,rx,ry in((.04,-.40,.10,.15),(-.76,.18,.08,.09)): c=mix(c,hexc('#fffdfc'),np.clip((1-np.hypot((u-hx)/rx,(v-hy)/ry))*8,0,1))
save('iris.png',c)
t=np.linspace(0,1,256)[:,None]*np.ones((1,8)); save('white.png',ramp(t,[(0,'#b9a9bd'),(.28,'#e6dbe4'),(.55,'#fdfafa'),(1,'#fbeeee')]))
# 머리카락: 가로 = 가닥 폭, 세로 = 뿌리→끝
H,W=1024,256; yy,xx=np.mgrid[0:H,0:W]; u=xx/W; v=yy/H; rng=np.random.default_rng(3)
c=ramp(v,[(0,'#cfc7d8'),(.1,'#e0dae6'),(.25,'#efebf1'),(.6,'#eeeaf0'),(.85,'#eae1ea'),(1,'#dccfdc')])
n=np.zeros(W)
for k in(3,7,13,29): n+=np.sin(np.arange(W)/W*2*np.pi*k+rng.uniform(0,6))/k**.6
n/=np.abs(n).max(); edge=.06*n[None]+.0
c=mix(c,hexc('#fdfbff'),np.clip((.085-np.abs(v-.34-.055*n[None]))*40,0,1)*.85); c=mix(c,hexc('#fdfbff'),np.clip((.02-np.abs(v-.47-.05*n[None]))*60,0,1)*.6)
for i in range(9):
    p=rng.uniform(.08,.92); w=rng.uniform(.004,.012); v0=rng.uniform(.2,.5); v1=v0+rng.uniform(.25,.5); m=np.clip(1-np.abs(u-p-(v-.5)*.03)/w,0,1)*np.clip((v-v0)*8,0,1)*np.clip((v1-v)*8,0,1); c=mix(c,hexc('#b7a2c4' if i%3 else '#e2a9b8'),m*.6)
for i,(p,w,v0,v1,k,h) in enumerate(((.22,.10,.0,.42,.75,'#b8abc8'),(.70,.13,.05,.5,.6,'#bdb0cb'),(.42,.05,.45,1.1,.7,'#c3b0cd'),(.82,.09,.5,1.1,.75,'#b5a7c6'),(.12,.07,.55,1.1,.6,'#d9b9c8'),(.52,.08,.12,.55,.9,'#ffffff'),(.33,.05,.5,.95,.8,'#fffdff'),(.63,.04,.55,.9,.7,'#ffffff'))):   # 앞머리 원화처럼 굵은 명암 결
    m=np.clip(1.25-np.abs(u-p-(v-.5)*.10*(-1)**i)/w,0,1)*np.clip((v-v0)*7,0,1)*np.clip((v1-v)*7,0,1); c=mix(c,hexc(h),np.clip(m*2.2,0,1)*k*.8)
c=mix(c,hexc('#cfc3d8'),np.clip((np.abs(u-.5)-.36)/.14,0,1)*.7); c=c*np.array([1,.972,.99]); 
if os.path.exists(D+'hairF.png'):   # 원화 앞머리에서 떠낸 결: 앞머리와 뒷머리의 그림체를 같게
    J=json.load(open('art.json'))['hairF']; A=cv2.imread(D+'hairF.png',-1).astype(np.float32); hh,ww=A.shape[:2]; TX=lambda x:(x-J[0])/(J[1]-J[0])*ww; TY=lambda z:(J[2]-z)/(J[2]-J[3])*hh
    def lock(P,w,h=1024,n=256):   # 가닥 흐름을 따라 곧게 폄
        C=crv(P,h); d=np.gradient(C,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; q=np.stack([-d[:,1],d[:,0]],-1); t=np.linspace(-.5,.5,n)*w; return cv2.remap(A,TX(C[:,:1]+q[:,:1]*t).astype(np.float32),TY(C[:,1:]+q[:,1:]*t).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[...,2::-1]
    T_=[lock(p,w) for p,w in(([(-70,535),(-118,450),(-134,370),(-134,312)],66),([(-48,530),(-42,450),(-38,370),(-34,305)],66),([(-20,530),(48,450),(74,380),(80,318)],66),([(-80,530),(-150,450),(-185,370),(-190,300)],66))]
    c=np.concatenate(T_,1).astype(float); g=c.mean(2,keepdims=True); c=np.where(g<120,c*.35+np.array([150,132,158])*.65,c); c=mix(c,hexc('#cdbfd6'),np.clip((v[:,:1]-.72)/.28,0,1)*np.ones((1,1024))*.35); L_=c.astype(np.uint8); L2=np.concatenate([cv2.GaussianBlur(cv2.morphologyEx(L_[:,k:k+256],cv2.MORPH_CLOSE,np.ones((31,31),np.uint8)),(0,0),4) for k in range(0,1024,256)],1).astype(float); dk_=np.clip((L2.mean(2)-c.mean(2)-14)/16,0,1); dk_=cv2.GaussianBlur(cv2.dilate(dk_.astype(np.float32),np.ones((7,7))),(0,0),3); c=mix(c,L2,dk_*.92)   # 먹선 조각이 점 얼룩으로 남지 않게
save('hair.png',c); save('hairb.png',c*np.array([.84,.80,.86]))
t=np.linspace(0,1,256)[:,None]*np.ones((1,8)); save('neckg.png',ramp(t,[(0,'#f0c3c1'),(.3,'#f3cbc8'),(.62,'#fbe3de'),(1,'#fdebe6')]))
# 옷감 (흰 재킷: 접힌 그늘), 티셔츠 무늬
def fold(H,W,sx,sy,seed):
    r=np.random.default_rng(seed).normal(size=(H,W)); a=cv2.GaussianBlur(np.tile(r,(3,3)),(0,0),sigmaX=sx,sigmaY=sy)[H:2*H,W:2*W]; return a/a.std()
# 주름: 끝이 뾰족한 붓 자국 (모양을 입체 굴곡에도 그대로 씀)
def brush(m,P,w,v=255,side=0):   # side: 한쪽으로 치우친 그늘
    C=crv(P); d=np.gradient(C,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]+1e-9; q=np.stack([-d[:,1],d[:,0]],-1); t=np.linspace(0,1,len(C)); k=(np.sin(np.pi*t**.75)**.9)[:,None]*w/2; cv2.fillPoly(m,[np.round(np.vstack([C+q*k*(1+side),(C-q*k*(1-side))[::-1]])*16).astype(np.int32)],v,cv2.LINE_AA,4)
def paint(c,strokes,c1,c2,hi=None,wrap=0):
    H,W=c.shape[:2]; a=np.zeros((H,W),np.uint8); b=a.copy(); h=a.copy(); off=[(0,0)] if not wrap else [(x*W,y*H) for x in(-1,0,1) for y in(-1,0,1)]
    for P,w in strokes:
        for o in off: Q=np.array(P,float)+o; brush(a,Q,w,side=.3); brush(b,Q*.0+crv(Q,len(Q)),w*.34,side=-.5); brush(h,Q+[w*.55,-w*.15],w*.22)
    g=lambda m,k:cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),k)
    if hi: c=mix(c,hexc(hi),g(h,1.6)*.8)
    return mix(mix(c,hexc(c1),g(a,1.5)*.92),hexc(c2),g(b,1.5)*.8),g(a,9)
R_=np.random.default_rng(21); H=W=1024; st=[]
for i in range(15):
    x,y=R_.uniform(0,W),R_.uniform(0,H); an=R_.normal(0,.38)+np.pi/2; L_=R_.uniform(170,430); b_=R_.normal(0,.22); st.append(([(x,y),(x+L_*.5*np.cos(an+b_),y+L_*.5*np.sin(an+b_)),(x+L_*np.cos(an-b_),y+L_*np.sin(an-b_))],R_.uniform(20,50)))
c,_=paint(np.ones((H,W,3))*hexc('#fbf8fc'),st,'#e6deee','#d3c8de',wrap=1); save('cloth.png',c)
# 등판: 가로 s(-660~660), 세로 z(-180~-1360), 1.2배
H,W=1416,1584; tp=lambda P:[((x+660)*1.2,(-180-z)*1.2) for x,z in P]; st=[]
for s_ in(-1,1):
    for P,w in [([(420,-400),(330,-520),(190,-590)],44),([(430,-470),(350,-640),(235,-740)],38),([(395,-330),(290,-420),(120,-455)],30),([(470,-840),(350,-930),(205,-960)],40),([(520,-880),(430,-1040),(320,-1130)],46),([(560,-560),(540,-700),(480,-790)],34),([(330,-1335),(322,-1220),(350,-1085)],40),([(210,-1340),(196,-1230),(214,-1140)],30),([(470,-1330),(470,-1230),(510,-1120)],38),([(110,-1330),(120,-1200),(80,-1020)],30),([(600,-900),(585,-1060),(600,-1200)],36),([(80,-640),(100,-740),(70,-770)],22),([(300,-845),(180,-890),(60,-880)],26)]: st.append((tp([(s_*x*(1+.03*s_),z+s_*9) for x,z in P]),w*1.2))
c,mk=paint(np.ones((H,W,3))*hexc('#fbf8fc'),st,'#d9cee5','#bdafce',hi='#ffffff')
def ln(P,w,col): cv2.polylines(c_,[np.round(np.array(tp(P))*16).astype(np.int32)],False,col,int(w),cv2.LINE_AA,4)
c_=np.ascontiguousarray(c.astype(np.float32)); G1,G2=(186,172,198),(214,60,70)
ln([(-560,-372),(-300,-398),(0,-410),(300,-398),(560,-372)],3,G1)
for z in(-392,):
    for x in range(-540,541,22): ln([(x,z-24+abs(x)*.05),(x+11,z-24+abs(x)*.05)],2,(205,120,130))
for x in(-430,430): ln([(x,-300),(x*1.02,-800),(x*1.03,-1300)],3,G1)
ln([(-660,-1282),(0,-1290),(660,-1282)],3,G1)
for x in range(-650,651,22): ln([(x,-1300),(x+11,-1300)],2,(205,120,130))
# 등 가운데 각설탕 무늬
hx=lambda r,k0=0:[(r*math.sin(math.radians(60*k)),-590+r*math.cos(math.radians(60*k))) for k in range(6)]
import math
cv2.fillPoly(c_,[np.round(np.array(tp(hx(104)))*16).astype(np.int32)],(46,38,44),cv2.LINE_AA,4); cv2.fillPoly(c_,[np.round(np.array(tp(hx(94)))*16).astype(np.int32)],(250,247,251),cv2.LINE_AA,4)
q=hx(94); o=(0,-590); cv2.fillPoly(c_,[np.round(np.array(tp([o,q[1],q[2],q[3]]))*16).astype(np.int32)],(222,212,230),cv2.LINE_AA,4); cv2.fillPoly(c_,[np.round(np.array(tp([o,q[3],q[4],q[5]]))*16).astype(np.int32)],(236,229,241),cv2.LINE_AA,4)
for k in(1,3,5): ln([o,q[k]],5,(178,32,43))
save('backA.png',c_.astype(float)); cv2.imwrite(D+'back_h.png',(mk*255).astype(np.uint8))
# 바지: 가로 = 둘레(안쪽 솔기→앞→바깥→뒤), 세로 = 허리→발목
H,W=2048,1024; st=[]; w0=lambda P:[(x*W,y*H) for x,y in P]
for P,w in [([(.10,.03),(.25,.07),(.36,.15)],40),([(.05,.07),(.18,.13),(.24,.22)],34),([(.50,.05),(.46,.14),(.50,.25)],30),([(.95,.05),(.84,.10),(.72,.12)],36),([(.93,.10),(.80,.17),(.70,.19)],30),([(.30,.24),(.27,.33),(.31,.41)],30),([(.62,.22),(.60,.32),(.56,.40)],28),
  ([(.05,.44),(.18,.455),(.33,.435)],38),([(.08,.49),(.22,.485),(.36,.505)],34),([(.55,.45),(.44,.47),(.36,.46)],28),([(.98,.45),(.84,.47),(.68,.455)],40),([(.96,.495),(.82,.49),(.66,.51)],36),([(.30,.52),(.27,.61),(.32,.70)],30),([(.62,.54),(.66,.63),(.60,.72)],28),([(.88,.55),(.84,.64),(.88,.72)],28),
  ([(.02,.79),(.17,.815),(.36,.79)],42),([(.60,.80),(.48,.83),(.30,.835)],38),([(.05,.865),(.24,.885),(.44,.86)],46),([(.70,.86),(.55,.90),(.38,.90)],40),([(.03,.925),(.20,.95),(.42,.93)],44),([(.98,.80),(.82,.83),(.66,.805)],42),([(.99,.88),(.84,.905),(.64,.885)],46),([(.97,.945),(.80,.96),(.60,.945)],40)]: st.append((w0(P),w*1.15))
c,mk=paint(np.ones((H,W,3))*hexc('#3d353c'),st,'#29222a','#1c171c',hi='#574d57'); c_=np.ascontiguousarray(c.astype(np.float32))
for x in(.005,.995): cv2.line(c_,(int(x*W),0),(int(x*W),H),(24,20,24),4,cv2.LINE_AA)
for x in(.24,): cv2.line(c_,(int(x*W),int(.02*H)),(int(x*W),int(.99*H)),(48,41,47),2,cv2.LINE_AA)
save('pants.png',c_.astype(float)); cv2.imwrite(D+'pants_h.png',(mk*255).astype(np.uint8)); H=W=1024
yy,xx=np.mgrid[0:H,0:W]; X=(xx/W-.5)*800; Z=-yy/H*1400; k=fold(H,W,20,70,4); c=np.ones((H,W,3))*hexc('#352c31'); c=mix(c,hexc('#282126'),np.clip((k-.5)*4,0,1)*.9); c=mix(c,hexc('#453a41'),np.clip((k-1.7)*5,0,1)*.7)
rng=np.random.default_rng(8); n=fold(H,W,5,5,6)
for i in range(-3,4):
    for j in range(-2,3):
        d=abs(i)*.8+abs(j)
        if (i+j)%2==0 and d<=3.4: x0=i*62;z0=-520+j*58; m=(np.abs(X-x0)<31)*(np.abs(Z-z0)<29); c=mix(c,hexc('#b3202b'),m*np.clip(1.25-d*.28+n*.22,0,1))
save('shirt.png',c)

# 홍조·빗금·눈물 (투명 그림)
H,W=128,256; yy,xx=np.mgrid[0:H,0:W]; u=(xx+.5)/W*2-1; v=(yy+.5)/H*2-1
def rgba(n,c,a): cv2.imwrite(D+n,np.dstack([np.ones((*a.shape,1))*hexc(c)[None,None,::-1],a*255]).astype(np.uint8))
rgba('blush.png','#ff7f92',np.clip(1-np.hypot(u,v),0,1)**1.1*.95)
rgba('hatch.png','#e8566f',np.clip(sum(np.clip((.055-np.abs(u-o+v*.22))*18,0,1) for o in(-.5,0,.5))*np.clip((.8-np.abs(v))*9,0,1),0,1))
# 눈물: 가로 105px(바깥→안쪽), 세로 93px. 둥근 막대를 부드럽게 이어 붙인 모양
W=H=512; yy,xx=np.mgrid[0:H,0:W]; X_=(xx+.5)/W*105; Y_=(yy+.5)/H*93; d=np.full((H,W),99.)
for x0,y0,r0,x1,y1,r1 in((15,5,2.2,34,6,4.2),(34,6,4.2,70,6,4),(70,6,4,92,5,2),(32,7,4,29,30,2.5),(29,30,2.5,31,50,2.6),(31,50,2.6,29.5,66,4.8),(12,8,1.8,7.5,19,3.8)):
    t=np.clip(((X_-x0)*(x1-x0)+(Y_-y0)*(y1-y0))/((x1-x0)**2+(y1-y0)**2),0,1); q=np.hypot(X_-x0-(x1-x0)*t,Y_-y0-(y1-y0)*t)-(r0+(r1-r0)*t); h=np.clip(.5+.5*(d-q)/2.4,0,1); d=d*(1-h)+q*h-2.4*h*(1-h)
in_=np.clip(.5-d*2.2,0,1); rim=np.exp(-((d+.75)/.75)**2); hi=np.zeros((H,W))
for x0,y0,rx,ry in((40,5.5,9,1.1),(66,5.4,3,1),(28.2,63.5,1.3,2.4),(28.6,24,.7,9),(6.6,17,1,1.8)): hi=np.maximum(hi,np.clip(1.6-1.6*np.hypot((X_-x0)/rx,(Y_-y0)/ry),0,1))
c=np.ones((H,W,1))*hexc('#d3ecff'); c=c*(1-rim[...,None])+hexc('#6fa6d8')*rim[...,None]; c=c*(1-hi[...,None])+255*hi[...,None]; a=in_*np.maximum(np.maximum(.62,rim*.92),hi)
cv2.imwrite(D+'tear.png',np.dstack([c[...,::-1],a*255]).clip(0,255).astype(np.uint8))
