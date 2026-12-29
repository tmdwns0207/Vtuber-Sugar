import bpy,sys,math,os
import numpy as np
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector
S=sys.argv[sys.argv.index('--')+1]; T=S+'/d3/tex/'; U=0.0004
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; TK=1.2003
lerp=lambda a,b,t:a+(b-a)*t
def ss(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
# ------------------------------------------------ 재질
def img(n): i=bpy.data.images.load(T+n); return i
def mat(name,tex=None,col=(1,1,1),shade=(.8,.72,.86),th=.42,soft=.05,flat=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; L=m.node_tree.links; n.clear(); o=n.new('ShaderNodeOutputMaterial'); e=n.new('ShaderNodeEmission'); L.new(e.outputs[0],o.inputs[0]); m.use_backface_culling=False
    if tex: t=n.new('ShaderNodeTexImage'); t.image=img(tex); t.extension='REPEAT' if tex in('cloth.png','pants.png') else 'EXTEND'; c=t.outputs[0]
    else: t=n.new('ShaderNodeRGB'); t.outputs[0].default_value=(*[((v+.055)/1.055)**2.4 if v>.04 else v/12.92 for v in col],1); c=t.outputs[0]
    if flat: L.new(c,e.inputs[0]); return m
    d=n.new('ShaderNodeBsdfDiffuse'); s=n.new('ShaderNodeShaderToRGB'); r=n.new('ShaderNodeValToRGB'); L.new(d.outputs[0],s.inputs[0]); L.new(s.outputs[0],r.inputs[0]); r.color_ramp.elements[0].position=th; r.color_ramp.elements[1].position=th+soft
    x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; k=n.new('ShaderNodeMix'); k.data_type='RGBA'; L.new(r.outputs[0],k.inputs[0]); k.inputs[6].default_value=(*[v**2.2 for v in shade],1); k.inputs[7].default_value=(1,1,1,1)
    L.new(c,x.inputs[6]); L.new(k.outputs[2],x.inputs[7]); L.new(x.outputs[2],e.inputs[0]); return m
import json
ART=json.load(open(S+'/d3/art.json'))
def amat(n,alpha=False,sh=(.90,.86,.93),th=.18):
    if 'a_'+n in bpy.data.materials: return bpy.data.materials['a_'+n]
    m=mat('a_'+n,n+'.png',shade=sh,th=th,soft=.12)
    if alpha:
        N=m.node_tree.nodes;L=m.node_tree.links; o=next(q for q in N if q.type=='OUTPUT_MATERIAL'); e=next(q for q in N if q.type=='EMISSION'); t=next(q for q in N if q.type=='TEX_IMAGE'); x=N.new('ShaderNodeMixShader'); tr=N.new('ShaderNodeBsdfTransparent'); g=N.new('ShaderNodeMath'); g.operation='GREATER_THAN'; g.inputs[1].default_value=.5; L.new(t.outputs[1],g.inputs[0]); L.new(g.outputs[0],x.inputs[0]); L.new(tr.outputs[0],x.inputs[1]); L.new(e.outputs[0],x.inputs[2]); L.new(x.outputs[0],o.inputs[0])
    return m
def puv(n,V): V=np.asarray(V,float).reshape(-1,3); x0,x1,z1,z0=ART[n][:4]; return np.stack([(V[:,0]-x0)/(x1-x0),(V[:,2]-z0)/(z1-z0)],-1)
def out_mat(name,col):
    m=mat(name,None,col,flat=True); m.use_backface_culling=True; return m
def mesh(name,V,F,m,uv=None,smooth=True,ol=0,olm=None,vg=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(np.array(v)*U) for v in V],[],F); me.materials.append(m); me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    if uv is not None: l=me.uv_layers.new(name='UVMap'); idx=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',idx); l.data.foreach_set('uv',np.asarray(uv,float)[idx].ravel())
    o=bpy.data.objects.new(name,me); sc.collection.objects.link(o)
    if ol: me.materials.append(olm); q=o.modifiers.new('outline','SOLIDIFY'); q.thickness=ol*U; q.offset=1; q.use_flip_normals=True; q.material_offset=1; q.use_rim=False
    return o
SKIN=mat('skin','face.png',shade=(.97,.86,.87),th=.22,soft=.10); INK=mat('ink',None,(.16,.06,.09),flat=True); LASH=mat('lash','ink.png',flat=True); WING=mat('wing',None,(.16,.06,.09),flat=True); NECK=mat('neckm','neckg.png',shade=(.97,.86,.87),th=.22,soft=.1); HAIR=mat('hair','hair.png',shade=(.88,.85,.91),th=.34,soft=.07); CAP=mat('cap',None,(.83,.79,.87),flat=True)
OL=out_mat('outline',(.20,.14,.21)); OLS=out_mat('outline_skin',(.30,.12,.17)); WHITE=mat('eyewhite','white.png',flat=True); IRIS=mat('iris','iris.png',flat=True); MOUTH=mat('mouth',None,(.45,.10,.16),flat=True); TEETH=mat('teeth',None,(1,.98,.97),flat=True); TONG=mat('tongue',None,(.90,.47,.49),flat=True); TONG2=mat('tongue2',None,(.93,.50,.52),shade=(.90,.72,.76)); TGL=mat('tonguel',None,(.74,.27,.33),flat=True); BROW=mat('brow',None,(.80,.72,.78),flat=True); CREASE=mat('crease',None,(.62,.33,.37),flat=True)
# ------------------------------------------------ 머리 표면 (px 단위: x 오른쪽, z 위(턱=0), y 뒤(+))
CT=np.array([110.1,116.5,123.3,130.3,136.5,142.9,148.9,154.5,159.8,164.6,168.2,170.8,172.7,175.0,177.3,179.3,180.6,181.4,182.2,183.3,184.2,184.2,183.1,181.5,180.1,178.9,177.8,177.3,177.1,177.0,176.5,175.5,174.5,173.2,171.8,170.5,168.7,166.8,165.0,162.3,159.7,157.0,153.3,149.7,146.0,141.0,136.0,129.5,122.5,114.5,106.0,97.0,87.5,77.5,67.5,57.0,46.0,31.0,8.0])
CZ=452-8*np.arange(len(CT))
Zf=np.arange(452,-12.5,-1.); Tf=np.interp(Zf,CZ[::-1],CT[::-1]); q_=np.interp(Zf,[-12,-11,-9,-6,-2,3,10,18,28],[7,16,25,33,41,49,58,67,77.5]); Tf=np.where(Zf<28,q_,Tf); k_=np.exp(-np.linspace(-2,2,15)**2); k_/=k_.sum(); Tf=np.where((Zf>14)&(Zf<200),np.convolve(np.pad(Tf,7,mode='edge'),k_,'valid'),Tf)   # 부드러운 턱선
def Wd(z):
    z=np.asarray(z,float); lo=np.interp(z,Zf[::-1],Tf[::-1]); up=198*np.sqrt(np.clip(1-((np.maximum(z,330)-330)/262)**2,1e-6,1)); return lerp(lo,up,ss(215,320,z))
PZ=[-12,0,14,40,60,84,118,150,190,215,250,300,360,430,500,550,580,592]; PF=[136,153,164,168,171,175,179,182,178,178,186,192,190,176,138,92,45,0]
BZ=[-12,0,30,60,100,150,200,330]; BB=[-116,-96,-34,22,72,126,172,222]
YC=[(-12,124),(0,122),(60,75),(110,25),(160,0)]
def Fr(z): return np.interp(z,PZ,PF)
def Bk(z): z=np.asarray(z,float); return np.where(z<330,np.interp(z,BZ,BB),222*np.sqrt(np.clip(1-((np.maximum(z,330)-330)/262)**2,0,1)))
def surf(ph,z,off=0):
    ph=np.asarray(ph,float); z=np.asarray(z,float); c=np.cos(ph); s=np.sin(ph); w=Wd(z); yc=np.interp(z,[a for a,_ in YC],[b for _,b in YC]); x=(w+off)*s
    f=np.sign(c)*np.abs(c)**lerp(1.12,.8,ss(235,330,z)); y=np.where(c>0,-yc-(Fr(z)-yc+off)*f,-yc-(Bk(z)+yc+off)*c)
    G=lambda cx,cz,rx,rz:np.exp(-((np.abs(x)-cx)/rx)**2-((z-cz)/rz)**2)
    # 얼굴 굴곡(앞으로 나온 정도): 콧등·코끝, 윗입술·아랫입술, 입술 밑 오목, 턱끝, 볼, 눈두덩 오목, 눈썹뼈
    y=y-(24*G(0,137,12,np.where(z>137,20,10))+13*G(0,172,10,30)+6.5*G(0,88,24,8)+5.5*G(0,67,20,7)-4*G(0,46,24,10)+9*G(0,12,30,18)+8*G(92,128,42,34)-9*G(92,216,44,26)+5*G(80,268,60,18))*(c>0)
    z=z+np.maximum(112-z,0)*.50*ss(0,150,y+yc)*(c<0)
    z=np.where(z<172,172-(172-z)*.86,z)   # 아래 얼굴을 짧게
    return np.stack(np.broadcast_arrays(x,y,z),-1)
def front(x,z,off=0): z=np.asarray(z,float); return surf(np.arcsin(np.clip(np.asarray(x,float)/Wd(z),-.999,.999)),z,off)
# ------------------------------------------------ 눈·입 곡선 (벡터 모델 수치)
def cv(xs,ys): return np.stack([np.array(xs)/TK-754,712-np.array(ys)/TK],-1)
E=[dict(out=-1,xs=[702,720,738,757,776,796,815,832,848],top=[583,574,568.5,565.5,565,567,572,582,605],lid=[588,585,580.5,578,577.5,578.5,582,590,605],low=[590,610,624,631,634,634.5,632,623,606],shut=[613,619.5,623,625,625.5,625,622.5,618.5,612],iris=(790,599,39.5,37),wing=[[694,588],[708,581],[724,574],[724,588],[720,596],[729,613],[716,603],[706,593]],crease=[[712,570],[738,557],[774,552.5],[812,556],[838,570]]),
   dict(out=1,xs=[953,969,987,1006,1025,1044,1063,1081,1098],top=[600,578,566,560,557,557,560,566,575.5],lid=[600,588,578.5,573.5,571,570.5,572,575.5,581],low=[601,616,625,627.5,628,627,621,607,583],shut=[606,611,613.5,614.5,614,612.5,609,604.5,598],iris=(1018,594,36.5,36),wing=[[1107,576.5],[1094,572],[1078,566],[1077,580],[1081,588],[1071,607],[1083,597],[1095,585]],crease=[[962,568],[985,552],[1022,546.5],[1060,549],[1090,560]])]
def cr(P,n):   # Catmull-Rom
    P=np.asarray(P,float); t=np.linspace(0,len(P)-1,n); i=np.minimum(t.astype(int),len(P)-2); u=(t-i)[:,None]; g=lambda k:np.where((k<0)[:,None],2*P[0]-P[1],np.where((k>=len(P))[:,None],2*P[-1]-P[-2],P[np.clip(k,0,len(P)-1)])); a,b,c,d=g(i-1),g(i),g(i+1),g(i+2)
    return .5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(3*b-a-3*c+d)*u**3)
NE=25
for e_ in E: e_['lid']=[v+4.5*math.sin(math.pi*(j+.5)/9) for j,v in enumerate(e_['lid'])]; e_['low']=[v-1.5*math.sin(math.pi*j/8) for j,v in enumerate(e_['low'])]
def eye(e,o,happy=0,tilt=0,sqz=0):
    k=np.arange(9); bump=np.sin(np.pi*k/8); shut=np.array(e['shut'])-happy*(37*bump**.8-9)+(1-happy)*bump*1.5; w=o
    low=lerp(shut+.5,np.array(e['low'])-sqz*11*bump,ss(0,.35,w)); inn=k/8 if e['out']<0 else 1-k/8; lid=np.minimum(lerp(shut,np.array(e['lid'])+tilt*13*(inn-.45),w),low-.3*bump); th=(np.array(e['lid'])-e['top'])*lerp(.55,1,w); top=lid-th-(1-w)*1.2*bump
    return [cr(cv(e['xs'],a),NE) for a in(lid,low,top)]
def mouth(W=40,lift=3,top=0,hgt=.8,sq=.6,cz=77,wav=0,tl=0,cx=0,tt=0,fang=1):
    n=17; u=np.linspace(-1,1,n); x=.8+W*u; a=np.abs(u); up=cz+lift*a**1.7-top*(1-a**2)+wav*np.sin(u*3*np.pi)*(1-a**6); lo=up*(a**4)+(1-a**4)*(cz-hgt+lift*.2*a) ; bl=(1-a**(2+2*sq))**(1/1.25); lo=up-(up-(cz-hgt))*bl; lo=np.minimum(lo,up-.35*(1-a**6)); return np.stack([x+cx,up+tl*u],-1),np.stack([x+cx,lo+tl*u],-1)
POSE=dict(neutral={},blink_L=dict(o=(1,0)),blink_R=dict(o=(0,1)),happy=dict(o=(0,0),h=1,m=dict(W=38,lift=13,top=0,hgt=35,sq=.12,cz=86),jaw=5,brow=9,fang=.45),aa=dict(m=dict(W=37,lift=2,hgt=38),jaw=9),ih=dict(m=dict(W=44,lift=3,hgt=13,sq=1),jaw=3),ou=dict(m=dict(W=17,lift=0,top=-5,hgt=14),jaw=3),ee=dict(m=dict(W=43,lift=4,hgt=20,sq=1),jaw=5),surprised=dict(o=(1.14,1.14),m=dict(W=16,lift=0,top=-5,hgt=22),brow=14,jaw=5),angry=dict(o=(.88,.88),tilt=1.8,sqz=.6,bt=1.7,bw=1.9,m=dict(W=37,lift=-9,hgt=12,sq=1.6,cz=84,tt=1,fang=(0,.55)),brow=-17),sad=dict(o=(.8,.8),tilt=-1,m=dict(W=30,lift=-8,hgt=1),brow=4),relaxed=dict(o=(0,0),h=.75,m=dict(W=46,lift=8),brow=4),lookLeft=dict(look=(12,0)),lookRight=dict(look=(-12,0)),lookUp=dict(look=(0,8)),lookDown=dict(look=(0,-8)),oh=dict(m=dict(W=24,lift=0,top=-6,hgt=30),jaw=8),
    # 조작 패널용 세부 표정 (VRM custom 표정)
    joyLeft=dict(o=(1,0),h=1),joyRight=dict(o=(0,1),h=1),eyeWide=dict(o=(1.2,1.2)),eyeSquint=dict(sqz=1),lidAngry=dict(tilt=1.9,bt=0,sqz=.7,o=(.94,.94)),lidSad=dict(tilt=-1,bt=0,o=(.95,.95)),pupilSmall=dict(pu=.55),
    browUp=dict(brow=14),browAngry=dict(bt=1.7,bw=1.9,brow=-17),browSad=dict(bt=-1.3,bw=1.3,brow=3),mouthSmile=dict(m=dict(W=45,lift=11)),mouthFrown=dict(m=dict(W=33,lift=-8,hgt=1)),mouthWavy=dict(m=dict(W=34,lift=0,wav=4.5)),
    mouthLaugh=dict(m=dict(W=38,lift=13,top=0,hgt=35,sq=.12,cz=86),jaw=5,fang=.45),tongueOut=dict(to=1),
    mouthGrin=dict(m=dict(W=41,lift=11,top=0,hgt=29,sq=.15,cz=85,tl=4.5,cx=3,fang=(0,.8)),jaw=4),mouthSnarl=dict(m=dict(W=37,lift=-9,hgt=12,sq=1.6,cz=84,tt=1,fang=(0,.55)),jaw=1),mouthSad=dict(m=dict(W=35,lift=-8,hgt=1,cz=80,wav=2)),mouthTease=dict(m=dict(W=43,lift=13,hgt=17,sq=.3,cz=85,fang=(0,.7)),jaw=3),cheekPuff=dict(puff=1,m=dict(W=30,lift=1)))
def curves(p): h=p.get('h',0); o=p.get('o',(1,1)); return [eye(E[i],o[i],h if o[i]<.5 else 0,p.get('tilt',0),p.get('sqz',0)) for i in(0,1)],mouth(**p.get('m',{}))
def strip(A,B,off): n=len(A); V=np.vstack([front(A[:,0],A[:,1],off),front(B[:,0],B[:,1],off)]); return V,[(i,i+1,n+i+1,n+i) for i in range(n-1)]
def wide(P,W):
    P=np.asarray(P,float); d=np.gradient(P,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]+1e-9; q=np.stack([-d[:,1],d[:,0]],-1)*np.asarray(W)[:,None]/2; return P+q,P-q
# ------------------------------------------------ 얼굴 그물망 (눈·입 구멍을 뚫은 삼각망)
KS=3.2; base=curves({}); loops=[np.vstack([a[0],a[1][-2:0:-1]]) for a in base[0]]+[np.vstack([base[1][0],base[1][1][-2:0:-1]])]
def s_of(p): return np.degrees(np.arcsin(np.clip(p[:,0]/Wd(p[:,1]),-1,1)))*KS
def inside(q,P):
    x,y=q[:,0],q[:,1]; c=np.zeros(len(q),bool); j=len(P)-1
    for i in range(len(P)): t=((P[i,1]>y)!=(P[j,1]>y))&(x<(P[j,0]-P[i,0])*(y-P[i,1])/(P[j,1]-P[i,1]+1e-12)+P[i,0]); c^=t; j=i
    return c
lp=[np.stack([s_of(L),L[:,1]],-1) for L in loops]; pts=[]; ed=[]
for L in lp: b=sum(map(len,pts)); pts.append(L); ed+=[(b+i,b+(i+1)%len(L)) for i in range(len(L))]
con=np.vstack(pts); g=[]
g+=[(s,-12.) for s in np.arange(-280,281,28)]
for z in np.arange(28,268,8): g+=[(s+(4 if int(z/8)%2 else 0),z) for s in np.arange(-200,201,8)]
for z in(-9.,-5.,0.,6.,13.,20.): g+=[(s,z) for s in np.arange(-280,281,28)]
for z in np.concatenate([np.arange(-12,268,16),np.arange(268,592,18),[591.5]]):
    for s in np.linspace(-576,576,65):
        if (abs(s)>206 and (z>=28 or abs(s)>290)) or z>=268: g.append((s,z))
g=np.array(g); d=np.sqrt(((g[:,None]-con[None])**2).sum(-1)).min(1); g=g[d>5]; g=g[~np.any([inside(g,L) for L in lp],axis=0)]
P2=np.vstack([con,g]); r=delaunay_2d_cdt([Vector(p) for p in P2],ed,[],0,1e-5); P2=np.array([tuple(v) for v in r[0]]); F=[f for f in r[2]]; cen=np.array([P2[list(f)].mean(0) for f in F]); hole=np.any([inside(cen,L) for L in lp],axis=0); F=[f for f,h in zip(F,hole) if not h]
fz=P2[:,1]; fx=np.sin(np.radians(P2[:,0]/KS))*Wd(fz); fr=np.abs(P2[:,0]/KS)<80
def facepts(p):
    cs=curves(p); D=np.zeros((len(P2),2)); X=np.stack([fx,fz],-1)
    for i in range(3):
        a=loops[i]; q=cs[0][i] if i<2 else cs[1]; b=np.vstack([q[0],q[1][-2:0:-1]]); mv=b-a
        if np.abs(mv).max()<1e-6: continue
        dd=np.sqrt(((X[:,None]-a[None])**2).sum(-1)); dm=dd.min(1); w=1/(dd+.05)**3; R=30 if i<2 else 58
        if i==2:   # 윗입술 위 피부는 윗입술만, 아랫입술 아래 피부는 아랫입술만 따라감
            mid=(base[1][0][:,1]+base[1][1][:,1])/2; bl=X[:,1]<np.interp(X[:,0],base[1][0][:,0],mid); up_=np.arange(len(a))<17; lo_=~up_; lo_[[0,16]]=True; w=np.where(bl[:,None],w*lo_,w*up_)
        D+=((w[...,None]*mv[None]).sum(1)/w.sum(1)[:,None])*((1-ss(0,R,dm))*fr)[:,None]
    x=fx+D[:,0]; z=fz+D[:,1]; y=surf(np.radians(P2[:,0]/KS),fz); V=y.copy(); m=(np.abs(D).sum(1)>1e-6); V[m]=front(x[m],z[m]); j=p.get('jaw',0); V[:,2]-=j*(1-ss(20,95,fz))*(ss(60,-60,V[:,1])); g_=p.get('puff',0)*np.exp(-((np.abs(V[:,0])-98)/44)**2-((V[:,2]-82)/34)**2)*(V[:,1]<20); V[:,0]+=np.sign(V[:,0])*23*g_; V[:,1]-=13*g_; return V
OBJ=[]   # (이름, 자세→정점)
def keyed(name,fn,F,m,uv=None,ol=0,olm=None,smooth=True):
    o=mesh(name,fn({}),F,m,uv,smooth,ol,olm); o.shape_key_add(name='Basis'); b=fn({})
    for k,p in POSE.items():
        if k=='neutral': continue
        V=fn(p)
        if np.abs(V-b).max()<1e-4: continue
        s=o.shape_key_add(name=k); s.data.foreach_set('co',(V*U).ravel()); s.value=0
    return o
face=keyed('face',facepts,F,SKIN,np.stack([(P2[:,0]/KS+95)/190,(fz+20)/500],-1),ol=3.2,olm=OLS)
def egg(o):
    me=o.data; c=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',c); c=c.reshape(-1,3)/U; n=np.stack([c[:,0]/200**2*200,(c[:,1]-20)/200,(c[:,2]-250)/420],-1); n/=np.linalg.norm(n,axis=1)[:,None]; 
    a_,z_=np.radians(P2[:,0]/KS),fz; v=np.cross(surf(a_+.02,z_)-surf(a_-.02,z_),surf(a_,z_+3)-surf(a_,z_-3)); v/=np.linalg.norm(v,axis=1)[:,None]+1e-9; k=(.42*(1-ss(230,300,fz))*ss(22,62,fz)*(1-ss(62,84,np.degrees(np.abs(a_)))))[:,None]; n=n*(1-k)+v*k; n/=np.linalg.norm(n,axis=1)[:,None]   # 코·입·볼 굴곡도 음영에 조금 반영
    me.normals_split_custom_set_from_vertices([tuple(v) for v in n])
egg(face)
# 눈: 흰자, 눈동자, 속눈썹, 쌍꺼풀, 아래선
for i,e in enumerate(E):
    nm='LR'[1-i] if False else ('R' if i==0 else 'L')   # 캐릭터 기준
    c0=cv([e['iris'][0]],[e['iris'][1]])[0]; rx,ry=e['iris'][2]/TK,e['iris'][3]/TK; L=loops[i]; lo,hi=L.min(0)-6,L.max(0)+6
    gx=np.linspace(lo[0],hi[0],14); gz=np.linspace(lo[1],hi[1],9); X,Z=np.meshgrid(gx,gz); V=front(X.ravel(),Z.ravel(),-9); mesh('white_'+nm,V,[(a*14+b,a*14+b+1,a*14+b+15,a*14+b+14) for a in range(8) for b in range(13)],WHITE,np.stack([X.ravel()*0+.5,(Z.ravel()-lo[1])/(hi[1]-lo[1])],-1))
    uv=[(.5,.5)]+[(.5+.48*q*np.cos(a),.5+.48*q*np.sin(a)) for q in(.35,.7,1) for a in np.linspace(0,2*np.pi,36,endpoint=False)]
    def irisf(p,c0=c0,rx=rx,ry=ry):
        l=p.get('look',(0,0)); c=c0+l; V=[front(c[0],c[1],-3.5)]
        for q in(.35,.7,1):
            for a in np.linspace(0,2*np.pi,36,endpoint=False): V.append(front(c[0]+rx*p.get('pu',1)*q*np.cos(a),c[1]+ry*p.get('pu',1)*q*np.sin(a),-3.5-3*(1-q)))
        return np.array(V)
    F2=[(0,1+a,1+(a+1)%36) for a in range(36)]+[(1+36*q+a,1+36*(q+1)+a,1+36*(q+1)+(a+1)%36,1+36*q+(a+1)%36) for q in(0,1) for a in range(36)]; keyed('iris_'+nm,irisf,F2,IRIS,uv)
    def lash(p,i=i):
        l,w,t=curves(p)[0][i]; return strip(t,l-[0,.8],2.2)[0]
    keyed('lash_'+nm,lash,strip(L[:NE],L[:NE],0)[1],LASH,np.array([(.5,1)]*NE+[(.5,0)]*NE))
    W=cv([a for a,_ in e['wing']],[b for _,b in e['wing']]); ei=0 if e['out']<0 else NE-1
    def wing(p,i=i,W=W,ei=ei):
        a=base[0][i][0][ei]; b=curves(p)[0][i][0][ei]; k=1 if abs(b-a).max()<1e-6 else .55; c=W[0:1]*0+a; Q=b+(W-a)*[1,k]; return front(np.append(Q[:,0],Q[:,0].mean()),np.append(Q[:,1],Q[:,1].mean()),2.0)
    keyed('wing_'+nm,wing,[(j,(j+1)%8,8) for j in range(8)],WING)
    def lowl(p,i=i,out=e['out']):
        w=curves(p)[0][i][1]; u=np.linspace(0,1,NE); u=u if out>0 else 1-u; a,b=wide(w,.4+1.6*ss(.35,.8,u)*(1-ss(.93,1,u))); return strip(a,b,1.2)[0]
    keyed('low_'+nm,lowl,strip(L[:NE],L[:NE],0)[1],CREASE)
    C=cr(cv(*zip(*e['crease'])),21)
    def crease(p,i=i,C=C): d=(curves(p)[0][i][2][NE//2]-base[0][i][2][NE//2])*.35; a,b=wide(C+d,1.5*np.sin(np.linspace(.1,3.04,21))); return strip(a,b,1.2)[0]
    keyed('crease_'+nm,crease,strip(C,C,0)[1],CREASE)
    s=e['out']; Bc=cr(np.array([[s*48,281],[s*78,291],[s*112,294],[s*146,284],[s*166,272]],float),21)
    def brow(p,Bc=Bc): t=p.get('bt',p.get('tilt',0)); a,b=wide(Bc+np.stack([Bc[:,0]*0,p.get('brow',0)+t*14*((np.abs(Bc[:,0])-105)/60)],-1),5*p.get('bw',1)*np.sin(np.linspace(.3,3.0,21))**.8); return strip(a,b,2.5)[0]
    keyed('brow_'+nm,brow,strip(Bc,Bc,0)[1],BROW)
def frown(p):   # 미간 주름: 화날 때만
    k=max(0,p.get('bt',p.get('tilt',0)))/1.7; R=[]
    for s in(-1,1): C=cr([[s*13,272],[s*15,262],[s*21,252]],7); a,b=wide(C,3.4*k*np.sin(np.linspace(.2,2.9,7))+.01); R.append(strip(a,b,lerp(-14,2.5,min(1,k)))[0])
    return np.vstack(R)
keyed('brow_F',frown,[(o+i,o+i+1,o+8+i,o+7+i) for o in(0,14) for i in range(6)],BROW)
# 입
def lipline(p): u,l=curves(p)[1]; e=np.abs(np.linspace(-1,1,17)); a,b=wide(u,(1.1+2.3*ss(.4,.88,e))*np.where(e>.99,.3,1)); return strip(a,b,1.6)[0]
q17=np.zeros((17,2)); keyed('lipline',lipline,strip(q17,q17,0)[1],INK)
def liplow(p): u,l=curves(p)[1]; a,b=wide(l,1.8*np.ones(17)*min(1,p.get('m',{}).get('hgt',0)/10)+.01); return strip(a,b,1.4)[0]
keyed('liplow',liplow,strip(q17,q17,0)[1],INK)
NL=32
def bag(p):
    u,l=curves(p)[1]; L=np.vstack([u,l[-2:0:-1]]); c=L.mean(0); R=[front(L[:,0],L[:,1],-.6)]
    for k,dy in((1.12,26),(.7,48)): Q=c+(L-c)*k; V=front(L[:,0],L[:,1]); V=V.copy(); V[:,0]=Q[:,0]; V[:,2]=Q[:,1]; V[:,1]=V[:,1]+dy; R.append(V)
    R.append(R[-1].mean(0)[None]); return np.vstack(R)
keyed('mouth_in',bag,[(r*NL+i,r*NL+(i+1)%NL,(r+1)*NL+(i+1)%NL,(r+1)*NL+i) for r in(0,1) for i in range(NL)]+[(2*NL+i,2*NL+(i+1)%NL,3*NL) for i in range(NL)],MOUTH)
def teeth(p):
    u,l=curves(p)[1]; h=p.get('m',{}).get('hgt',0); A=cr(u*[.93,1]+[0,1],33); q_=p.get('m',{}); t=min(8,h*.28)*(1-q_.get('tt',0))+q_.get('tt',0)*h*.8; fg=q_.get('fang',p.get('fang',1)); fg=fg if isinstance(fg,tuple) else (fg,fg); B=A-[0,1]*np.array([t])[:,None]; k=np.linspace(-1,1,33)
    if q_.get('tt',0): B=lerp(A,cr(l*[.93,1],33),.86*np.sqrt(np.clip(1-np.abs(k)**5,0,1))[:,None])   # 꽉 문 이
    for c,w_ in zip((-.5,.5),fg): B[:,1]-=min(t,8)*.95*w_*np.clip(1-np.abs(k-c)/.11,0,1)
    V=strip(A,B,-4)[0]; return V
keyed('teeth',teeth,strip(np.zeros((33,2)),np.zeros((33,2)),0)[1],TEETH)
def tongue(p):
    u,l=curves(p)[1]; h=p.get('m',{}).get('hgt',0); W=(u[-1,0]-u[0,0])/2; cz=l[8,1]; a=np.linspace(0,2*np.pi,24,endpoint=False); X=.8+W*.62*np.cos(a); Z=cz-2+max(.2,h*.42)*np.sin(a); V=front(X,Z,-9); return np.vstack([V,V.mean(0)[None]+[0,-3,0]])
keyed('tongue',tongue,[(i,(i+1)%24,24) for i in range(24)],TONG)
def tsurf(q,h,k,g=0):   # 혀 위의 점 (q: 뿌리→끝, h: 왼쪽→오른쪽, g: 테두리로 넓히는 폭)
    w=(lerp(20,22,float(ss(0,.45,q))) if q<.52 else 22*math.sqrt(max(0,1-((q-.52)/.48)**2.2)))+g
    return front(4+3*q+w*h*(.15+.85*k),lerp(72,80-(44+g)*q+4*h*(1-q),k),lerp(-18,lerp(-7,6.5,float(ss(0,.34,q)))+3*math.sin(math.pi*q)-2.2*(1-abs(h))**2-3*abs(h)**3-(1.6 if g else 0),k))
def tongue2(p,g=0): k=p.get('to',0); return np.array([tsurf(q,h,k,g) for q in np.sin(np.linspace(0,1,13)*np.pi/2) for h in(-1,-.5,0,.5,1)])   # 내민 혀: 평소에는 입안에 숨어 있음
TF_=[(r*5+i,r*5+i+5,r*5+i+6,r*5+i+1) for r in range(12) for i in range(4)]; keyed('tongue2',tongue2,TF_,TONG2); keyed('tongue2o',lambda p:tongue2(p,2.4*p.get('to',0)+.01),TF_,MOUTH)
def tline(p):
    k=p.get('to',0); R=[]
    for sg in(-1,1): R+=[tsurf(q,sg*(.075*math.sin(a)*k+.002),k)+[0,-1.0*k,0] for q,a in zip(np.linspace(.26,.72,9),np.linspace(.35,2.95,9))]
    return np.array(R)
keyed('tongue2l',tline,strip(np.zeros((9,2)),np.zeros((9,2)),0)[1],TGL)
# 홍조·빗금·눈물: 평소에는 투명 (표정 값으로 진하게)
def clearfx(m):   # 미리보기 촬영에서는 투명 (실제 재질은 vrm.py)
    t=m.node_tree; t.links.clear(); t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0],next(q for q in t.nodes if q.type=='OUTPUT_MATERIAL').inputs[0]); m.surface_render_method='BLENDED'
for nm,cx,cz,rx,rz in(('blush',100,132,50,25),('hatch',100,130,36,16)):
    m_=mat(nm,nm+'.png',flat=True); clearfx(m_)
    for s in(-1,1):
        X,Z=np.meshgrid(np.linspace(-1,1,13),np.linspace(1,-1,13)); mesh(nm+str(s),front(s*cx+rx*X.ravel(),cz+rz*Z.ravel(),dict(blush=1.0,hatch=1.4)[nm]),[(a*13+b,a*13+b+1,a*13+b+14,a*13+b+13) for a in range(12) for b in range(12)],m_,np.stack([(X.ravel()+1)/2,(Z.ravel()+1)/2],-1))
TEAR=mat('tear','tear.png',flat=True); clearfx(TEAR)
for i,e in enumerate(E):   # 눈물: 아래 눈꺼풀 선에 붙어 눈 모양을 따라감 (고인 눈물 + 흐르는 줄기)
    def tear(p,i=i):
        l=curves(p)[0][i][1][::2]; m=l[:,1].mean(); return np.vstack([front(l[:,0],lerp(l[:,1],m,q)+5-93*q,2.8) for q in np.linspace(0,1,15)])
    u=np.linspace(0,1,13); u=u if e['out']<0 else 1-u; keyed('tear'+str(e['out']),tear,[(a*13+b,a*13+b+1,a*13+b+14,a*13+b+13) for a in range(14) for b in range(12)],TEAR,[(q,1-r) for r in np.linspace(0,1,15) for q in u])
a,b=wide(cr([[-9,134],[-8,129],[-6,125]],7),[.4,1.4,2,2.2,2,1.2,.3]); V,Fq=strip(a,b,1.2); 0 and mesh('nose',V,Fq,CREASE)
# 귀
for s in(-1,1):
    V=[];n=28
    for q,d in((1,0),(1.0,9),(.86,13),(.66,5),(.3,2)):
        for a in np.linspace(0,2*np.pi,n,endpoint=False):
            ex=34*q*np.cos(a); ez=60*q*np.sin(a)*(1 if np.sin(a)>0 else .92); ex*=1+.18*np.sin(a); V.append((s*(172+d+ex*.42),18+ex*.95-ez*.12,172+ez+ex*.1))
    V.append((s*176,18,172)); F2=[(r*n+i,r*n+(i+1)%n,(r+1)*n+(i+1)%n,(r+1)*n+i) for r in range(4) for i in range(n)]+[(4*n+i,4*n+(i+1)%n,5*n) for i in range(n)]
    if s<0: F2=[f[::-1] for f in F2]
    r=[.62]*n+[.72]*n+[.70]*n+[.93]*n+[.97]*n+[.97]; mesh('ear'+str(s),V,F2,SKIN,[(q,.36) for q in r],ol=2.2,olm=OLS)
# 목, 임시 옷깃
def tube(name,rows,m,n=40,ol=0,olm=None,uv=None):
    V=[(cx+rx*math.sin(a),cy-ry*math.cos(a),z) for z,cx,cy,rx,ry in rows for a in np.linspace(0,2*math.pi,n,endpoint=False)]; k=len(rows); return mesh(name,V,[(r*n+i,(r+1)*n+i,(r+1)*n+(i+1)%n,r*n+(i+1)%n) for r in range(k-1) for i in range(n)],m,[(uv[i//n] if uv else (.5,.2)) for i in range(len(V))],ol=ol,olm=olm)
nk=[(170,0,44,72,66),(120,2,38,76,70),(70,6,32,79,73),(30,9,28,81,74),(-8,11,27,84,77),(-50,12,28,92,82),(-95,10,32,102,88),(-140,8,34,112,92)]; NV=np.array([(cx+rx*math.sin(a),0,z) for z,cx,cy,rx,ry in nk for a in np.linspace(0,2*math.pi,40,endpoint=False)]); o=tube('neck',nk,NECK,ol=2.2,olm=OLS,uv=[(.5,min(.999,max(.001,1-(130-r_[0])/190))) for r_ in nk]); KNIT=mat('knit',None,(.20,.17,.19),shade=(.6,.55,.62),th=.3); out_mat('olk',(.07,.05,.07))
# ------------------------------------------------ 머리카락
def shell(x,z,off=0):
    z=float(z); t=float(ss(110,330,z)); W=lerp(205,258,t); D=lerp(196,232,t); B=lerp(190,262,t)
    if z>330: k=math.sqrt(max(1e-4,1-((z-330)/284)**2)); W*=k; D*=k; B*=k
    return W+off,D+off,B+off
def pt_front(x,z,off,yb=8):
    W,D,_=shell(x,z,off); r=abs(x)/W; y=-D*math.sqrt(1-r*r) if r<1 else 0; return np.array([x,max(-1e9,y+yb*min(1,r)),z])
def pt_back(ph,z,off): W,D,B=shell(0,z,off); a=math.radians(ph); return np.array([W*math.sin(a),(-D if math.cos(a)>0 else -B)*math.cos(a),z])
CV=[];CF=[];CU=[];CT_=[];CH={};TAG=None
def chain_of(P):
    t=P[-1]; a=math.degrees(math.atan2(t[0],-(t[1]-10)))
    return 'front%d'%int(np.clip(round(t[0]/95),-2,2)) if t[1]<-90 else ('side'+('L' if t[0]>0 else 'R') if abs(a)<118 else 'back'+('L' if a>0 and a<160 else 'R' if a<0 and a>-160 else 'C'))
def clump(P,hw,th=.38,N=18,vt=(0,1),fw=0):
    P=cr(P,N); w=np.interp(np.linspace(0,1,N),np.linspace(0,1,len(hw)),hw); u=np.linspace(0,1,N); w=w*np.where(u>.8,np.sqrt(np.clip(1-((u-.8)/.2)**1.6,0,1))*.9+.1*(1-u)/.2,1); d=np.gradient(P,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]+1e-9
    c=np.array([0,20,300.]); nr=(P-c)/[250,240,300.]; nr=nr/np.linalg.norm(nr,axis=1)[:,None]*(1-fw)+np.array([0,-1,.15])*fw; nr=nr-(nr*d).sum(1)[:,None]*d; nr/=np.linalg.norm(nr,axis=1)[:,None]; sd=np.cross(d,nr); b=sum(map(len,CV)); prof=[(-1,0,0),(-.62,.62,.2),(0,1,.5),(.62,.62,.8),(1,0,1),(0,-.45,.5)]; M=len(prof); V=[];Q=[]
    for i in range(N):
        for a,h,uu in prof: V.append(P[i]+sd[i]*a*w[i]+nr[i]*(h*th*w[i]-(a*a)*w[i]**2/330)); Q.append((uu,1-lerp(*vt,u[i])))
    k0=(len(CV)*7%4+.12+.10*(len(CV)*5%7)/7)/4; Q=[(k0+q[0]*.165*(1 if len(CV)%2 else .999),q[1]) for q in Q]
    CV.append(np.array(V)); CU.extend(Q); tg=TAG or chain_of(P); CH.setdefault(tg,[]).append(P); CT_.extend([(tg,u[i]) for i in range(N) for _ in prof]); 
    for i in range(N-1):
        for j in range(M): CF.append((b+i*M+j,b+i*M+(j+1)%M,b+(i+1)*M+(j+1)%M,b+(i+1)*M+j))
    CF.append(tuple(b+j for j in range(M))[::-1]); CF.append(tuple(b+(N-1)*M+j for j in range(M)))
FCL=[]
def fc(pts,hw,off,**k):
    FCL.append((pts,hw,off))
    return
    pts=[(x*(1.16 if off==10 else .97),max(z,170) if off==10 else z,-14) for x,z,*_ in pts]; clump([pt_front(x,z,off+(o[0] if o else 0)) for x,z,*o in pts],hw,**k)
# 앞머리 (원화에서 잰 중심선)
fc([(-85,556),(-215,455),(-243,330),(-228,215),(-196,112)],[14,40,46,34,0],2)
fc([(-38,566),(165,470),(232,345),(228,220),(168,126)],[14,42,46,36,0],2)
fc([(-78,552),(-172,462),(-196,340),(-182,225),(-126,135)],[12,38,42,34,0],10)
fc([(-40,562),(135,470),(190,345),(184,230),(118,130)],[12,42,46,36,0],10)
fc([(-72,548),(-130,465),(-154,360),(-152,290),(-139,220)],[10,34,36,24,0],16)
fc([(-42,556),(98,480),(138,360),(150,270),(146,212)],[10,38,38,26,0],16)
fc([(-45,552),(44,480),(82,370),(98,285),(134,218)],[10,34,34,24,0],20)
fc([(-46,550),(26,475),(48,380),(44,300),(24,238)],[8,24,24,15,0],23)
fc([(-70,546),(-97,460),(-100,365),(-80,275),(-38,188)],[10,30,35,27,0],22)
fc([(-50,548),(-6,470),(17,370),(17,285),(46,192)],[10,30,35,26,0],24)
fc([(-60,548),(-55,460),(-46,365),(-24,275),(4,198)],[10,30,36,28,0],29)
# 정수리에서 넘어가는 큰 가닥
fc([(-52,556),(-20,592),(40,570),(110,490),(150,400)],[10,22,34,34,8],18)
fc([(-62,556),(-92,580),(-140,545),(-190,460),(-215,370)],[10,18,28,30,8],16)
# 바깥으로 삐친 가닥
def sp(pts,hw,**k):
    q=(TAG is None)
    if q: return   # 바깥으로 뻗친 가닥은 원화 앞머리 그림에 이미 있음
    clump([np.array([x*(.82 if q else 1),y+(75 if q else 0),z-(14 if q else 0)],float) for x,y,z in pts],hw,**{'fw':.7,'th':.55,**k})
sp([(-90,-60,590),(-215,-40,505),(-285,-10,420),(-376,0,418)],[16,38,28,0]); sp([(-95,0,585),(-240,10,440),(-288,20,322),(-352,20,290)],[16,42,32,0]); sp([(-95,-30,570),(-252,-20,390),(-292,0,270),(-304,10,198)],[16,44,34,0]); sp([(-200,-40,430),(-258,-40,300),(-272,-30,230),(-288,-20,192)],[20,36,26,0]); sp([(-200,-10,400),(-236,0,260),(-212,10,160),(-214,10,100)],[20,40,28,0])
sp([(0,-20,612),(130,0,572),(210,10,548),(278,10,582)],[16,34,24,0]); sp([(20,20,606),(190,30,515),(280,40,462),(320,40,410)],[16,38,26,0]); sp([(30,-40,600),(225,-30,470),(284,-10,370),(304,0,322)],[16,42,32,0]); sp([(40,20,590),(240,20,410),(290,30,322),(354,30,320)],[16,44,34,0]); sp([(60,-10,570),(252,0,350),(290,10,255),(288,20,196)],[16,46,34,0]); sp([(200,-20,400),(256,0,260),(250,10,190),(262,20,136)],[20,42,28,0])
# 뒷머리 3단
rng=np.random.default_rng(5)
for lay,(zt,dz,n,off,wd,out,z0) in enumerate(((22,20,13,-34,44,8,380),(105,46,13,-12,46,26,520),(215,58,12,8,48,36,572),(330,56,9,20,50,34,592))):
    for i in range(n):   # 길이·폭·방향이 제각각인 긴 가닥 (비늘처럼 보이지 않게)
        ph=lerp(86 if lay else 122,274 if lay else 238,(i+.3+.4*(lay%2))/n); j=rng.uniform(-1,1,6); z=zt+j[0]*dz+(24 if lay==0 and abs(ph-180)>70 else 0); w_=wd*(1+.32*j[1]); sw=(9+7*j[2])*(1 if ph<180 else -1)*(1 if j[3]>-.55 else -1); zs=np.linspace(z0,z,6); fl=out*(.7+.6*abs(j[4]))
        clump([pt_back(lerp(180+(ph-180)*.55,ph,min(1,k/2.2))+sw*(k/5)**2,zs[k],off+fl*(k/5)**3.2-(14 if k==0 else 0)) for k in range(6)],[w_*.45,w_*.9,w_,w_*.82,w_*.45,0],th=.42)
    continue
    for i in range(n):
        ph=lerp(84 if lay else 122,276 if lay else 238,(i+.5*(lay%2)+.25)/(n)); j=rng.uniform(-1,1,4); z=zt+j[0]*26+(26 if lay==0 and abs(ph-180)>70 else 0); zs=np.linspace(z0,z,5); clump([pt_back(lerp(ph,180,.25*(k==0)) + j[1]*4*k/4,zs[k],off+(out*(k/4)**3)-(16 if k==0 else 0)) for k in range(5)],[wd*.5,wd*.95,wd,wd*.7,0])
# 관자놀이를 덮는 가닥 (옆모습에서 앞머리와 뒷머리를 이어 줌)
for sg in(-1,1):
    for q,(ph,z1,wd,of) in enumerate(((104,150,40,-20),(92,172,42,-15),(80,196,40,-12),(70,226,34,-14))):
        zs=np.linspace(560,z1,6); clump([pt_back(sg*(ph+(k-5)*-1.5),zs[k],of+(7 if k==5 else 0)) for k in range(6)],[wd*.4,wd*.9,wd,wd*.95,wd*.65,0])
# 정수리에서 옆으로 넘어가며 앞뒤 머리 경계를 덮는 가닥
for sg in(-1,1):
    for ph,z1,wd,of,tw in((82,300,40,9,-9),(95,236,50,13,-7),(109,286,48,15,5),(121,212,46,12,6)):
        zs=np.linspace(0,1,8)**.85; clump([np.array([-48.,-62.,604.])*(1-ss(0,.22,t))+pt_back(sg*(ph+tw*t*t),lerp(588,z1,t),of*ss(0,.3,t)+(10*t**4))*ss(0,.22,t) for t in zs],[wd*.25,wd*.75,wd,wd*1.02,wd*.9,wd*.6,0],th=.34)
# 정수리에서 뒤로 넘어가는 가닥 (가마 주변의 빈 곳을 덮음)
for ph,z1,wd,of in((138,420,44,16),(160,380,46,19),(184,410,46,17),(207,376,46,19),(230,424,44,16)):
    zs=np.linspace(0,1,8); clump([np.array([-44.,-66.,611.])*(1-ss(0,.4,t))+(pt_back(ph,lerp(590,z1,t),of*ss(0,.3,t))+[0,0,14*(1-t)])*ss(0,.4,t) for t in zs],[wd*.3,wd*.8,wd,wd,wd*.8,wd*.5,0],th=.34)
# 귀 앞으로 내려오는 옆머리: 넓은 볼을 덮고 앞뒤 머리를 이음
for sg in(-1,1):
    for P,w in (([(214,-62,330),(208,-46,250),(196,-34,170),(182,-40,96),(172,-54,48)],20),([(224,-28,330),(218,-14,240),(204,-4,160),(192,-8,104)],22),([(206,-88,310),(196,-78,240),(184,-72,180),(172,-80,136)],15)): clump([np.array([sg*x,y,z+sg*5],float) for x,y,z in P],[w*.8,w,w,w*.6,0],th=.24,fw=.1,N=16)
# 얇은 가닥
fc([(-62,540),(-40,440),(20,378),(92,358)],[3,8,7,0],40,th=.3); fc([(-66,540),(-150,430),(-178,330),(-170,250)],[3,8,8,0],36,th=.3); fc([(-52,545),(70,450),(116,330),(110,250)],[3,8,8,0],36,th=.3); fc([(-58,545),(-20,420),(-4,300),(-14,226)],[3,8,8,0],42,th=.3); fc([(-205,300),(-200,230),(-170,170),(-112,137)],[4,12,10,0],14,th=.3); fc([(212,300),(205,230),(176,175),(140,132)],[4,12,10,0],14,th=.3)
# 바보털
AH=[sum(map(len,CV)),len(CF)]; TAG='ahoge1'; sp([(-56,-70,556),(-78,-62,600),(-78,-55,645),(-40,-52,673),(8,-50,676),(52,-50,658),(79,-52,632)],[10,17,17,12,8,5,0],th=.3,fw=.9); TAG='ahoge2'; sp([(-88,-60,588),(-102,-50,612),(-140,-42,641),(-188,-42,622),(-229,-45,576)],[6,8,8,6,0],th=.3,fw=.9)
AH+=[sum(map(len,CV)),len(CF)]; TAG=None; mesh('hair',np.vstack(CV),CF[:AH[1]]+CF[AH[3]:],HAIR,CU,ol=2.0,olm=OL)
# 두피를 덮는 속머리
V=[];Fc=[];nA=60;nR=16
for r in range(nR):
    for i in range(nA):
        ph=i/nA*2*math.pi; c=math.cos(ph); lim=lerp(165,440,float(ss(-.62,-.08,c))); z=lerp(590,lim,(r/(nR-1))**1.0); V.append(surf(ph,min(z,591.9),12+14*(1-c)/2))
V.append((0,-5,607)); Fc=[(i,(i+1)%nA,nR*nA) for i in range(nA)]+[(r*nA+i,(r+1)*nA+i,(r+1)*nA+(i+1)%nA,r*nA+(i+1)%nA) for r in range(nR-1) for i in range(nA)]; mesh('cap',V,Fc,CAP)
# 머리핀
def box(name,c,sz,rot,m,ol=2.4,olm=None,order='XYZ',fy=1):
    from mathutils import Euler; M=Euler([math.radians(a) for a in rot],order).to_matrix(); V=[np.array(M@Vector((sx*sz[0]/2,sy*sz[1]/2,sz_*sz[2]/2)))*[1,fy,1]+c for sx in(-1,1) for sy in(-1,1) for sz_ in(-1,1)]; return mesh(name,V,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,smooth=False,ol=ol,olm=olm)
OLD=bpy.data.materials['olk']; CUBE=mat('cube',None,(.985,.975,.98),shade=(.86,.82,.90),th=.45,soft=.02); RED=mat('red',None,(.80,.12,.13),shade=(.72,.45,.50),th=.35)
PINLATE=1
def cubelines(name,c,sz,y):   # 큐브 모서리 빨간 선 (정면에서 Y자)
    r=sz*.80; o=c+np.array([0,-y,0]); L=[]
    for k,(dx,dz) in enumerate(((0,-1),(-.866,.5),(.866,.5))):
        d=np.array([dx,0,dz]); n=np.array([dz,0,-dx]); e=o+d*r+np.array([0,y*.52,0]); w=1.6; L+= [o-n*w,o+n*w,e+n*w*.6,e-n*w*.6]
    return mesh(name,L,[(0,1,2,3),(4,5,6,7),(8,9,10,11)],mat(name+'m',None,(.80,.42,.47),flat=True))

# ------------------------------------------------ 원화 앞머리를 두상 곡면에 (가닥마다 볼록하게)
def hy(x,z):
    W,D,_=shell(0,z,6); D=min(D,float(Fr(z))+float(np.interp(z,[180,260,360,430,500],[20,24,30,38,48]))); W=min(W,float(Wd(z))+float(np.interp(z,[180,300,420],[34,42,60]))); r=np.abs(x)/W; q=.84; y=-D*np.sqrt(1-np.minimum(r,q)**2); return np.minimum(y+np.maximum(np.abs(x)-q*W,0)*.95,5)
st=6; gx=np.arange(-399,369,st,float); gz=np.arange(637,30,-st,float); XX,ZZ=np.meshgrid(gx,gz); Y=np.array([hy(gx,z) for z in gz]); H=np.zeros_like(Y)
for pts,hw,off in FCL:
    C=cr([p[:2] for p in pts],40); w=np.interp(np.linspace(0,1,40),np.linspace(0,1,len(hw)),hw)+5; d=np.sqrt((XX[...,None]-C[:,0])**2+(ZZ[...,None]-C[:,1])**2); k=(d/w).argmin(-1); dn=np.take_along_axis(d/w,k[...,None],-1)[...,0]; H=np.maximum(H,np.where(dn<1,np.interp(ZZ,[200,420],[.35,.75])*off+np.interp(ZZ,[200,420],[.3,.42])*w[k]*np.sqrt(np.clip(1-dn**2,0,1)),0))
for _ in range(2): P_=np.pad(H,1,mode='edge'); H=(P_[1:-1,1:-1]*2+P_[:-2,1:-1]+P_[2:,1:-1]+P_[1:-1,:-2]+P_[1:-1,2:])/6
im=img('hairF.png'); iw,ih=im.size; I_=np.array(im.pixels[:],np.float32).reshape(ih,iw,4); A_=I_[...,3]; uv=puv('hairF',np.stack([XX,Y,ZZ],-1)).reshape(*XX.shape,2)
def blur(a,s):
    k=np.exp(-.5*(np.arange(-3*s,3*s+1)/s)**2); k/=k.sum(); r=len(k)//2
    for ax in(0,1): a=np.apply_along_axis(lambda v:np.convolve(np.pad(v,r,mode='edge'),k,'valid'),ax,a)
    return a
_i=np.clip((uv[...,1]*ih).astype(int),0,ih-1),np.clip((uv[...,0]*iw).astype(int),0,iw-1); Lm=I_[...,:3].mean(-1)[_i]; Am=(A_[_i]>.3).astype(float); Ls=blur(Lm*Am,2)/np.maximum(blur(Am,2),.05); Lb=blur(Lm*Am,8)/np.maximum(blur(Am,8),.05); H=H+blur(np.clip((Ls-Lb)*70,-8,8)*np.clip(blur(Am,3)*2-1,0,1),1)-5*(1-blur(Am,4))
V=np.stack([XX,Y-H,ZZ],-1)
Al=lambda u,v:A_[np.clip((v*ih).astype(int),0,ih-1),np.clip((u*iw).astype(int),0,iw-1)]
n0=len(gx); keep=np.zeros((len(gz)-1,n0-1),bool)
for a in np.linspace(0,1,5):
    for b in np.linspace(0,1,5): U0=uv[:-1,:-1]*(1-a)*(1-b)+uv[1:,:-1]*a*(1-b)+uv[:-1,1:]*(1-a)*b+uv[1:,1:]*a*b; keep|=Al(U0[...,0],U0[...,1])>.3
F=[(i*n0+j,(i+1)*n0+j,(i+1)*n0+j+1,i*n0+j+1) for i,j in zip(*np.nonzero(keep))]; us=np.unique(np.array(F)); mp=np.full(XX.size,-1); mp[us]=np.arange(len(us))
SHV=V.reshape(-1,3)[us]; mesh('hair_shell',SHV,[tuple(int(mp[q]) for q in f) for f in F],amat('hairF',True,(.90,.87,.94)),uv.reshape(-1,2)[us])
for i in range(-2,3): CH['front%d'%i]=[np.array([[i*95,float(hy(np.array(i*95.),z))-20,z] for z in np.linspace(560,150,18)])]

# 더듬이: 3D 가닥에 원화 색
b0=AH[0]; f0=AH[1]; b1,f1=AH[2],AH[3]; VA=np.vstack(CV)[b0:b1]; mesh('hair_ahoge',VA,[tuple(v-b0 for v in f) for f in CF[f0:f1]],amat('ahoge',sh=(.92,.9,.95)),puv('ahoge',VA),ol=2.4,olm=OL); AHT=CT_[b0:b1]
# 귀 옆·목덜미 가닥 (원화 위치)
m0=len(CV); b0=sum(map(len,CV)); f0=len(CF)
for P,w in (([(222,35,250),(246,30,180),(264,30,130)],15),([(212,45,240),(222,45,160),(202,45,104)],17),([(190,60,220),(172,60,110),(168,60,68),(183,60,44)],18),([(165,75,200),(145,75,100),(128,75,46),(140,75,16)],20),([(135,85,160),(116,85,70),(107,85,20)],17),([(-235,35,250),(-244,30,180),(-225,30,133)],14),([(-215,45,240),(-203,45,150),(-213,45,99)],15),([(-190,60,220),(-172,60,130),(-164,60,86)],16),([(-160,75,200),(-138,75,90),(-117,75,46),(-129,75,17)],18),([(-132,85,160),(-108,85,66),(-90,85,8)],17)): clump([np.array(p,float) for p in P],[w*.8,w,w*.6,0] if len(P)>3 else [w*.9,w*.8,0],th=.4,fw=.75,N=16)
HAIRB=mat('hairb','hairb.png',shade=(.84,.80,.90),th=.3,soft=.07); mesh('hair_side',np.vstack(CV[m0:]),[tuple(v-b0 for v in f) for f in CF[f0:]],HAIRB,CU[b0:],ol=2.4,olm=OL); del CT_[b0:]
# 뒷머리 아래쪽은 그늘색
o=bpy.data.objects['hair']; HB_=HAIRB; me=o.data; m1=list(me.materials); me.materials.clear(); me.materials.append(m1[0]); me.materials.append(HB_); me.materials.append(m1[1])
for md in o.modifiers: md.material_offset=2
# 머리핀: 원화 그림을 입힌 입체 큐브와 X
hyo=lambda x,z:float(hy(np.array(float(x)),z))-float(H[np.abs(gz-z).argmin(),np.abs(gx-x).argmin()])
pcx,pcz=161.,437.; pc=np.array([pcx,hyo(pcx,pcz)-37,pcz]); o=box('pin_cube',pc,(58,58,58),(35.26,0,45),amat('pin'),ol=4.5,olm=OLD,order='ZYX',fy=.6)
def boxuv(o,tex,c,k):
    me=o.data; c_=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',c_); q=puv(tex,c_.reshape(-1,3)/U); l=me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name='UVMap'); ix=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',ix); cc=puv(tex,np.array(c)[None]); l.data.foreach_set('uv',(cc+(q[ix]-cc)*k).ravel())
boxuv(o,'pin',pc,.93); xc=np.array([174.5,hyo(174,364)-25,364.]); XM=amat('pin',sh=(.8,.7,.74))
RED2=mat('red2',None,(.58,.09,.12),shade=(.72,.5,.55),th=.35); o=box('pin_x1',xc,(98,11,14),(0,21,0),XM,olm=OLD); boxuv(o,'pin',xc,.95); o=box('pin_x2',xc+[0,-6,0],(91,11,14),(0,-45,0),XM,olm=OLD); boxuv(o,'pin',xc,.95)
