# args: glb texdir outdir style:team,...  size
import bpy,sys,os,math
from mathutils import Vector
glb,tex,out,jobs,size=sys.argv[sys.argv.index('--')+1:]
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
for t in arm.animation_data.nla_tracks: t.mute = not t.name.startswith('idle')
arm.animation_data.action=None
bpy.context.scene.frame_set(8)
sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE';sc.view_settings.view_transform='Standard';sc.render.film_transparent=False
w=sc.world=bpy.data.worlds.new('w');w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.44,.50,1);w.node_tree.nodes['Background'].inputs[1].default_value=.9
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN'));s.data.energy=2.6;s.rotation_euler=(math.radians(38),0,math.radians(25));sc.collection.objects.link(s)
c=bpy.data.objects.new('c',bpy.data.cameras.new('c'));c.data.type='ORTHO';sc.collection.objects.link(c);sc.camera=c
W=int(size);sc.render.resolution_x=W
hide=[m for m in bpy.data.materials if 'Hide' in m.name][0];eye=[m for m in bpy.data.materials if 'Eye' in m.name][0];claw=([m for m in bpy.data.materials if 'Claw' in m.name]+[bpy.data.materials.new('none')])[0];claw.use_nodes=True;hot=[m for m in bpy.data.materials if 'Hot' in m.name]
T={"blue":(.2,.8,1),"red":(1,.3,.3),"green":(.35,.9,.35),"yellow":(1,.85,.2),"purple":(.75,.45,1),"white":(.92,.92,.96)}
lin=lambda c:tuple(x**2.2 for x in c)+(1,)
bs=lambda m:[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
tn=bs(hide).inputs['Base Color'].links[0].from_node
while tn.type!='TEX_IMAGE': tn=[i for i in tn.inputs if i.links][0].links[0].from_node
gl=hide.node_tree.nodes.new('ShaderNodeTexImage')
old=tuple(bs(claw).inputs['Base Color'].default_value)
for m in ([eye]+hot if 'now' not in jobs else []):
    for k in ('Base Color','Emission Color'):
        for l in list(bs(m).inputs[k].links): m.node_tree.links.remove(l)
for j in jobs.split(','):
    st,tm,view=j.split(':')
    if st!='now':
        tn.image=bpy.data.images.load(os.path.join(tex,f'{st}_{tm}.png'));g=os.path.join(tex,f'{st}_{tm}_glow.png')
        if os.path.exists(g):
            gl.image=bpy.data.images.load(g);hide.node_tree.links.new(gl.outputs[0],bs(hide).inputs['Emission Color']);bs(hide).inputs['Emission Strength'].default_value=.9
        else: bs(hide).inputs['Emission Strength'].default_value=0
        for m in [eye]+hot: bs(m).inputs['Base Color'].default_value=(0,0,0,1);bs(m).inputs['Emission Color'].default_value=lin(T[tm]);bs(m).inputs['Emission Strength'].default_value=1
        bs(claw).inputs['Base Color'].default_value=lin(T[tm]) if 'warpaint' in st else (.02,.02,.025,1) if 'circuit' in st else old
    pitch,yaw,sc_,at={'side':(8,-80,12.6,(-.9,0,2.0)),'game':(45,-60,12.4,(-.9,0,1.9)),'head':(12,-50,4.6,(3.4,0,2.9))}[view]
    sc.render.resolution_y=int(W*(.72 if view=='game' else .5 if view=='side' else .72))
    a,b=math.radians(pitch),math.radians(yaw);d=Vector((math.cos(a)*math.cos(b),math.cos(a)*math.sin(b),math.sin(a)))
    c.location=Vector(at)+d*40;c.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=sc_
    sc.render.filepath=os.path.join(out,f'{st}_{tm}_{view}.png');bpy.ops.render.render(write_still=True)
