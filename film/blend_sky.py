"""Native Cycles lighting for the portable edit. The four HDR skies are CC0 by
Poly Haven. Their names and source links are listed next to the deliverables.
The effects here use material nodes and keyframes only.
"""
from pathlib import Path
from collections import Counter
import math,json
import bpy,numpy as np
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
PROFILES=[
 ('kloofendal_48d_partly_cloudy_puresky',(2.128,2.176,2.284),'薄云',.59497),
 ('overcast_soil_puresky',(.392,.427,.479),'雨云',.4668),
 ('wasteland_clouds_puresky',(.486,.294,.245),'晚霞',.59961),
 ('qwantani_dusk_1_puresky',(.082,.091,.147),'暮蓝',.59448),
]

def add(tree,kind,x,y,label=''):
    inst=tree.nodes.new(kind);inst.location=(x,y)
    if label:inst.label=label
    return inst

def sky(s,t,m,animate):
    w=s.world
    w.name='航空港 · 晴雨晨昏'
    nodes=w.node_tree
    nodes.nodes.clear()
    link=nodes.links.new
    coord=add(nodes,'ShaderNodeTexCoord',-1710,290,'方向')
    sun=np.unwrap(np.arctan2(m[:,16],m[:,17]))
    skyMaps=[]
    for i,(name,gain,label,bright) in enumerate(PROFILES):
        y=705-i*358
        mapping=add(nodes,'ShaderNodeMapping',-1450,y,label)
        tex=add(nodes,'ShaderNodeTexEnvironment',-1190,y,label)
        img=bpy.data.images.load(str(ROOT/'work/skies'/(name+'.hdr')),check_existing=True)
        img.pack()
        tex.image=img
        rotation=math.tau*(.25-bright)
        if i==0:
            angles=np.zeros((len(t),3));angles[:,2]=sun+rotation
            animate(nodes,mapping.inputs['Rotation'].path_from_id('default_value'),angles,t+1,name='天光 · 风云')
        else:mapping.inputs['Rotation'].default_value[2]=math.radians(255.)+rotation
        link(coord.outputs['Generated'],mapping.inputs['Vector'])
        link(mapping.outputs[0],tex.inputs['Vector'])
        col=add(nodes,'ShaderNodeVectorMath',-842,y,'色温与亮度');col.operation='MULTIPLY'
        col.inputs[1].default_value=gain
        cap=add(nodes,'ShaderNodeVectorMath',-637,y,'太阳高光');cap.operation='MINIMUM'
        cap.inputs[1].default_value=(12,10,8) if i in (0,2) else (2.2,2.2,2.2)
        link(tex.outputs[0],col.inputs[0]);link(col.outputs[0],cap.inputs[0])
        skyMaps.append(cap.outputs[0])
    last=skyMaps[0]
    for i,(idx,title) in enumerate([(26,'阴晴'),(22,'日落'),(23,'暮色')]):
        mix=add(nodes,'ShaderNodeMixRGB',-398+i*206,480-i*165,title)
        link(last,mix.inputs[1]);link(skyMaps[i+1],mix.inputs[2])
        animate(nodes,mix.inputs[0].path_from_id('default_value'),m[:,idx],t+1)
        last=mix.outputs[0]
    # Exclude the direct HDR sun from diffuse bounces, since that contribution is
    # already animated on the explicit sun. Retain the HDR in specular reflections.
    rays=add(nodes,'ShaderNodeLightPath',-225,-203)
    test=add(nodes,'ShaderNodeMath',36,-191);test.operation='MAXIMUM'
    link(rays.outputs['Is Camera Ray'],test.inputs[0]);link(rays.outputs['Is Glossy Ray'],test.inputs[1])
    skyMix=add(nodes,'ShaderNodeMixRGB',263,203,'天空反射')
    link(test.outputs[0],skyMix.inputs[0]);link(last,skyMix.inputs[2])
    blue=np.array([.31,.42,.57]);cloud=np.array([.477,.508,.57])
    amb=blue+(cloud-blue)*m[:,26:27]
    amb+=(np.array([.332,.266,.322])-amb)*m[:,22:23]
    amb+=(np.array([.054,.089,.175])-amb)*m[:,23:24]
    animate(nodes,skyMix.inputs[1].path_from_id('default_value'),np.column_stack([amb,np.ones(len(t))]),t+1)
    bg=add(nodes,'ShaderNodeBackground',505,222)
    result=add(nodes,'ShaderNodeOutputWorld',866,222)
    link(skyMix.outputs[0],bg.inputs[0]);link(bg.outputs[0],result.inputs[0])
    # Preserve headroom over the wet grounds.
    animate(s,'view_settings.exposure',.20+.21*m[:,26]+.22*m[:,22]+.47*m[:,23],t+1,name='天空 · 曝光')

def lampGroup(s,t,m,animate):
    data=json.loads((ROOT/'work/film/practicals.json').read_text())
    lights=bpy.data.collections.new('17 · 道路与沿湖灯光')
    s.collection.children.link(lights)
    evenings=np.clip(m[:,23]+m[:,22]*.113,0.,1.)
    bank={}
    for x,y,z,r,energy,green,blue,down in data['points']:
        watts=round(energy*9.15,1)
        idx=(round(r,1),watts,round(green/energy,2),round(blue/energy,2),round(down,1))
        if idx not in bank:
            lamp=bpy.data.lights.new('池畔与路灯 %02d'%(len(bank)+1),'POINT')
            lamp.color=(1.,green/energy,blue/energy)
            lamp.shadow_soft_size=max(.14,z*.093)
            lamp.use_custom_distance=True
            lamp.cutoff_distance=r
            lamp.use_shadow=True
            animate(lamp,'energy',watts*evenings,t+1)
            bank[idx]=lamp
        o=bpy.data.objects.new('晚灯',bank[idx])
        o.location=(x,y,z-.17)
        lights.objects.link(o)
    # A single line mesh follows the geometry of the bridges in the film.
    mesh=bpy.data.meshes.new('梦云湖 · 桥灯')
    verts=data['rails']
    mesh.from_pydata(verts,[],[(i,i+1,i+2) for i in range(0,len(verts),3)])
    obj=bpy.data.objects.new('梦云湖 · 灯带',mesh)
    lights.objects.link(obj)
    material=bpy.data.materials.new('桥灯 · 暖黄');material.use_nodes=True
    material.diffuse_color=(.32,.18,.09,1)
    p=material.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=material.diffuse_color
    p.inputs['Emission Color'].default_value=(1.,.398,.077,1.)
    animate(material.node_tree,p.inputs['Emission Strength'].path_from_id('default_value'),2.7*evenings,t+1)
    mesh.materials.append(material)
    return evenings

def windows(t,evenings,animate):
    group=bpy.data.node_groups.new('楼宇灯火 · 以世界坐标分房间','ShaderNodeTree')
    group.interface.new_socket(name='暖光',in_out='OUTPUT',socket_type='NodeSocketColor')
    geo=add(group,'ShaderNodeNewGeometry',-1110,94)
    scale=add(group,'ShaderNodeVectorMath',-891,94);scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(.309,.309,.267)
    floor=add(group,'ShaderNodeVectorMath',-674,94);floor.operation='FLOOR'
    noise=add(group,'ShaderNodeTexWhiteNoise',-463,94)
    variation=add(group,'ShaderNodeValToRGB',-214,94,'室内色温')
    shade=variation.color_ramp
    shade.elements[0].color=(.002,.001,.001,1.)
    shade.elements[0].position=.40
    shade.elements[1].color=(1.,.78,.49,1.)
    shade.elements.new(.54).color=(.57,.229,.049,1.)
    illumination=add(group,'ShaderNodeVectorMath',113,94,'天色');illumination.operation='SCALE'
    animate(group,illumination.inputs['Scale'].path_from_id('default_value'),evenings*.90,t+1)
    out=add(group,'NodeGroupOutput',364,94)
    link=group.links.new
    for x,y in [(geo,scale),(scale,floor),(floor,noise),(noise,variation),(variation,illumination),(illumination,out)]:link(x.outputs[0],y.inputs[0])
    seen={}
    for mesh in list(bpy.data.meshes):
        if mesh.name.startswith(('远景路','校园 ·','苗圃_','绿地','行人','共享单车','小汽车','体育','南区田径场','北区田径场','梦云湖','南大门','腾飞广场','北区网球场','北区室外篮球场','大件路','生活','民大路','地形','映月潭')):continue
        for i,mat in enumerate(list(mesh.materials)):
            if not mat or not mat.name.startswith('窗 ·'):continue
            if mat.name not in seen:
                tinted=mat.copy();tinted.name='入夜 · '+mat.name
                nt=tinted.node_tree;p=nt.nodes.get('Principled BSDF')
                if p is None:continue
                g=add(nt,'ShaderNodeGroup',-349,-228);g.node_tree=group
                nt.links.new(g.outputs[0],p.inputs['Emission Color'])
                p.inputs['Emission Strength'].default_value=1.
                seen[mat.name]=tinted
            mesh.materials[i]=seen[mat.name]
    return len(seen)

def vegetation(t,m,animate):
    # Derive new leaf-only materials so the same green on a shirt or court
    # does not change with the seasons. Group species variations by data.
    seen={}
    for mesh in list(bpy.data.meshes):
        if not mesh.name.startswith('苗圃_'):continue
        kind=mesh.name.split('_')[1]
        blossoming=kind=='broad' and any('_'+str(i) in mesh.name for i in (1,5))
        for k,mat in enumerate(list(mesh.materials)):
            col=np.array(mat.diffuse_color[:3])
            if col[1]<.98*col[0] or col[1]<1.12*col[2] or col[0]>.7:continue
            key=(mat.name,kind,blossoming)
            if key not in seen:
                own=mat.copy()
                own.name='叶色 · '+kind+' '+mat.name
                changes=col+np.zeros((len(t),3))
                value=.7*col[1]+.3*col[0]
                if blossoming:
                    changes+=(np.array([.95,.431,.517])*(.29+2.47*value)-changes)*m[:,24:25]*.91
                amount={'ginkgo':.97,'platanus':.028,'broad':.32,'willow':.155}.get(kind,.015)
                gold=np.array([1.,.621 if kind=='ginkgo' else .412,.044])*(.109+2.88*value)
                changes+=(gold-changes)*m[:,25:26]*amount
                frost=np.array([.72,.805,.91])*(.57+value)
                changes+=(frost-changes)*m[:,21:22]*.094
                changes=np.column_stack([np.clip(changes,0.,1.),np.ones(len(t))])
                p=own.node_tree.nodes.get('Principled BSDF')
                pigment=p.inputs['Base Color']
                if pigment.is_linked:
                    texture=pigment.links[0].from_node
                    if texture.type=='MIX_RGB' and texture.blend_type=='MULTIPLY':pigment=texture.inputs[1]
                animate(own.node_tree,pigment.path_from_id('default_value'),changes,t+1)
                animate(own,'diffuse_color',changes,t+1)
                seen[key]=own
            mesh.materials[k]=seen[key]
    return len(seen)

def ground(t,m,animate):
    season=bpy.data.node_groups.new('初雪 · 覆盖朝上的表面','ShaderNodeTree')
    season.interface.new_socket(name='雪层',in_out='OUTPUT',socket_type='NodeSocketFloat')
    geo=add(season,'ShaderNodeNewGeometry',-718,90)
    sep=add(season,'ShaderNodeSeparateXYZ',-495,90)
    trim=add(season,'ShaderNodeMapRange',-276,90)
    trim.inputs['From Min'].default_value=.42
    trim.inputs['From Max'].default_value=.931
    level=add(season,'ShaderNodeMath',-56,90);level.operation='MULTIPLY'
    animate(season,level.inputs[1].path_from_id('default_value'),.87*m[:,21],t+1)
    out=add(season,'NodeGroupOutput',152,90)
    link=season.links.new
    link(geo.outputs['Normal'],sep.inputs[0]);link(sep.outputs[2],trim.inputs[0]);link(trim.outputs[0],level.inputs[0]);link(level.outputs[0],out.inputs[0])
    finishes=['#57616A','#424D5B','#586470','#58616A','#63727A','#5C6568','#5B6569','#525C62']
    lawns=['#678551','#647564','#89A865','#7E9D60','#93AA66','#7A9954','#95B372','#819965']
    paving=['#C2C1B5','#E8E4D5','#D5D5C6','#D3D4C9','#DBE0D9']
    for mat in list(bpy.data.materials):
        if not mat.use_nodes:continue
        leaves=mat.name.startswith('叶色 ·')
        code=mat.name.upper()
        nt=mat.node_tree;p=nt.nodes.get('Principled BSDF')
        if not p:continue
        if code.startswith('湖水'):
            noise=next(n for n in nt.nodes if n.type=='TEX_NOISE' and n.inputs['Scale'].default_value>1.)
            noise.noise_dimensions='4D'
            animate(nt,noise.inputs['W'].path_from_id('default_value'),np.sin(math.tau*16*t/10800)*1.5,t+1)
            continue
        if code not in finishes+lawns+paving and not code.startswith('草地') and not leaves:continue
        source=p.inputs['Base Color']
        group=add(nt,'ShaderNodeGroup',-435,533);group.node_tree=season
        mix=add(nt,'ShaderNodeMixRGB',-207,482,'雪与本色')
        if source.is_linked:
            origin=source.links[0].from_socket
            nt.links.new(origin,mix.inputs[1])
        else:mix.inputs[1].default_value=source.default_value[:]
        mix.inputs[2].default_value=(.215,.236,.26,1) if code in finishes else (.774,.837,.88,1)
        if leaves:
            group.location=(-646,511)
            mix.location=(-46,511)
        nt.links.new(group.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],source)
        if code in finishes+paving:
            animate(nt,p.inputs['Roughness'].path_from_id('default_value'),.72-.55*m[:,27],t+1)
    return True

def install(s,table,animate):
    i=np.arange(0,len(table),15)
    a=table[i]
    sky(s,i,a,animate)
    e=lampGroup(s,i,a,animate)
    # The material keys change on the scale of seconds rather than frames.
    sparse=np.arange(0,len(table),30)
    count=windows(i,e,animate)
    leaves=vegetation(sparse,table[sparse],animate)
    ground(sparse,table[sparse],animate)
    import blend_trees
    blend_trees.install()
    print('Glass hues',count,'Botanical material variations',leaves)
