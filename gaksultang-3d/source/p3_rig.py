# ================================================ 뼈대
UPA,LOA,WRI=290,816,1398; SZ=-290.; A1,A2=68.6,82.7; B={}
for n in('jacket_back',): pass
def bn(n,h,t,p): B[n]=(np.array(h,float),np.array(t,float),p)
ZK=float(LS(-2240.)); ZA=-3330+339.2; ZT=-3500+339.2
bn('hips',(0,30,-1120),(0,30,-960),None); bn('spine',(0,30,-960),(0,30,-720),'hips'); bn('chest',(0,30,-720),(0,30,-480),'spine'); bn('upperChest',(0,30,-480),(0,30,-150),'chest'); bn('neck',(0,30,-150),(0,18,10),'upperChest'); bn('head',(0,18,10),(0,18,400),'neck')
for s,b in((1,'left'),(-1,'right')):
    c='L' if s>0 else 'R'; bn(b+'Shoulder',(s*60,30,-280),(s*UPA,30,SZ),'upperChest'); bn(b+'UpperArm',(s*UPA,30,SZ),(s*LOA,34,SZ),b+'Shoulder'); bn(b+'LowerArm',(s*LOA,34,SZ),(s*WRI,28,SZ),b+'UpperArm'); bn(b+'Hand',(s*WRI,28,SZ),(s*1588,28,SZ),b+'LowerArm')
    for k in('thumb','index','middle','ring','little'):
        J=FB[k+c]; N=('Metacarpal','Proximal','Distal') if k=='thumb' else('Proximal','Intermediate','Distal'); p=b+'Hand'
        for i,nn in enumerate(N): q=b+k.capitalize()+nn; bn(q,J[i],J[i+1],p); p=q
    bn(b+'UpperLeg',(s*126,32,-1190),(s*144,6,ZK),'hips'); bn(b+'LowerLeg',(s*144,6,ZK),(s*151,38,ZA),b+'UpperLeg'); bn(b+'Foot',(s*151,38,ZA),(s*156,-130,ZT),b+'LowerLeg'); bn(b+'Toes',(s*156,-130,ZT),(s*156,-270,ZT-10),b+'Foot')
SPR=[]
for tg,Ps in CH.items():
    P=np.mean([p[[int(len(p)*.42),int(len(p)*.72),len(p)-1]] for p in Ps],0) if not tg.startswith('ahoge') else Ps[0][[3,9,17]]
    bn('hair_'+tg+'_1',P[0],P[1],'head'); bn('hair_'+tg+'_2',P[1],P[2],'hair_'+tg+'_1'); SPR.append(('hair_'+tg,['hair_'+tg+'_1','hair_'+tg+'_2'],'ahoge' if 'ahoge' in tg else 'hair'))
bn('key_1',(210,-190,-385),(228,-215,-500),'chest'); bn('key_2',(228,-215,-500),(242,-240,-618),'key_1'); SPR.append(('key',['key_1','key_2'],'key'))
for s,c in((1,'R'),(-1,'L')): bn('tail_'+c+'_1',(s*318,-190,-1055),(s*390,-190,-1150),'hips'); bn('tail_'+c+'_2',(s*390,-190,-1150),(s*440,-180,-1265),'tail_'+c+'_1'); SPR.append(('tail'+c,['tail_'+c+'_1','tail_'+c+'_2'],'tail'))
ar=bpy.data.armatures.new('Armature'); ao=bpy.data.objects.new('Armature',ar); sc.collection.objects.link(ao); bpy.context.view_layer.objects.active=ao; bpy.ops.object.mode_set(mode='EDIT')
for n,(h,t,p) in B.items():
    e=ar.edit_bones.new(n); e.head=h*U; e.tail=t*U
    if p: e.parent=ar.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
# ------------------------------------------------ 가중치
def chainz(z,W): # 몸통을 높이로 나눔
    e=[('hips',-9999,-1000),('spine',-1000,-740),('chest',-740,-500),('upperChest',-500,9999)]; k=70; o={}
    for n,a,b in e: o[n]=(ss(a-k,a+k,z) if a>-9000 else 1)*(1-ss(b-k,b+k,z) if b<9000 else 1)*W
    return o
def armw(V,k):
    a=np.abs(V[:,0]); L=V[:,0]>0; up=ss(215,430,a)*k; lo=ss(LOA-75,LOA+75,a); ha=ss(WRI-25,WRI+15,a); o={}
    for m,b in((L,'left'),(~L,'right')): o[b+'UpperArm']=up*(1-lo)*m; o[b+'LowerArm']=up*lo*(1-ha)*m; o[b+'Hand']=up*ha*m
    return o,1-up
def rule(n,V):
    z=V[:,2]; one=np.ones(len(V))
    if n=='hair':
        o={'head':one.copy()}
        for i,(tg,u) in enumerate(CT_):
            a,b=float(ss(.32,.62,u)),float(ss(.62,.92,u)); q='hair_'+tg; o.setdefault(q+'_1',np.zeros(len(V)))[i]=a*(1-b); o.setdefault(q+'_2',np.zeros(len(V)))[i]=a*b; o['head'][i]=1-a
        return o
    if n=='hair_ahoge':
        o={'head':one.copy()}
        for i,(tg,u) in enumerate(AHT):
            a,b=float(ss(.25,.55,u)),float(ss(.55,.9,u)); q='hair_'+tg; o.setdefault(q+'_1',np.zeros(len(V)))[i]=a*(1-b); o.setdefault(q+'_2',np.zeros(len(V)))[i]=a*b; o['head'][i]=1-a
        return o
    if n=='hair_side':
        a=ss(170,90,z); q='hair_side'; L=V[:,0]>0; return {'head':1-a,'hair_sideL_1':a*L,'hair_sideR_1':a*~L}
    if n=='hair_shell':
        x=np.clip(V[:,0]/95,-2,2); a=ss(330,215,z); b=ss(235,150,z); o={'head':1-a}
        for i in range(-2,3): w=np.clip(1-np.abs(x-i),0,1); o[f'hair_front{i}_1']=w*a*(1-b); o[f'hair_front{i}_2']=w*a*b
        return o
    if n in HEADS: return {'head':one}
    if n=='neck': h=ss(-20,125,z); u=1-ss(-190,-70,z); return {'head':h,'neck':(1-h)*(1-u),'upperChest':(1-h)*u}
    if n.startswith('key'): return {'key_2':one} if n!='key_clip' else {'chest':1-ss(-385,-420,z),'key_1':ss(-385,-420,z)}
    if n.startswith('tail'): c=n[-1]; k=ss(-1062,-1100,z); l=ss(-1120,-1190,z); return {'hips':1-k,f'tail_{c}_1':k*(1-l),f'tail_{c}_2':k*l}
    if n.startswith('sleeve'):
        b='right' if n[-1]=='L' else 'left'; up=ss(-225,-400,z); lo=ss(-700,-860,z); return {'upperChest':1-up,b+'UpperArm':up*(1-lo),b+'LowerArm':up*lo}
    if n.startswith(('jacket','belt','tag')):
        k=.55*ss(330,455,np.abs(V[:,0]))*ss(-760,-480,z); o=chainz(z,1-k); o['leftUpperArm']=k*(V[:,0]>0); o['rightUpperArm']=k*(V[:,0]<0); return o
    if n.startswith(('hp_','hood','eyelet','cord')): return {'upperChest':one}
    if n.startswith('shirt'): k=ss(-150,-40,z); o=chainz(z,1-k); o['neck']=k*.8; o['upperChest']=o['upperChest']+k*.2; return o
    if n[:-1] in('thumb','index','middle','ring','little'):
        b='left' if n[-1]=='L' else 'right'; k=n[:-1]; J=FB[n]; D=J[3]-J[0]; t=(V-J[0])@D/(D@D); f=[(J[i]-J[0])@D/(D@D) for i in(1,2)]; a=ss(f[0]-.05,f[0]+.05,t); c=ss(f[1]-.05,f[1]+.05,t); N=('Metacarpal','Proximal','Distal') if k=='thumb' else('Proximal','Intermediate','Distal'); q=b+k.capitalize(); h=1-ss(-.10,.03,t); return {b+'Hand':h,q+N[0]:(1-a)*(1-h),q+N[1]:a*(1-c)*(1-h),q+N[2]:c*(1-h)}
    if n[:-1] in('hand','nails','palml'):   # 손: 가장 가까운 손가락 마디를 따라감
        b='left' if n[-1]=='L' else 'right'; o={b+'Hand':one.copy()}; I={}
        for k in('thumb','index','middle','ring','little'):
            J=np.array(FB[k+n[-1]]); D=J[3]-J[0]; T=np.linalg.norm(D); D/=T; t=(V-J[0])@D; I[k]=(t,np.linalg.norm(V-J[0]-t[:,None]*D,axis=1),np.linalg.norm(J[1]-J[0]),np.linalg.norm(J[2]-J[0]))
        E=np.stack([np.exp(-(I[k][1]/13)**2)+1e-12 for k in I]); E/=E.sum(0)
        for i,k in enumerate(I):
            t,d,a,c=I[k]; h=E[i]*(ss(-6,22,t)*(1-ss(28,40,d)) if k!='thumb' else ss(2,46,t)*(1-ss(28,44,d))); p=ss(a-11,a+11,t); q=ss(c-10,c+10,t); N=('Metacarpal','Proximal','Distal') if k=='thumb' else('Proximal','Intermediate','Distal'); r=b+k.capitalize(); o[b+'Hand']-=h; o[r+N[0]]=h*(1-p); o[r+N[1]]=h*p*(1-q); o[r+N[2]]=h*p*q
        return o
    if n[:4] in('slee','kn1L','kn1R','kn2L','kn2R','kn3L','kn3R','palm','srin') or n[:2]=='sb': o,r=armw(V,1); o['upperChest']=r; return o
    if n=='hipp': return {'hips':one}
    b='left' if n[-1]=='L' else 'right'
    if n.startswith('leg'): h=ss(-1330,-1200,z)*.55; l=1-ss(ZK-90,ZK+90,z); f=1-ss(ZA-30,ZA+40,z); return {'hips':h,b+'UpperLeg':(1-h)*(1-l),b+'LowerLeg':l*(1-f),b+'Foot':l*f}
    if n.startswith('boot'): l=ss(ZA-70,ZA+10,z); return {b+'LowerLeg':l,b+'Foot':1-l}
    if n.startswith(('shoe','sole','toe','lace')): t=ss(-90,-170,V[:,1]); return {b+'Foot':1-t,b+'Toes':t}
    k=ss(-720,-420,z); o,r=armw(V,k*(1 if n=='jacket' else .8)); o.update(chainz(z,r)); return o
def Rm(d,s): a=math.radians(d); c,q=math.cos(a),math.sin(a); return np.array([[c,0,s*q],[0,1,0],[-s*q,0,c]])
def armT(b):   # T자세 → 팔 내린 자세 변환
    s=1 if b=='left' else -1; S0=np.array([s*UPA,30,SZ]); E0=np.array([s*LOA,34.,SZ]); R1,R2=Rm(A1,s),Rm(A2,s); E1=S0+R1@(E0-S0); return {b+'UpperArm':(R1,S0-R1@S0),b+'LowerArm':(R2,E1-R2@E0)}
TF={**armT('left'),**armT('right')}
def unpose(o,V,W):
    n=len(V); M=np.zeros((n,3,3)); t=np.zeros((n,3))
    for b,w in W.items(): R_,q=TF.get(b,(np.eye(3),np.zeros(3))); w=np.broadcast_to(w,(n,)); M+=w[:,None,None]*R_; t+=w[:,None]*q
    N=np.linalg.solve(M,(V-t)[...,None])[...,0]; o.data.vertices.foreach_set('co',(N*U).ravel()); o.data.update(); return N
for o in [o for o in bpy.data.objects if o.type=='MESH']:
    n=len(o.data.vertices); V=np.empty(n*3); o.data.vertices.foreach_get('co',V); V=V.reshape(-1,3)/U; W=rule(o.name,V); V=unpose(o,V,W) if o.name in AP else V; tot=sum(W.values())
    assert np.abs(tot-1).max()<.02,(o.name,tot.min(),tot.max())
    for b,w in W.items():
        ix=np.nonzero(w>1e-3)[0]
        if len(ix)==0: continue
        g=o.vertex_groups.new(name=b)
        for q in np.unique(np.round(w[ix],3)): g.add([int(i) for i in ix[np.abs(np.round(w[ix],3)-q)<1e-6]],float(q),'REPLACE')
    m=o.modifiers.new('arm','ARMATURE'); m.object=ao
    if len(o.modifiers)>1: o.modifiers.move(len(o.modifiers)-1,0)
    o.parent=ao
import json; json.dump(dict(spr=SPR,A1=A1,A2=A2,U=U,tips={b:(B[b][1]-B[b][0]).tolist() for _,c,_ in SPR for b in c[-1:]}),open(S+'/d3/rig.json','w'))
