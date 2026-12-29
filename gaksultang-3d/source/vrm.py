# raw.glb → VRM 1.0 (휴머노이드, 표정, MToon, 흔들림)
import json,struct,sys,os
D=sys.argv[1]+'/d3/'; out=sys.argv[2]; b=open(D+'raw.glb','rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); BIN=bytearray(b[28+n:28+n+struct.unpack('<I',b[20+n:24+n])[0]])
R=json.load(open(D+'rig.json')); N={x['name']:i for i,x in enumerate(J['nodes'])}; lin=lambda c:[((v+.055)/1.055)**2.4 if v>.04 else v/12.92 for v in c]
J['images']=[];J['textures']=[];J['samplers']=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071),dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)]
def tex(f):
    for i,im in enumerate(J['images']):
        if im['name']==f: return i
    while len(BIN)%4: BIN.append(0)
    d=open(D+'tex/'+f,'rb').read(); J['bufferViews'].append(dict(buffer=0,byteOffset=len(BIN),byteLength=len(d))); BIN.extend(d); J['images'].append(dict(name=f,mimeType='image/png',bufferView=len(J['bufferViews'])-1)); J['textures'].append(dict(source=len(J['images'])-1,sampler=1 if f in('cloth.png','pants.png') else 0)); return len(J['textures'])-1
OL,OLS,OLD=(.27,.20,.30),(.42,.20,.24),(.07,.05,.07)
# 이름: (그림, 색, 그늘색, 윤곽선 굵기px, 윤곽선색, 그늘 위치)
M=dict(skin=('face.png',(1,1,1),(.97,.86,.87),2.2,OLS,-.25),hair=('hair.png',(1,1,1),(.90,.87,.94),2.0,OL,-.12),cloth=('cloth.png',(1,1,1),(.83,.79,.90),2.6,OLD,-.12),shirt=('shirt.png',(1,1,1),(.62,.57,.66),2.4,OLD,-.2),blk=(None,(.17,.14,.16),(.55,.5,.58),2.2,OLD,0),wht=(None,(.96,.95,.97),(.80,.76,.87),2.2,OLD,-.05),metal=(None,(.78,.76,.80),(.55,.52,.6),2,OLD,.1),pants=(None,(.23,.20,.235),(.62,.58,.68),2.4,OLD,-.1),hoodred=(None,(.78,.11,.13),(.62,.42,.48),2.4,OLD,0),red=(None,(.80,.12,.13),(.72,.45,.50),2.2,OLD,-.1),cube=(None,(.985,.975,.98),(.86,.82,.90),4,OLD,0),cap=(None,(.83,.79,.87),None,0,OL,0),ink=(None,(.16,.06,.09),None,0,OL,0),eyewhite=('white.png',(1,1,1),None,0,OL,0),iris=('iris.png',(1,1,1),None,0,OL,0),mouth=(None,(.45,.10,.16),None,0,OL,0),teeth=(None,(1,.98,.97),None,0,OL,0),tongue=(None,(.90,.47,.49),None,0,OL,0),brow=(None,(.62,.55,.65),None,0,OL,0),crease=(None,(.80,.52,.54),None,0,OL,0),pin_linem=(None,(.80,.42,.47),None,0,OL,0),key_linem=(None,(.80,.42,.47),None,0,OL,0))
M['pants']=('pants.png',(1,1,1),(.62,.58,.68),2.4,OLD,-.1); M['hairb']=('hairb.png',(1,1,1),(.84,.80,.90),2.4,OL,-.2); M['red2']=(None,(.58,.09,.12),(.72,.5,.55),2.2,OLD,-.1); M['pnk']=(None,(.93,.86,.90),(.80,.70,.78),2,OLD,0)
SH=dict(phoneL=(.75,.7,.78),phoneR=(.75,.7,.78),shirtA=(.7,.66,.74),hoodI=(.72,.6,.66),ahoge=(.92,.9,.95))
for i,m in enumerate(J['materials']):
    if m['name'].startswith('a_'): q=m['name'][2:]; M[m['name']]=(q+'.png',(1,1,1),SH.get(q,(.90,.86,.93)),0 if q in('hairF','hoodI') else 2.2,OL if q=='ahoge' else OLD,-.35)
M['knit']=(None,(.20,.17,.19),(.6,.55,.62),2,OLD,-.2); M['pantp']=(None,(.235,.205,.235),(.62,.58,.68),2.4,OLD,-.1); M['lining']=(None,(.62,.10,.13),(.55,.4,.46),0,OLD,0); M['strap']=(None,(.17,.14,.16),(.55,.5,.58),2.2,OLD,0); M['strapr']=(None,(.72,.11,.14),(.66,.45,.52),2.2,OLD,-.05); M['buckle']=(None,(.80,.78,.83),(.58,.55,.64),2,OLD,.05); M['a_backA']=('backA.png',(1,1,1),(.90,.87,.94),2.4,OLD,-.15)
M['band']=(None,(.40,.36,.40),(.6,.55,.62),2.2,OLD,0); M['nail']=(None,(.985,.80,.80),None,0,OLS,0); M['palm']=(None,(.90,.62,.62),None,0,OLS,0); M['lash']=('ink.png',(1,1,1),None,0,OLD,0); M['neckm']=('neckg.png',(1,1,1),(.97,.86,.87),2.2,OLS,-.25)
M['wing']=M['ink']; M['tongue2']=(None,(.93,.50,.52),(.90,.72,.76),0,OLS,-.3); M['tonguel']=(None,(.74,.27,.33),None,0,OLS,0)
FX=('blush','hatch','tear')
for k in FX: M[k]=(k+'.png',(1,1,1),None,0,OLD,0)
for i,m in enumerate(J['materials']):
    t,c,sh,w,oc,sf=M[m['name']]; p=dict(baseColorFactor=lin(c)+[1],metallicFactor=0,roughnessFactor=1); mt=dict(specVersion='1.0',shadeColorFactor=lin([a*b for a,b in zip(c,sh)]) if sh else lin(c),shadingToonyFactor=.93,shadingShiftFactor=sf if sh else 1,giEqualizationFactor=.9,outlineWidthMode='worldCoordinates' if w else 'none',outlineWidthFactor=w*R['U'],outlineColorFactor=lin(oc),outlineLightingMixFactor=0)
    if sh and t: mt['shadeColorFactor']=lin(sh)
    if sh: mt.update(parametricRimColorFactor=[.10,.09,.12],parametricRimFresnelPowerFactor=5,parametricRimLiftFactor=0,rimLightingMixFactor=1)   # 가장자리 빛으로 둥근 느낌
    if m['name']=='a_hairF': mt.update(transparentWithZWrite=True,renderQueueOffsetNumber=3)
    if m['name'] in FX: p['baseColorFactor'][3]=0.; mt.update(transparentWithZWrite=True,renderQueueOffsetNumber=FX.index(m['name']))   # 앞머리보다 먼저 그림
    if t: k=tex(t); p['baseColorTexture']=dict(index=k); mt['shadeMultiplyTexture']=dict(index=k)
    J['materials'][i]=dict(name=m['name'],doubleSided=True,alphaMode='BLEND' if m['name'] in FX+('a_hairF',) else 'OPAQUE',pbrMetallicRoughness=p,extensions=dict(VRMC_materials_mtoon=mt))
HB=['hips','spine','chest','upperChest','neck','head']+[s+k for s in('left','right') for k in['Shoulder','UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot','Toes']+[f+q for f in('Index','Middle','Ring','Little') for q in('Proximal','Intermediate','Distal')]+['Thumb'+q for q in('Metacarpal','Proximal','Distal')]]
fi=N['Face']; T=J['meshes'][J['nodes'][fi]['mesh']]['extras']['targetNames']; B=lambda *a:[dict(node=fi,index=T.index(k),weight=w) for k,w in a]
P=dict(happy=dict(morphTargetBinds=B(('happy',1)),overrideBlink='block',overrideMouth='blend'),angry=dict(morphTargetBinds=B(('angry',1))),sad=dict(morphTargetBinds=B(('sad',1))),relaxed=dict(morphTargetBinds=B(('relaxed',1)),overrideBlink='block'),surprised=dict(morphTargetBinds=B(('surprised',1))),blink=dict(morphTargetBinds=B(('blink_L',1),('blink_R',1))),blinkLeft=dict(morphTargetBinds=B(('blink_L',1))),blinkRight=dict(morphTargetBinds=B(('blink_R',1))),neutral={})
for k in('aa','ih','ou','ee','oh','lookUp','lookDown','lookLeft','lookRight'): P[k]=dict(morphTargetBinds=B((k,1)))
CU={k:dict(morphTargetBinds=B((k,1))) for k in('joyLeft','joyRight','eyeWide','eyeSquint','lidAngry','lidSad','pupilSmall','browUp','browAngry','browSad','mouthSmile','mouthFrown','mouthWavy','mouthLaugh','tongueOut','cheekPuff','mouthGrin','mouthSnarl','mouthSad','mouthTease')}
for k in FX: CU[k]=dict(materialColorBinds=[dict(material=next(i for i,m in enumerate(J['materials']) if m['name']==k),type='color',targetValue=[1,1,1,1])])
rm=lambda x:dict(inputMaxValue=30,outputScale=x)
meta=dict(name='각설탕',version='0.1',authors=['각설탕 제작자'],licenseUrl='https://vrm.dev/licenses/1.0/',avatarPermission='onlyAuthor',commercialUsage='personalNonProfit',creditNotation='required',allowRedistribution=False,modification='prohibited')
J.setdefault('extensions',{})['VRMC_vrm']=dict(specVersion='1.0',meta=meta,humanoid=dict(humanBones={k:dict(node=N[k]) for k in HB}),expressions=dict(preset=P,custom=CU),lookAt=dict(type='expression',offsetFromHeadBone=[0,.08,.05],rangeMapHorizontalInner=rm(1),rangeMapHorizontalOuter=rm(1),rangeMapVerticalDown=rm(1),rangeMapVerticalUp=rm(1)),firstPerson=dict(meshAnnotations=[]))
# 흔들림: 끝 마디 추가
SET=dict(ahoge=(1.1,.35,.05),hair=(1.6,.5,.05),key=(.35,.25,.8),tail=(1.6,.5,.02)); sp=[]; U=R['U']
head=dict(node=N['head'],shape=dict(sphere=dict(offset=[0,.095,0],radius=.075))); up=dict(node=N['upperChest'],shape=dict(sphere=dict(offset=[0,0,0],radius=.06)))
import math
for nm,ch,kind in R['spr']:
    st,dr,gp=SET[kind]; last=N[ch[-1]]; L=math.dist((0,0,0),R['tips'][ch[-1]])*U; J['nodes'].append(dict(name=ch[-1]+'_end',translation=[0,L,0])); J['nodes'][last].setdefault('children',[]).append(len(J['nodes'])-1); j=[N[c] for c in ch]+[len(J['nodes'])-1]
    sp.append(dict(name=nm,joints=[dict(node=q,hitRadius=.004,stiffness=st,gravityPower=gp,gravityDir=[0,-1,0],dragForce=dr) for q in j],colliderGroups=[0] if kind=='hair' else []))
J['extensions']['VRMC_springBone']=dict(specVersion='1.0',colliders=[head],colliderGroups=[dict(name='head',colliders=[0])],springs=sp)
J['extensionsUsed']=sorted(set(J.get('extensionsUsed',[])+['VRMC_vrm','VRMC_materials_mtoon','VRMC_springBone'])); J['asset']['generator']='gaksultang-3d'
while len(BIN)%4: BIN.append(0)
J['buffers'][0]['byteLength']=len(BIN); j=json.dumps(J,ensure_ascii=False,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
open(out,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(BIN))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(BIN),b'BIN\0')+BIN)
pr=[p for m in J['meshes'] for p in m['primitives']]; print('VRM',os.path.getsize(out)//1024,'KB, 삼각형',sum(J['accessors'][p['indices']]['count']//3 for p in pr),'uv 누락',[J['materials'][p['material']]['name'] for p in pr if 'TEXCOORD_0' not in p['attributes']],'뼈',len(J['skins'][0]['joints']))
