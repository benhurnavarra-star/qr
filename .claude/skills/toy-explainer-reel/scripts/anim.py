import bpy,sys,math,random,time,os
from mathutils import Vector,Matrix
random.seed(2); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; G={}
F=bpy.data.fonts.load('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf')
def lin(h): return tuple((lambda x:x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in(0,2,4))
C_={}
def mat(h,ro=.6,me=0,em=0,al=1,kind=None,sc=6,h2=None,bump=.3):
    k=(h,ro,me,em,al,kind,sc,h2,bump)
    if k in C_: return C_[k]
    m=bpy.data.materials.new(h); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; p=next(x for x in n if x.type=='BSDF_PRINCIPLED'); c=(*lin(h),1)
    p.inputs['Base Color'].default_value=c; p.inputs['Roughness'].default_value=ro; p.inputs['Metallic'].default_value=me; p.inputs['Alpha'].default_value=al
    if em: p.inputs['Emission Color'].default_value=c; p.inputs['Emission Strength'].default_value=em
    if kind:
        tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); l.new(tc.outputs['Object'],mp.inputs[0]); hh=(*lin(h2 or h),1)
        no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=sc; no.inputs['Detail'].default_value=9; no.inputs['Roughness'].default_value=.65
        mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=c if h2 else tuple(x*.62 for x in c[:3])+(1,); mx.inputs[7].default_value=hh if h2 else tuple(min(1,x*1.15) for x in c[:3])+(1,)
        l.new(mp.outputs[0],no.inputs[0]); src=no.outputs[0]; fac=src
        if kind in('brick','brickf'):
            if kind=='brick': mp.inputs['Rotation'].default_value=(math.pi/2,0,0)
            b=n.new('ShaderNodeTexBrick'); b.inputs['Scale'].default_value=sc; b.inputs['Color1'].default_value=c; b.inputs['Color2'].default_value=tuple(x*.7 for x in c[:3])+(1,); b.inputs['Mortar'].default_value=hh; b.inputs['Mortar Size'].default_value=.015
            l.new(mp.outputs[0],b.inputs[0]); no.inputs['Scale'].default_value=5; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=.55; l.new(b.outputs[0],mx.inputs[6]); l.new(no.outputs[0],mx.inputs[7]); src=b.outputs[1]; fac=None
        if kind=='wood': mp.inputs['Scale'].default_value=(1,9,9)
        if kind=='worn':
            r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=.55; r.inputs[2].default_value=.68; l.new(no.outputs[0],r.inputs[0]); fac=r.outputs[0]
        if fac: l.new(fac,mx.inputs[0])
        l.new(mx.outputs[2],p.inputs['Base Color']); bu=n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=bump; bu.inputs['Distance'].default_value=.03; bu.invert=kind.startswith('brick'); l.new(src,bu.inputs['Height']); l.new(bu.outputs[0],p.inputs['Normal'])
    C_[k]=m; return m
OL=bpy.data.materials.new('ol'); OL.use_nodes=True; n=OL.node_tree.nodes; l=OL.node_tree.links; n.clear(); o=n.new('ShaderNodeOutputMaterial'); g=n.new('ShaderNodeNewGeometry'); t=n.new('ShaderNodeBsdfTransparent'); d=n.new('ShaderNodeEmission'); d.inputs[0].default_value=(.006,.005,.006,1); x=n.new('ShaderNodeMixShader'); l.new(g.outputs['Backfacing'],x.inputs[0]); l.new(d.outputs[0],x.inputs[2]); l.new(t.outputs[0],x.inputs[1]); l.new(x.outputs[0],o.inputs[0])
def fin(o,g,m,pa=None,sm=False,ol=0,bev=0):
    G.setdefault(g,[]).append(o); o.data.materials.append(m)
    if sm:
        for p in o.data.polygons: p.use_smooth=True
    if pa: o.parent=pa
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3
    if ol:
        d=o.data.copy(); d.materials.clear(); d.materials.append(OL); ns=[v.normal.copy() for v in d.vertices]
        for v,q in zip(d.vertices,ns): v.co+=q*ol
        h=bpy.data.objects.new('ol',d); S.collection.objects.link(h); h.parent=o; h.visible_shadow=False; h.visible_diffuse=False; h.visible_glossy=False; G[g].append(h)
    return o
import bmesh
from mathutils import Euler
PC={}
def prim(k,f):
    if k not in PC: bm=bmesh.new(); f(bm); d=bpy.data.meshes.new('p'); bm.to_mesh(d); bm.free(); PC[k]=d
    return PC[k].copy()
def obj(d,l,rot): o=bpy.data.objects.new('o',d); S.collection.objects.link(o); o.location=l; o.rotation_euler=rot; return o
def box(g,l,s,m,pa=None,rot=(0,0,0),bev=.02,ol=0):
    d=prim('c',lambda b:bmesh.ops.create_cube(b,size=1)); d.transform(Matrix.Diagonal((*s,1))); return fin(obj(d,l,rot),g,m,pa,False,ol,bev)
def sph(g,l,s,m,pa=None,ol=0,rot=(0,0,0),e=1):
    big=max(s) if hasattr(s,'__len__') else s; q=(40,24) if big>.15 or ol else (18,10)
    d=prim(q,lambda b:bmesh.ops.create_uvsphere(b,u_segments=q[0],v_segments=q[1],radius=1)); s=s if hasattr(s,'__len__') else(s,)*3
    if e!=1:
        for v in d.vertices: v.co=Vector([math.copysign(abs(c)**e,c) for c in v.co])
    d.transform(Matrix.Diagonal((*s,1))); d.update(); return fin(obj(d,l,rot),g,m,pa,True,ol)
def cyl(g,l,r,h,m,pa=None,r2=None,rot=(0,0,0),ol=0,v=32):
    r2=r if r2 is None else r2; d=prim((v,r,r2,h),lambda b:bmesh.ops.create_cone(b,cap_ends=True,segments=v,radius1=r,radius2=r2,depth=h)); return fin(obj(d,l,rot),g,m,pa,False,ol,.01 if ol else 0)
def rod(g,a,b,r,m,pa=None,ol=0):
    a,b=Vector(a),Vector(b); o=cyl(g,(a+b)/2,r,(b-a).length,m,pa,ol=ol,v=16); o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); return o
def txt(g,s,l,sz,m,rot=(math.pi/2,0,0),pa=None,ex=.012):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.font=F; c.size=sz; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=ex; o=bpy.data.objects.new('t',c); S.collection.objects.link(o); o.location=l; o.rotation_euler=rot; c.materials.append(m); G.setdefault(g,[]).append(o); o.parent=pa; return o
def emp(g,l,r=0,s=1): o=bpy.data.objects.new('e',None); S.collection.objects.link(o); o.location=l; o.rotation_euler=(0,0,r); o.scale=(s,)*3; return o
def lamp(g,k,l,e,c,sz=1,rot=(0,0,0)):
    d=bpy.data.lights.new('l',k); d.energy=e; d.color=lin(c); o=bpy.data.objects.new('l',d); S.collection.objects.link(o); o.location=l; o.rotation_euler=rot; G.setdefault(g,[]).append(o)
    if k=='AREA': d.size=sz
    elif k=='SUN': d.angle=.009
    else: d.shadow_soft_size=sz
    return o
INK=mat('0b090b',.35); WH=mat('fffaf0',.4)
# original cast: sculpted nose, solid legs, textured clothes
def man(g,l,rot=0,skin='c98a5b',top='e9b949',pants='3c4f78',hw=(.36,.31,.42),e=.8,hair='bun',hc='1d1412',apron=None,mood='smile',L=(-.45,-.1,.62),R=(.45,-.1,.62),s=1,look=0):
    r=emp(g,l,rot,s); O=.022; T=mat(top,.8,kind='n',sc=30,bump=.5); K=mat(skin,.65); P=mat(pants,.85,kind='n',sc=45,bump=.6); H=mat(hc,.45,kind='wood',sc=9,bump=.6)
    for x in(-1,1): rod(g,(x*.12,0,.62),(x*.13,0,.1),.095,P,r,O); sph(g,(x*.14,-.06,.07),(.11,.18,.08),mat('6b3a26',.5),r,O)
    sph(g,(0,0,.92),(.29,.21,.38),T,r,O,e=.75)
    if apron: sph(g,(0,-.035,.85),(.255,.2,.37),mat(apron,.85,kind='n',sc=25,bump=.5),r,.012,e=.6); box(g,(0,-.235,.82),(.24,.03,.13),mat(apron,.9),r,ol=.01)
    AR=[];EY=[];MO=[]
    for sd,h in((-1,L),(1,R)):
        n0=len(G.get(g,[]))
        a=Vector((sd*.27,0,1.14)); h=Vector(h)+Vector((0,0,.0)); m_=(a+h)/2+Vector((sd*.1,.06,-.04)); rod(g,a,m_,.075,T,r,O); sph(g,m_,.076,T,r,O); rod(g,m_,h,.06,K,r,O); sph(g,h,.085,K,r,O)
        pv=emp(g,a); pv.parent=r; AR.append(pv)
        for z in G[g][n0:]:
            if z.parent is r: z.parent=pv; z.matrix_parent_inverse=Matrix.Translation(-a)
    q=emp(g,(0,0,1.66),look); q.parent=r; a,b,c=hw; sph(g,(0,0,0),hw,K,q,.03,e=e); fy=-b*.985
    for x in(-1,1):
        sph(g,(x*a,.02,-.02),(.06,.05,.09),K,q,O); ex=x*a*.42
        EY+=[sph(g,(ex,fy,.05),(.075,.02,.095),WH,q,.012),sph(g,(ex+.01,fy-.02,.04),(.036,.012,.052),INK,q),sph(g,(ex+.022,fy-.032,.06),(.011,.006,.013),WH,q)]
        an={'smile':0,'worry':.38,'sly':-.25,'wow':0,'sad':.4}[mood]*x; box(g,(ex,fy-.015,.19+(.05 if mood in('wow','smile') else 0)),(.15,.025,.035),INK,q,(0,an,0),.012)
        sph(g,(x*a*.66,fy+.03,-.11),(.055,.012,.035),mat('e0765c',.8),q)
    sph(g,(0,fy-.03,-.045),(.055,.06,.05),mat(skin,.6),q,.014)
    if mood=='smile':
        o=sph(g,(0,fy-.004,-.13),(.17,.022,.13),mat('5a1418',.6),q); 
        for v in o.data.vertices: v.co.z=min(v.co.z,0)
        h=sph(g,(0,fy+.004,-.126),(.186,.02,.15),INK,q)
        for v in h.data.vertices: v.co.z=min(v.co.z,.012)
        t_=box(g,(0,fy-.022,-.148),(.27,.012,.035),WH,q); u_=sph(g,(0,fy-.02,-.225),(.07,.008,.025),mat('d8606a',.6),q); MO+=[o,h,t_,u_]
    elif mood=='wow': MO.append(sph(g,(0,fy-.002,-.2),(.085,.018,.1),mat('5a1418',.6),q,.012)); box(g,(0,fy-.018,-.135),(.11,.012,.03),WH,q)
    elif mood=='sad':
        for x in(-1,0,1): MO.append(box(g,(x*.05,fy-.01,-.2-.02*abs(x)),(.06,.02,.022),INK,q,(0,x*.45,0),.01))
    else: MO.append(box(g,(0,fy-.01,-.2),(.16,.02,.022),INK,q,(0,-.15 if mood=='sly' else 0,0),.01))
    if hair=='bun':
        sph(g,(0,.07,.13),(a*1.05,b*.98,c*.86),H,q,.02,e=e); sph(g,(0,.12,c+.13),.15,H,q,.02); B=mat('2f8f9d',.8,kind='n',sc=30); sph(g,(0,.02,.27),(a*1.0,b*1.0,.075),B,q,.015,e=.7)
    elif hair=='spike':
        sph(g,(0,.06,.18),(a*1.04,b*1.0,c*.72),H,q,.02,e=e)
        for i in range(6): o=cyl(g,(-.25+.1*i,-.16+.03*abs(i-2.5),.42+.05*math.sin(i*2)),.09,.24,H,q,0,rot=(.7,(i-2.5)*.22,0),ol=.018)
    elif hair=='cap': sph(g,(0,.02,.2),(a*1.08,b*1.06,c*.62),mat('d95d39',.8,kind='n',sc=30),q,.02); sph(g,(0,-b*.95,.2),(.26,.2,.03),mat('d95d39',.8),q,.018)
    elif hair=='grey': sph(g,(0,.09,.12),(a*1.08,b*.95,c*.84),mat('b9b4ae',.7,kind='wood',sc=9),q,.02)
    elif hair=='long': sph(g,(0,.1,-.02),(a*1.18,b*.95,c*1.12),H,q,.022,e=.8); sph(g,(0,-.02,.3),(a*1.02,b*.98,.14),H,q)
    return dict(r=r,h=q,L=AR[0],R=AR[1],ey=EY,mo=MO,z=l[2],x=l[0],y=l[1])
BR=mat('c9833f',.55,kind='n',sc=9,h2='edb46c',bump=.4)
def bun(g,x,y,z,s=.1): sph(g,(x,y,z),(s,s*.85,s*.6),BR)
def card(g,l,a,b,col,rot,w=.62):
    e=emp(g,l); e.rotation_euler=rot; box(g,(0,0,0),(w,.02,.42),mat('fbf4e2',.7),e,ol=.008); box(g,(0,-.012,.14),(w,.02,.14),mat(col,.6),e); txt(g,a,(0,-.028,.14),.085,WH,pa=e); txt(g,b,(0,-.018,-.06),.2,mat(col,.6),pa=e)
# ===== STREET
g='st'; box(g,(0,-7.5,-.1),(40,9,.1),mat('4b4c50',.95,kind='n',sc=14,h2='6a6a6b',bump=.5)); box(g,(0,-.9,-.02),(40,4.2,.16),mat('b9a48c',.9,kind='brickf',sc=1.5,h2='7c6c5c',bump=.4)); box(g,(0,-3.05,0),(40,.18,.2),mat('b8b4aa',.9,kind='n',sc=8))
for i in range(-6,7): box(g,(i*2.6,-6.4,-.045),(1.3,.14,.01),mat('f2c230',.7,kind='worn',sc=9,h2='6a6a6b'))
WAL=mat('ee9c86',.85,kind='worn',sc=2.2,h2='c98472',bump=.4); box(g,(0,2.6,2.9),(5.8,3,.0+1.6),WAL); 
for x in(-2.55,2.55): box(g,(x,2.6,1.05),(.7,3,2.1),WAL)
box(g,(-.55,1.25,.5),(3.4,.35,1.0),mat('2f8f9d',.7,kind='brick',sc=3.2,h2='d8e6e2')); box(g,(-.55,1.1,1.03),(3.6,.7,.08),mat('8d5a34',.5,kind='wood',sc=4))
box(g,(0,4,1.5),(5.6,.2,3),mat('f3d9a4',.8,kind='n',sc=3)); 
for z in(1.45,1.95): box(g,(-.55,3.6,z),(3.2,.5,.06),mat('8d5a34',.5,kind='wood',sc=4))
box(g,(-.55,1.0,1.98),(3.35,.03,.02),mat('5c5f66',.4,.8)); 
box(g,(1.75,1.15,1.05),(.85,.1,2.1),mat('3a6ea5',.6,kind='worn',sc=5,h2='6d94bb')); box(g,(1.75,1.08,1.5),(.6,.05,.7),mat('bfe3ee',.1)); sph(g,(1.43,1.05,1.0),.045,mat('d8a63c',.3,1))
for i in range(12): box(g,(-2.75+.5*i,.72,2.42),(.5,1.25,.05),mat('fff3dc' if i%2 else '2f8f9d',.85,kind='n',sc=20),rot=(.38,0,0)); sph(g,(-2.75+.5*i,.13,2.16),(.25,.03,.13),mat('fff3dc' if i%2 else '2f8f9d',.85))
box(g,(0,1.0,3.2),(4.9,.16,.85),mat('f4c542',.6,kind='worn',sc=4,h2='e0ae2e'),ol=.02); txt(g,"PANADERYA MILA",(0,.9,3.27),.47,mat('8a2b2b',.5)); txt(g,"MAINIT NA PANDESAL • ₱3",(0,.9,2.93),.19,mat('2b4a6b',.5))
for x,w,h,c in((-6,6,7.5,'d9c79c'),(6.4,6.6,8.8,'a9bccb'),(0,5.8,0,'fff')):
    if not h: continue
    box(g,(x,3.2,h/2),(w,4,h),mat(c,.85,kind='worn',sc=1.6,h2='9d9077'))
    for i in range(3):
        for j in range(1,int(h/2)): box(g,(x-w/3+i*w/3,1.18,j*2+.9),(1.1,.1,1.15),mat('3d5a73',.12,.3)); box(g,(x-w/3+i*w/3,1.12,j*2+.28),(1.3,.3,.08),mat('efe6d2',.8))
    box(g,(x,1.15,1.05),(w*.8,.08,2.1),mat('7d8890',.5,.6,kind='brick',sc=1.2,h2='5a636a'))
box(g,(0,3.6,4.9),(5.8,2,2.4),mat('cfe0d2',.85,kind='worn',sc=2,h2='a9bcae'))
for i in(-1.7,0,1.7): box(g,(i,2.55,4.9),(1,.1,1.2),mat('3d5a73',.12,.3)); box(g,(i,2.45,4.25),(1.2,.3,.08),mat('efe6d2',.8))
rod(g,(-3.5,-2.7,0),(-3.5,-2.7,7.5),.11,mat('75614d',.9,kind='wood',sc=3)); box(g,(-3.5,-2.7,6.6),(1.7,.1,.12),mat('75614d',.9))
for k in(-.7,-.2,.3,.7):
    pr=None
    for i in range(25): x=-14+i*1.2; z=6.6-.55*math.sin(math.pi*((x+3.5)%12)/12); p=(x,-2.7+k*.3,z+k*.12); pr and rod(g,pr,p,.016,INK); pr=p
for x in(-2.35,2.5):
    cyl(g,(x,.35,.28),.2,.42,mat('b5583a',.8,kind='n',sc=8),r2=.27)
    for i in range(14): a=i*2.4; sph(g,(x+.17*math.cos(a),.35+.17*math.sin(a),.72+.03*i),(.05,.2,.11),mat('3f8a45',.6),rot=(.8*math.sin(a),.8*math.cos(a),a))
lamp(g,'SUN',(0,0,9),5.4,'ffe0b0',rot=(.8,.42,.3)); lamp(g,'AREA',(-.5,2.4,2.6),60,'ffc987',1.5)
for z in(1.54,2.04):
    for i in range(9): bun('stock',-1.95+.35*i,3.5,z,.13)
sg=emp('ubos',(-.75,.82,1.72)); box('ubos',(0,0,0),(1.5,.05,.55),mat('c8372d',.6,kind='worn',sc=6,h2='b02c24'),sg,ol=.015); txt('ubos','UBOS NA!',(0,-.05,0),.29,WH,pa=sg); 
for x in(-.55,.55): rod('ubos',(x,0,.27),(x*.6,0,.75),.012,INK,sg)




# ===== KITCHEN x=40
X=40;g='kt'; box(g,(X,0,-.05),(9,8,.1),mat('c9b391',.7,kind='brickf',sc=1.6,h2='8b765a')); box(g,(X,3,2.4),(9,.2,4.9),mat('e9cf9d',.85,kind='worn',sc=1.6,h2='c9a874')); box(g,(X-4,0,2.4),(.2,8,4.9),mat('d8b988',.85,kind='worn',sc=2)); 
box(g,(X,0,4.6),(9,8,.12),mat('8d5a34',.7,kind='wood',sc=3))
for i in range(-4,5): box(g,(X+i*1.0,0,4.45),(.14,8,.2),mat('6b4226',.7,kind='wood',sc=4))
box(g,(X+1.2,2.3,1.15),(2.7,1.5,2.3),mat('a94f35',.9,kind='brick',sc=2.6,h2='d9c3a5',bump=.8)); box(g,(X+1.2,1.53,1.2),(1.35,.1,.85),mat('1a0c08',.9)); lamp(g,'POINT',(X+1.2,1.2,1.15),60,'ff7a2a',.25)
for i in range(8): sph(g,(X+.75+.13*i,1.52,.9+.05*(i%2)),(.1,.06,.13+.05*(i%3)),mat('ff9a2e',.5,em=5))
box(g,(X+1.2,2.2,3.4),(.9,.8,2.4),mat('a94f35',.9,kind='brick',sc=2.6,h2='d9c3a5',bump=.8))
box(g,(X-.2,-.55,.82),(3.3,1.1,.1),mat('9a6536',.5,kind='wood',sc=4,h2='c58c52')); 
for x in(-1.7,1.3): box(g,(X+x,-.55,.4),(.12,.9,.8),mat('7b4f2a',.6,kind='wood',sc=4))
for i in range(5):
    for j in range(3): bun(g,X-1.6+.23*i,-.8+.22*j,.95,.1)
box(g,(X-1.14,-.58,.885),(1.25,.8,.03),mat('8c9197',.35,.9)); box(g,(X+1.05,-.4,1.12),(.5,.4,.52),mat('efe4cf',.95,kind='n',sc=12,bump=.8),bev=.1); txt(g,'HARINA',(X+1.05,-.63,1.12),.12,mat('2b4a6b',.7))
cyl(g,(X-1.9,2.88,3),.42,.06,WH,rot=(math.pi/2,0,0),ol=.03); hA=-math.pi/2
rod(g,(X-1.9,2.83,3),(X-1.62,2.83,3),.022,INK); rod(g,(X-1.9,2.83,3),(X-1.9,2.83,3.33),.016,INK)
for i in range(12): a=i*math.pi/6; sph(g,(X-1.9+.35*math.cos(a),2.84,3+.35*math.sin(a)),.018,INK)
box(g,(X-3.0,2.87,2.2),(1.0,.06,1.3),mat('16224a',.3,em=.35)); box(g,(X-3,2.84,2.2),(.06,.07,1.3),mat('8d5a34',.6))
lamp('nt','POINT',(X-.6,-.6,3.1),95,'ffb765',.15); sph('nt',(X-.6,-.6,3.3),.09,mat('ffe2a8',.4,em=9)); rod('nt',(X-.6,-.6,3.35),(X-.6,-.6,5),.012,INK); lamp('nt','AREA',(X-3,-4,3),50,'7f9bff',2,(1,0,-.6))

lamp('dy','AREA',(X-3,-4,4.4),420,'ffe9c9',2.5,(.75,0,-.6)); lamp('dy','AREA',(X+3,-3,3),120,'a9c9ff',2,(1,0,.8))

# ===== MATH TABLE x=80
X=80;g='mt'; box(g,(X,0,-.05),(16,40,.1),mat('9a6536',.55,kind='wood',sc=2.2,h2='c99257',bump=.6))
for i in range(10):
    for j in range(5): bun(g,X-1.35+.3*i,1.35+.27*j,.07,.12)
R=(-.75,0,0)
card(g,(X-.75,.75,.2),'300 PIRASO','UBOS','2f7f8d',R,.95); card(g,(X+.75,.75,.2),'KITA','₱300','2e8b4a',R,.95)
for i in range(6):
    for j in range(2): bun(g,X-1.3+.3*i,-.05+.27*j,.07,.12)
for i in range(5):
    e=(X+.62+.2*(i%3),.02+.2*(i//2),.07); sph(g,e,(.12,.1,.07),mat('6d5a48',.9,kind='n',sc=8))
card(g,(X-.75,-.75,.2),'500 PIRASO','SOBRA','c8372d',R,.95); card(g,(X+.75,-.75,.2),'KITA','₱50','c8372d',R,.95)
rod(g,(X+1.2,-1.3,.04),(X+.4,-1.6,.04),.035,mat('f2b233',.5)); lamp(g,'SUN',(0,0,5),3.6,'ffe2b8',rot=(.5,-.6,0)); lamp(g,'AREA',(X-2,-3,4),90,'a9c9ff',3,(.6,0,-.4))
# world: blue sky with clouds
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; bg=next(x for x in n if x.type=='BACKGROUND'); tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,2.2); no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=3.4; no.inputs['Detail'].default_value=10; no.inputs['Roughness'].default_value=.52; r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.5; r.color_ramp.elements[0].color=(*lin('1f6fd0'),1); r.color_ramp.elements[1].position=.62; r.color_ramp.elements[1].color=(1,.98,.95,1); l.new(tc.outputs['Generated'],mp.inputs[0]); l.new(mp.outputs[0],no.inputs[0]); l.new(no.outputs[0],r.inputs[0]); l.new(r.outputs[0],bg.inputs[0])
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera=cam
def look(p,t,le): cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=le
import addon_utils; addon_utils.enable('cycles',default_set=True)
S.render.engine='CYCLES'; S.cycles.samples=int(os.environ.get('SPP','40')); S.cycles.use_denoising=True; S.cycles.max_bounces=5; S.cycles.transparent_max_bounces=16; S.cycles.sample_clamp_indirect=4; S.render.use_persistent_data=True
S.render.resolution_x=int(os.environ.get('RX','720')); S.render.resolution_y=S.render.resolution_x*16//9; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - High Contrast'; S.view_settings.exposure=.3

# ===== extra dressing
g='st'
def trike(x,y,r):
    e=emp(g,(x,y,.02),r); Bm=mat('d8442f',.35,.3,kind='worn',sc=5,h2='b5b9bd'); box(g,(0,0,.75),(1.15,.95,.75),Bm,e,bev=.08,ol=.02); box(g,(0,0,1.62),(1.35,1.1,.08),mat('f4c542',.5),e,bev=.03,ol=.02); box(g,(0,-.49,1.3),(.95,.02,.42),mat('bfe3ee',.08),e)
    for sx in(-.55,.55):
        for sy in(-.42,.42): rod(g,(sx,sy,1.1),(sx,sy,1.6),.03,mat('c9ced4',.25,.9),e)
    for X_,Y_ in((-.35,-.52),(.35,-.52),(1.0,.1),(-.95,.1)): cyl(g,(X_,Y_,.27),.27,.12,mat('191a1e',.8),e,rot=(math.pi/2,0,0),ol=.012); cyl(g,(X_,Y_-.07,.27),.13,.03,mat('c9ced4',.25,.9),e,rot=(math.pi/2,0,0))
    rod(g,(-.95,.1,.3),(-.5,.1,.85),.05,mat('33363c',.5,.6),e); box(g,(-.85,.1,.85),(.6,.24,.16),mat('23252b',.5),e,bev=.05); txt(g,'BIYAHENG LANGIT',(0,-.5,.8),.1,mat('fff3dc',.5),pa=e)
trike(3.9,-3.7,.25)
cols=['e8443a','f4c542','2f8f9d','fff3dc','5aa04a']
for y0,z0 in((-1.0,5.6),(-3.6,6.0)):
    pr=None
    for i in range(33):
        x=-6+i*.4; z=z0-.5*math.sin(math.pi*(i/32)); p=(x,y0+.12*i*.2,z); pr and rod(g,pr,p,.008,INK); pr=p
        o=cyl(g,(p[0],p[1],z-.15),.13,.28,mat(cols[i%5],.8),r2=0,v=3,rot=(math.pi,0,.5)); o.scale=(1,.12,1)
for x,y,c in((2.95,.2,'3a6ea5'),(2.95,.2,'x'),(-3.15,.1,'c8372d')):
    if c=='x': box(g,(x,y,.62),(.5,.4,.26),mat('d95d39',.6,kind='n',sc=8),ol=.012); continue
    box(g,(x,y,.24),(.55,.42,.42),mat(c,.6,kind='worn',sc=7,h2='b9a48c'),ol=.012)
for x,z,t,c in((-2.55,1.5,'WALANG\nUTANG',"f4e6b8"),(2.55,1.55,'BAWAL\nDUMIKIT','e9efe9')): box(g,(x,1.08,z),(.5,.02,.42),mat(c,.8,kind='n',sc=5)); txt(g,t,(x,1.06,z),.1,mat('8a2b2b',.6),ex=.002)
for i in range(26): sph(g,(random.uniform(-4,4),random.uniform(-6,-.4),.065 if random.random()<.5 else -.04),(random.uniform(.03,.12),random.uniform(.03,.1),.004),mat(random.choice(['5a4b40','8a7a68','6f8a4a']),.95))
g='kt'; X=40
for z in(2.05,): 
    box(g,(X-.55,2.78,2.0),(1.5,.35,.06),mat('7b4f2a',.6,kind='wood',sc=4))
    for i in range(6): c=['e8443a','f4c542','fff3dc','2f8f9d','5aa04a','c58c52'][i]; cyl(g,(X-1.15+.24*i,2.76,2.16),.09,.26,mat(c,.35),ol=.01); cyl(g,(X-1.15+.24*i,2.76,2.31),.095,.04,mat('c9ced4',.3,.8))
for i in range(4): cyl(g,(X-1.0+.33*i,2.8,1.62),.13,.04,mat('8c9197',.3,.9),rot=(math.pi/2,0,0)); rod(g,(X-1.0+.33*i,2.8,1.75),(X-1.0+.33*i,2.8,1.95),.015,mat('8c9197',.3,.9))
for i in range(3): box(g,(X+3.1,1.6-.9*i,.35),(.75,.7,.7),mat('efe4cf',.95,kind='n',sc=12,bump=.8),bev=.14)
for i in range(16): sph(g,(X+random.uniform(-1.6,1.2),random.uniform(-1,-.15),.875),(random.uniform(.03,.13),random.uniform(.03,.09),.004),mat('fbf3e2',.95))
box('nw',(X-3.0,2.8,2.2),(1.0,.06,1.3),mat('9fd3f2',.3,em=1.4))
# puffs
PF=[]
for i in range(9): PF.append((sph('pf',(0,0,0),.1,mat('fff6e6',1,al=.16)),i/9))
AP='f6ead0'; MIL=dict(apron=AP); JEP=dict(skin='b97a4d',top='3f7fbf',pants='6a4a3a',hair='spike',hw=(.29,.29,.44)); K1=dict(skin='a86b43',top='5b8c5a',pants='54452f',hair='cap',hw=(.31,.3,.45)); K2=dict(skin='d9a273',top='8e5aa8',hair='long',hw=(.34,.3,.38)); K3=dict(skin='b87a4c',top='d7d2c4',hair='grey',hw=(.38,.32,.37))
c1=[man('c1',(1.35,-.2,.06),-.2,mood='sly',L=(-.12,-.3,.98),R=(.14,-.3,.92),**MIL),man('c1',(.25,-1.9,.06),2.7,mood='worry',R=(.5,-.3,1.35),**K1),man('c1',(-1.75,-1.35,.06),2.1,mood='wow',**K2),man('c1',(-2.75,-1.0,.06),1.6,mood='worry',**K3)]
c2=[man('c2',(.35,-.5,.06),-.12,mood='smile',L=(-.42,-.25,1.15),**MIL)]
c3=[man('c3',(X-.35,.35,0),.1,mood='smile',L=(-.3,-.62,1.0),R=(.2,-.62,1.0),**MIL)]; dough=sph('c3',(X-.4,-.45,.98),(.3,.2,.12),mat('f7ead0',.8,kind='n',sc=5))
c4=[man('c4',(X-.85,.3,0),.25,mood='smile',L=(-.5,-.45,1.5),R=(.42,-.5,1.2),**JEP),man('c4',(X+.45,.35,0),-.3,mood='sly',L=(-.35,-.55,1.05),R=(.4,-.1,.7),**MIL)]
pen=rod('c4',(X+.02,-.22,1.0),(X-.12,-.38,1.24),.02,mat('f2b233',.5))
c6=[man('c6',(X-.95,.3,0),.35,mood='sad',L=(-.36,-.2,.62),R=(.36,-.2,.62),**JEP),man('c6',(X+.3,.35,0),-.15,mood='sad',L=(-.2,-.6,1.05),R=(.2,-.6,1.05),**MIL)]
box('c6',(X+.25,-.35,1.02),(.62,.42,.07),mat('7a3d2a',.8,kind='worn',sc=6,h2='4f271a'),rot=(.5,0,-.12),ol=.012); box('c6',(X+.25,-.38,1.065),(.56,.37,.02),mat('eadfbf',.9,kind='n',sc=6),rot=(.5,0,-.12)); 
for i in range(4): box('c6',(X+.25,-.42+.07*i,1.045+.038*i),(.42,.012,.004),mat('5a4b40',.9),rot=(.5,0,-.12))
c7=[man('c7',(X+.25,.4,0),-.05,mood='sad',L=(-.42,-.1,.65),R=(.42,-.1,.65),**{**MIL,'top':'b98b9b'})]
cyl('c7',(X-.95,-1.05,.42),.36,.84,mat('6f7a80',.45,.7,kind='worn',sc=5,h2='8a5a3a'),r2=.43,ol=.015)
for i in range(26): a=i*2.4; r=.36*math.sqrt(i/26); sph('c7',(X-.95+r*math.cos(a),-1.05+r*math.sin(a),.86+.24*(1-r/.36)),(.12,.1,.075),mat('8a7258',.9,kind='n',sc=8))
for i in range(3):
    for j in range(8): sph('c7',(X-.95+.2*j,-.45+.03*i,1.08+.12*i),(.12,.1,.075),mat('a98b62',.8,kind='n',sc=8))
c8=[man('c8',(X-.75,.35,0),.3,mood='wow',L=(-.6,-.1,1.35),R=(.6,-.1,1.35),**JEP)]
c9=[man('c9',(X+1.5,.45,0),-.3,mood='smile',R=(.5,-.3,1.3),**MIL)]+[man('c9',(X+dx,.3,0),.35,mood='smile',L=(-.18,-.55,1.05),R=(.18,-.55,1.05),**k) for dx,k in((-1.45,K1),(-.5,K2),(.45,K3))]
for w_,c,t in((c9[1],'f2c063','b'),(c9[2],'c97a24','f'),(c9[3],'f6b6c4','c')):
    r=w_['r']; cyl('c9',(0,-.58,1.1),.27,.03,mat('e9edf0',.3,.4),r,ol=.01); cyl('c9',(0,-.58,1.18),.21,.14 if t!='c' else .22,mat(c,.35 if t=='f' else .7,kind=None if t=='f' else 'n',sc=10),r,ol=.012)
    if t=='c': 
        for a in range(6): sph('c9',(.15*math.cos(a),-.58+.15*math.sin(a),1.32),.04,mat('d8303a',.3),r)
c10=[man('c10',(.35,-.35,.06),-.1,mood='smile',L=(-.5,-.05,1.35),**{**JEP,**MIL}),man('c10',(1.4,-.05,.06),-.35,mood='smile',**MIL)]
c11=c10+[]
# math groups
def cards(gn,z,a,b,ca,cb): card(gn,(80-.75,z,.2),*a,ca,(-.75,0,0),.95); card(gn,(80+.75,z,.2),*b,cb,(-.75,0,0),.95)
for q_ in list(G['mt']): pass
sm=lambda a,b,x:(lambda u:u*u*(3-2*u))(max(0,min(1,(x-a)/(b-a))))
mix=lambda a,b,k:tuple(x+(y-x)*k for x,y in zip(a,b))
SH=[(5,'st ubos c1','Alas-nuwebe pa lang ng umaga, sarado na ang panaderya ni Aling Mila.'),
(5.5,'st ubos c1','May pila pa sa labas. May harina pa sa loob. Pero ayaw na niyang magluto. Bakit?'),
(6,'st stock c2','Tatlong piso ang pandesal. Tatlong daang piraso kada araw. Ni isa, hindi niya dinadagdagan.'),
(5.5,'kt nt c3 pf','Alas-tres ng madaling-araw, gising na siya. Masa. Hulma. Salang sa pugon.'),
(3.5,'kt nt c3 pf','Pagsapit ng alas-nuwebe, ubos na lahat.'),
(5,'kt dy nw c4 pf','Sabi ni Jepoy: "Tita, gawin nating limang daan! Sayang ang benta!"'),
(3,'kt dy nw c4 pf','"Sige. Kuwentahin mo."'),
(7.5,'mt','Halimbawa: dalawang piso ang puhunan, piso ang tubo. Tatlong daan, ubos lahat? Tatlong daang piso ang kita.'),
(10,'mt','Limang daan, pero tatlong daan at limampu lang ang nabili? Isang libo at limampu ang benta, isang libo ang puhunan. Singkuwenta na lang ang natira!'),
(5,'kt dy nw c6','Natahimik si Jepoy. Inilabas ni Aling Mila ang isang lumang kuwaderno.'),
(8,'kt nt c7','Noon, puno lagi ang estante niya. Puno rin ang basurahan. Ganoon nagsara ang una niyang panaderya.'),
(4,'kt dy nw c8 pf','"Eh Tita, sayang naman ang pugon pag sarado na!"'),
(8,'kt dy nw c9 pf','Ngumiti siya. Isa-isang pumasok ang mga kapitbahay, may dalang bibingka, leche flan at cake. Pinauupahan pala niya ang pugon!'),
(5,'st ubos c10','Kinabukasan, si Jepoy na mismo ang nagsabit ng karatula.'),
(7,'st ubos c10','Hindi lahat ng ubos ay sayang. Minsan, iyon ang plano. Kayo, dadagdagan n\'yo ba?')]
ST=[sum(x[0] for x in SH[:i]) for i in range(len(SH)+1)]; FPS=12
MO0={}
mt=G['mt']; mbase=[o.location.copy() for o in mt]
def act(p,T,talk=0,ph=0,amp=1,L=None,R=None,nod=.06):
    p['r'].location.z=p['z']+.018*amp*abs(math.sin(5*T+ph)); p['r'].scale.z=p.setdefault('s',p['r'].scale.x)*(1+.012*amp*math.sin(5*T+ph)); p['h'].rotation_euler=(nod*math.sin(3.1*T+ph),.05*amp*math.sin(2.3*T+ph),.1*amp*math.sin(1.3*T+ph)+p.get('hz',0))
    b=.1 if (T+ph)%2.9<.13 else 1
    for e in p['ey']: e.scale.z=b
    m=1+(.35*abs(math.sin(11*T))-.3)*talk
    for o in p['mo']: o.scale.z=m
    p['L'].rotation_euler=L or (.08*math.sin(2.6*T+ph),0,0); p['R'].rotation_euler=R or (.08*math.sin(2.9*T+ph+1),0,0)
def setT(T):
    i=max(k for k in range(len(SH)) if ST[k]<=T+1e-6); d=SH[i][0]; t=T-ST[i]; u=t/d; v=SH[i][1].split(); n=i+1; roll=0
    for k,os_ in G.items():
        for o in os_: o.hide_render=k not in v
    e=sm(0,1,u); w=1-math.exp(-7*t); bgv=.85
    sg.rotation_euler=(0,.05*math.sin(2.4*T),0); sg.location=(-.75,.82,1.72)
    if n==1: 
        for j,p in enumerate(c1): act(p,T,ph=j*1.7,talk=.0)
        P_,L_,le=mix((-3.4,-7.4,4.6),(-1.5,-6.6,1.5),sm(0,1,min(1,u*1.15))),mix((0,.5,3.4),(.1,0,1.9),e),25; roll=.10*(1-e)
    if n==2:
        for j,p in enumerate(c1): act(p,T,ph=j*1.7)
        if t>4.2: c1[0]['h'].rotation_euler.y+=.12
        P_,L_,le=mix((.35,-3.3,.75),(.75,-2.5,1.0),e),(1.05-.1*u,0,1.55),25; roll=-.09
        c1[1]['r'].hide_render=False
        for o in c1[1]['r'].children_recursive: o.hide_render=True
    if n==3: act(c2[0],T,talk=.8,L=(.25*math.sin(3*T),0,.2*math.sin(2*T))); P_,L_,le=mix((-1.5,-2.2,1.5),(-.35,-3.1,1.3),sm(0,.6,u)),mix((-1.3,3.5,1.75),(.1,0,1.6),sm(.0,.6,u)),27; roll=.06
    if n in(4,5):
        k=.09*math.sin(7*T); act(c3[0],T,L=(k,0,0),R=(-k,0,0),nod=.09); dough.scale=(1+.14*math.sin(7*T),1-.1*math.sin(7*T),1-.16*math.sin(7*T)); bgv=.03
        if n==4: P_,L_,le=mix((38.6,.6,2.9),(39.2,-3.4,1.6),sm(.12,.6,u)),mix((38.1,2.9,3.0),(39.9,0,1.35),sm(.12,.6,u)),25; roll=.05*(1-u)
        else: P_,L_,le=mix((38.4,-1.9,1.05),(39.0,-1.9,1.12),e),(40.4,1.0,1.15),24; roll=-.12
    if n==6: act(c4[0],T,talk=1,L=(.35*math.sin(8*T),0,.2),R=(.25*math.sin(8*T+1),0,0),amp=1.6); act(c4[1],T,ph=1); P_,L_,le=mix((39.0,-3.3,1.05),(39.0,-2.5,1.2),e),(39.4,0,1.55),25; roll=.09
    if n==7: act(c4[0],T,amp=.4); act(c4[1],T,ph=1,L=(-.25*sm(0,.4,t),0,0)); P_,L_,le=mix((40.1,-2.3,1.2),(40.25,-1.6,1.45),w),(40.42,0,1.6),27; roll=-.08
    pen.location.z=1.12+(.1*sm(0,.4,t) if n==7 else 0)
    if n in(8,9):
        for o,b0 in zip(mt,mbase): pass
        P_,L_,le=(mix((78.9,-1.2,2.0),(79.95,-.5,4.8),sm(0,.7,u)),mix((79.3,1.6,0),(80,.65,0),sm(0,.7,u)),30) if n==8 else (mix((79.95,-.8,5.0),(80.0,-1.6,4.4),sm(.1,.95,u)),mix((80,.35,0),(80,-.2,0),sm(.1,.95,u)),30); roll=.07*(1-u) if n==8 else -.07*u
        for o in LOW: o.hide_render=n==8
        for o,z0 in SOBRA: o.hide_render=n==8 or t<3.2; o.location.z=z0+max(0,1.2-(t-3.2)*3.2)
        for o in CK1: o.hide_render=n==8 and t<5.4
        for o in CK2: o.hide_render=n==8 or t<7.8
        bgv=.6
    if n==10: act(c6[0],T,amp=.4,ph=1); act(c6[1],T,amp=.5); c6[1]['h'].rotation_euler.x+=.18; P_,L_,le=mix((40.9,-3.0,1.35),(40.5,-2.0,1.6),e),(39.95,0,1.4),26; roll=.05
    if n==11: act(c7[0],T,amp=.4); c7[0]['h'].rotation_euler.x+=.15; bgv=.14; P_,L_,le=mix((38.6,-2.7,1.9),(39.3,-3.7,1.25),e),mix((39.1,-1,.85),(39.8,0,1.35),e),26; roll=-.08*(1-e)
    if n==12: act(c8[0],T,talk=1,amp=1.5,L=(.2*math.sin(7*T),0,0),R=(.2*math.sin(7*T),0,0)); P_,L_,le=mix((39.9,-2.6,1.0),(39.75,-2.1,1.2),w),(39.4,0,1.6),25; roll=.1
    if n==13:
        act(c9[0],T,R=(.4*math.sin(6*T),0,0))
        for j,p in enumerate(c9[1:]): s_=sm(.8+.9*(2-j),2.2+.9*(2-j),t); act(p,T,ph=j,amp=2.5 if s_<1 and s_>0 else 1); p['r'].location.x=p['x']-4.2*(1-s_); p['r'].location.z=p['z']+.09*abs(math.sin(9*t+j))*(0<s_<1)
        P_,L_,le=mix((40.9,-3.0,1.2),(40.0,-4.6,1.55),sm(0,.55,u)),mix((41.3,0,1.5),(40.0,0,1.45),sm(0,.55,u)),25; roll=-.05*(1-u)
    if n==14:
        k=sm(.3,1.6,t); sg.location=(-.75+.0,.82-1.0*(1-k),1.72-.5*(1-k)); act(c10[0],T,L=(-.35*(1-k),0,0),amp=1.3); act(c10[1],T,ph=1.2); P_,L_,le=mix((-1.3,-3.0,.8),(-.5,-3.3,.95),e),(.15,0,1.6),24; roll=.09
    if n==15:
        act(c10[0],T,ph=.4,amp=1.4,R=(0,-.0,0)); act(c10[1],T,ph=1.2,talk=.7,R=(-1.9+.3*math.sin(8*T),0,0) if t>3.6 else None); P_,L_,le=mix((.8,-3.2,1.3),(-.4,-8.2,3.6),sm(.35,1,u)),mix((.7,0,1.6),(.1,0,2.6),sm(.35,1,u)),25; roll=-.04*(1-u)
    for o,ph in PF:
        a=(T*.33+ph)%1; o.location=(X+1.2+.25*math.sin(9*ph+T),1.3-.3*a,1.6+1.7*a); o.scale=(.4+3*a,)*3; o.hide_render|=a>.93
    cam.location=P_; cam.rotation_euler=((Vector(L_)-Vector(P_)).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler(); cam.data.lens=le; bg.inputs[1].default_value=bgv
def top(o):
    while o.parent: o=o.parent
    return o.location
MT=[o for o in mt if o.type!='LIGHT' and abs(top(o).y)+abs(top(o).x-80)>.01]
LOW=[o for o in MT if -1.0<top(o).y<.5]
SOBRA=[(o,o.location.z) for o in MT if o.type=='MESH' and not o.parent and .55<o.location.x-80<1.1 and 0<o.location.y<.5]
CK1=[o for o in MT if abs(top(o).y-.75)<.01 and top(o).x>80]; CK2=[o for o in MT if abs(top(o).y+.75)<.01 and top(o).x>80]
cam.data.clip_start=.03
S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=93; S.cycles.samples=int(os.environ.get('SPP','8')); S.cycles.max_bounces=4; S.cycles.diffuse_bounces=2; S.cycles.glossy_bounces=2; S.cycles.caustics_reflective=False; S.cycles.caustics_refractive=False
if __name__=='__main__':
    os.makedirs('fr',exist_ok=True); m=sys.argv[1]
    if m=='test': L_=[(int((ST[int(i)-1]+SH[int(i)-1][0]*f)*FPS),f'q{int(i):02d}.jpg') for i in sys.argv[2].split(',') for f in(.7,)]
    else: k,nn_=int(sys.argv[2]),int(sys.argv[3]); L_=[(f,f'fr/{f:05d}.jpg') for f in range(int(ST[-1]*FPS)) if (f//24)%nn_==k]
    for f,p in L_:
        if m!='test' and os.path.exists(p): continue
        q=time.time(); setT(f/FPS); S.render.filepath=os.path.abspath(p); bpy.ops.render.render(write_still=True); print('F',f,round(time.time()-q,1),flush=True)
