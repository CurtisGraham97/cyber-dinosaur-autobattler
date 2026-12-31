"""Where every texel of a dino's skins sits on its body. args: models folder, out folder, ids
Writes <id>_<slot>.npz with P (place), N (normal), B (bone number), BAD (shared by parts in different places), C (the picture)."""
import bpy,sys,os,math,numpy as np
from mathutils import Vector
M,O,ids=sys.argv[-3:]
R=2048
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=p)
    ob=max((o for o in bpy.data.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)),key=lambda o:len(o.data.vertices))
    me=ob.data;mw=np.array(ob.matrix_world);n=len(me.vertices)
    v=np.empty(n*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]
    nn=np.empty(n*3,np.float32);me.vertices.foreach_get('normal',nn);nn=nn.reshape(-1,3)@mw[:3,:3].T
    vb=np.array([max(((g.weight,g.group) for g in x.groups),default=(0,0))[1] for x in me.vertices])
    me.calc_loop_triangles();T=len(me.loop_triangles)
    tv=np.empty(T*3,np.int32);me.loop_triangles.foreach_get('vertices',tv);tl=np.empty(T*3,np.int32);me.loop_triangles.foreach_get('loops',tl)
    tm=np.empty(T,np.int32);me.loop_triangles.foreach_get('material_index',tm)
    uv=np.empty(len(me.loops)*2,np.float32);me.uv_layers[0].data.foreach_get('uv',uv)
    return ob,me,v,nn,vb,tv.reshape(-1,3),tl.reshape(-1,3),tm,uv.reshape(-1,2)
def pic(m):
    if not m.use_nodes: return None
    b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
    if not b or not b[0].inputs['Base Color'].links: return None
    st=[b[0].inputs['Base Color'].links[0].from_node]
    while st:
        n=st.pop()
        if n.type=='TEX_IMAGE': return n.image
        st+= [l.from_node for i in n.inputs for l in i.links]
def raster(tv,tl,v,nn,vb,uv):
    P=np.full((R,R,3),np.nan,np.float32);N=np.zeros((R,R,3),np.float32);C=np.zeros((R,R),np.uint8);BAD=np.zeros((R,R),bool);B=np.full((R,R),-1,np.int16)
    for a,l in zip(tv,tl):
        q=uv[l]*R-.5;lo=np.maximum(np.floor(q.min(0)-1),0).astype(int);hi=np.minimum(np.ceil(q.max(0)+1),R-1).astype(int)
        d=(q[1,1]-q[2,1])*(q[0,0]-q[2,0])+(q[2,0]-q[1,0])*(q[0,1]-q[2,1])
        if abs(d)<1e-9 or (hi<lo).any(): continue
        x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1))
        b0=((q[1,1]-q[2,1])*(x-q[2,0])+(q[2,0]-q[1,0])*(y-q[2,1]))/d;b1=((q[2,1]-q[0,1])*(x-q[2,0])+(q[0,0]-q[2,0])*(y-q[2,1]))/d
        w=np.stack([b0,b1,1-b0-b1],-1);k=w.min(-1);i=k>.02;s=k>-.35
        pp=w@v[a];q0=P[y,x];far=np.hypot(np.hypot(pp[...,0]-q0[...,0],pp[...,2]-q0[...,2]),np.abs(pp[...,1])-np.abs(q0[...,1]))>SIZE*.007
        e=i&(C[y,x]>0)&far;BAD[y[e],x[e]]=True;C[y[i],x[i]]+=1
        s&=np.isnan(q0[...,0])|(k>=0)
        P[y[s],x[s]]=pp[s];N[y[s],x[s]]=(w@nn[a])[s];B[y[s],x[s]]=vb[a][w.argmax(-1)][s]
    return P,N,B,BAD,C
for d in ids.split(','):
    seen={}
    for f in (d,d+'_mech',d+'_tier1',d+'_tier2',d+'_tier3'):
        ob,me,v,nn,vb,tv,tl,tm,uv=load(f'{M}/{d}/{f}.glb');SIZE=np.ptp(v,0).max()
        for i,m in enumerate(me.materials):
            im=pic(m)
            if im is None: continue
            k=tm==i;tier='tier' in f
            slot='mech' if (f.endswith('_mech') or m.name.startswith('Mech')) else 'feather' if 'Feather' in m.name else 'tuft' if 'Tuft' in m.name else 'hide'
            if not tier:
                P,N,B,BAD,C=raster(tv[k],tl[k],v,nn,vb,uv)
                a=np.empty(im.size[0]*im.size[1]*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(im.size[1],im.size[0],4)
                if im.size[0]!=R: print('SIZE',f,m.name,tuple(im.size)); r=im.size[0]/R; ii=(np.arange(R)*r).astype(int); a=a[ii][:,ii]
                np.savez(f'{O}/{d}_{slot}.npz',P=P,N=N,B=B,BAD=BAD,C=a[...,:3],bones=[g.name for g in ob.vertex_groups]);seen[slot]=P
                print('BAKE',f,m.name,slot,'cover %.2f bad %.3f'%((C>0).mean(),BAD.sum()/max(1,(C>0).sum())),'tris',k.sum(),im.name)
            else:
                P=seen.get(slot)
                if P is None: print('CHECK',f,m.name,slot,'NO MAP');continue
                c=uv[tl[k]].mean(1);w=v[tv[k]].mean(1);px=np.clip((c*R).astype(int),0,R-1);q=P[px[:,1],px[:,0]];q=q.copy();e=np.hypot(np.hypot(q[:,0]-w[:,0],q[:,2]-w[:,2]),np.abs(q[:,1])-np.abs(w[:,1]))/SIZE
                print('CHECK',f,m.name,slot,'tris',k.sum(),'median off %.4f'%np.nanmedian(e),'over 2%%: %.3f'%np.mean(~(e<.02)))
        if f==d:
            arm=ob.find_armature();print('BONES',d,' '.join('%s(%.2f,%.2f,%.2f)'%(b.name,*(arm.matrix_world@b.head_local)) for b in arm.data.bones if not b.name.endswith(('_R','.R'))))
            print('BOX',d,v.min(0).round(2),v.max(0).round(2))
