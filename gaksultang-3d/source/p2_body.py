# ================================================ 몸 (px, 턱=0)
HEADS=[o.name for o in bpy.data.objects if o.type=='MESH' and o.name!='neck']; WR={}   # 이름 → 뼈 배정 규칙
CLOTH=mat('cloth','cloth.png',shade=(.83,.79,.90),th=.34); SHIRT=mat('shirt','shirt.png',shade=(.62,.57,.66),th=.28); BLK=mat('blk',None,(.17,.14,.16),shade=(.55,.5,.58),th=.45); WHT=mat('wht',None,(.96,.95,.97),shade=(.80,.76,.87),th=.4); MET=mat('metal',None,(.78,.76,.80),shade=(.55,.52,.6),th=.55,soft=.02); PANT=mat('pants','pants.png',shade=(.62,.58,.68),th=.36); HOODR=mat('hoodred',None,(.78,.11,.13),shade=(.62,.42,.48),th=.42)
def grid(name,G,m,uv=None,close=False,ol=2.6,olm=None,flip=False,caps=False):
    G=np.asarray(G,float); r,n=G.shape[:2]; V=list(G.reshape(-1,3)); F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(r-1) for j in range(n if close else n-1)]
    if caps: V+= [G[0].mean(0),G[-1].mean(0)]; F+=[(j,r*n,(j+1)%n) for j in range(n)]+[((r-1)*n+(j+1)%n,r*n+1,(r-1)*n+j) for j in range(n)]
    if flip: F=[f[::-1] for f in F]
    if uv is None: uv=np.full((len(V),2),.3)
    else: uv=np.vstack([np.asarray(uv,float).reshape(-1,2),np.full((len(V)-r*n,2),.5)])
    return mesh(name,V,F,m,uv,ol=ol,olm=olm or OLD)
JZ=[-1350,-1290,-1200,-1100,-1050,-700,-600,-500,-400,-330,-260,-215,-185]; JX=[455,448,434,418,412,412,412,424,440,448,400,300,190]; JF=[222,232,238,236,234,226,222,216,206,190,160,128,100]; JB=[214,244,256,250,244,230,232,242,246,234,200,160,125]; YO=30
ji=lambda z,T:np.interp(z,JZ,T)
GL=lambda z:np.interp(z,[-1350,-1290,-1200,-1100,-1000,-900,-800,-700,-430,-330,-250,-185],[182,172,157,135,108,92,82,77,78,200,250,180]); GR=lambda z:np.interp(z,[-1350,-1290,-1200,-1100,-1000,-900,-800,-700,-430,-330,-250,-185],[250,235,207,178,143,118,98,85,80,200,250,180])
def wr(ph,z): return 4*np.sin(ph*5+z*.013)+3*np.sin(ph*9-z*.021+1)+3*np.sin(z*.035+ph*3)
def jac(ph,z,off=0,wk=1):
    p=jac0(ph,z,off,wk); k=ss(-1130,-1350,p[...,2]); q=np.asarray(ph,float); p[...,2]=p[...,2]+k*(9*np.sin(q*4+.6)+7*np.sin(q*7+2)-13*ss(.2,-.9,np.cos(q))+4); return p   # 밑단이 자로 자른 듯하지 않게
def jac0(ph,z,off=0,wk=1): c=np.cos(ph); s=np.sin(ph); w=wr(ph,z)*wk; x=(ji(z,JX)+off+w*(c<.2))*np.sign(s)*np.abs(s)**.86; y=YO+np.where(c>0,-(ji(z,JF)+off+w)*np.abs(c)**.58,(ji(z,JB)+off+w)*np.abs(c)**.75); return np.stack(np.broadcast_arrays(x,y,z),-1)
def jph(x,z): return np.sign(x)*np.arcsin(np.clip((np.abs(x)/ji(z,JX))**(1/.86),0,.9999))
def orient(o,ctr=None):   # 겉면이 바깥을 보도록
    me=o.data; n=np.empty(len(me.polygons)*3); c=n.copy(); a=np.empty(len(me.polygons)); me.polygons.foreach_get('normal',n); me.polygons.foreach_get('center',c); me.polygons.foreach_get('area',a); c=c.reshape(-1,3)/U; n=n.reshape(-1,3); q=c-(np.array(ctr) if ctr is not None else c.mean(0))
    if ctr is None or True:
        if ((n*q).sum(1)*a).sum()<0: me.flip_normals()
    return o
AP=[]   # 팔 내린 자세에서 만든 것들
def ag(name,G,tex,m=None,close=False,ol=2.4,ctr=(0,30,-600),caps=False,sh=(.90,.86,.93)): G=np.asarray(G,float); o=grid(name,G,m or amat(tex,sh=sh),puv(tex,G) if tex else None,close=close,ol=ol,caps=caps); orient(o,ctr); AP.append(name); return o
zs=np.concatenate([np.linspace(-1350,-420,28),np.linspace(-395,-185,10)]); SD=1.50
for s,nm,g in((-1,'jackL',GL),(1,'jackR',GR)): ag('jacket_'+nm,[jac(s*np.linspace(float(jph(np.array(g(z)),z)),SD,26),z) for z in zs],nm)
NB=91; pb=np.linspace(SD,2*np.pi-SD,NB); q_=jac0(pb,-800.,0,0); sb=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q_,axis=0),axis=1))]); sb=-(sb-sb[-1]/2)   # 등에서 잰 거리
def hmap(n): im=bpy.data.images.load(T+n); w,h=im.size; return np.array(im.pixels[:],np.float32).reshape(h,w,4)[...,0]
def hat(A,u,v): h,w=A.shape; return A[np.clip((np.asarray(v)*h).astype(int),0,h-1),np.clip((np.asarray(u)*w).astype(int),0,w-1)]
BH=hmap('back_h.png'); zb=np.concatenate([np.linspace(-1350,-420,56),np.linspace(-400,-185,14)]); bu=lambda s:(660-s)/1320; bv=lambda z:(z+1360)/1180   # 뒤에서 볼 때 바로 보이게
def back(ph,z,off=0,fold=1): s=np.interp(ph,pb,sb); e=ss(SD,SD+.25,ph)*ss(2*np.pi-SD,2*np.pi-SD-.25,ph); return jac(ph,z,off-fold*20*e*hat(BH,bu(s),bv(np.full_like(s,z))),1)
Gb=[back(pb,z) for z in zb]; o=grid('jacket_back',Gb,amat('backA',sh=(.90,.87,.94),th=.34),[np.stack([bu(sb),np.full(NB,bv(z))],-1) for z in zb]); orient(o,(0,30,-600)); AP.append('jacket_back')
# 밑단 띠: 원화가 끝나는 아래쪽을 옷감으로 마감
for s,nm,g in((-1,'jackL',GL),(1,'jackR',GR)):
    ph_=s*np.linspace(float(jph(np.array(g(-1300)),-1300)),SD+.02,40); RW=((-1262,1),(-1264,7),(-1300,8),(-1346,7),(-1356,0),(-1350,-8)); o=grid('jacket_hm'+nm,[jac(s*np.linspace(float(jph(np.array(g(z)),z))-.004,SD+.02,40),z,o_) for z,o_ in RW],CLOTH,[np.stack([ph_*.45,np.full(40,z/900)],-1) for z,_ in RW],ol=2); orient(o,(0,30,-600)); AP.append(o.name)
o=grid('jacket_hmb',[back(pb,z,o_,.4) for z,o_ in((-1262,1),(-1264,7),(-1300,8),(-1346,7),(-1356,0),(-1350,-8))],CLOTH,[np.stack([sb/900,np.full(NB,z/900)],-1) for z in(-1262,-1264,-1300,-1346,-1356,-1350)],ol=2); orient(o,(0,30,-600)); AP.append('jacket_hmb')
# 밑단 안쪽 접힘과 안감
ha=np.linspace(.62,2*np.pi-.62,90)
o=grid('jacket_lin',[[*jac(ha,-1350.,o_)+[0,0,dz]] for o_,dz in((-6,1),(-12,-2),(-22,8),(-36,60),(-46,330))],mat('lining',None,(.62,.10,.13),shade=(.55,.4,.46),th=.4),ol=0); AP.append('jacket_lin')
# 등 벨트: 앞의 검은 끈과 빨간 띠가 뒤로 이어짐
def bbelt(name,path,w,m,off=5,t=9):
    G=[]
    for (s0,z0),(s1,z1) in zip(path[:-1],path[1:]):
        d=np.array([s1-s0,z1-z0],float); d/=np.linalg.norm(d); n=np.array([-d[1],d[0]])*w/2
        G.append([back(np.interp(-(s0+k*n[0]),-sb,pb)*np.ones(1),z0+k*n[1],o_)[0] for k,o_ in((-1,off),(-1,off+t),(1,off+t),(1,off))])
    o=grid(name,G,m,close=True,caps=True,ol=2.2); orient(o); AP.append(name)
STRP=mat('strap',None,(.17,.14,.16),shade=(.55,.5,.58),th=.45); STRR=mat('strapr',None,(.72,.11,.14),shade=(.66,.45,.52),th=.4); BUCK=mat('buckle',None,(.80,.78,.83),shade=(.58,.55,.64),th=.5)
for s in(-1,1):
    k='LR'[s>0]; bbelt('jacket_sv'+k,[(s*np.interp(z,[-1080,-700,-300],[262,238,205]),z) for z in np.linspace(-1080,-330,30)],54,STRP); bbelt('jacket_sb'+k,[(s*np.interp(z,[-1080,-700,-300],[262,238,205]),z) for z in(-650,-640,-622,-612)],68,BUCK,off=13,t=7); bbelt('jacket_sc'+k,[(s*np.interp(z,[-1080,-700,-300],[262,238,205]),z) for z in(-640,-632,-624)],46,STRP,off=17,t=6); bbelt('jacket_se'+k,[(s*262,z) for z in(-1062,-1072,-1086)],58,STRR,off=9,t=8)
bbelt('jacket_sh',[(s_,-808-10*math.cos(s_/200)) for s_ in np.linspace(-540,540,44)],40,STRR,off=10,t=9)
# 앞단 두께 (지퍼 안쪽)
for s,nm,g in((-1,'jackL',GL),(1,'jackR',GR)): ag('jacket_ed'+nm,[[jac(s*float(jph(np.array(g(z)),z)),z,o_) for o_ in(0,-7,-14)] for z in zs[zs<-395]],nm,m=BLK,ol=0)
# 티셔츠
G=[];n=48
for z,cx,rx,rf,rb in[(-1330,0,300,180,190),(-1000,0,300,182,190),(-700,0,310,184,190),(-420,0,320,176,190),(-300,0,262,140,175),(-250,4,190,122,150),(-215,8,150,108,126),(-165,10,124,102,104),(-120,12,114,106,100),(-60,14,108,102,94),(-22,14,104,98,90),(-13,14,99,93,85),(-24,14,91,84,78)]:
    a=np.linspace(0,2*np.pi,n,endpoint=False); c=np.cos(a); G.append(np.stack([cx+rx*np.sin(a),24-np.where(c>0,rf,rb)*c,z+(z>-30)*np.where(c>0,-11*c+13*np.clip(np.sin(a),-.35,1)**2*c+4*(1-c),4-6*c)],-1))
ag('shirt',G,'shirtA',close=True,sh=(.7,.66,.74))
a=np.linspace(0,2*np.pi,48,endpoint=False); ag('shirt_hm',[np.stack([(300+o_)*np.sin(a),24-np.where(np.cos(a)>0,180+o_,190+o_)*np.cos(a),z+5*np.sin(a*5)],-1) for z,o_ in((-1256,1),(-1258,6),(-1330,7),(-1338,0),(-1330,-8))],None,m=KNIT,close=True,ol=2)
def ribbon(name,P,w,m,off=8,t=9,N=None,surf=None,ol=2.2,cap=True):
    P=np.asarray(P,float); N=N or max(4,int(np.linalg.norm(np.diff(P,axis=0),axis=1).sum()/28)); C=cr(P,N); d=np.gradient(C,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; q=np.stack([d[:,1],-d[:,0]],-1)*w/2; f=surf or (lambda x,z,o:jac(jph(x,z),z,o,1)); G=[]
    for i in range(N): l,r=C[i]-q[i],C[i]+q[i]; G.append([f(l[0],l[1],off),f(l[0],l[1],off+t),f(r[0],r[1],off+t),f(r[0],r[1],off)])
    return grid(name,G,m,close=True,ol=ol,caps=cap)
# 원화에서 오린 납작한 소품: 재킷 곡면 위에 두께를 줘서 얹음
def jy(x,z,off): return jac(jph(np.clip(np.asarray(x,float),-385,385),np.asarray(z,float)),np.asarray(z,float),off)
def card(name,tex,off,t,clip=None,surf=jy,step=24,ol=2):
    C=np.array(ART[tex][4])
    if clip: C=np.array([p for p in C if clip(p)])
    lo,hi=C.min(0),C.max(0); g=np.array([(x,z) for x in np.arange(lo[0],hi[0],step) for z in np.arange(lo[1],hi[1],step)]); g=g[inside(g,C)]; g=g[np.sqrt(((g[:,None]-C[None])**2).sum(-1)).min(1)>7] if len(g) else g.reshape(0,2)
    P=np.vstack([C,g]); r=delaunay_2d_cdt([Vector(p) for p in P],[(i,(i+1)%len(C)) for i in range(len(C))],[],1,1e-5); Q=np.array([tuple(v) for v in r[0]]); fs=[tuple(f) for f in r[2]]; m=len(Q); xs,zz=Q[:,0],Q[:,1]; top=surf(xs,zz,off+t); bot=surf(xs,zz,off); top[:,0]=xs; bot[:,0]=xs
    e={}
    for f in fs:
        for i in range(3): e[(f[i],f[(i+1)%3])]=1
    side=[(a,b,b+m,a+m) for a,b in e if (b,a) not in e]; V=np.vstack([top,bot]); o=mesh(name,V,fs+[tuple(q+m for q in f[::-1]) for f in fs]+[s_[::-1] for s_ in side],amat(tex),puv(tex,V),smooth=False,ol=ol,olm=OLD); orient(o); AP.append(name); return o
card('tag_L1','tagL1',8,9); card('tag_L2','tagL2',8,9); card('tag_R','tagR',8,9); card('tail_L','cordL',10,14); card('tail_R','cordR',10,14); card('key_clip','charm',14,7,clip=lambda p:p[1]>-503)
kx,kz,kr=242.,-560.,59.; kc=jy(kx,kz,52); kc[0]=kx; o=box('key_cube',kc,(kr*1.2247,)*3,(35.26,0,45),amat('charm'),ol=4,olm=OLD,order='ZYX',fy=.7); AP.append('key_cube')
me=o.data; c_=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',c_); uvq=puv('charm',c_.reshape(-1,3)/U); l=me.uv_layers.new(name='UVMap') if not me.uv_layers else me.uv_layers[0]; ix=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',ix); cc=puv('charm',kc[None]); l.data.foreach_set('uv',(cc+(uvq[ix]-cc)*.94).ravel())
# 재킷 벨트: 원화 벨트 자리를 살짝 띄운 띠
def belt(name,P,w,tex,off=7,t=10): P=np.array(P,float); N=max(6,int(np.linalg.norm(np.diff(P,axis=0),axis=1).sum()/26)); C=cr(P,N); d=np.gradient(C,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; q=np.stack([d[:,1],-d[:,0]],-1)*np.interp(np.linspace(0,1,N),np.linspace(0,1,len(w)),w)[:,None]/2; L,R_=C-q,C+q; f=lambda p,o:np.array([p[0],jy(p[0],p[1],o)[1],p[1]]); ag(name,[[f(L[i],off),f(L[i],off+t),f(C[i],off+t+2),f(R_[i],off+t),f(R_[i],off)] for i in range(N)],tex,close=True,caps=True,ol=2.2,ctr=None)
belt('belt_L',[(-364,-312),(-366,-480),(-364,-600),(-364,-720),(-358,-850),(-353,-930),(-385,-1036)],[76,86,84,84,84,74,66],'jackL'); belt('belt_R',[(318,-318),(346,-480),(372,-620),(392,-740),(400,-860),(415,-1028)],[78,82,86,88,90,94],'jackR',off=24)
# 후드
ST=[[(0,330,60),(0,362,-40),(0,418,-170),(0,400,-290),(0,300,-320)],[(200,250,30),(250,285,-40),(335,310,-160),(355,300,-300),(270,220,-325)],[(348,70,-36),(368,80,-105),(436,90,-155),(488,90,-285),(430,70,-345)],[(376,-50,-62),(384,-52,-116),(454,-50,-152),(514,-34,-266),(452,-36,-346)],[(292,-140,-196),(372,-170,-188),(452,-165,-262),(400,-172,-308),(330,-130,-312)],[(208,-182,-240),(262,-226,-262),(306,-236,-296),(292,-224,-322),(270,-185,-326)],[(140,-200,-322),(172,-234,-338),(214,-243,-354),(232,-232,-376),(238,-200,-384)],[(92,-204,-414),(112,-220,-416),(150,-224,-418),(190,-220,-412),(204,-196,-412)]]
ST=np.array(ST,float); RI=np.array([(0,150,-150),(115,115,-150),(185,40,-175),(196,-50,-205),(168,-108,-235),(134,-140,-275),(112,-165,-335),(90,-190,-410)],float)
STS={-1:ST,1:ST.copy()}; STS[1][1,0]=(255,235,45); STS[1][1,1]=(275,280,-30); STS[1][2,0]=(316,70,-34); STS[1][2,1]=(352,80,-95); STS[1][3,0]=(386,-50,-82); STS[1][3,1]=(390,-52,-118)
for s_,Q in((-1,[(3,0,372,-100),(4,0,304,-173),(5,0,204,-237),(6,0,140,-306),(7,0,99,-414),(5,3,284,-314),(5,4,262,-318),(6,3,212,-372),(6,4,216,-378)]),(1,[(2,2,442,-160),(3,0,386,-92),(4,0,318,-147),(5,0,222,-201),(6,0,148,-310),(7,0,99,-414),(5,3,284,-304),(5,4,262,-308),(6,3,206,-368),(6,4,208,-374)])):
    for i,j,x,z in Q: STS[s_][i,j,0]=x; STS[s_][i,j,2]=z
def mkprof(ST):
    fine=np.stack([cr(np.stack([cr(ST[:,p,c_][:,None].repeat(2,1),43)[:,0] for c_ in range(3)],-1),43) for p in range(5)],1); return np.stack([cr(fine[i],15) for i in range(43)],0)   # (둘레, 단면)
ri=cr(RI,43)
for s in(-1,1):
    k='L' if s<0 else 'R'; prof=mkprof(STS[s]); M_=np.array([s,1,1]); q=prof*M_; q=q+np.stack([0*q[...,0],4*np.sin(q[...,0]*.03+q[...,2]*.05),0*q[...,0]],-1); ag('hood_f'+k,q[16:],'hood'+k,ctr=(s*300,-40,-230)); HBK=globals().setdefault('HBK_',{}); HBK[s]=q[:17]
    red=np.stack([prof[:,0]*(1-t)+ri*t+np.array([0,0,-10*math.sin(t*3.1)]) for t in np.linspace(0,1,8)],1)*M_; ag('hood_i'+k,red,'hoodI',ctr=None,ol=0,sh=(.72,.6,.66))
Gb=np.concatenate([HBK_[-1][::-1],HBK_[1][1:]]); o=ag('hood_b',Gb,None,m=CLOTH,ctr=(0,100,-200)); me=o.data; ix=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',ix); uu=np.stack(np.meshgrid(np.linspace(0,.6,15),np.linspace(0,1.6,33)),-1).reshape(-1,2); me.uv_layers[0].data.foreach_set('uv',uu[ix].ravel())
# 헤드폰
def lathe(name,c,ax,prof,m,n=40,ol=2.4,cap=True):
    ax=np.array(ax,float); ax/=np.linalg.norm(ax); u=np.cross(ax,[0,0,1.]); u/=np.linalg.norm(u); v=np.cross(u,ax); G=[[np.array(c)+ax*h+r*(u*math.cos(t)+v*math.sin(t)) for t in np.linspace(0,2*math.pi,n,endpoint=False)] for r,h in prof]; o=grid(name,G,m,close=True,caps=cap,ol=ol); orient(o); AP.append(name); return o
PNK=mat('pnk',None,(.93,.86,.90),shade=(.80,.70,.78),th=.4)
for s,c,ax in((-1,(-150,-150,-137),(-.965,-.26,.02)),(1,(164,-150,-140),(.80,-.60,.0))):
    c=np.array(c,float); a_=np.array(ax)/np.linalg.norm(ax)
    lathe(f'hp_pad{s}',c,ax,[(66,-64),(88,-62),(98,-48),(101,-34),(95,-16)],BLK); lathe(f'hp_seam{s}',c,ax,[(100.5,-44),(102.5,-42),(100.5,-40)],KNIT,cap=False,ol=0); lathe(f'hp_r0{s}',c,ax,[(92,-18),(97,-14),(97,-8),(92,-5)],RED); lathe(f'hp_w{s}',c,ax,[(92,-7),(98,-3),(97,14),(92,18)],PNK); lathe(f'hp_c{s}',c,ax,[(90,16),(93,21),(90,34),(80,46)],BLK); lathe(f'hp_d{s}',c,ax,[(79,46),(76,56),(60,62)],BLK)
    lathe(f'hp_hex{s}',c+a_*61,ax,[(37,0),(37,5),(33,8)],WHT,n=6,ol=2)
for s,k in((-1,'L'),(1,'R')):   # 앞에서 보이는 면에는 원화 헤드폰을 입힘
    for o in [o for o in bpy.data.objects if o.name.startswith('hp_') and o.name.endswith(str(s)) and (s<0 or not o.name.endswith('-1'))]:
        if o.name.startswith('hp_seam'): bpy.data.objects.remove(o); AP.remove(f'hp_seam{s}'); continue
        me=o.data; plain=me.materials[0]; mats=list(me.materials); me.materials.clear(); me.materials.append(plain); me.materials.append(amat('phone'+k,sh=(.75,.7,.78))); 
        for q in mats[1:]: me.materials.append(q)
        l=me.uv_layers[0]
        for p in me.polygons:
            if p.normal[1]<-.22:
                p.material_index=1
                for li in p.loop_indices: l.data[li].uv=puv('phone'+k,np.array(me.vertices[me.loops[li].vertex_index].co)/U)[0]
        for mo in o.modifiers:
            if mo.type=='SOLIDIFY': mo.material_offset=2
G=[]
BP=cr([(-168,-128,-78),(-196,-92,-46),(-208,-30,-34),(-196,60,-26),(-130,138,-18),(4,168,-14),(138,138,-18),(206,60,-26),(222,-30,-36),(212,-94,-48),(184,-130,-80)],61); d=np.gradient(BP,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]
for i,(p,t) in enumerate(zip(BP,d)):
    o_=np.cross(t,[0,0,1.]); o_/=np.linalg.norm(o_); u_=np.cross(o_,t); u_/=np.linalg.norm(u_); e=min(i,60-i); w_=np.interp(e,[0,5,14],[13,15,20]); k_=np.interp(e,[0,8],[9,8]); G.append([p+o_*k_*math.copysign(abs(math.cos(a))**.6,math.cos(a))+u_*w_*math.copysign(abs(math.sin(a))**.6,math.sin(a)) for a in np.linspace(0,2*math.pi,16,endpoint=False)])
BND=mat('band',None,(.40,.36,.40),shade=(.6,.55,.62),th=.4); o=grid('hp_band',G,BND,close=True,caps=True); orient(o); AP.append('hp_band')
# 소매 (원화 윤곽: 바깥선·안쪽선)
OZ=[-205,-250,-350,-400,-500,-600,-700,-800,-900,-1000,-1050,-1100,-1150,-1200,-1236,-1246,-1290,-1352]; OX=[395,430,462,487,520,546,571,604,632,666,695,710,700,676,648,646,643,636]; IX=[300,290,290,305,330,345,360,370,375,385,388,395,408,430,448,452,456,462]
sz=np.unique(np.concatenate([np.linspace(-205,-1230,42),[-1236,-1246,-1290,-1352]]))[::-1]; iv=lambda T,z:float(np.interp(z,OZ[::-1],T[::-1]))
for s in(-1,1):
    k='L' if s<0 else 'R'; G=[]
    for z in sz:
        o_,i_=iv(OX,z),iv(IX,z); a=np.linspace(0,2*np.pi,36,endpoint=False); rx=(o_-i_)/2; w=(z>-1236)*(4*np.sin(a*3+z*.03)+3*np.sin(a*5-z*.05)); ry=rx*np.interp(z,[-1352,-1240,-700,-205],[.95,.9,.98,1.05])+w; G.append(np.stack([s*((o_+i_)/2+rx*np.sin(a)),26-ry*np.cos(a),np.full(36,z)],-1))
    G.append((G[-1]-G[-1].mean(0))*[.86,.86,1]+G[-1].mean(0)+[0,0,14]); ag('sleeve_'+k,G,'arm'+k,close=True,ctr=(s*500,40,-700)); o=bpy.data.objects['sleeve_'+k]; me=o.data; ix=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',ix); Uu=np.asarray(G).reshape(-1,3).copy()
    a=np.degrees(np.linspace(0,2*np.pi,36,endpoint=False)); T0=66; g=np.interp(a,[0]+list(range(0,T0+1,3))[1:]+[180]+[360-q for q in range(T0,0,-3)]+[360],[0]+[math.sin(math.radians(q)) for q in range(0,T0+1,3)][1:]+[0]+[-math.sin(math.radians(q)) for q in range(T0,0,-3)]+[0]); q=Uu.reshape(-1,36,3); mid=(q[...,0].max(1)+q[...,0].min(1))/2; hw=(q[...,0].max(1)-q[...,0].min(1))/2; q[...,0]=mid[:,None]+s*hw[:,None]*g[None]; me.uv_layers[0].data.foreach_set('uv',puv('arm'+k,q)[ix].ravel())
# 팔 (T자세), 손
def armtube(name,s,rows,m,n=32,uvs=1,flip=False,cap=False,cz=-330,wk=0,ol=2.6):
    G=[];UV=[]
    for i,(x,ry,rz,*o) in enumerate(rows):
        a=np.linspace(0,2*np.pi,n,endpoint=False); w=wk*(5*np.sin(a*3+x*.03)+4*np.sin(a*5-x*.05)); G.append(np.stack([np.full(n,s*x),28+(o[1] if len(o)>1 else 0)+(ry+w)*np.sin(a),cz+(o[0] if o else 0)+(rz+w)*np.cos(a)],-1)); UV.append(np.stack([a/np.pi,np.full(n,x/900)],-1))
    return grid(name,G,m,UV,close=True,flip=(s<0),caps=cap,ol=ol)
for s in(-1,1):
    b='R' if s<0 else 'L'
    armtube('kn1'+b,s,[(1280,80,74),(1284,84,78),(1310,80,74)],BLK); armtube('kn2'+b,s,[(1306,80,74),(1310,83,77),(1326,82,76),(1330,79,73)],RED); armtube('kn3'+b,s,[(1326,79,73),(1332,81,75),(1354,72,66),(1358,60,54)],BLK)

FING=dict(index=(-64,1602,(72,50,38),18.5),middle=(-22,1613,(80,56,41),19),ring=(20,1605,(74,52,40),18.5),little=(59,1584,(58,40,34),16)); FB={}; NAIL=mat('nail',None,(.985,.80,.80),flat=True); HZ=-290.
def fingm(P0,D,L,r):
    D=np.array(D,float); D/=np.linalg.norm(D); u=np.cross(D,[0,0,1.]); u/=np.linalg.norm(u); v=np.cross(u,D); T=sum(L); J=[0,L[0],L[0]+L[1],T]; ts=[-34,-10,.5*L[0],J[1],J[1]+.5*L[1],J[2],T-22,T-12,T-5,T-1,T]; rs=[.95,1,.95,1,.9,.92,.84,.72,.5,.25,.05]
    G=[[P0+D*t+r*k*(u*math.cos(a)+v*.93*math.sin(a)) for a in np.linspace(0,2*math.pi,18,endpoint=False)] for t,k in zip(ts,rs)]; return G,[P0+D*q for q in J],u,v
def handmesh(s,b):
    from mathutils.bvhtree import BVHTree
    Gs=[]; a=np.linspace(0,2*np.pi,28,endpoint=False); ca,sa=np.cos(a),np.sin(a); f=lambda q,e:np.sign(q)*np.abs(q)**e
    Gs.append([np.stack([np.full(28,s*x),28+cy+ry*f(sa,.8),HZ+cz+rz*f(ca,.9)],-1) for x,ry,rz,cy,cz in((1380,42,36,2,0),(1420,43,36,2,0),(1450,50,36,0,0),(1490,65,33,-2,0),(1535,79,30,-2,0),(1580,83,26,-2,1),(1604,80,22,-3,1),(1620,68,15,-4,0))])
    for c,R in(((1500,-24,-14),(62,36,30)),((1500,84,-10),(66,28,28)),((1584,26,-10),(26,74,19))): Gs.append([np.stack([np.full(28,s*(c[0]+R[0]*math.cos(t))),c[1]+R[1]*math.sin(t)*sa,HZ+c[2]+R[2]*math.sin(t)*ca],-1) for t in np.linspace(math.pi-.05,.05,14)])
    info={}
    for k,(y,x,L,r) in FING.items(): info[k]=fingm(np.array([s*x,28.+y,HZ]),(s,y*.0013,-.03),L,r)
    info['thumb']=fingm(np.array([s*1472,-6.,HZ-12]),(s*.80,-.57,-.18),(74,58,46),22.5)
    for k,(G,J,u,v) in info.items(): Gs.append(G); FB[k+b]=[np.array(q) for q in J]
    V=[];F=[]
    for G in Gs:
        G=np.asarray(G); n,m=G.shape[:2]; o=len(V); V+=list(G.reshape(-1,3)); F+=[(o+i*m+j,o+i*m+(j+1)%m,o+(i+1)*m+(j+1)%m,o+(i+1)*m+j) for i in range(n-1) for j in range(m)]+[tuple(o+j for j in range(m))[::-1],tuple(o+(n-1)*m+j for j in range(m))]
    me=bpy.data.meshes.new('t'); me.from_pydata([tuple(np.array(v)*U) for v in V],[],F); me.update(); t=bpy.data.objects.new('t',me); sc.collection.objects.link(t)
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    q=t.modifiers.new('r','REMESH'); q.mode='VOXEL'; q.voxel_size=4*U; q=t.modifiers.new('s','SMOOTH'); q.factor=.5; q.iterations=7; q=t.modifiers.new('d','DECIMATE'); q.ratio=.42
    dg=bpy.context.evaluated_depsgraph_get(); r=bpy.data.meshes.new_from_object(t.evaluated_get(dg)); W_=np.empty(len(r.vertices)*3); r.vertices.foreach_get('co',W_); W_=W_.reshape(-1,3)/U; FF=[tuple(p.vertices) for p in r.polygons]; bpy.data.objects.remove(t)
    mesh('hand'+b,W_,FF,SKIN,[(.5,.7)]*len(W_),ol=2.2,olm=OLS); tr=BVHTree.FromPolygons([tuple(v) for v in W_],FF)
    def on(p,n,h): n=n/np.linalg.norm(n); q=tr.ray_cast(Vector(p+n*70),Vector(-n)); return np.array(q[0])+n*h if q[0] else p+n*16
    NV=[];NF=[]
    for k,(G,J,u,v) in info.items():
        D=J[3]-J[0]; D/=np.linalg.norm(D); n=v if k!='thumb' else v*.75-u*.65*(1 if (u*[0,1,0]).sum()>0 else -1); n=n*(1 if n[2]>0 else -1); n/=np.linalg.norm(n); w=np.cross(D,n); R=FING[k][3] if k in FING else 21; c=J[3]-D*17; o=len(NV); NV.append(on(c,n,1.6))
        for g_ in(.35,.7,1):
            for q in np.linspace(0,2*math.pi,16,endpoint=False): NV.append(on(c+D*12*g_*f(math.cos(q),.8)+w*R*.50*g_*f(math.sin(q),.8),n,1.5 if g_<1 else .9))
        NF+=[(o,o+1+i,o+1+(i+1)%16) for i in range(16)]+[(o+1+16*q+i,o+17+16*q+i,o+17+16*q+(i+1)%16,o+1+16*q+(i+1)%16) for q in(0,1) for i in range(16)]
    mesh('nails'+b,NV,NF,NAIL)
    # 손금
    CV_=[];CF_=[]
    for P in([(1580,-44),(1556,-22),(1520,6),(1478,12)],[(1572,-50),(1560,0),(1540,50),(1532,86)],[(1592,100),(1580,58),(1588,10),(1606,-14)]):
        A,B_=wide(cr([(s*x,y) for x,y in P],15),2.6*np.sin(np.linspace(.15,3.0,15))); o=len(CV_); CV_+=[on(np.array([x,y,HZ]),np.array([0,0,-1.]),.8) for x,y in np.vstack([A,B_])]; CF_+=[(o+i,o+i+1,o+16+i,o+15+i) for i in range(14)]
    mesh('palml'+b,CV_,CF_,PALM)
PALM=mat('palm',None,(.90,.62,.62),flat=True)
for s in(-1,1): handmesh(s,'R' if s<0 else 'L')
for o in bpy.data.objects:   # 손을 새 손목 자리로
    if o.type=='MESH' and o.name[:-1] in('kn1','kn2','kn3'):
        s=1 if o.name[-1]=='L' else -1
        for v in o.data.vertices: v.co.x+=s*88*U; v.co.z+=40*U
# 다리·신발
PH=hmap('pants_h.png'); PANTP=mat('pantp',None,(.235,.205,.235),shade=(.62,.58,.68),th=.36)
def leg2(name,s,rows,m,n=48):   # 안쪽에 솔기를 두고 주름 그림대로 굴곡을 줌
    t=np.linspace(0,1,n+1); a=-math.pi/2+t*2*math.pi; G=[];UV=[]
    for z,cx,cy,rx,ry in rows:
        v=1-(-1180-z)/2150; d=17*hat(PH,np.clip(t,0,.999),np.full(n+1,v))*np.minimum(1,np.minimum(t,1-t)*14)-4*np.sin(a*3+z*.012); G.append(np.stack([s*(cx+(rx-d)*np.sin(a)),cy-(ry-d)*np.cos(a),np.full(n+1,z)],-1)); UV.append(np.stack([t,np.full(n+1,v)],-1))
    o=grid(name,G,m,UV); orient(o); return o
def leg(name,s,rows,m,n=28,wk=0,cap=False): return grid(name,[[(s*cx+(rx+wk*5*math.sin(a*4+z*.02))*math.sin(a),cy-(ry+wk*5*math.sin(a*3-z*.03))*math.cos(a),z) for a in np.linspace(0,2*math.pi,n,endpoint=False)] for z,cx,cy,rx,ry in rows],m,uv=[(j/n*1.2+.1*s,r[0]/900) for r in rows for j in range(n)],close=True,caps=cap)
leg('hipp',1,[(-1000,0,24,260,165),(-1150,0,24,268,172),(-1230,0,26,262,170),(-1290,0,28,200,140)],PANTP,n=40,cap=True); ZL=[-1180,-1300,-1500,-1800,-2100,-2260,-2450,-2750,-3050,-3260,-3330]
for s in(-1,1):
    b='R' if s<0 else 'L'; R=[(120,34,148,160),(127,30,148,156),(134,20,138,146),(139,12,122,130),(142,6,110,118),(144,4,107,112),(146,18,108,118),(148,34,107,122),(150,42,104,114),(151,40,112,122),(151,38,106,114)]; zz=np.linspace(-1180,-3330,76); rows=[(z,*[np.interp(-z,[-a for a in ZL],[q[k] for q in R]) for k in range(4)]) for z in zz]; leg2('leg'+b,s,rows,PANT)
    leg('boot'+b,s,[(-3290,151,38,86,94),(-3300,151,38,90,98),(-3400,152,34,88,96),(-3470,154,28,92,104)],BLK)
    def shoe(nm,rows,m,off=0):
        G=[]
        for y,w,h,z0 in rows: a=np.linspace(0,2*np.pi,24,endpoint=False); ca=np.cos(a);sa=np.sin(a); G.append(np.stack([s*158+(w+off)*np.sign(sa)*np.abs(sa)**.7,np.full(24,float(y)),z0+h/2+(h/2+off*.5)*np.sign(ca)*np.abs(ca)**.6],-1))
        grid(nm+b,G,m,close=True,caps=True,flip=True)
    Y=lambda y:36+(y-36)*1.10
    shoe('shoe',[(Y(y),w*1.10,h,z) for y,w,h,z in[(150,30,84,-3520),(146,56,128,-3520),(126,76,168,-3520),(84,84,182,-3520),(30,87,176,-3520),(-20,88,156,-3520),(-70,91,128,-3520),(-120,95,104,-3520),(-170,97,88,-3520),(-215,91,76,-3520),(-248,74,64,-3520),(-266,50,52,-3520),(-273,24,38,-3520)]],WHT)
    shoe('sole',[(Y(y),w*1.10,h,z) for y,w,h,z in[(158,40,40,-3552),(152,70,50,-3558),(130,86,52,-3560),(60,92,50,-3560),(-10,92,48,-3560),(-80,98,48,-3560),(-150,106,48,-3560),(-205,103,48,-3560),(-248,86,48,-3558),(-272,60,46,-3554),(-284,30,38,-3548)]],RED)
    shoe('toecap',[(Y(y),w*1.10,h,z) for y,w,h,z in[(-196,97,58,-3520),(-222,92,56,-3520),(-251,75,50,-3520),(-270,51,42,-3520),(-278,24,32,-3520)]],BLK); shoe('toeheel',[(Y(y),w*1.10,h,z) for y,w,h,z in[(156,30,92,-3520),(151,60,136,-3520),(128,80,150,-3520),(104,84,120,-3520),(98,84,60,-3520)]],BLK)
    top=lambda y:-3520+np.interp(-y,[-150,-84,-30,20,70,120,170,215],[128,182,176,156,128,104,88,76])
    grid('toetong'+b,[[(s*158-30,Y(y),top(y)+5),(s*158-30,Y(y),top(y)+11),(s*158+30,Y(y),top(y)+11),(s*158+30,Y(y),top(y)+5)] for y in np.linspace(0,-150,10)],BLK,close=True,caps=True,ol=2)
    for q,y in enumerate((-22,-54,-86,-118)):
        for g in(-1,1): grid('lace%d%s'%(q*2+(g>0),b),[[(s*158-g*46+g*92*t,Y(y-26*t)+e,top(y-26*t)+f_-abs(t-.5)*22) for e,f_ in((5,12),(5,20),(-5,20),(-5,12))] for t in np.linspace(0,1,6)],RED,close=True,caps=True,ol=1.6)
    grid('toestr'+b,[[(s*(158+99),Y(y)+w_,-3520+z_) for w_,z_ in((-13,0),(13,0))] for y,z_ in((-60,20),(-30,60),(-5,100))],RED,ol=0)

# 바지 장식: 허벅지 벨트, 옆선
def legring(nm,s,z,w,m,off=7,t=9,tilt=0):
    i=lambda k:np.interp(-z,[-a for a in ZL],[q[k] for q in R]); rx,ry=i(2),i(3); G=[]
    for a in np.linspace(0,2*np.pi,36): zz=z+tilt*math.sin(a)*s; G.append([(s*i(0)+(rx+o)*math.sin(a),i(1)-(ry+o)*math.cos(a),zz+h) for o,h in((off,w/2),(off+t,w/2),(off+t,-w/2),(off,-w/2))])
    grid(nm,G,m,close=True,flip=True)
for s in(-1,1):
    b='R' if s<0 else 'L'; legring('legbk'+b,s,-1640,44,BLK,tilt=26)
    if s<0: legring('legrd'+b,s,-1730,26,RED,tilt=26)
    legring('legcf'+b,s,-3290,54,BLK,off=2,t=8); legring('legcr'+b,s,-3262,12,RED,off=4,t=8)
    f=lambda x,z,o,s=s:np.array([s*(np.interp(-z,[-a for a in ZL],[q[0]+q[2] for q in R])+o),np.interp(-z,[-a for a in ZL],[q[1] for q in R])+x,z]); ribbon('legln'+b,[(0,-1360),(0,-3230)],16,RED,2,6,surf=f)
    def pk(a,z,o): r=lambda k:np.interp(-z,[-q for q in ZL],[q[k] for q in R]); return (s*(r(0)+(r(2)+o)*math.sin(a)),r(1)-(r(3)+o)*math.cos(a),z)
    AA=np.linspace(math.pi/2-.62,math.pi/2+.62,11); e_=lambda u:(1-abs(u)**4)**.5
    for nm,z0,z1,h,m in(('legpk',-2030,-1800,24,PANTP),('legpf',-1846,-1780,33,PANTP)): grid(nm+b,[[pk(a,z,2+h*e_(np.interp(a,[AA[0],AA[-1]],[-1,1]))*q) for a in AA] for z,q in[(z0,0),(z0+7,.75),(z0+22,1),(z1-22,1),(z1-7,.75),(z1,0)]],m,ol=2.2,flip=(s>0))
    grid('legpb'+b,[[pk(a,z,o) for a in np.linspace(math.pi/2-.10,math.pi/2+.10,3)] for z,o in((-1872,30),(-1870,40),(-1800,41),(-1798,30))],RED,ol=2,flip=(s>0))
# 다리 길이 줄이기
LS=lambda z:np.where(z<-1180,-1180+(z+1180)*.84,z)
for o in bpy.data.objects:
    if o.type!='MESH' or not o.name.startswith(('leg','boot','shoe','sole','toe','lace')): continue
    dz=0 if o.name.startswith('leg') else (-3300+1180)*(.84-1)*U
    for v in o.data.vertices: v.co.z=float(LS(v.co.z/U))*U if o.name.startswith('leg') else v.co.z+dz
