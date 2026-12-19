"""Four native Geometry Nodes particle systems for the animated Blender edit.
Particles are attached to a moving air mass. The camera chooses the visible
cell, but it never carries the individual rain drops along with its motion.
"""
from pathlib import Path
import math
import bpy
import numpy as np
from mathutils import Vector

# Title, start/full, full/end, side radius, particle count, velocity, size, colour, opacity.
SYSTEMS=(
 ('春日 · 花瓣',(18.,23.,34.,37.8),16.,2100,(-1.64,-.51,-1.02),(.019,.036,.005),(1.,.45,.55),.96),
 ('夏日 · 雨丝',(38.5,44.5,54.5,61.5),20.,11300,(1.9,1.3,-16.7),(.006,.006,.159),(.66,.79,.98),.32),
 ('秋日 · 落叶',(105.,109.,115.,118.2),17.,2150,(-1.66,-.51,-1.12),(.039,.064,.009),(1.,.502,.034),.95),
 ('冬日 · 初雪',(142.5,149.5,157.,164.),18.,10700,(1.18,.69,-1.65),(.019,.019,.019),(.95,.99,1.),.9),
)

def install(scene,animate):
    rng=np.random.default_rng(64389)
    layer=bpy.data.collections.new('18 · 风与四季')
    scene.collection.children.link(layer)
    for idx,(label,interval,extent,count,speed,dim,color,alpha) in enumerate(SYSTEMS):
        mesh=bpy.data.meshes.new(label+' · 种子')
        pts=rng.uniform(-extent,extent,(count,3)).astype('f')
        mesh.from_pydata(pts.tolist(),[],[])
        mesh.update()
        obj=bpy.data.objects.new(label,mesh)
        layer.objects.link(obj)
        obj.visible_shadow=False
        obj.visible_diffuse=False
        obj.visible_glossy=False
        obj.visible_transmission=False
        obj.visible_volume_scatter=False
        material=bpy.data.materials.new(label+' · 颜色');material.use_nodes=True
        material.diffuse_color=(*color,1.)
        p=material.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=(*color,1.)
        p.inputs['Emission Color'].default_value=(*color,1.)
        p.inputs['Emission Strength'].default_value=.91 if idx==3 else .56
        p.inputs['Alpha'].default_value=alpha
        mesh.materials.append(material)
        a,b,c,d=interval
        for key in ['hide_viewport','hide_render']:
            animate(obj,key,[1,0,1],[1,1+round(a*60),1+round(d*60)],hold=True)
        group=bpy.data.node_groups.new(label+' · 空间流场','GeometryNodeTree')
        group.interface.new_socket(name='种子',in_out='INPUT',socket_type='NodeSocketGeometry')
        group.interface.new_socket(name='粒子',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        def add(code,x,y,title=''):
            n=group.nodes.new(code);n.location=(x,y)
            n.label=title
            return n
        def feed(value,node,slot=0):
            if isinstance(value,bpy.types.NodeSocket):group.links.new(value,node.inputs[slot])
            else:node.inputs[slot].default_value=value
        def vec(operation,x,y,left,right=None):
            n=add('ShaderNodeVectorMath',x,y);n.operation=operation
            feed(left,n)
            if right is not None:feed(right,n,3 if operation=='SCALE' else 1)
            return n.outputs[1 if operation=='LENGTH' else 0]
        def mathnode(operation,x,y,left,right):
            n=add('ShaderNodeMath',x,y);n.operation=operation
            feed(left,n);feed(right,n,1)
            return n.outputs[0]
        def remap(x,y,value,l,h,u,v):
            n=add('ShaderNodeMapRange',x,y);n.clamp=True
            n.interpolation_type='SMOOTHSTEP'
            for j,f in enumerate([value,l,h,u,v]):feed(f,n,j)
            return n.outputs[0]
        def randomValue(x,y,lo,hi,seed):
            n=add('FunctionNodeRandomValue',x,y);n.data_type='FLOAT'
            n.inputs[2].default_value=lo;n.inputs[3].default_value=hi;n.inputs[8].default_value=seed
            return n.outputs[1]
        mod=obj.modifiers.new(label,'NODES');mod.node_group=group
        start=add('NodeGroupInput',-520,830)
        pos=add('GeometryNodeInputPosition',-1890,500).outputs[0]
        camera=add('GeometryNodeObjectInfo',-1740,-510,'飞行镜头')
        camera.inputs[0].default_value=scene.camera
        eye=camera.outputs['Location']
        clock=add('GeometryNodeInputSceneTime',-1890,183)
        age=mathnode('SUBTRACT',-1700,186,clock.outputs['Seconds'],b+1/60)
        offset=vec('SCALE',-1500,180,speed,age)
        wind=vec('ADD',-1265,509,pos,offset)
        if idx!=1:
            phase=vec('SCALE',-1500,-85,(2.13,1.73,1.18),age)
            local=vec('ADD',-1275,-55,pos,phase)
            flow=vec('SINE',-1060,-72,local)
            swirl=vec('MULTIPLY',-870,-73,flow,(.53,.5,.29))
            wind=vec('ADD',-686,490,wind,swirl)
        p=vec('SUBTRACT',-453,488,wind,eye)
        wrap=add('ShaderNodeVectorMath',-240,492,'远端回收');wrap.operation='WRAP'
        feed(p,wrap);feed((extent,)*3,wrap,1);feed((-extent,)*3,wrap,2)
        place=vec('ADD',-22,487,wrap.outputs[0],eye)
        scatter=add('GeometryNodeSetPosition',273,807)
        feed(start.outputs[0],scatter);feed(place,scatter,2)
        # The fields after Set Position are evaluated against the new world coordinates.
        final=add('GeometryNodeInputPosition',-609,-418).outputs[0]
        delta=vec('SUBTRACT',-369,-490,final,eye)
        dist=vec('LENGTH',-147,-465,delta)
        far=remap(62,-271,dist,extent*.67,extent*.99,1.,0.)
        near=remap(65,-615,dist,.37,1.3,0.,1.)
        mask=mathnode('MULTIPLY',291,-418,near,far)
        alt=add('ShaderNodeSeparateXYZ',-376,-934);feed(final,alt)
        ground=remap(-119,-945,alt.outputs[2],.057,.42,0.,1.)
        if idx in (0,2):
            low=remap(-101,-1243,alt.outputs[2],7.,16.,1.,0.)
            ground=mathnode('MULTIPLY',162,-1054,ground,low)
        body=mathnode('MULTIPLY',544,-432,mask,ground)
        rate=randomValue(333,-741,.54,1.26,56)
        size=mathnode('MULTIPLY',765,-485,body,rate)
        fade=add('ShaderNodeMath',986,-498,'季节变化');fade.operation='MULTIPLY'
        feed(size,fade)
        animate(group,fade.inputs[1].path_from_id('default_value'),[0.,1.,1.,0.],np.array(interval)*60+1)
        scale=vec('SCALE',1196,-489,dim,fade.outputs[0])
        active=mathnode('GREATER_THAN',1189,-186,fade.outputs[0],.017)
        geo=add('GeometryNodeMeshIcoSphere',531,488)
        geo.inputs['Radius'].default_value=1.
        geo.inputs['Subdivisions'].default_value=1
        tint=add('GeometryNodeSetMaterial',780,506)
        feed(geo.outputs[0],tint)
        tint.inputs['Material'].default_value=material
        inst=add('GeometryNodeInstanceOnPoints',1512,774)
        feed(scatter.outputs[0],inst)
        feed(active,inst,'Selection')
        feed(tint.outputs[0],inst,'Instance')
        feed(scale,inst,'Scale')
        if idx==1:inst.inputs['Rotation'].default_value=Vector(speed).to_track_quat('Z','Y').to_euler()
        elif idx!=3:
            randomAxis=randomValue(290,-1414,0.,math.tau,27)
            turn=mathnode('ADD',702,-1242,randomAxis,age)
            spin=vec('SCALE',949,-1132,(1.62,1.04,2.11),turn)
            feed(spin,inst,'Rotation')
        out=add('NodeGroupOutput',1771,787)
        feed(inst.outputs[0],out)
        obj['时段']='%.2f–%.2f s'%(a,d)
        obj['速度 m/s']=list(speed)
