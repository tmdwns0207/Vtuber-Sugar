# ================================================ 촬영
sun=bpy.data.lights.new('s','SUN'); sun.energy=3; so=bpy.data.objects.new('s',sun); sc.collection.objects.link(so); sun.use_shadow=False
w=bpy.data.worlds.new('w'); sc.world=w; w.color=(0,0,0)
sc.render.engine='BLENDER_EEVEE'; sc.view_settings.view_transform='Standard'; sc.render.film_transparent=True
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=85; cam.clip_start=.01
def pose(P):
    from mathutils import Quaternion
    for pb in ao.pose.bones: pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=(1,0,0,0)
    for n,(ax,deg) in P.items():
        pb=ao.pose.bones[n]; q=Quaternion(Vector(ax),math.radians(deg)); R=pb.bone.matrix_local.to_quaternion(); pb.rotation_quaternion=R.inverted()@q@R
def armpose(d=68.6,f=14.1): return {'leftUpperArm':((0,1,0),d),'rightUpperArm':((0,1,0),-d),'leftLowerArm':((0,1,0),f),'rightLowerArm':((0,1,0),-f)}
def front():   # 원화와 같은 크기·위치의 정면
    pose(armpose()); cam.type='ORTHO'; cam.ortho_scale=2000*U; sc.render.resolution_x,sc.render.resolution_y=1493,2000; co.location=(-7.5*U,-3,-288*U); co.rotation_euler=(math.pi/2,0,0); so.rotation_euler=(math.radians(58),math.radians(-14),0); sc.render.filepath=S+'/d3/front.png'; bpy.ops.render.render(write_still=True); cam.type='PERSP'
front()
def shot(name,yaw,pitch=0,keys={},dist=1.05,cz=310,P=None,res=(640,640)):
    pose(armpose() if P is None else P); sc.render.resolution_x,sc.render.resolution_y=res
    for o in bpy.data.objects:
        if o.type=='MESH' and o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks[1:]: k.value=keys.get(k.name,0)
    t=Vector((0,0,cz*U)); a=math.radians(yaw); p=math.radians(pitch); v=Vector((math.sin(a)*math.cos(p),-math.cos(a)*math.cos(p),math.sin(p))); co.location=t+v*dist; co.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler(); so.rotation_euler=(math.radians(58),math.radians(-14),a*.75); sc.render.filepath=S+'/d3/r_'+name+'.png'; bpy.ops.render.render(write_still=True)
Q=(960,960); W={**armpose(),'leftUpperArm':((0,1,0),38),'leftLowerArm':((0,1,0),-125)}
if '--quick' not in sys.argv:
    shot('0',0,0,{},2.35,-330,None,Q); shot('1',40,0,{},2.35,-330,None,Q); shot('2',-150,0,{},4.2,-1330,None,Q); shot('3',0,0,{},4.2,-1330,None,Q); shot('4',0,0,{'surprised':1},1.0,250,None,Q); shot('5',-30,0,{'angry':1,'lookLeft':1},1.0,250,None,Q); shot('6',90,0,{},2.35,-330,None,Q); shot('7',-20,0,{'happy':1},2.35,-330,W,Q)
if '--quick' not in sys.argv:   # 확대 점검용
    def near(name,t,yaw,pitch,P,w,keys={}):
        shot(name,yaw,pitch,keys,1.6,0,P,(700,700)); cam.type='ORTHO'; cam.ortho_scale=w*U; v=co.location.copy(); co.location=v+Vector(t)*U; bpy.ops.render.render(write_still=True); cam.type='PERSP'
    T0={'leftUpperArm':((0,1,0),0)}
    near('c0',(1560,20,-300),0,75,T0,470); near('c1',(1560,20,-300),0,-75,T0,470); near('c2',(0,0,85),0,0,None,190,{'aa':1})
    ph=ao.pose.bones['leftHand']; pose(W); bpy.context.view_layer.update(); hp=(ao.matrix_world@ph.matrix@Vector((0,ph.length*.55,0)))/U; near('c3',(0,0,85),0,0,None,190,{'happy':1})
    near('c4',(0,0,230),0,0,None,760,{'happy':1}); near('c5',(0,0,230),35,0,None,760,{'happy':1}); near('c6',(0,0,200),90,0,None,900); near('c7',(0,0,60),45,8,None,900)
pose({}); [setattr(k,'value',0) for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]]
bpy.ops.wm.save_as_mainfile(filepath=S+'/d3/full.blend'); print('OK',sum(len(o.data.vertices) for o in bpy.data.objects if o.type=='MESH'))
