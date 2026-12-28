# ================================================ 내보내기: 얼굴 부품을 하나로 합치고 GLB로
ME=[o for o in bpy.data.objects if o.type=='MESH']
fc_=[o for o in ME if o.data.shape_keys or o.name.startswith(('white_','nose'))]; bd=[o for o in ME if o not in fc_ and o.name!='hair']
def join(L,name):
    act=next((o for o in L if o.name=='face'),L[0])
    for o in L:
        for m in list(o.modifiers):
            if m.type=='SOLIDIFY': o.modifiers.remove(m)
        while len(o.data.materials)>1 and o.data.materials[-1].name in('outline','outline_skin','olk'): o.data.materials.pop()
    if len(L)>1:
        with bpy.context.temp_override(active_object=act,object=act,selected_objects=L,selected_editable_objects=L): bpy.ops.object.join()
    act.name=name; act.data.name=name; return act
F_=join(fc_,'Face'); Hr=join([bpy.data.objects['hair']],'Hair'); Bd=join(bd,'Body')
print('OK keys',[k.name for k in F_.data.shape_keys.key_blocks])
for o in list(bpy.data.objects):
    if o.type in('CAMERA','LIGHT'): bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=S+'/d3/raw.glb',export_format='GLB',export_yup=True,export_apply=False,export_animations=False,export_morph=True,export_morph_normal=False,export_skins=True,export_materials='EXPORT',export_image_format='NONE',export_texcoords=True,export_normals=True,export_def_bones=False)
