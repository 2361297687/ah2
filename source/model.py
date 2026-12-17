"""Blender 4.3 background builder. X east, Y north, Z up, metres."""
import bpy, bmesh, random, os, json
from mathutils import Vector as V, Matrix
from math import *
from random import uniform as u, choice as pick
from functools import lru_cache

random.seed(21)
bpy.ops.wm.read_factory_settings(use_empty=True)
out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
art = out+'/art/'
wood='9c543f'; bark='764039'; dark='513648'; trim='fff0c4'; stone='c8ada0'; glass='386076'
red='e85054'; yellow='ffbb32'; pink='ff87ab'; blue='70cdfb'
leaf=['61b563','88cb51','b1da48','489d69','b9e456']
obs=[]
angles={}
@lru_cache(None)
def rgb(c):
    return tuple((int(c[i:i+2],16)/255)**2.2 for i in (0,2,4))
def tone(c,f):
    return (*[min(1,k*f) for k in rgb(c)],1)
def begin():
    global verts,faces,cols,origin,rot
    verts=[]; faces=[]; cols=[]; origin=V((0,0,0)); rot=Matrix.Identity(3)
def place(x,y,z=0,a=0):
    global origin,rot
    origin=V((x,y,z)); rot=Matrix.Rotation(a,3,'Z')
def finish(name,p=(0,0,0)):
    m=bpy.data.meshes.new(name)
    m.from_pydata([v-V(p) for v in verts],[],faces)
    att=m.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='POINT')
    att.data.foreach_set('color',[n for col in cols for n in col])
    ob=bpy.data.objects.new(name,m)
    ob.location=p
    bpy.context.collection.objects.link(ob)
    return ob
def add(v,f,c,sh=None):
    n=len(verts)
    verts.extend(origin+rot@V(pt) for pt in v)
    faces.extend(tuple(n+i for i in face) for face in f)
    cols.extend([tone(c,1)]*len(v) if sh is None else [tone(c,k) for k in sh])
def export(name):
    bpy.ops.export_scene.gltf(filepath=art+name+'.glb',export_vertex_color='ACTIVE',export_all_vertex_colors=True,export_materials='NONE',export_yup=True)
    for ob in list(bpy.context.scene.objects): bpy.data.objects.remove(ob,do_unlink=True)
def cube(x,y,z,w,d,h,c,a=0):
    R=Matrix.Rotation(a,3,'Z')
    add([V((x,y,z))+R@V((i*w/2,j*d/2,k*h/2)) for k in [-1,1] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],
        [(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],c,[.76]*4+[1]*4)
def beam(p,q,r,c,t=None,n=8):
    p,q=V(p),V(q)
    axis=(q-p).normalized()
    b=axis.orthogonal().normalized()
    d=axis.cross(b)
    vs=[a+(b*cos(i*tau/n)+d*sin(i*tau/n))*rad for a,rad in [(p,r),(q,r if t is None else t)] for i in range(n)]
    add(vs,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],c,[.78]*n+[1]*n)
def pot(x,y,z,r,h,c,t=None,n=12):
    beam((x,y,z),(x,y,z+h),r,c,t,n)
@lru_cache(None)
def ico(s):
    b=bmesh.new()
    bmesh.ops.create_icosphere(b,subdivisions=s,radius=1)
    b.verts.index_update()
    return [v.co.copy() for v in b.verts], [tuple(v.index for v in f.verts) for f in b.faces]
def ball(x,y,z,w,d,h,c,s=1):
    v,f=ico(s)
    add([(x+a*w,y+b*d,z+e*h) for a,b,e in v],f,c,[.84+.31*p.z for p in v])
def flower(x,y,z,r,c):
    for j in range(5):
        a=tau*j/5
        ball(x+cos(a)*r*.62,y+sin(a)*r*.55,z,r*.49,r*.49,r*.36,c)
    ball(x,y,z+r*.28,r*.45,r*.45,r*.3,yellow)
def block(x,y,w,d):
    obs.append([x,y,w,d])
def bush(x,y,r):
    for i in range(6):
        a=i*2.4
        ball(x+cos(a)*r*.54,y+sin(a)*r*.54,r*.39,r*.64,r*.6,u(.48,.86)*r,pick(leaf),2 if r>.65 else 1)
    for i in range(5):
        ball(x+u(-r,r),y+u(-r,r),r*.85,.1,.1,.11,pick([pink,trim,yellow]))
def tree(x,y,r,blossom=False):
    block(x,y,.87,.87)
    begin()
    place(x,y)
    pot(0,0,0,.29,r*1.95,wood,.14)
    palette=['fe87aa','ffbbcc','ff95b7','ffced3','f87799'] if blossom else leaf
    for i in range(9):
        a=i*2.4
        f=(i/9)**.5
        X,Y=cos(a)*r*f*.84,sin(a)*r*f*.84
        z=(2.52-f*.87)*r
        if i>3: beam((0,0,.78*r),(X,Y,z),.15,wood,.08)
        ball(X,Y,z,.72*r,.68*r,.68*r,pick(palette),2)
        for j in range(7):
            b=u(0,tau)
            ball(X+cos(b)*r*.56,Y+sin(b)*r*.56,z+u(-.28,.34)*r,.28*r,.29*r,.29*r,pick(palette))
    for j in range(28):
        a=u(0,tau)
        ball(cos(a)*1.26*r,sin(a)*1.26*r,u(1.5,2.04)*r,.105,.11,.126,pick([trim,pink]) if blossom else pick([red,'ff9646',yellow]))
    bush(0,0,.59)
    finish('Tree'+str(len(obs)))
def fence(x,y,n,a=0):
    place(x,y,0,a)
    L=.48*n
    block(x+L*cos(a)/2,y+L*sin(a)/2,abs(L*cos(a))+.18,abs(L*sin(a))+.18)
    for z in [.25,.6]: cube(L/2,0,z,L,.1,.12,'db975c')
    for i in range(n+1):
        h=u(.7,.86)
        cube(i*.48,-.08,h/2,.29,.13,h,trim)
        pot(i*.48,-.08,h,.17,.17,trim,.01,4)
    place(0,0)
def window(x,y,z):
    cube(x,y,z,1,.14,1.23,wood)
    cube(x,y-.09,z,.8,.07,1,glass)
    for i in [-1,1]:
        cube(x+.6*i,y-.1,z,.24,.11,1.06,'4aa79f')
        cube(x+.21*i,y-.133,z+.24,.31,.03,.35,'96ddd7')
    cube(x,y-.14,z,.06,.05,1,trim)
    cube(x,y-.14,z,.81,.06,.07,trim)
    cube(x,y-.18,z-.62,1.35,.36,.22,wood)
    for i in range(9):
        q=x+(i-4)*.14
        ball(q,y-.26,z-.47,.18,.16,.16,pick(leaf))
        ball(q,y-.35,z-u(.32,.46),.1,.1,.11,pick([pink,red,trim,yellow]))
def house(x,y,a,palette,wall):
    begin()
    place(x,y,0,a)
    angles[len(obs)]=a
    block(x,y,5.5,4.4)
    cube(0,0,1.61,5.4,4.2,3.22,wall)
    cube(0,0,.21,5.54,4.38,.42,stone)
    for i in [-1,1]:
        for j in [-1,1]: cube(i*2.64,j*2.08,1.66,.2,.2,3.24,wood)
        cube(0,2.13*i,2.98,5.6,.22,.22,wood)
        window(1.69*i,-2.14,1.64)
        for k in [-.75,.75]: cube(k,i*2.14,1.56,.14,.17,3,wood)
        cube(i*2.73,0,1.7,.15,1.6,1.42,wood)
        cube(i*2.82,0,1.7,.05,1.38,1.2,glass)
        for j in range(-1,2): cube(i*2.86,j*.43,1.7,.05,.07,1.22,trim)
        cube(i*2.86,0,1.7,.05,1.44,.07,trim)
    for r,c,b in [(.71,bark,-2.2),(.57,'24958c',-2.29)]:
        cube(0,b,1,r*2,.1,1.86,c)
        beam((0,b,1.85),(0,b-.06,1.85),r,c,n=24)
    for k in range(-2,3): cube(k*.2,-2.36,1,.02,.025,1.7,'237577')
    beam((0,-2.36,1.81),(0,-2.4,1.81),.31,trim,n=20)
    beam((0,-2.41,1.81),(0,-2.42,1.81),.23,glass,n=20)
    ball(.34,-2.43,1,.105,.1,.11,yellow,2)
    cube(0,-2.51,.1,1.75,.79,.2,'ecceb0')
    for j in [-1,1]:
        v=[(-2.8,j*2.13,3),(2.8,j*2.13,3),(0,j*2.13,5.95)]
        add(v,[(0,1,2) if j<0 else (2,1,0)],wall)
    for r,c,b in [(.69,wood,-2.18),(.54,trim,-2.24),(.45,glass,-2.3)]:
        beam((0,b+.07,4.09),(0,b,4.09),r,c,n=24)
    cube(0,-2.33,4.09,.89,.05,.07,trim)
    cube(0,-2.33,4.09,.07,.05,.89,trim)
    def roof(t): return 6.18-1.53*t+.148*t*t
    for i in [-1,1]:
        for j in range(9):
            l=j*.37; h=l+.39
            for k in range(11):
                b=-2.64+k*.48
                v=[(l*i,b,roof(l)),(h*i,b,roof(h)),((h+.075)*i,b+.24,roof(h)-.03),(h*i,b+.485,roof(h)),(l*i,b+.485,roof(l))]
                add(v,[(0,1,2,3,4) if i>0 else (4,3,2,1,0)],pick(palette))
                beam(v[1],v[3],.039,palette[0],n=5)
            for b in [-2.68,2.68]:
                beam((i*l,b,roof(l)-.1),(i*h,b,roof(h)-.1),.165,wood)
                beam((i*l,b*1.05,roof(l)-.068),(i*h,b*1.05,roof(h)-.068),.08,trim)
        beam((i*3.3,-2.7,roof(3.3)-.13),(i*3.3,2.7,roof(3.3)-.13),.16,wood)
    beam((0,-2.8,6.2),(0,2.8,6.2),.15,palette[1])
    cube(1.7,.8,4.94,.61,.62,2.6,'cf7254')
    cube(1.7,.8,6.2,.78,.78,.24,trim)
    for i in range(6): cube(1.7,.8,4.9+i*.21,.63,.64,.032,'ffd6aa')
    for i in [-1,1]: bush(i*2.49,-2.45,.54)
    finish('House'+str(len(obs)))
coral=['c63c48','ff7752','fa5b46','ed5243','fa684b']
iris=['434389','8384e0','7374ca','6863b2']
mint=['217983','42c4b1','3cb7b1','3294a4']
for p in [(-7.3,7.5,-.29,coral,'ffe6a4'),(3.4,8.9,.25,iris,'fff4cf'),(-16,-2,-.43,mint,'ffdc99'),(18,6,.35,coral,'ffedca'),(-13,-13,-.2,iris,'ffccad'),(3,-14,.19,mint,'fff0c2'),(-5,20,0,mint,trim),(5,21,0,coral,trim),(18,-13,.1,iris,trim)]:
    house(*p)
for x,y,r,p in [(-10,-2,1.98,1),(-2.75,9,1.58,1),(8.45,8.4,1.84,0),(7,-9.1,2,1),(-6,-9.7,1.78,0),(-16,7,2,0),(16,-6,1.8,0),(-14,14,1.85,1),(3,15,1.69,0),(-8,14,1.67,0)]:
    tree(x,y,r,p)
for j in range(12):
    for x,y in [(-23,j*3.5-19),(23,j*3.5-19),(j*4-22,-20),(j*4-22,19)]:
        if abs(x-11.5)>2 and j%2==0: tree(x,y,u(1.52,2.15),j%4==0)
begin()
for f in [(-11,3.45,8),(-4.86,3.5,4),(2,4.89,4),(6,4.89,6),(-11,-5,9),(-5.5,-5,4),(4,-5,6),(14,3,5),(14,-4,6),(-17,4,5),(-10,11,7)]:
    fence(*f)
finish('Pickets')
begin()
# Plaza fountain
place(-4.34,.55)
block(-4.34,.55,3.04,3.04)
for z,r,h,c,t in [(0,1.72,.18,stone,1.69),(.18,1.47,.48,'f1d4aa',1.54),(.65,1.38,.04,'52dadd',1.38),(.68,.46,1.03,'ffe5ba',.2),(1.46,.25,.37,'f7c9a3',.9),(1.84,.83,.05,'5bdef3',.83),(1.89,.17,.5,trim,.09)]:
    pot(0,0,z,r,h,c,t,24)
for i in range(20):
    a=tau*i/20
    cube(cos(a)*1.48,sin(a)*1.48,.68,.32,.45,.19,trim,a)
    if i%2==0:
        beam((.79*cos(a),.79*sin(a),1.87),(1.08*cos(a),1.08*sin(a),.69),.041,'9df4ff',.073)
        ball(1.08*cos(a),1.08*sin(a),.72,.16,.16,.06,'ccffff')
ball(0,0,2.51,.22,.22,.25,yellow,2)
finish('Fountain')
begin()
# Striped flower stall
place(7,2.93,0,.14)
angles[len(obs)]=.14
block(7,2.93,3.1,1.7)
cube(0,0,.57,3,1.45,1,wood)
for i in [-1,1]:
    for j in [-1,1]:
        pot(1.42*i,.62*j,0,.079,2.54,wood)
        ball(1.42*i,.62*j,2.59,.11,.11,.15,yellow)
for k in range(11):
    x=(k-5)*.31
    c=trim if k%2 else 'ff6572'
    cube(x,-.74,.59,.29,.09,.95,'d78c50')
    for i in [-1,1]:
        v=[(x-.16,0,2.89),(x+.16,0,2.89),(x+.16,i,2.39),(x-.16,i,2.39)]
        add(v,[(0,1,2,3) if i==1 else (3,2,1,0)],c)
        ball(x,i,2.39,.182,.082,.18,c,2)
    for j in [-1,0,1]:
        ball(x,j*.45,1.13,.24,.25,.21,pick(leaf))
        flower(x,j*.45,1.35,.19,[pink,trim,yellow,red][k//3])
place(0,0)
finish('Flowers')
begin()
# Suspended flags
for x in [-3,5.3]: pot(x,4.17,0,.065,3.56,wood);ball(x,4.17,3.6,.11,.11,.14,yellow)
for k in range(16):
    def cord(i): return (-3+i*.51875,4.17,2.89+.67*((i-8)/8)**2)
    l,r=cord(k),cord(k+1)
    beam(l,r,.023,wood,n=5)
    add([l,r,(l[0]+.19,4.16,l[2]-.5)],[(0,2,1)],['ff645b','ffbe29','35c3ba','fff0ca'][k%4])
# Canal, bridges and lily pads
for y,h in [(-8.25,13.5),(6,9),(15.75,4.5)]: block(11.5,y,3.48,h)
cube(11.5,0,-.31,4.2,61,.23,'42cdd9')
for i in [-1,1]:
    x=11.5+1.9*i
    cube(x,0,-.23,.26,61,.46,'bb9066')
    for j in range(-55,56):
        y=j*.49
        ball(x+u(-.09,.09),y,-.088,u(.17,.41),u(.28,.54),u(.16,.36),pick([stone,'c7c3b6','e0c3a2']))
        if abs(y)>2 and abs(y-12)>2 and j%4==0:
            for k in range(5): beam((x,y,-.1),(x+u(-.19,.19),y+u(-.2,.2),u(.34,.68)),.063,pick(leaf),.005,4)
for i in range(220):
    x=u(9.98,13.02); y=u(-19,21)
    if i%6:
        ball(x,y,-.19,u(.06,.45),.035,.012,pick(['8aecec','5ddeda','c7fbef']))
    else:
        pot(x,y,-.19,.24,.028,'7dcd59')
        if i%2==0: flower(x,y,-.12,.16,pink)
for y in [0,12]:
    for i in range(-6,7):
        x=11.5+i*.36
        cube(x,y,.024,.35,3.16,.13,pick(['dd9964','d38a59','ebb572']))
    for j in [-1,1]:
        cube(11.5,y+1.51*j,.56,4.55,.14,.15,wood)
        for i in range(-2,3):
            pot(11.5+i*1.06,y+1.51*j,.06,.114,.67,wood)
            pot(11.5+i*1.06,y+1.51*j,.68,.14,.12,yellow)
# Ground blended footpaths, squares and contact shading
def road(x,y):
    return min(abs(y-.47*sin(.44*x))-1.32,abs(x+1.62*sin(y*.41))-1.42,
        hypot(x*.83,y)-3.62,abs(y-12)-1.24,abs(x+12.46)-1.21,abs(x-15.5)-1.15,
        hypot(x-5,y-5)-1.38,hypot(x+7,y-4)-1.55)
def ground(x1,x2):
    n=round((x2-x1)*3)
    for j in range(145):
        y=j/3-24
        for i in range(n+1):
            x=x1+(x2-x1)*i/n
            g=.5+.22*cos(1.15*x+.9*y)+.16*sin(1.5*y-.6*x)+u(-.12,.12)
            b=max(0,min(1,(road(x,y)+u(-.24,.24))*2+.5))
            col=[((1-g)*l+g*h)*b+v*(1-b) for l,h,v in zip(rgb('68be8a'),rgb('bfe875'),rgb('ffda9f'))]
            shade=1.
            for X,Y,w,d in obs:
                if abs(x-X)>6 or abs(y-Y)>7 or d>7: continue
                edge=hypot(max(0,abs(x-X)-w/2),max(0,abs(y-Y)-d/2))
                
                if w==3.04:
                    edge=max(0,hypot(x-X-.22,y-Y+.1)-1.53)
                if w==.87:
                    edge=hypot((x-X-1.35)*.89,y-Y+.65)
                    shade=min(shade,.49+max(0,edge-1.66)*.48)
                shade=min(shade,.46+.47*edge)
                if w>2 and d>1 and w!=3.04:
                    edge=hypot(max(0,abs(x-X-w*.26)-w*.54),max(0,abs(y-Y+d*.13)-d*.52))
                    shade=min(shade,.53+.62*edge)
            if i*j>0:
                k=len(verts)
                faces.append((k-n-2,k-n-1,k,k-1))
            verts.append(V((x,y,0)))
            cols.append(tuple(min(.999,v*shade*u(.94,1.03)+(.98-shade)*t) for v,t in zip(col,(.0,.046,.135)))+(1,))
ground(-34,9.65);ground(13.35,34)
for i in range(2850):
    x=u(-21,21); y=u(-18,19)
    if 9.56<x<13.45: continue
    d=road(x,y)
    if d<0:
        if i%3==0:
            s=u(.08,.34)
            ball(x,y,.008,s*1.26,s,.022,pick(['fff0c5','edc384','f7ca88','ffe5a7']))
    elif i%7==0:
        for j in range(3):
            X=x+u(-.25,.25); Y=y+u(-.25,.25)
            ball(X,Y,.09,.1,.11,.16,pick(leaf))
            if j==0: flower(X,Y,.24,u(.084,.155),pick([trim,trim,pink,yellow,red,blue]))
    else:
        for j in range(3):
            a=u(0,tau)
            add([(x-.047,y,0),(x+.047,y+.024,0),(x+.13*cos(a),y+.09*sin(a),u(.08,.25))],[(0,1,2)],pick(leaf))
for x,y in [(-9,3),(-6,3.9),(-3.6,3.85),(2.5,5.35),(8,5),(9,-4),(5,-5.4),(-7,-5.42),(-14,4),(16,3)]:
    for j in range(4): bush(x+u(-.75,.75),y+u(-.41,.41),u(.38,.78))
finish('Meadow')
export('village')
with open(art+'obstacles.json','w') as f: json.dump([row+[angles.get(i,0)] for i,row in enumerate(obs)],f,indent=1)
def person(name,coat,hair,cap,style):
    begin()
    # face, bangs, eyes, blush
    skin='ffbb85'
    pot(0,0,.51,.33,.52,coat,.212,16)
    pot(0,0,.54,.34,.055,trim,.33,16)
    pot(0,0,.74,.296,.085,bark,.28,16)
    cube(0,-.299,.8,.14,.042,.1,yellow)
    ball(0,0,1.02,.338,.331,.153,cap,2)
    ball(0,0,1.42,.48,.438,.492,hair,3)
    ball(0,-.111,1.39,.435,.43,.409,skin,3)
    for i in [-1,1]:
        ball(i*.163,-.509,1.425,.052,.033,.086,'372237',2)
        ball(i*.167,-.54,1.46,.019,.012,.021,trim)
        ball(i*.289,-.43,1.335,.082,.039,.047,'ff8276',2)
        ball(i*.38,-.254,1.51,.11,.17,.238,hair,2)
        if style==1: ball(i*.45,.05,1.27,.237,.256,.261,hair,2)
        if style==2: beam((i*.162,-.527,1.41),(i*.162,-.558,1.41),.096,glass, n=16)
    ball(0,-.535,1.302,.048,.018,.02,bark)
    for j in range(-2,3):
        ball(j*.143,-.41+.025*j*j,1.702+.02*j,.134,.123,.137,hair,2)
    if style==0:
        # traveller's hat, sash and sprout
        pot(0,0,1.75,.633,.061,'ffce67',.62,32)
        ball(0,0,1.82,.46,.446,.307,'ffcd60',3)
        pot(0,0,1.807,.468,.112,cap,.435,24)
        beam((.289,0,1.91),(.539,.045,2.24),.028,'508945')
        ball(.572,.045,2.21,.167,.073,.081,'94e85a',2)
        ball(.347,.045,2.14,.137,.072,.066,'56bf62',2)
        flower(.45,-.22,1.926,.134,trim)
        cube(0,.319,.84,.49,.249,.461,wood)
        cube(0,.379,.94,.52,.237,.18,'ffad57')
        beam((-.3,.35,1.148),(.3,.35,1.148),.103,trim)
    elif style==1:
        for j in range(11):
            a=j*tau/11
            flower(.398*cos(a),.398*sin(a),1.797,.144,pick([trim,yellow,pink]))
    elif style==2:
        pot(0,0,1.775,.51,.144,cap,.524,20)
        ball(0,0,1.914,.537,.511,.209,cap,2)
        ball(0,0,2.136,.088,.088,.092,yellow)
        ball(0,-.339,1.16,.344,.212,.255,hair,2)
    else:
        for i in [-1,1]:
            ball(i*.208,0,1.954,.135,.137,.418,cap,2)
            ball(i*.208,-.091,1.965,.086,.077,.299,pink,2)
    finish('Body')
    for i in [-1,1]:
        begin()
        x=.146*i
        pot(x,0,.148,.104,.471,'513658')
        ball(x,-.045,.153,.147,.199,.159,bark,2)
        pot(x,0,.21,.131,.098,wood)
        finish('LegL' if i<0 else 'LegR',(x,0,.565))
        begin()
        beam((.265*i,0,.96),(.414*i,0,.664),.135,coat,.106)
        ball(.433*i,-.028,.625,.109,.118,.133,skin,2)
        finish('ArmL' if i<0 else 'ArmR',(.265*i,0,.96))
    export(name)
person('hero','138b91','743630','f34338',0)
person('flora','fd527e','843939','ffecbb',1)
person('milo','2b7292','fff1cd','e26335',2)
person('lulu','8656c5','79426a','fff0c4',3)
# Assemble an editable copy with all meshes and vertex colour material
for name,x in [('village',0),('hero',0),('flora',2),('milo',4),('lulu',6)]:
    bpy.ops.import_scene.gltf(filepath=art+name+'.glb')
    for ob in bpy.context.selected_objects:
        if ob.parent is None: ob.location.x+=x
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D': area.spaces.active.shading.color_type='VERTEX'
bpy.ops.wm.save_as_mainfile(filepath=out+'/source/Village.blend',compress=True)
