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
obs=[]
@lru_cache(None)
def rgb(c):
    return tuple((int(c[i:i+2],16)/255)**2.2 for i in (0,2,4))
def tone(c,f):
    return (*[min(1,k*f) for k in rgb(c)],SURFACE)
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
woods=['503932','624735','4f3b32','6a4b35','3f312d']
stones=['797878','787374','615f5f','74716c','686563','8a8273']
tiles=['45454a','404046','505052','4c4b4a','525356','373941']
iron='343335'; steel='88868a'; oak='422e25'; bone='a99470'; gold='c69046'; red='8c1a19'
fires=[]
def block(x,y,w,d,h,a=0):
    obs.append([x,y,w,d,a,h])
def flame(x,y,z,r):
    loc=origin+rot@V((x,y,z))
    fires.append([*loc,r])
def line(a,b,r,c):
    beam(a,b,r,c,n=6)
# Detailed meshes store surface family in the otherwise unused vertex alpha.
# Used by the Godot shader for metal highlights and grain direction.
IRON=.16
GILT=.32
CLOTH=.48
TIMBER=.64
MASON=.80
SURFACE=1.
def surface(f):
    global SURFACE
    SURFACE=f

def taper(x,y,rings,c,n=16,flute=0):
    """Contoured elliptical cross sections, bottom to top: z, width, depth, offset."""
    v=[]; f=[]
    for j,section in enumerate(rings):
        z,w,d=section[:3]
        dy=section[3] if len(section)>3 else 0
        dx=section[4] if len(section)>4 else 0
        for k in range(n):
            a=tau*k/n
            r=1+flute*(k%2)
            v.append((x+dx+w*sin(a)*r,y+dy-d*cos(a)*r,z))
            i=j*n+k
            if j:
                l=j*n+(k+1)%n
                f.append((i-n,l-n,l,i))
    f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
    add(v,f,c)

def frame(points,r,c,n=5):
    for a,b in zip(points,points[1:]): beam(a,b,r,c,n=n)

def panel(points,c,light=None):
    add(points,[tuple(range(len(points)))],c,light)

def board(a,b,w,d,c):
    """Square timber with grain following the beam, local depth along Y."""
    a,b=V(a),V(b)
    delta=b-a
    t=V((delta.z,0,-delta.x)).normalized()*w*.5
    h=V((0,d*.5,0))
    add([p+i*t+j*h for p in [a,b] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],
        [(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],c)

def detail(name,p=(0,0,0),smooth=False):
    """Bake short-range ambient occlusion into the colour stream once per asset."""
    from mathutils.bvhtree import BVHTree
    obj=finish(name,p)
    mesh=obj.data
    mesh.update()
    if smooth:
        mesh.set_sharp_from_angle(angle=radians(39))
        mesh.shade_smooth()
    tree=BVHTree.FromPolygons(verts,faces)
    rays=[V((cos(2.4*i)*sqrt(1-z*z),sin(2.4*i)*sqrt(1-z*z),z)) for i in range(20) for z in [(i+.5)/10-1]]
    data=mesh.color_attributes[0].data
    reach=.111 if smooth else .79
    for i,vert in enumerate(mesh.vertices):
        normal=vert.normal
        start=verts[i]+normal*reach*.009
        count=0
        for direction in rays:
            if normal.dot(direction)<.13: continue
            hit=tree.ray_cast(start,direction,reach)[3]
            if hit is not None: count+=1-hit/reach
        v=cols[i]
        ao=max(.17,1-count*.096)
        if v[0]>.94 and v[1]>.16: ao=1
        data[i].color=(*[k*ao for k in v[:3]],v[3])
    surface(1)
    return obj

wood=oak
def arch(x,y,z,r,c):
    for k in range(13):
        def p(l,R,b):
            a=(k+l)*pi/13
            return (x+R*cos(a),y+b,z+R*sin(a))
        v=[p(l,R,b) for b in [-.215,.1] for l,R in [(.015,r),(.985,r),(.985,r+.31),(.015,r+.31)]]
        add(v,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],pick(c))
def flag(x,y,z,h,w):
    # Ragged draped swallowtail with embroidered edging
    line((x-w*.66,y,z),(x+w*.66,y,z),.041,iron)
    for i in [-1,1]: ball(x+i*w*.66,y,z,.079,.079,.103,gold)
    for k in range(19):
        def point(i,t):
            q=i/19
            return (x+(q-.5)*w+.13*t*t,y-.094*cos(q*16)-.13*sin(t*pi),z-(h-abs(q-.5)*.82)*t)
        for j in range(6):
            v=[point(k,j/6),point(k+1,j/6),point(k+1,(j+1)/6),point(k,(j+1)/6)]
            if j==5: v[2]=(v[2][0],v[2][1],v[2][2]+u(-.14,.21))
            add(v,[(0,3,2,1)],'b07a3f' if k in [1,17] else pick(['831319','991a1c','70191d']))
    Y=y-.31
    for i in [-1,1]:
        line((x,Y,z-.33),(x+i*.24*w,Y,z-.82),.031,gold)
        line((x+i*.24*w,Y,z-.82),(x,Y,z-1.23),.031,gold)
    beam((x,Y,z-.55),(x,Y,z-1.73),.05,bone,.01)
def brazier(x,y,z,r,emit=True):
    pot(x,y,z,.16*r,.65*r,iron,.098*r)
    pot(x,y,z+.5*r,.11*r,.27*r,iron,.299*r)
    pot(x,y,z+.751*r,.31*r,.042*r,gold)
    for i in range(6):
        a=i*tau/6
        beam((x+.21*r*cos(a),y+.21*r*sin(a),z+.61*r),(x+.34*r*cos(a),y+.34*r*sin(a),z+1.034*r),.032,iron,.012)
    if emit: flame(x,y,z+.785*r,.59*r)
def ashlar(x,y,z,w,h,c):
    # Broken corners and a small chipped bevel on the exposed face.
    r=u(.028,.073)
    front=y-u(.038,.107)
    h*=.5; w*=.5
    outline=[(-w+r,-h),(w-r,-h),(w,-h+r),(w,h-r),(w-r,h),(-w+r,h),(-w,h-r),(-w,-h+r)]
    vs=[(x+i,y,z+j) for i,j in outline]+[(x+i*.948,front,z+j*.85) for i,j in outline]
    add(vs,[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)]+[tuple(range(8,16))],c,[.42]*8+[u(.63,1.08) for i in range(8)])

def vault_pts(x,y,z,w,h):
    # The two arcs meet at a pointed apex.
    return [(x+w*i,y,z+h*v) for i,v in [(-1,0),(-1,.64),(-.89,.762),(-.59,.875),(0,1),(.59,.875),(.89,.762),(1,.64),(1,0)]]

def lancet(x,y,z,w,h,lit=True):
    surface(MASON)
    for r,k,col in [(1.31,.00,'2c2625'),(1.19,.046,'988675'),(1.06,.068,'342822')]:
        panel(vault_pts(x,y-k,z,w*r,h+(r-1)*.43)[::-1],col)
    surface(1)
    for i in [-1,1]:
        col=pick(['ffb740','ff9d38','ffcc61']) if lit else '476074'
        panel(vault_pts(x+i*w*.47,y-.088,z+.055,w*.404,h*.847)[::-1],col)
        for j in range(4):
            a=.08+j*.152
            for s in [-1,1]:
                # Glazing bars are narrow strips, without hidden sides or end caps.
                mid=x+i*w*.47
                tip=mid+s*.38*w
                for px,pz,qx,qz in [(mid,a,tip,a+.076),(tip,a+.076,mid,a+.152)]:
                    panel([(px-.021,y-.109,z+pz*h),(px+.021,y-.109,z+pz*h),
                           (qx+.021,y-.109,z+qz*h),(qx-.021,y-.109,z+qz*h)],'3c2a21')
    # One continuous bevel along the visible side of the arched surround.
    rings=[vault_pts(x,y-.125-offset,z,w*1.1+k,h+.066+k)
           for k,offset in [(-.04,0),(0,.041),(.04,0)]]
    for a,b in zip(rings,rings[1:]):
        for j in range(len(a)-1):
            panel([a[j],b[j],b[j+1],a[j+1]],'a39074')
    cube(x,y-.129,z+.28*h,w*2,.056,.047,iron)
    cube(x,y-.129,z+.57*h,w*2,.056,.059,iron)
    beam((x,y-.134,z+.815*h),(x,y-.14,z+.815*h),.084,'ffcf74' if lit else steel,n=8)
    cube(x,y-.13,z,w*2.98,.38,.132,'958779')
    for i in [-1,1]: cube(x+i*w*.79,y-.099,z-.093,.136,.23,.24,'625a51')

def slates(width,length,rise,Y,Z,rows,num,palette):
    surface(MASON)
    for side in [-1,1]:
        def roof(t,y,lift=0):
            return (side*t*width,Y+y,Z-rise*t-.21*width*t*(1-t)+lift+.029*cos(y*2))
        def tile(points,c,shade=None):
            winding=-side
            panel(points[::winding],c,shade[::winding] if shade else None)
        for j in range(rows):
            a=j/rows
            b=(j+1)/rows
            tile([roof(a,-length/2,-.059),roof(a,length/2,-.059),roof(b,length/2,-.059),roof(b,-length/2,-.059)],'1d1c20')
            for k in range(num+(j%2)):
                l=max(-length*.5,(-.5+(k-(j%2)*.5)/num)*length)
                r=min(length*.5,l+length/num if k or not j%2 else l+length/num*.5)
                tip=b+u(.003,.017)
                shade=pick(palette)
                tile([roof(a,l),roof(a,r-.008),roof(b,r-.008,.039),roof(tip,r-.056,.047),
                       roof(tip,l+.045,.047),roof(b,l,.039)],shade,[.35,.41,.95,1.,1.,.87])
        for j in [-1,1]:
            frame([roof(k/6,j*(length/2+.015),-.049) for k in range(7)],min(.139,width*.084),oak,6)
            frame([roof(k/6,j*(length/2+.097),-.041) for k in range(7)],.033,'aa895c')
        frame([roof(1,-length/2,-.071),roof(1,length/2,-.071)],.101,wood)
    beam((0,Y-length/2-.11,Z),(0,Y+length/2+.11,Z),.115,'675948',n=7)

def door(style):
    surface(MASON)
    arch(0,-3.035,2.029,.949,stones)
    for i in [-1,1]:
        for k in range(6):
            ashlar(i*1.1,-3.144,k*.338+.17,.366,.326,pick(stones))
        for z in [.285,1.99]:
            cube(i*1.098,-3.135,z,.456,.331,.159,'a39279')
    cube(0,-3.208,3.112,.286,.28,.364,'bda786')
    surface(TIMBER)
    for k in range(12):
        x=(k-5.5)*.155
        h=1.979+sqrt(.94**2-x*x)
        cube(x,-3.081,h*.5,.148,.104,h,pick(woods))
    surface(IRON)
    for i in [-1,1]:
        cube(i*.046,-3.148,1.437,.056,.082,2.837,'312828')
        for z in [.46,1.78,2.317]:
            cube(i*.563,-3.171,z,.724,.056,.077,iron)
            for j in [-1,1]:
                frame([(i*.666,-3.212,z),(i*.495,-3.21,z+j*.106),(i*.33,-3.207,z+j*.117)],.024,iron)
            for j in range(3): ball(i*(.258+j*.268),-3.218,z,.038,.028,.038,gold)
        ball(i*.207,-3.193,1.247,.082,.065,.083,gold,2)
        frame([(i*.208+.089*cos(k*pi/5),-3.257,1.158+.106*sin(k*pi/5)) for k in range(11)],.021,gold)
    for j in range(3):
        for i in range(4):
            cube((i-1.5)*.683,-3.29-j*.237,.154-j*.046,.677,.561,.2-j*.054,pick(stones))
    if style==0:
        # Small slate-roofed porch on knee braces.
        for i in [-1,1]:
            cube(i*1.31,-3.64,3.28,.14,1.39,.148,wood)
            line((i*1.31,-3.12,2.51),(i*1.31,-4.087,3.31),.098,wood)
        slates(1.58,1.42,.92,-3.652,4.14,5,6,tiles)
        cube(0,-4.21,3.34,3.06,.149,.17,oak)
        panel([(-1.46,-4.19,3.39),(1.46,-4.19,3.39),(0,-4.19,4.11)],'514038')
        for i in [-1,1]: board((0,-4.31,3.39),(i*.78,-4.31,3.76),.086,.08,wood)
        line((0,-4.308,3.387),(0,-4.308,4.193),.076,wood)
    elif style==1:
        # Lancet arcade and paired spirelets.
        for i in [-1,1]:
            taper(i*1.26,-3.25,[(.06,.21,.18),(.51,.2,.18),(.62,.13,.12),(2.87,.134,.134),(3.02,.25,.22),(3.21,.17,.15),(4.29,.01,.01)],'837566',8)
            board((i*1.44,-3.22,2.97),(0,-3.22,4.33),.216,.177,'7a6a58')
            board((i*1.44,-3.332,2.97),(0,-3.332,4.33),.04,.058,bone)
        ball(0,-3.318,3.668,.169,.097,.174,gold,2)

def creeper(x,y,z,length):
    surface(CLOTH)
    for branch in range(5):
        a=x+u(-.31,.31)
        for k in range(int(length*u(5,11))):
            a+=u(-.103,.103)
            b=z-.113*k
            for side in [-1,1]:
                t=u(.067,.181)
                panel([(a,y,b),(a+.87*t*side,y-.031,b+.27*t),(a+1.21*t*side,y-.139,b-t),(a,y-.093,b-.76*t)],
                    pick(['596239','414d2f','78753a','5e5224','363923']),[.65,1.22,1.,.48])

def mansion(style):
    begin()
    # The same structural footprint supports an inn, sanctuary and guild house.
    plaster=['a18c71','76716c','948373'][style]
    palette=[tiles,['394754','48545b','36434a','424548','586069'],['734739','694138','6e5247','624433','844c38']][style]
    peak=[8.68,10.12,9.14][style]
    cube(0,0,1.44,6.9,5.78,2.84,'3a3532')
    cube(0,0,4.013,7.023,5.92,2.25,plaster)
    for face in range(4):
        theta=face*pi*.5
        half,depth=(3.444,2.888) if face%2==0 else (2.879,3.447)
        place(0,0,0,theta)
        surface(MASON)
        for j in range(9):
            pos=-half
            while pos<half-.01:
                end=pos+u(.48,1.01)
                if half-end<.29: end=half
                ashlar((pos+end)/2,-depth-.012,.167+j*.318,end-pos-.007,.312,pick(stones))
                pos=end
        surface(TIMBER)
        for k in [-2,-1,0,1,2]:
            X=half*k*.492
            cube(X,-depth-.121,4.054,.156,.203,2.251,oak)
            if abs(k)<2:
                cube(X,-depth-.21,2.896,.179,.53,.292,wood)
                board((X-.284,-depth-.16,2.448),(X,-depth-.17,2.883),.125,.174,wood)
            for off in [-1,1]:
                if abs(k+off)>2: continue
                board((X,-depth-.156,4.542),(X+off*.505,-depth-.156,5.06),.093,.14,wood)
        for z,h,col in [(2.88,.22,oak),(3.052,.09,'956940'),(3.14,.114,wood),(5.09,.236,wood)]:
            cube(0,-depth-.155,z,half*2+.469,.277,h,col)
        for side in [-1,1]:
            board((side*half*.5,-depth-.135,3.162),(side*half*.981,-depth-.135,5.14),.16,.16,oak)
            if face%2:
                lancet(side*half*.69,-depth-.134,.997,.392,1.451,side==1 or style==1)
                lancet(side*half*.246,-depth-.134,3.27,.389,1.661,style!=2)
            if not face:
                lancet(side*2.361,-3.012,.881,.416,1.694)
                for j in [-1,1]:
                    cube(side*2.361+j*.718,-3.089,1.501,.281,.113,1.284,wood)
                    for z in [1.055,1.933]: cube(side*2.361+j*.718,-3.168,z,.307,.048,.08,iron)
                if style==1: lancet(side*.77,-3.087,3.344,.401,1.622)
            if (face+side+style)%3==0:
                creeper(side*(half-.293),-depth-.297,2.838,2.21)
        if face%2==0:
            panel([(-3.6,-2.949,5.09),(3.6,-2.949,5.09),(0,-2.949,peak)],plaster)
            for i in [-1,1]:
                board((i*3.48,-3.025,5.08),(0,-3.025,peak),.15,.201,oak)
                board((i*2.193,-3.029,5.071),(i*.381,-3.029,peak-.832),.119,.185,wood)
            cube(0,-3,6.33,.153,.17,2.51,oak)
            if style==1 and not face:
                for r,y,c in [(.973,-3.16,iron),(.861,-3.239,'af956b'),(.754,-3.269,'402e27'),(.678,-3.285,'ffa135')]:
                    beam((0,y+.077,6.369),(0,y,6.369),r,c,n=28)
                for k in range(12):
                    a=tau*k/12
                    line((0,-3.33,6.369),(.74*cos(a),-3.33,6.369+.74*sin(a)),.037,iron)
                ball(0,-3.34,6.369,.238,.071,.238,gold)
            else:
                lancet(0,-3.13,5.367,.456,1.647,style!=2)
        if not face:
            door(style)
            if style!=1:
                # Projecting bay with individual glazed lights.
                cube(0,-3.29,4.206,2.656,.733,1.63,wood)
                for k in range(-1,2): lancet(.84*k,-3.722,3.604,.302,1.259,k!=1)
                for k in [-1,1]: cube(k*1.324,-3.52,4.202,.117,.776,1.736,oak)
                for j in range(5):
                    cube(0,-3.704,3.429+j*.064,2.943,.157,.057,pick(woods))
                creeper(-.83,-3.879,3.577,.82)
            brazier(1.37,-3.22,.79,.91,False)
            flag(-1.565,-3.543,4.798,2.276,.698)
    place(0,0)
    slates(4.114,7.256,peak-4.793,0,peak,21,19,palette)
    # Chimney with staggered stone courses and twin flues.
    for i in range(11):
        cube(2.27,.941,peak-2.42+i*.29,.92,.996,.282,pick(stones))
    for z in [.42,.767]:
        cube(2.27,.941,peak+z,1.119,1.15,.122,'756655')
    for k in [-1,1]:
        pot(2.27+k*.214,.941,peak+.791,.197,.438,'594138')
        pot(2.27+k*.214,.941,peak+1.151,.231,.122,iron)
    # Ridge finials and hooded dormers.
    for i in [-1,1]:
        taper(0,i*3.559,[(peak-.14,.142,.142),(peak+.31,.122,.122),(peak+.414,.179,.179),(peak+.995,.008,.008)],'69543e',8)
        place(i*2.86,-.94,0,i*pi/2)
        base=peak-(peak-4.793)*.784-.146
        cube(0,.338,base+.558,1.38,1.622,1.204,wood)
        panel([(-.746,-.502,base+1.11),(.746,-.502,base+1.11),(0,-.502,base+1.97)],plaster)
        lancet(0,-.552,base+.109,.338,1.225,style!=2)
        slates(.949,2.13,.998,.349,base+2.097,6,7,palette)
    place(0,0)
    return detail('Hall'+str(style))

def houses(sites):
    models=[mansion(style) for style in range(3)]
    for n,(x,y,a) in enumerate(sites):
        block(x,y,7,5.9,6,a)
        ob=models[n%3]
        if n>=3:
            ob=ob.copy()
            bpy.context.collection.objects.link(ob)
        ob.location=(x,y,0)
        ob.rotation_euler.z=a
        place(x,y,0,a)
        flame(1.37,-3.22,.79+.785*.91,.59*.91)
    # Reproduce the original scenery scatter, independent of decorative detail.
    random.seed(21)
    for _ in range(14000): random.getrandbits(32)

def tree(x,y,h):
    begin()
    place(x,y)
    block(x,y,.64,.64,h*.43)
    def twig(p,angle,s,width,it):
        v=V((cos(angle)*s,sin(angle)*s,u(.45,1.4)*s))
        if it==4: v=V((.21,.15,h*.36))
        end=p+v
        mid=p+v*.55+V((u(-.22,.22)*s,u(-.2,.2)*s,.075))
        beam(p,mid,width,'312922',width*.81,6)
        beam(mid,end,width*.81,'40352f',width*.57,6)
        if it:
            for j in [-1,1]:
                twig(end,angle+j*u(.42,1.53),s*u(.49,.8),width*.54,it-1)
            if it>=2: twig(mid,angle+2,s*.58,width*.51,it-1)
    twig(V((0,0,0)),u(0,6),h*.31,.408,4)
    for i in range(8):
        beam((0,0,.74),(cos(i*2.4)*.93,sin(i*2.4)*.93,0),.19,'37312b',.025)
    finish('Ash'+str(len(obs)))
def barrel(x,y):
    pot(x,y,0,.346,.54,pick(woods),.408)
    pot(x,y,.54,.408,.54,pick(woods),.34)
    for z in [.09,.32,.76,1.01]: pot(x,y,z,.367+min(z,1-z)*.132,.052,iron)
    for k in range(9):
        a=tau*k/9
        line((x+cos(a)*.34,y+sin(a)*.34,0),(x+cos(a)*.408,y+sin(a)*.408,.54),.012,iron)
def cart(x,y,a):
    begin()
    place(x,y,0,a)
    block(x,y,2.38,3.35,1.36,a)
    for k in range(7):
        cube((k-3)*.265,0,.81,.256,3.28,.159,pick(woods))
    for i in [-1,1]:
        for j in range(4):
            cube(i*.92,0,.98+j*.19,.094,3.26,.16,pick(woods))
            cube(0,1.56,.98+j*.19,1.91,.087,.178,pick(woods))
        for j in [-1,1]:
            cube(i*.99,1.36*j,1.13,.09,.099,1.06,wood)
            X=i*1.16; Y=.91*j
            for k in range(14):
                def p(l): return (X,Y+cos(l*tau/14)*.754,.77+sin(l*tau/14)*.754)
                line(p(k),p(k+1),.068,wood)
                line((X,Y,.77),p(k),.031,'906144')
            beam((X-.146,Y,.77),(X+.146,Y,.77),.14,iron)
        line((i*.81,-1.29,.774),(i*.81,-3.3,.13),.073,wood)
    barrel(.24,.48)
    finish('Wagon'+str(len(obs)))
def monument(x,y):
    begin()
    place(x,y,0,-.52)
    block(x,y,2.7,2.7,4.38,-.52)
    for i in range(4):
        cube(0,0,.127+.26*i,3-.35*i,3-.35*i,.24,pick(stones))
    cube(0,0,1.77,1.61,1.61,1.55,'504947')
    for j in [-1,1]:
        for k in [-1,1]:
            pot(.77*j,.77*k,1,.136,1.57,'a39781')
            pot(.77*j,.77*k,2.55,.182,.82,iron,.01)
    for z in [1.17,2.38,2.59]: cube(0,0,z,1.94,1.94,.16,'887c6b')
    pot(0,0,2.69,.54,1.29,'514e50',.34)
    ball(0,0,4,.53,.36,.54,'6e6661',2)
    ball(0,-.077,4.65,.32,.3,.424,'83786b',2)
    ball(0,-.276,4.62,.229,.186,.258,iron)
    for i in [-1,1]:
        beam((i*.4,0,4.09),(i*.03,-.55,3.93),.19,'8a7961',.14)
        for j in range(12):
            beam((i*.34,.12,3.44+j*.054),(i*(.63+.078*j),.25,3.41+j*.205),.135,pick(stones),.016)
    beam((0,-.57,4.38),(0,-.57,2.67),.056,'c7a97d',.012)
    line((-.336,-.57,3.78),(.336,-.57,3.78),.04,gold)
    flag(0,-1,2.52,1.31,.84)
    for i in [-1,1]: brazier(i*1.07,-1.02,.61,.91)
    finish('Shrine'+str(len(obs)))
# The market square, north gate and winding lanes
houses([(-10,10,.68),(10.7,11,-.77),(-18,.4,1.18),(19,1,-1.15),(-15,-16,2.21),(15,-16,-2.29),(17,-29,2.97),(19,-21,-2),(-20,21,.78),(21,22,-.5),(-5,23,.14)])
monument(6.64,1.77)
cart(-10,-2.4,-.78)
cart(12.6,5.41,.64)
for x,y,h in [(-13.1,4.34,7),(-3.77,10.82,6.7),(12.2,-4,7),(5.4,-12,6),(-6,-8.89,6.7),(3.7,17,9),(-15,-16,7),(17,15,9),(20,-9,7),(-19,-7,7)]:
    tree(x,y,h)
for i in range(10):
    for j in [-1,1]:
        tree((i*6-27)*(4 if j<0 and i in [4,5] else 1),j*27+u(-1,1),u(7,12))
begin()
for x,y in [(-3.67,1.87),(-8,-15),(11,-7),(-10,16),(6,18)]:
    block(x,y,1.62,1.62,.55)
    for k in range(18):
        a=k*tau/18
        ball(x+cos(a)*.86,y+sin(a)*.86,.115,.25,.22,u(.18,.29),pick(stones))
        ball(x+u(-.46,.46),y+u(-.46,.46),.12,.201,.149,.115,'ff5721')
    for k in range(7):
        beam((x+cos(k)*.67,y+sin(k)*.67,.12),(x-cos(k)*.32,y-sin(k)*.32,u(.38,.74)),.11,'261818',.089)
    flame(x,y,.29,1.46)
for x,y in [(-7,5),(-8.04,4.84),(7.43,6.94),(-16,6.72),(15,-2),(-7.21,-3.12),(6.19,-10),(-9.32,4.87)]:
    block(x,y,.78,.78,1)
    barrel(x,y)
for x,y,a in [(-6.35,2,.32),(9,-5,-1),(-14,-5,.41),(-3,-15,.58),(2.98,11.6,-.46)]:
    place(x,y,0,a)
    block(x,y,.41,.41,2.7)
    pot(0,0,0,.129,3.7,wood,.098)
    beam((0,0,3.7),(0,0,4.08),.12,iron,.006)
    line((0,0,2.1),(1,0,3.3),.049,wood)
    line((-.3,0,3.3),(1.55,0,3.3),.064,wood)
    flag(.92,0,3.25,2.25,.89)
    for i in range(4): pot(0,0,.18+i*.94,.134,.078,iron)
place(0,0)
for x,y,a in [(-6,-5.5,-.68),(-1,14,.77),(12,-9,.72),(17,6,-.7),(-17,12,.94),(3.65,-15,.62)]:
    place(x,y,0,a)
    block(x,y,4.39,.23,.89,a)
    for i in range(5):
        pot(i-2,0,0,.108,u(1,1.34),wood,.083)
    for z in [.37,.86]: cube(0,0,z,4.62,.149,.173,pick(woods))
place(0,0)
# outer curtain walls
for a in [0,pi/2,pi,-pi/2]:
    place(0,0,0,a)
    for j in range(9):
        for k in range(46):
            x=k*1.1-25+(j%2)*.4
            col=pick(stones)
            if a!=pi or abs(x)>4: cube(x,24,j*.41,.99,.8,.399,col)
    for k in range(41):
        x=k*1.25-25
        col=pick(stones)
        if a!=pi or abs(x)>4: cube(x,24,3.77,.77,.78,.89,col)
finish('Outskirts')
begin()
for k in range(4700):
    x=u(-24,24); y=u(-24,24)
    dist=min(abs(x+y),abs(x-y))*.707
    if dist<2.32 or hypot(x,y)<4.2:
        if k%5: continue
    if k%3==0:
        s=u(.031,.164)
        ball(x,y,.008,s,s*.76,s*.46,pick(stones+woods))
    elif dist>2.52 and hypot(x,y)>4.5:
        for j in range(8):
            a=u(0,tau); r=u(.03,.27); h=u(.063,.41)
            X=x+cos(a)*r; Y=y+sin(a)*r
            col=pick(['948452','766639','494d31','686348','626440'])
            if y<-5 and abs(x)<1.87: continue
            add([(X-.03,Y,.0),(X+.04,Y,0),(X+.136*cos(a),Y+.13*sin(a),h)],[(0,1,2)],col,[.17,.19,1])
finish('Heath')
# South road. Keep the centre of the battlefield clear, with silhouettes along its edges.
def burial_ground():
    random.seed(607)
    for x,y,h in [(-12,-33,8),(12,-36,8),(-9,-42,7),(10,-45,8),(-15,-41,9),(14,-29,7)]:
        tree(x,y,h)
    begin()
    for sign in [-1,1]:
        x=sign*4.23
        block(x,-24,1.89,2.04,5.1)
        for j in range(12):
            w=1.88 if j in [0,1,8,11] else 1.62
            cube(x,-24,.21+j*.412,w,w,.4,pick(stones))
        for i in [-1,1]:
            for j in [-1,1]:
                cube(x+i*.68,-24+j*.68,5.17,.49,.49,.56,stones[1])
                pot(x+i*.68,-24+j*.68,5.45,.161,.62,iron,.012)
        flag(x,-25.05,4.78,2.54,.92)
        brazier(x-sign*.93,-24.77,1.48,1.16)
        for k in range(12):
            X=sign*(6.1+k*.92)
            for j in range(4):
                cube(X,-46,.236+j*.472,.91,.634,.46,pick(stones))
        for k in range(24):
            y=-25-k*.888
            for j in range(3):
                cube(sign*13,y,.236+j*.472,.72,.863,.46,pick(stones))
        # Grave markers and broken shrines.
        for j in range(11):
            x=sign*u(7.5,11.9)
            y=-28-j*1.56
            place(x,y,0,u(-.37,.37))
            if j==5:
                brazier(0,0,0,1.6)
                for h in range(3): cube(0,0,.097+h*.192,1.49-h*.23,1.49-h*.23,.19,pick(stones))
            else:
                height=u(.6,1.62)
                cube(0,0,.125,.91,.59,.25,pick(stones))
                cube(0,0,height*.5,.644,.247,height,pick(stones))
                cube(0,-.136,height*.58,.421,.026,height*.64,'504942')
                for d in [-1,1]:
                    board((0,0,height+.294),(.327*d,0,height),.143,.33,stones[2])
                cube(0,-.161,height*.59,.048,.082,height*.42,bone)
                cube(0,-.161,height*.667,.289,.087,.048,bone)
                if j%3==2: pot(0,0,height+.28,.06,.36,iron,.004)
            block(x,y,.94,.65,1.24)
            place(0,0)
    for k in range(1160):
        x=u(-14,14); y=u(-47,-24)
        if abs(x+.99*sin(y*.56))<1.93 and k%7: continue
        if k%4==0:
            r=u(.043,.189)
            ball(x,y,.014,r,.84*r,r*.59,pick(stones+woods))
        else:
            for j in range(7):
                a=u(0,tau); X=x+.232*cos(a); Y=y+.232*sin(a)
                add([(X-.042,Y,0),(X+.042,Y,0),(X+.19*cos(a),Y+.14*sin(a),u(.085,.46))],
                    [(0,1,2)],pick(['8b7849','9b743b','676039','52603e','706644']),[.13,.21,1])
    finish('Necropolis')
town_rng=random.getstate()
burial_ground()
random.setstate(town_rng)
export('town')
for name,rows in [('walls',obs),('lights',fires)]:
    with open(art+name+'.json','w') as f: json.dump(rows,f)

# The pivots are shared with stride.gd. Armour is tailored around the moving links.
mail='28313e'; plate='748399'; silver='b1bcca'; gun='465368'
rim='e2b361'; bronze='9f6b37'; cloth='8e1421'; lining='411626'; leather='412b27'
black='171922'; ruby='ce1c29'

def stud(p,s=.011,c=rim):
    ball(*p,s,s,s,c)
def cord(path,r=.01,c=rim):
    frame(path,r,c,5)
def arc(z,w,d,y=0,n=16):
    return [(w*sin(a*tau/n),y-d*cos(a*tau/n),z) for a in range(n+1)]

def crest(to_point,scale,c):
    # Winged solar spear carried through breastplate, shield and mantle.
    def badge(points):
        panel([to_point(a*scale,b*scale) for a,b in points],c)
    badge([(0,.96),(-.109,.47),(-.055,-.53),(0,-1),(.055,-.53),(.109,.47)])
    for s in [-1,1]:
        for i in range(3):
            k=1-i*.184
            h=.49-i*.175
            badge([(s*.05,h-.3),(s*k,h+.16),(s*(k-.184),h-.17),(s*.05,h-.421)])

def harness():
    begin()
    surface(IRON)
    taper(0,0,[(.86,.19,.131),(1.08,.164,.105),(1.394,.223,.118),(1.513,.107,.096)],mail)
    # Articulated fauld and raised gothic breastplate.
    for j in range(4):
        z=.974+j*.061
        w=.198-.009*j
        taper(0,0,[(z,w,.144),(z+.016,w+.004,.148),(z+.097,w-.012,.131)],gun,20,.017)
        taper(0,0,[(z,w+.005,.152),(z+.009,w+.006,.153)],silver,20)
    taper(0,0,[(1.153,.173,.136),(1.219,.207,.172,-.012),(1.358,.251,.189,-.014),
                (1.423,.243,.165),(1.472,.192,.147),(1.506,.126,.127)],plate,24,.032)
    for i in [-1,1]:
        for j in range(3):
            x=i*(.179+.022*j)
            cord([(x,-.109,1.379-.069*j),(x*.68,-.174,1.318-.051*j),(0,-.183+.009*j,1.227-.021*j)],.009,gun)
    surface(GILT)
    cord(arc(1.156,.18,.151),.01)
    crest(lambda a,b:(a,-.218+.27*abs(a),1.35+b),.13,rim)
    stud((0,-.227,1.349),.032,bronze)
    stud((0,-.249,1.349),.022,ruby)
    for i in [-1,1]:
        cord([(0,-.165,1.18),(i*.143,-.138,1.238),(i*.208,-.122,1.336)],.009)
        stud((i*.207,-.119,1.345),.017)
    surface(CLOTH)
    taper(0,0,[(.792,.239,.178),(.845,.227,.161),(1.055,.168,.123)],lining,20,.045)
    taper(0,0,[(.976,.209,.157),(1.056,.207,.155)],leather,20)
    surface(GILT)
    cube(0,-.167,1.014,.138,.041,.085,bronze)
    cube(0,-.192,1.014,.101,.016,.064,black)
    stud((0,-.208,1.014),.029)
    for i in [-1,1]:
        for j in [1,2,3]:
            a=i*j*.397
            stud((.21*sin(a),-.16*cos(a),1.019),.014)
        for j in range(3):
            z=.796+j*.057
            x=i*(.183-.008*j)
            surface(IRON)
            taper(x,0,[(z,.094,.164),(z+.012,.093,.169),(z+.083,.077,.143)],gun,12)
            taper(x,0,[(z,.095,.166),(z+.01,.097,.17)],rim if not j else silver,12)
        surface(CLOTH)
        for j in range(4):
            p=(j*.032)*i
            panel([(p,-.174,.974),(p+.032*i,-.173,.974),(p+.051*i,-.207,.631+j*.024),
                   (p+.011*i,-.21,.607+j*.024)],rim if j==3 else cloth,[1,.66,.9,.57])
    # Wrapped scarf and gorget
    for j in range(3):
        surface(CLOTH)
        taper(0,0,[(1.416+j*.034,.181,.173),(1.464+j*.033,.223-j*.024,.189-j*.012),
                   (1.512+j*.025,.169,.152)],['641322',cloth,'ac2022'][j],20,.025)
    surface(IRON)
    # Sallet with a recessed eye slit and a fluted, perforated bevor.
    taper(0,0,[(1.548,.119,.127),(1.631,.142,.157),(1.729,.146,.155),(1.814,.123,.139),
                (1.872,.076,.089),(1.898,.029,.045)],gun,24)
    taper(0,0,[(1.701,.154,.179,-.014),(1.716,.155,.18,-.014),(1.783,.14,.16),
               (1.856,.102,.117),(1.9,.032,.042)],plate,24,.025)
    taper(0,0,[(1.626,.145,.183,-.015),(1.705,.153,.182,-.015)],black,20)
    taper(0,0,[(1.529,.109,.133,-.008),(1.59,.135,.181,-.036),
               (1.658,.148,.19,-.027),(1.667,.15,.191,-.025)],plate,16,.035)
    surface(GILT)
    for z,w,d in [(1.669,.151,.2),(1.71,.158,.188)]: cord(arc(z,w,d,-.019,20),.008)
    cord([(0,-.22,1.568),(0,-.229,1.656),(0,-.204,1.723),(0,-.16,1.793),
          (0,-.081,1.885),(0,.024,1.916),(0,.158,1.788)],.016)
    for i in [-1,1]:
        for j in range(3):
            x=(j*.028+.031)*i
            y=-.227+j*.015
            cord([(x,y,1.596),(x,y,1.643)],.007,black)
        stud((i*.152,-.021,1.704),.035,bronze)
        for j in range(3):
            p=(i*(.135+j*.009),-.05+j*.044,1.668)
            q=(i*(.155+j*.023),.069+.031*j,1.798+j*.044)
            beam(p,q,.031,rim,.002,5)
    # Curved horsehair crest, split into ribbons.
    surface(CLOTH)
    for j in range(9):
        x=(j-4)*.012
        path=[(x*.54,0,1.892),(x,-.039,1.992),(x,.081,2.045-abs(x)),
              (x*.9,.22,2.014-j*.009),(x*1.22,.31,1.895-j*.013),(x*.7,.375,1.759+u(-.061,.091))]
        for n,(a,b) in enumerate(zip(path,path[1:])):
            beam(a,b,.031 if n<3 else .024,pick([cloth,'b6262e','66111b']),.008 if n==4 else .03,5)
    detail('Chest',(0,0,1),True)

def legs(i,s):
    x=i*.119
    begin()
    surface(CLOTH)
    taper(x,0,[(.491,.078,.075),(.657,.107,.113),(.806,.114,.119),(.948,.11,.094)],mail)
    surface(IRON)
    taper(x,0,[(.606,.089,.095),(.676,.109,.121),(.798,.12,.128)],gun)
    for z,w in [(.639,.102),(.749,.121)]: taper(x,0,[(z,w,w+.007),(z+.024,w+.003,w+.013)],leather)
    taper(x,-.051,[(.462,.056,.081),(.543,.125,.128),(.582,.116,.117),(.646,.069,.102)],plate,12,.069)
    surface(GILT)
    for j in [-1,1]:
        cord([(x,-.178,.536),(x+j*.089,-.142,.577),(x+j*.113,-.084,.586)],.008)
    stud((x+i*.119,-.038,.547),.021)
    detail('Thigh'+s,(x,0,.944),True)
    begin()
    surface(IRON)
    taper(x,0,[(.094,.071,.072),(.163,.078,.082),(.345,.093,.122,.018),
               (.431,.104,.121),(.486,.097,.097),(.551,.081,.075)],gun,16,.018)
    for j in [-1,1]:
        panel([(x,-.141,.463),(x+j*.088,-.061,.446),(x+j*.061,-.063,.149),(x,-.112,.127)],plate)
        cord([(x+j*.087,-.068,.447),(x+j*.062,-.062,.164)],.007,bronze)
    cord([(x,-.139,.46),(x,-.115,.13)],.008,silver)
    for z,r in [(.152,.085),(.393,.112),(.458,.107)]:
        taper(x,0,[(z,r,r*1.22),(z+.018,r+.003,r*1.24)],bronze if z!=.393 else leather)
    detail('Shin'+s,(x,0,.539),True)
    begin()
    taper(x,0,[(.013,.093,.187,-.068),(.053,.099,.192,-.068),(.126,.089,.16,-.049),
               (.195,.073,.082)],leather,16)
    surface(IRON)
    for k in range(4):
        y=-.183+.044*k
        taper(x,y,[(.05,.092,.084),(.097+.016*k,.092,.081),(.134+.014*k,.066,.036)],plate if k==0 else gun,12)
        cord([(x-.081,y-.049,.089),(x,y-.05,.124+.014*k),(x+.081,y-.049,.089)],.007,bronze)
    detail('Boot'+s,(x,0,.117),True)

def sword():
    surface(IRON)
    # Diamond ground blade with silver edges, central fuller and a gilt ricasso.
    for side in [-1,1]:
        for j in [-1,1]:
            def edge(y,t):
                return (-.346+.029*j*(1-t),y,.785+side*t*.067)
            panel([edge(-.196,0),edge(-.196,.78),edge(-.976,.57),edge(-.997,0)],gun if side<0 else plate)
            panel([edge(-.196,.78),edge(-.196,1),edge(-.955,.74),edge(-.976,.57)],'dce9ef')
            panel([edge(-.997,0),edge(-.976,.57),edge(-.955,.74),(-.346,-1.217,.785)],silver)
        cord([(-.346+side*.031,-.207,.785),(-.346+side*.031,-.961,.785)],.006,mail)
    surface(GILT)
    for side in [-1,1]:
        path=[(-.346,-.18,.785),(-.346+side*.117,-.181,.785),(-.346+side*.193,-.247,.801)]
        cord(path,.022,rim)
        stud(path[-1],.029)
    beam((-.346,-.214,.785),(-.346,.237,.785),.032,leather)
    for k in range(8):
        y=-.151+k*.05
        beam((-.346,y,.785),(-.346,y+.013,.785),.037,bronze)
    stud((-.346,-.191,.785),.066)
    stud((-.346,-.203,.841),.031,ruby)
    stud((-.346,.261,.785),.062)

def shield():
    # Convex kite shield with a raised centre rib, two rims and inlaid heraldry.
    outline=[(0,.447),(.283,.361),(.318,.147),(.251,-.109),(.142,-.32),(0,-.5),
             (-.142,-.32),(-.251,-.109),(-.318,.147),(-.283,.361)]
    def point(a,b,h=0):
        return (.549-.92*a*a-.115*b*b+h,a,1.004+b)
    def layer(scale,h,c):
        pts=[point(x*scale,z*scale,h) for x,z in outline]
        for a,b in zip(pts,pts[1:]+pts[:1]): panel([point(0,0,h),a,b] if h<0 else [point(0,0,h),b,a],c)
        return pts
    surface(IRON)
    front=layer(1,0,gun)
    back=layer(1,-.056,leather)
    for k in range(10): panel([back[k-1],front[k-1],front[k],back[k]],bronze)
    layer(.89,.01,'1f2530')
    layer(.826,.021,'731424')
    surface(GILT)
    cord(front+[front[0]],.018,rim)
    inner=[point(x*.867,z*.867,.025) for x,z in outline]
    cord(inner+[inner[0]],.009,rim)
    for a,b in zip(front,front[1:]+front[:1]):
        stud((V(a)+V(b))*.5,.019)
    crest(lambda x,z:point(x,z,.056),.223,rim)
    for k in range(2):
        beam((.584,0,1.004),(.629+k*.014,0,1.004),.087-k*.038,bronze if not k else ruby,n=10)

def arms(i,s):
    begin()
    x=i*.282
    surface(IRON)
    beam((i*.245,0,1.414),(i*.296,0,1.106),.105,mail,.077,14)
    for j in range(3):
        z=1.171+j*.046
        taper(i*.289,0,[(z,.093,.092),(z+.034,.094,.098)],gun)
    # Overlapping lames under a broad swept shoulder shell.
    for j in range(3):
        z=1.246+j*.069
        w=.136+.011*j
        taper(x,0,[(z,w,.163),(z+.061,w-.012,.151),(z+.168,.098,.129)],plate if j==2 else gun,16,.053)
        taper(x,0,[(z-.006,w+.007,.176),(z+.013,w+.005,.174)],rim if j!=1 else silver)
    taper(x,0,[(1.403,.159,.176),(1.47,.174,.189),(1.558,.119,.144),(1.603,.053,.068)],plate,16,.036)
    surface(GILT)
    for j in [-1,1]:
        cord([(x+i*.161,0,1.451),(x+i*.078,j*.063,1.589),(x-i*.087,j*.084,1.561)],.014)
        for k in [-1,0,1]: stud((x+.07*k,j*.17,1.451),.016)
    beam((x+i*.024,0,1.551),(x+i*.145,.035,1.701),.051,bronze,.003)
    detail('Shoulder'+s,(i*.253,0,1.427),True)
    begin()
    surface(IRON)
    taper(i*.319,0,[(.804,.064,.069),(.873,.069,.071),(.994,.091,.098),(1.091,.098,.101),(1.173,.071,.08)],gun)
    for j in range(3):
        z=.866+.061*j
        w=.08+j*.008
        taper(i*.319,0,[(z,w,w+.007),(z+.073,w+.016,w+.027)],plate,12,.047)
        taper(i*.319,0,[(z,w+.008,w+.012),(z+.014,w+.009,w+.014)],rim)
    taper(i*.34,0,[(.702,.056,.059),(.745,.087,.086),(.817,.087,.093),(.851,.068,.075)],leather)
    for j in range(4):
        y=-.059+j*.037
        beam((i*.407,y,.804),(i*.407,y,.733),.026,steel,n=8)
    if i<0: sword()
    else: shield()
    detail('Glove'+s,(i*.297,0,1.104),True)

def mantle():
    begin()
    surface(CLOTH)
    def drape(f,t,lift=0):
        y=.168+t*.156+(.023+.022*t)*cos(f*pi*4.5+t)+.057*(1-f*f)
        z=1.508-.974*t+(abs(f)**3*.224+.031*sin(f*10))*t**3
        return (f*(.243+.108*t),y+lift,z)
    for j in range(15):
        for k in range(40):
            a=k/20-1; b=a+.05; t=j/15; h=(j+1)/15
            col=rim if k in [1,38] or j==13 else (lining if k in [0,39] or j==14 else cloth)
            panel([drape(a,t),drape(b,t),drape(b,h),drape(a,h)],col)
    surface(GILT)
    # Embroidery follows the valleys of the cloth.
    for j in range(18):
        t=.206+j*.029
        w=max(.019,.168-abs(t-.41)*.73)
        for s in [-1,1]:
            a=s*w/.305
            if j%4 and j<13:
                cord([drape(a,t,.01),drape(0,t+.075,.01)],.008,bronze)
        cord([drape(0,t,.008),drape(0,t+.032,.008)],.014,rim)
    detail('Mantle',(0,.15,1.515),True)

harness()
for side,name in [(-1,'L'),(1,'R')]:
    legs(side,name)
    arms(side,name)
mantle()

export('sentinel')
# Cinder hound. +Z in Godot is -Y in Blender.
def hound():
    hide='533334'; pelt='3d3033'; ash='89746b'; tusk='e7c592'
    begin()
    surface(CLOTH)
    ball(0,-.184,.768,.339,.564,.393,hide,2)
    ball(0,.259,.703,.27,.47,.274,pelt,2)
    ball(0,.524,.758,.287,.322,.32,hide,2)
    beam((0,-.27,.791),(0,-.68,1.008),.373,pelt,.245,10)
    for s in [-1,1]:
        for j in range(5):
            y=-.45+j*.163
            beam((s*.252,y,.906),(s*(.335-j*.018),y+.173,.647),.08,ash,.01,6)
        for j in range(3):
            beam((s*.164,-.53+j*.119,1.022),(s*.397,-.292+j*.119,1.324-.05*j),.126,hide,.01)
    for i in range(8):
        y=-.589+.151*i
        z=1.132-.232*(i/7)
        beam((0,y,z-.08),(0,y+.21,z+.35-.024*i),.119,'29222b',.003,6)
        for s in [-1,1]:
            beam((.081*s,y+.044,z+.026),(.166*s,y+.136,z-.056),.021,'ff622b',.003,5)
    frame([(0,.612,.792),(0,.91,.719),(0,1.223,.525),(0,1.47,.59)],.064,pelt)
    beam((0,1.12,.585),(0,1.604,.636),.129,hide,.017)
    detail('Spine',(0,0,.73),True)
    begin()
    surface(MASON)
    ball(0,-.782,.946,.294,.284,.287,pelt,2)
    ball(0,-.946,.99,.237,.248,.192,'cbb08c',2)
    ball(0,-1.103,.885,.157,.233,.117,ash,2)
    ball(0,-1.292,.929,.113,.066,.066,'261b21')
    ball(0,-1.078,.781,.131,.212,.082,'330f14')
    for s in [-1,1]:
        beam((s*.16,-.689,1.052),(s*.321,-.466,1.383),.124,hide,.009)
        beam((s*.148,-.828,1.107),(s*.34,-.746,1.324),.109,bone,.066)
        beam((s*.34,-.746,1.324),(s*.446,-.512,1.511),.07,tusk,.005)
        ball(s*.182,-1.055,.998,.108,.103,.089,'261d23',2)
        ball(s*.192,-1.107,1.012,.072,.059,.041,'ff7729',2)
        beam((s*.089,-1.121,1.046),(s*.313,-.938,1.178),.041,tusk,.069,7)
        for j in range(3):
            beam((s*.117,-1.22+j*.076,.862),(s*.13,-1.251+j*.088,.681+j*.03),.037,tusk,.004)
        for j in range(4):
            beam((s*.209,-.943+j*.075,.887),(s*.373,-.812+j*.071,.651),.083,ash,.004)
    detail('Skull',(0,-.593,.955),True)
    for i in [-1,1]:
        for front in [True,False]:
            begin()
            surface(CLOTH)
            x=i*.236; y=-.366 if front else .476
            ball(x,y,.636,.163,.209,.297,hide,2)
            dy=y+(.114 if front else .213)
            beam((x,y,.632),(x,dy,.355),.13,pelt,.092)
            beam((x,dy,.355),(x,y,.097),.089,ash,.065)
            ball(x,y-.063,.096,.12,.156,.1,pelt,2)
            for j in [-1,0,1]:
                beam((x+j*.064,y-.135,.101),(x+j*.064,y-.277,.038),.044,tusk,.008)
            detail(('Fore' if front else 'Hind')+('L' if i<0 else 'R'),(x,y,.764),True)
hound()
export('hound')
for name in ['town','sentinel','hound']: bpy.ops.import_scene.gltf(filepath=art+name+'.glb')
for ob in bpy.context.scene.objects:
    if ob.name.startswith(('Spine','Skull','Fore','Hind')): ob.location.y-=33
bpy.ops.mesh.primitive_plane_add(size=100)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D': area.spaces.active.shading.color_type='VERTEX'
bpy.ops.wm.save_as_mainfile(filepath=out+'/source/Ashfall.blend',compress=True)
