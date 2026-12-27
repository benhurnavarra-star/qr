import bpy,sys,math,time,os,random
import numpy as np
from mathutils import Vector,Matrix
random.seed(4)
FPS=24; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fr'); os.makedirs(OUT,exist_ok=True)
SH=dict(A=(0,6),B=(6,11),C=(11,17),D=(17,23),E=(23,34),F=(34,38),G=(38,44),H=(44,50))
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; G={}
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]; return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)
MC={}
def mat(h,rough=.6,metal=0,em=0,alpha=1,bump=0,scale=8):
    k=(h,rough,metal,em,alpha,bump,scale)
    if k in MC: return MC[k]
    m=bpy.data.materials.new(h); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    p=next(x for x in n if x.type=='BSDF_PRINCIPLED'); c=(*lin(h),1)
    p.inputs['Base Color'].default_value=c; p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal
    p.inputs['Alpha'].default_value=alpha
    if em: p.inputs['Emission Color'].default_value=c; p.inputs['Emission Strength'].default_value=em
    if alpha<1: m.surface_render_method='BLENDED'
    if bump:
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=5
        b=n.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; l.new(t.outputs[0],b.inputs['Height']); l.new(b.outputs[0],p.inputs['Normal'])
        r=n.new('ShaderNodeMix'); r.data_type='RGBA'; r.inputs[6].default_value=tuple(x*.6 for x in c[:3])+(1,); r.inputs[7].default_value=tuple(min(1,x*1.25) for x in c[:3])+(1,)
        l.new(t.outputs[0],r.inputs[0]); l.new(r.outputs[2],p.inputs['Base Color'])
    MC[k]=m; return m
def reg(o,g,m=None,parent=None,smooth=True):
    G.setdefault(g,[]).append(o)
    if m: o.data.materials.append(m)
    if smooth and o.type=='MESH':
        for p in o.data.polygons: p.use_smooth=True
    if parent: o.parent=parent
    return o
def sph(g,loc,sc,m,parent=None,seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,location=loc); o=bpy.context.object; o.scale=sc if hasattr(sc,'__len__') else (sc,)*3; return reg(o,g,m,parent)
def cyl(g,loc,r,h,m,parent=None,r2=None,rot=(0,0,0),v=40,smooth=True):
    bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r if r2 is None else r2,depth=h,location=loc,rotation=rot); o=bpy.context.object
    reg(o,g,m,parent,smooth)
    if smooth:
        e=o.modifiers.new('e','EDGE_SPLIT'); e.split_angle=.7
    return o
def box(g,loc,sc,m,parent=None,rot=(0,0,0),bev=.03):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot); o=bpy.context.object; o.scale=sc; bpy.ops.object.transform_apply(location=False,rotation=False)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=2
    return reg(o,g,m,parent,False)
def tor(g,loc,R,r,m,parent=None,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,location=loc,rotation=rot,major_segments=56,minor_segments=12); return reg(bpy.context.object,g,m,parent)
def emp(g,loc):
    o=bpy.data.objects.new('e',None); S.collection.objects.link(o); o.location=loc; return reg(o,g)
def mesh(g,vs,fs,m,parent=None,smooth=False):
    d=bpy.data.meshes.new('m'); d.from_pydata(vs,[],fs); d.update(); o=bpy.data.objects.new('m',d); S.collection.objects.link(o); return reg(o,g,m,parent,smooth)
def light(g,kind,loc,e,col,size=1,rot=None):
    d=bpy.data.lights.new('l',kind); d.energy=e; d.color=lin(col); o=bpy.data.objects.new('l',d); S.collection.objects.link(o); o.location=loc
    if kind=='AREA': d.size=size
    if kind in('POINT','SPOT'): d.shadow_soft_size=size
    if rot: o.rotation_euler=rot
    return reg(o,g)
# --- palette
IND,PLUM,AMB,COR,CRM,BRS,MUS,MOSS,INK='1b1f4a','4b2a63','ffb347','e8604c','f3e6cf','c08a3e','e2a72e','5d7a4a','17132b'
skin='b9774f'
# --- toy-wood people, facing -Y, feet at origin
def person(g,loc,coat,kind):
    r=emp(g,loc); C=mat(coat,.45,bump=.15,scale=14); K=mat(skin,.55,bump=.08,scale=20); I=mat(INK,.25)
    cyl(g,(0,0,.72),.56,1.1,C,r,.3); sph(g,(0,0,1.26),(.31,.29,.16),C,r); tor(g,(0,0,.2),.55,.05,mat(BRS,.4),r)
    for s in(-1,1): sph(g,(s*.24,-.12,.09),(.19,.28,.12),mat('3b2a4f',.35),r)
    h=emp(g,(0,0,1.72)); h.parent=r
    sph(g,(0,0,0),(.42,.39,.4),K,h); sph(g,(0,-.4,-.05),(.09,.1,.08),mat('a0583c',.5),h)
    ey=[]
    for s in(-1,1):
        ey.append(sph(g,(s*.155,-.355,.07),(.05,.03,.075),I,h)); sph(g,(s*.25,-.31,-.09),(.08,.04,.05),mat('d9745a',.7),h)
    M=sph(g,(0,-.372,-.18),(.09,.03,.03),I,h)
    if kind=='ising':
        W=mat('d9d6e3',.7,bump=.5,scale=22); sph(g,(0,.09,.12),(.455,.4,.39),W,h); sph(g,(0,.12,.56),.19,W,h); cyl(g,(0,.12,.6),.015,.6,mat(COR,.4),h,rot=(0,1.2,0))
        for s in(-1,1): tor(g,(s*.155,-.4,.06),.115,.013,mat(BRS,.25,1),h,(math.pi/2,0,0))
        tor(g,(0,0,1.33),.27,.1,mat(MOSS,.9,bump=.8,scale=30),r)
    else:
        B=mat('4a2f2a',.85,bump=.6,scale=25); sph(g,(0,-.1,-.24),(.36,.3,.22),B,h); M.location=(0,-.41,-.17); M.scale=(.1,.03,.035); M.data.materials[0]=mat('f0b7a0',.6)
        cyl(g,(0,.02,.3),.4,.2,mat('2d6f7a',.8,bump=.6,scale=30),h,.36); sph(g,(0,.02,.4),(.36,.36,.14),mat('2d6f7a',.8,bump=.6,scale=30),h); sph(g,(0,.02,.58),.09,mat(COR,.8),h)
    arms=[]
    for s in(-1,1):
        a=emp(g,(s*.33,0,1.2)); a.parent=r; cyl(g,(0,0,-.27),.13,.54,C,a,.1); sph(g,(0,0,-.58),.13,K,a); arms.append(a)
    return dict(r=r,h=h,ey=ey,m=M,L=arms[0],R=arms[1])
def blink(p,t,o=0):
    b=.12 if (t+o)%2.7<.12 else 1
    for e in p['ey']: e.scale[2]=.075*b
# ================= OUTSIDE
N=130; SZ=90
gx,gy=np.meshgrid(np.linspace(-SZ/2,SZ/2,N),np.linspace(-SZ/2,SZ/2,N)); 
def H(x,y,t,a=1): return a*(.5*np.sin(.33*x+.9*t)+.38*np.sin(.27*y-.45*x+1.3*t+1)+.2*np.sin(.9*y+.5*x+2*t)+.09*np.sin(1.9*x-1.3*y+3*t))
vs=np.stack([gx.ravel(),gy.ravel(),np.zeros(N*N)],1); fs=[(i*N+j,i*N+j+1,(i+1)*N+j+1,(i+1)*N+j) for i in range(N-1) for j in range(N-1)]
sea=mesh('out',vs.tolist(),fs,mat('1f3f78',.18,bump=.25,scale=3),smooth=True)
rk=mat('3d3352',.85,bump=1,scale=4)
def rock(x,y,z,s):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,location=(x,y,z)); o=bpy.context.object
    for v in o.data.vertices: v.co*=1+.16*math.sin(5*v.co.x+x)+.13*math.sin(6*v.co.y+y*2)+.1*math.sin(7*v.co.z+x)
    o.scale=s; o.rotation_euler=(0,0,x); reg(o,'out',rk,None,False)
rock(0,0,.1,(4.6,4,1.9)); rock(2.8,-1.8,.1,(2,1.7,1.4)); rock(-3,.8,.2,(2,2.2,1.6)); rock(7,-6,0,(1.1,1,1.7)); rock(9,-8.4,0,(.9,1.2,1.2)); rock(5.2,-8,0,(.8,.7,1.0))
B0=1.6; TH=9
def rad(z): return 1.55-.55*z/TH
for i in range(6):
    z=i*TH/6; cyl('out',(0,0,B0+z+TH/12),rad(z),TH/6,mat([CRM,COR][i%2],.65,bump=.35,scale=5),None,rad(z+TH/6))
for i,(z,a) in enumerate([(3,-.3),(5.2,.25),(7.2,-.1)]):
    box('out',(math.sin(a)*rad(z),-math.cos(a)*rad(z),B0+z),(.34,.16,.55),mat(AMB,.4,em=3),rot=(0,0,a))
T=B0+TH
cyl('out',(0,0,T+.1),1.55,.2,mat(BRS,.4,.6)); 
for k in range(16): a=k*math.pi/8; cyl('out',(1.45*math.cos(a),1.45*math.sin(a),T+.5),.025,.7,mat(INK,.4),v=8)
tor('out',(0,0,T+.85),1.45,.035,mat(INK,.4))
cyl('out',(0,0,T+.95),.85,1.5,mat('9fd6e8',.1,alpha=.2))
for k in range(8): a=k*math.pi/4; cyl('out',(.87*math.cos(a),.87*math.sin(a),T+.95),.035,1.5,mat(INK,.4),v=8)
cyl('out',(0,0,T+2.05),1.1,.75,mat('2d6f7a',.35,.5),None,.1); sph('out',(0,0,T+2.5),.14,mat(BRS,.3,1))
lampM=mat('ffd27a',.4,em=8); lampO=sph('out',(0,0,T+.95),.3,lampM); lampL=light('out','POINT',(0,0,T+.95),300,AMB,.3)
# beam: fading fan of nested cones
beam=emp('out',(0,0,T+.95)); bm=[]
for j,(w,al) in enumerate([(2.6,.05),(1.7,.07),(.9,.12)]):
    m=bpy.data.materials.new('beam%d'%j); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear()
    o_=n.new('ShaderNodeOutputMaterial'); e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(*lin('ffcf7d'),1); e.inputs[1].default_value=1.5; tr=n.new('ShaderNodeBsdfTransparent'); mx=n.new('ShaderNodeMixShader')
    tc=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); mr=n.new('ShaderNodeMapRange'); mr.inputs[1].default_value=0; mr.inputs[2].default_value=34; mr.inputs[3].default_value=al*1.5; mr.inputs[4].default_value=0
    l.new(tc.outputs['Object'],sx.inputs[0]); l.new(sx.outputs[0],mr.inputs[0]); l.new(mr.outputs[0],mx.inputs[0]); l.new(tr.outputs[0],mx.inputs[1]); l.new(e.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],o_.inputs[0]); m.surface_render_method='BLENDED'
    q=32; v=[(.3,.25*math.cos(k*2*math.pi/q),.25*math.sin(k*2*math.pi/q)) for k in range(q)]+[(34,w*math.cos(k*2*math.pi/q),w*math.sin(k*2*math.pi/q)) for k in range(q)]
    bm.append(mesh('beam',v,[(k,(k+1)%q,q+(k+1)%q,q+k) for k in range(q)],m,beam,True))
spot=light('beam','SPOT',(0,0,0),26000,'ffd08a',.3,(0,-math.pi/2,0)); spot.parent=beam; spot.data.spot_size=.35
light('out','SUN',(0,0,20),1.5,'8f9dff',rot=(.75,.25,-.6)); light('out','SUN',(0,0,20),.55,'ff7fb0',rot=(1.25,0,2.4))
# door at tower base
D='door'
door=emp(D,(0,0,0))
box(D,(0,1.1,2),(6,.3,6),mat(CRM,.7,bump=.6,scale=4)); box(D,(0,1.02,4.35),(6,.3,.9),mat(COR,.7,bump=.6,scale=4)); box(D,(0,-1.5,-.1),(7,5.5,.2),mat('514664',.9,bump=1,scale=3))
box(D,(-.75,.93,1.35),(1.5,.12,2.7),mat('5b3426',.6,bump=.5,scale=6)); box(D,(-.75,.9,1.35),(1.2,.12,2.4),mat(AMB,.5,em=1.2))
for x in(-1.55,.05): box(D,(x,.85,1.4),(.16,.2,2.85),mat('2d6f7a',.5))
box(D,(-.75,.85,2.85),(1.8,.22,.18),mat('2d6f7a',.5)); sph(D,(1.0,.7,2.7),.16,mat('ffd27a',.4,em=6)); tor(D,(1,.7,2.86),.12,.03,mat(BRS,.3,1))
light(D,'POINT',(1,.1,2.7),90,AMB,.15); light(D,'AREA',(-3,-5,5),260,'8f9dff',3,(.8,0,-.55)); flash=light(D,'AREA',(3,-5,6),0,'ffd9a0',2,(.75,0,.5))
# boat
boat=emp('boat',(0,0,0)); xs=np.linspace(-1.9,2.3,15); v=[];f=[]
for x in xs:
    w=.85*(1-max(0,(x-.2)/2.15)**2.2)*(1 if x>-1.6 else .9); sh=.62+.1*x*x*.8*(x>0)
    v+=[(x,-w,sh),(x,-w*.75,0),(x,0,-.3),(x,w*.75,0),(x,w,sh)]
for i in range(14):
    for j in range(4): a=i*5+j; f.append((a,a+1,a+6,a+5))
f.append((0,1,2,3,4))
for i in range(14): a=i*5; 
hull=mesh('boat',v,f,mat('2d8a86',.45,bump=.3,scale=7),boat); so=hull.modifiers.new('s','SOLIDIFY'); so.thickness=.08
box('boat',(-.1,0,.35),(3.2,1.35,.06),mat('8a5a35',.7,bump=.6,scale=8),boat)
for s in(-1,1): 
    cu=[(x,s*.87*(1-max(0,(x-.2)/2.15)**2.2),.66+.08*x*x*(x>0)) for x in xs[:-1]]
    for p,q in zip(cu,cu[1:]):
        d=Vector(q)-Vector(p); o=cyl('boat',(Vector(p)+Vector(q))/2,.055,d.length*1.05,mat(COR,.5),boat,v=10); o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
box('boat',(-1.2,0,.95),(.9,1,1.15),mat(CRM,.6,bump=.3,scale=6),boat); box('boat',(-1.2,0,1.58),(1.15,1.2,.1),mat(COR,.5),boat); box('boat',(-1.2,-.52,1.1),(.4,.05,.4),mat(AMB,.4,em=2),boat)
cyl('boat',(.95,0,1.5),.05,2.3,mat('8a5a35',.7),boat,v=12); bl=sph('boat',(.95,0,2.7),.1,mat('ffd27a',.4,em=6),boat); ll=light('boat','POINT',(.6,-.8,2.2),45,AMB,.1); ll.parent=boat
ton=person('boat',(.05,0,.35),'6a4c93','tonyo'); ton['r'].parent=boat; ton['r'].scale=(.85,)*3; ton['r'].rotation_euler=(0,0,.35)
# rain
rv=[];rf=[]
for i in range(420):
    x,y,z=random.uniform(-7,7),random.uniform(3,20),random.uniform(-9,9); k=len(rv); w=.008+.0006*y; rv+=[(x,z,-y),(x+w,z,-y),(x+w-.1,z-.75,-y),(x-.1,z-.75,-y)]; rf.append((k,k+1,k+2,k+3))
rain=mesh('rain',rv,rf,mat('b9c4ff',.5,em=.7,alpha=.28)); rain.visible_shadow=False
# ================= LANTERN ROOM x=100
X=100
def P(x,y,z): return (X+x,y,z)
cyl('room',P(0,0,-.1),4.2,.2,mat('6d4530',.55,bump=.6,scale=5)); tor('room',P(0,0,.03),3.9,.08,mat(BRS,.3,1))
cyl('room',P(0,0,4.7),4.4,.3,mat('2d6f7a',.6,bump=.3))
for k in range(9):
    a=math.pi*k/8; cyl('room',P(3.9*math.cos(a),3.9*math.sin(a),2.3),.07,4.6,mat(BRS,.35,.9),v=12)
for z in(.75,2.6):
    o=tor('room',P(0,0,z),3.9,.05,mat(BRS,.35,.9)); import bmesh; b_=bmesh.new(); b_.from_mesh(o.data); bmesh.ops.delete(b_,geom=[v for v in b_.verts if v.co.y<-.05],context='VERTS'); b_.to_mesh(o.data); b_.free()
for k in range(8):
    a=math.pi*(k+.5)/8; box('room',P(3.95*math.cos(a),3.95*math.sin(a),.38),(1.55,.1,.72),mat(COR,.6,bump=.4,scale=6),rot=(0,0,a+math.pi/2))
light('room','AREA',P(-3,-5,5),330,'9aa4ff',3,(.8,0,-.55)); light('room','AREA',P(3.5,-3.5,3.5),130,'ff9d6b',1.5,(1.0,0,.8)); rl=light('room','POINT',P(0,-.55,2.3),40,AMB,.2); light('room','POINT',P(0,2.6,3),120,'b56bff',.6)
cyl('ped',P(.55,.3,.75),.42,1.5,mat(BRS,.35,.85),None,.3); cyl('ped',P(.55,.3,1.55),.6,.12,mat(BRS,.3,.9))
cyl('oil',P(.55,.3,1.8),.2,.4,mat('2d8a86',.25)); fl=sph('oil',P(.55,.3,2.18),(.08,.08,.17),mat('ffc861',.4,em=9)); cyl('oil',P(.55,.3,2.3),.17,.6,mat('dff4ff',.05,alpha=.18))
isi=person('ising',P(-.95,-.6,0),MUS,'ising')
GL=mat('8fe3e6',.06,alpha=.42); GL2=mat('c9fbf4',.05,alpha=.6)
big=emp('big',P(.75,.1,1.75)); sph('big',(0,0,0),(1.35,.75,1.35),GL,big,48); tor('big',(0,0,0),1.36,.09,mat(BRS,.3,1),big,(math.pi/2,0,0))
box('big',(0,0,-1.42),(2.3,1.3,.16),mat('8a5a35',.7,bump=.6,scale=8),big)
for sx in(-.85,.85):
    for sy in(-.55,.55): cyl('big',(sx,sy,-1.6),.16,.1,mat(INK,.5),big,rot=(math.pi/2,0,0))
crk=[mesh('crk',[P(.75+.1*0,-.75,.012),P(.75+.95*math.cos(a)+.1,-.75-.75*abs(math.sin(a)),.012),P(.75+.9*math.cos(a+.13),-.75-.75*abs(math.sin(a+.13)),.012)],[(0,1,2)],mat(INK,.9)) for a in(.1,.6,1.2,1.8,2.4,2.95)]
fr=emp('fres',P(.55,.1,2.75)); sph('fres',(0,0,0),(.33,.2,.33),GL2,fr); ringO=[]
for i in range(5):
    R=.46+.17*i; o=tor('fres',(0,0,0),R,.075,GL2,fr,(math.pi/2,0,0)); ringO.append(o); tor('fres',(0,.05,0),R+.085,.014,mat(BRS,.25,1),fr,(math.pi/2,0,0))
tor('fres',(0,0,0),1.3,.075,mat(BRS,.25,1),fr,(math.pi/2,0,0)); cyl('fres',P(.55,.1,1.5),.06,.5,mat(BRS,.3,1)); gm=mat('ffe2a0',.4,em=9.01); glow=sph('fres',(0,.4,0),.2,gm,fr); fgl=light('fres','POINT',P(.55,-1.4,2.75),160,'ffc56b',.4)
halo=[cyl('halo',P(.55,1.0+.02*i,2.75),1.6+.45*i,.01,mat('ffcf7d',.5,em=.8,alpha=.06-.012*i),rot=(math.pi/2,0,0),v=64) for i in range(4)]
# ================= DIAGRAM x=200
Y=200
def Q(x,y,z): return (Y+x,y,z)
box('dia',Q(0,1.2,0),(16,.2,22),mat('241d45',.95,bump=.5,scale=2),bev=0)
for i in range(60): a=i*2.399; r=.75*math.sqrt(i)+.3; sph('dia',Q(r*math.cos(a),1.08,r*1.2*math.sin(a)),.022,mat('8a7bc8',.6,em=.5),seg=8)
n=9; HH=2.6; Rr=4.0; ed=np.linspace(-HH,HH,n+1); base=.18
def th(z): return math.sqrt(Rr*Rr-z*z)-math.sqrt(Rr*Rr-HH*HH)
def slab(g,pts,m,dep=.5):
    k=len(pts); v=[(x,-dep/2,z) for x,z in pts]+[(x,dep/2,z) for x,z in pts]; return mesh(g,v,[tuple(range(k)),tuple(range(2*k-1,k-1,-1))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)],m)
caps=[];blk=[]
for i in range(n):
    a,b=ed[i]+.012,ed[i+1]-.012; t0=min(th(a),th(b)); zz=np.linspace(a,b,10)
    o=slab('dia',[(0,a),(base,a)]+[(base+th(z)-t0,z) for z in zz]+[(base,b),(0,b)],mat('7fe0dc',.12,em=.25)); caps.append((o,t0))
    if t0>.05: 
        o2=slab('dia',[(0,a),(t0,a),(t0,b),(0,b)],mat('e8604c',.4,em=.15)); blk.append((o2,i))
Lx=-.3; fx=-2.35; rays=[]
def ray(p,q,m):
    d=Vector(q)-Vector(p); o=cyl('dia',(0,0,0),.028,1,m,v=8); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); return o,Vector(p),Vector(q)
rm=mat('ffc861',.4,em=5)
for i in range(n): z=(ed[i]+ed[i+1])/2; rays.append((ray((fx,-.05,0),(Lx,-.05,z),rm),ray((Lx,-.05,z),(3.4,-.05,z),rm)))
sun_=sph('dia',Q(fx,0,0),.2,mat('ffe2a0',.4,em=9)); light('dia','AREA',Q(-3,-6,4),420,'b7b0ff',4,(1,0,-.45)); light('dia','POINT',Q(fx,-1,0),60,AMB,.2)
def grow(r,k):
    o,p,q=r; k=max(0,min(1,k)); o.hide_render=k<=.001; o.location=Vector((Y,0,0))+p+(q-p)*k/2; o.scale=(1,1,max(.001,(q-p).length*k))
# world + camera
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nn=w.node_tree.nodes; ln=w.node_tree.links; bg=next(x for x in nn if x.type=='BACKGROUND')
tc=nn.new('ShaderNodeTexCoord'); sx=nn.new('ShaderNodeSeparateXYZ'); ra=nn.new('ShaderNodeValToRGB'); no=nn.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.6; no.inputs['Detail'].default_value=7
ma=nn.new('ShaderNodeMath'); ma.operation='MULTIPLY_ADD'; ma.inputs[1].default_value=.55; ln.new(tc.outputs['Generated'],sx.inputs[0]); ln.new(tc.outputs['Generated'],no.inputs[0]); ln.new(no.outputs[0],ma.inputs[0]); ln.new(sx.outputs[2],ma.inputs[2])
c=ra.color_ramp; c.elements[0].position=.2; c.elements[0].color=(*lin('c9587a'),1); c.elements[1].position=.95; c.elements[1].color=(*lin('14163a'),1)
for p,h in((.33,'7a3f7d'),(.48,'3b2f6b'),(.62,'262a5e')): e=c.elements.new(p); e.color=(*lin(h),1)
ln.new(ma.outputs[0],ra.inputs[0]); ln.new(ra.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.75
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); S.collection.objects.link(cam); S.camera=cam; cam.data.clip_end=300
def look(p,t,lens=35,roll=0):
    p,t=Vector(p),Vector(t); cam.location=p; cam.rotation_euler=((t-p).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler(); cam.data.lens=lens
sm=lambda a,b,x:(lambda u:u*u*(3-2*u))(max(0,min(1,(x-a)/(b-a))))
mix=lambda a,b,k:tuple(x+(y-x)*k for x,y in zip(a,b))
VIS=dict(A='out boat rain',B='out boat rain',C='room ped oil ising',D='room big ising',E='dia',F='room ped fres halo ising',G='out boat rain beam',H='door ising2 rain')
ton2=person('ising2',(.95,-.75,0),'6a4c93','tonyo'); isi2=person('ising2',(-.85,-.35,0),MUS,'ising')
def pose_boat(x,y,t,yaw):
    z=float(H(x,y,t)); boat.location=(x,y,z+.12); dx=float(H(x+1,y,t)-H(x-1,y,t))/2; dy=float(H(x,y+1,t)-H(x,y-1,t))/2
    c,s=math.cos(yaw),math.sin(yaw); boat.rotation_euler=(.8*(-dx*s+dy*c),-.8*(dx*c+dy*s),yaw)
def setf(f):
    T_=f/FPS; k=next(k for k,(a,b) in SH.items() if a<=T_<b); a,b=SH[k]; t=T_-a; u=t/(b-a); vis=set(VIS[k].split())
    for g,os_ in G.items():
        for o in os_: o.hide_render=g not in vis
    if 'out' in vis:
        co=vs.copy(); co[:,2]=H(vs[:,0],vs[:,1],T_); sea.data.vertices.foreach_set('co',co.ravel()); sea.data.update()
    bg.inputs[1].default_value=.75+(1.6 if k in'AB' and (abs(t-2.6)<.05 or abs(t-2.8)<.09 or (k=='B' and abs(t-3.6)<.07)) else 0)
    if k=='A':
        fl_=.55+.35*math.sin(T_*19)*math.sin(T_*7); lampO.scale=(.16+.03*fl_,)*3; lampL.data.energy=60*fl_; pose_boat(-5.5+t*.35,-7,T_,.15)
        look(mix((-9,-21,2.2),(-4.5,-18,6),sm(0,6,t)),mix((0,0,5.2),(0,0,7.4),sm(0,6,t)),27,.03*math.sin(t))
    if k=='B':
        lampO.scale=(.17,)*3; lampL.data.energy=40; pose_boat(-7+t*.5,-10,T_,.25); p=boat.location; look((p.x+2.7-.25*t,p.y-5.6,p.z+1.7),(p.x+.1,p.y,p.z+1.5),34,.05*math.sin(1.7*t))
        ton['h'].rotation_euler=(-.15,0,.5*math.sin(1.6*t)); ton['L'].rotation_euler=(-2.3,.5+.1*math.sin(5*t),0); ton['R'].rotation_euler=(-.8,-.4,0); blink(ton,T_)
    if k in'CDF':
        isi['r'].location=P(-.95,-.6,.02*abs(math.sin(4*t))); isi['r'].rotation_euler=(0,0,.45); isi['h'].rotation_euler=(0,0,.15*math.sin(1.4*t)); blink(isi,T_); isi['m'].scale=(.09,.03,.03); isi['R'].rotation_euler=(-.5,-.3,0); isi['L'].rotation_euler=(-.3,.35,0)
    if k=='C':
        q=.7+.3*math.sin(T_*17)*math.sin(T_*5.3); fl.scale=(.07,.07,.13*q+.03); rl.data.energy=38*q; rl.location=P(.55,-.35,2.3)
        if t>3: isi['R'].rotation_euler=(-2.5*sm(3,3.4,t),-.3,0); isi['h'].rotation_euler=(-.12,0,0); isi['m'].scale=(.07,.03,.075); isi['r'].location=P(-.95,-.6,.22*max(0,math.sin((t-3)*7))*(t<3.5))
        else: isi['L'].rotation_euler=(-2.2,-.7,0); isi['h'].rotation_euler=(.08,.18,.05)
        look(mix(P(1.2,-8.2,2.3),P(.1,-6.4,2.1),sm(0,6,t)),P(-.15,0,1.75),33)
    if k=='D':
        x=2.9-2.15*sm(0,2.6,t); j=.02*math.sin(50*t)*(t<2.6); cr=sm(3,3.25,t); big.location=P(x,.1,1.75+j-.22*cr); big.rotation_euler=(0,.13*cr,0); rl.data.energy=70; rl.location=P(0,-1.5,3)
        for c_ in crk: c_.hide_render=cr<=0
        for o in G['crk']: o.scale=(1,1,1)
        isi['r'].location=P(-1.05,-.7,.3*max(0,math.sin((t-3)*8))*(3<t<3.4)); isi['r'].rotation_euler=(0,0,.7); isi['L'].rotation_euler=isi['R'].rotation_euler=(-1.2,0,0) if t<3 else (-2.7,0,0); isi['m'].scale=(.09,.03,.03) if t<3 else (.1,.03,.1)
        sh=.12*math.exp(-6*(t-3))*math.sin(60*t) if t>3 else 0; look((X+.2+sh,-7.6+.8*u,2.2+sh),P(.1,0,1.65),33)
    if k=='E':
        s1,s2=sm(4,5.3,t),sm(5.5,6.8,t); solid=t<5.3
        for (o,t0) in caps: o.location=Q(Lx+t0*(1-s2),0,0)
        for j,(o,i) in enumerate(blk): kk=sm(3.8+.12*j,4.9+.12*j,t); o.location=Q(Lx-.02,-.02-5.5*kk*kk,-1.5*kk*kk); o.rotation_euler=(0,2.2*kk*(1 if i%2 else -1),0); o.scale=(max(.001,1-kk),)*3; o.hide_render=kk>.98
        for i,(r1,r2) in enumerate(rays):
            on=sm(.5,1.4,t); on2=sm(1.3,2.3,t); grow(r1,on); grow(r2,on2)
        sun_.scale=(.2+.02*math.sin(9*t),)*3; look(Q(.9*math.sin(t*.35)+.2,-11.5+1.4*sm(3.5,6,t),.7),Q(.25,0,-.35),36)
    if k=='F':
        g_=sm(.8,1.6,t); fr.rotation_euler=(0,0,.5*(1-sm(0,.8,t))); fr.scale=(.6+.4*sm(0,.5,t),)*3; glow.scale=(.05+.2*g_,)*3; fgl.data.energy=260*g_; rl.data.energy=30
        for i,h_ in enumerate(halo): h_.scale=(max(.01,g_*(1+.05*math.sin(6*t+i))),)*2+(1,)
        isi['L'].rotation_euler=isi['R'].rotation_euler=(-2.6*g_-.3,.15*math.sin(9*t),0); isi['m'].scale=(.13,.03,.06); isi['r'].location=P(-1.05,-.6,.18*g_*abs(math.sin(5.5*t)))
        look(P(.1,-7.4+1.2*u,2.0),P(-.05,0,2.1),33)
    if k=='G':
        lampO.scale=(.34,)*3; lampL.data.energy=900; beam.rotation_euler=(0,.2,-2.35+.75*sm(.2,3.2,t)+.12*max(0,t-3.2)); pose_boat(-6.5+t*1.15,-13+t*.35,T_*.8,.25); ton['L'].rotation_euler=(-2.9,.3*math.sin(9*t),0); ton['h'].rotation_euler=(-.2,0,.6)
        look(mix((-11,-25,3.4),(-5,-24,3.0),sm(0,6,t)),mix((-1.5,-3,6.6),(-.6,-4,5.6),sm(0,6,t)),27)
    if k=='H':
        ph=(t%2.0)/2; flash.data.energy=1500*math.exp(-((ph-.5)/.13)**2); ton2['r'].rotation_euler=(0,0,-.75); isi2['r'].rotation_euler=(0,0,.7); blink(isi2,T_); 
        for e in ton2['ey']: e.scale[2]=.014 if flash.data.energy>300 or t<5 else .07
        ton2['L'].rotation_euler=(-2.35,.55,0); ton2['R'].rotation_euler=(-.9+.25*math.sin(6*t)*(t<3.4),-.2,0); ton2['h'].rotation_euler=(.12,.1*math.sin(3*t),0); ton2['m'].scale=(.1,.03,.035+.03*abs(math.sin(9*t))*(t<3.4))
        la=t>3.4; isi2['r'].location=(-.85,-.35,.06*abs(math.sin(11*t))*la); isi2['m'].scale=(.13,.03,.08) if la else (.08,.03,.025); isi2['h'].rotation_euler=(-.2*la,0,0); isi2['R'].rotation_euler=(-.9*la-.2,-.3,0)
        look(mix((.5,-8.2,1.9),(.15,-6.6,1.75),sm(0,6,t)),(.05,0,1.6),33)
    bpy.context.view_layer.update()
    rain.matrix_world=cam.matrix_world@Matrix.Translation((0,-((T_*13)%9)+3,0))
import addon_utils
addon_utils.enable('cycles',default_set=True)
S.render.engine='CYCLES'; S.cycles.device='CPU'; S.cycles.samples=int(os.environ.get('SPP','8')); S.cycles.use_denoising=True; S.cycles.denoiser='OPENIMAGEDENOISE'
S.cycles.max_bounces=4; S.cycles.diffuse_bounces=1; S.cycles.glossy_bounces=2; S.cycles.transmission_bounces=2; S.cycles.transparent_max_bounces=12; S.cycles.caustics_reflective=False; S.cycles.caustics_refractive=False; S.cycles.sample_clamp_indirect=3; S.render.use_persistent_data=True
S.render.resolution_x=int(os.environ.get('RX','540')); S.render.resolution_y=S.render.resolution_x*16//9; S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=93
S.view_settings.view_transform='AgX'
try: S.view_settings.look='AgX - Medium High Contrast'
except Exception as e: print(e)
S.view_settings.exposure=.55
a=sys.argv[1:]
fl_=[int(float(x)*FPS) for x in a[1].split(',')] if a[0]=='still' else range(int(a[1]),int(a[2]),int(a[3]))
for f in fl_:
    p=f'{OUT}/{f:05d}.jpg' if a[0]!='still' else f'{OUT}/../s_{f:05d}.jpg'
    if a[0]!='still' and os.path.exists(p): continue
    t=time.time(); setf(f); S.render.filepath=p; bpy.ops.render.render(write_still=True); print('FR',f,round(time.time()-t,2),flush=True)
