# bake position + normal of every hide texel -> npz ; report uv overlap; grid render
import bpy,sys,numpy as np
glb,out=sys.argv[-2:]
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=glb)
ob=[o for o in bpy.data.objects if o.type=='MESH' and o.data.uv_layers and len(o.data.polygons)>5000][0]
arm=ob.parent; me=ob.data
for m in ob.modifiers: m.show_viewport=False
mw=np.array(ob.matrix_world)
v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]
n=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('normal',n);n=n.reshape(-1,3)@mw[:3,:3].T
me.calc_loop_triangles();T=len(me.loop_triangles)
tv=np.empty(T*3,np.int32);me.loop_triangles.foreach_get('vertices',tv);tv=tv.reshape(-1,3)
tl=np.empty(T*3,np.int32);me.loop_triangles.foreach_get('loops',tl);tl=tl.reshape(-1,3)
tm=np.empty(T,np.int32);me.loop_triangles.foreach_get('material_index',tm)
uv=np.empty(len(me.loops)*2,np.float32);me.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2)
hide=tm==[i for i,m in enumerate(me.materials) if 'Hide' in m.name][0]
R=2048
P=np.full((R,R,3),np.nan,np.float32);N=np.zeros((R,R,3),np.float32);C=np.zeros((R,R),np.uint8);BAD=np.zeros((R,R),bool)
for a,l in zip(tv[hide],tl[hide]):
    q=uv[l]*R-.5
    lo=np.maximum(np.floor(q.min(0)-1),0).astype(int);hi=np.minimum(np.ceil(q.max(0)+1),R-1).astype(int)
    d=(q[1,1]-q[2,1])*(q[0,0]-q[2,0])+(q[2,0]-q[1,0])*(q[0,1]-q[2,1])
    if abs(d)<1e-9: continue
    x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1))
    b0=((q[1,1]-q[2,1])*(x-q[2,0])+(q[2,0]-q[1,0])*(y-q[2,1]))/d
    b1=((q[2,1]-q[0,1])*(x-q[2,0])+(q[0,0]-q[2,0])*(y-q[2,1]))/d
    b2=1-b0-b1; k=np.minimum(np.minimum(b0,b1),b2)
    s=k>-.35; i=k>.02
    w=np.stack([b0,b1,b2],-1)
    pp=w@v[a]; two=C[y,x]>0; q0=P[y,x]; far=np.hypot(np.hypot(pp[...,0]-q0[...,0],pp[...,2]-q0[...,2]),np.abs(pp[...,1])-np.abs(q0[...,1]))>.08
    k2=i&two&far; BAD[y[k2],x[k2]]=True
    C[y[i],x[i]]+=1
    s&=(np.isnan(P[y,x,0])|(k>=0))
    P[y[s],x[s]]=(w@v[a])[s];N[y[s],x[s]]=(w@n[a])[s]
print("COVER",(C>0).mean(),"OVERLAP",(C>1).sum()/(C>0).sum(),"BOX",v.min(0),v.max(0))
np.savez(out,P=P,N=N,BAD=BAD);print('COVER bad',BAD.sum()/(C>0).sum())
for b in arm.data.bones: print("BONE",b.name,[round(k,2) for k in arm.matrix_world@b.head_local])
