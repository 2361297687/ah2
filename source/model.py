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
    global verts,faces,cols,origin,rot,fabric
    fabric={}
    verts=[]; faces=[]; cols=[]; origin=V((0,0,0)); rot=Matrix.Identity(3)
def place(x,y,z=0,a=0):
    global origin,rot
    origin=V((x,y,z)); rot=Matrix.Rotation(a,3,'Z')
def finish(name,p=(0,0,0)):
    m=bpy.data.meshes.new(name)
    m.from_pydata([v-V(p) for v in verts],[],faces)
    att=m.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='POINT')
    att.data.foreach_set('color',[n for col in cols for n in col])
    if fabric:
        layer=m.uv_layers.new(name="Banner")
        layer.data.foreach_set("uv",[u for loop in m.loops for u in fabric.get(loop.vertex_index,(0,1))])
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
BARK=.92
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
def flag(x,y,z,h,w,free=False,wall_y=None):
    """Positive UV offset selects the cloth in a combined mesh. Top seam is pinned."""
    old=SURFACE
    surface(IRON)
    line((x-w*.66,y,z),(x+w*.66,y,z),.041,iron)
    surface(GILT)
    for side in [-1,1]:
        ball(x+side*w*.66,y,z,.079,.079,.103,gold)
        for d in [.36,.55]:
            a=x+side*d*w
            if wall_y is not None and d==.55:
                line((a,wall_y,z),(a,y,z),.041,iron)
            else:
                line((a-.022,y,z),(a+.022,y,z),.057,'a77b3c')
    beam((x-.05,y,z),(x+.05,y,z),.058,'b1813a')
    surface(CLOTH)
    def point(i,t):
        q=i/19
        # Continuous folds. The edge of the swallowtail never exceeds its nominal drop.
        rip=.05*(.5+.5*sin(9*i))*(t**7)
        pleat=.044*cos(15*q+1.8*t)*sin(t*pi*.5)
        return (x+(q-.5)*w,y-.014-pleat-.084*sin(t*pi),z-h*t*(1-.29*abs(q-.5)*2)+rip)
    for k in range(19):
        for j in range(6):
            pair=[(k,j/6),(k+1,j/6),(k+1,(j+1)/6),(k,(j+1)/6)]
            # Keep the existing random sequence and give the hem a worn colour.
            wear=u(.84,1.06) if j==5 else 1.
            color='ad772e' if k in [1,17] else pick(['791420','861424','700f19'])
            start=len(verts)
            add([point(i,t) for i,t in pair],[(0,3,2,1)],color,[1,1,wear,wear])
            for n,(i,t) in enumerate(pair):
                fabric[start+n]=((4 if free else 2)+i/19,1-t)
    surface(old)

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
            flag(-1.565,-4.52 if style==0 else -3.92,4.798,2.276,.698,wall_y=-3.04)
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

def blockwork(x,y,z,w,d,h,c,cut=.055,bevel=.029):
    """Weathered eight-sided block with a bright upper arris and recessed base."""
    r=min(cut,.29*min(w,d))
    b=min(bevel,h*.22,r*.82)
    v=[]; f=[]
    for j,(level,gap) in enumerate([(-h/2,b),(-h/2+b,0),(h/2-b,0),(h/2,b)]):
        W=w/2-gap; D=d/2-gap
        outline=[(-W+r,-D),(W-r,-D),(W,-D+r),(W,D-r),(W-r,D),(-W+r,D),(-W,D-r),(-W,-D+r)]
        v.extend([(x+a,y+dy,z+level) for a,dy in outline])
        if j:
            for i in range(8):
                k=(j-1)*8+i; n=(j-1)*8+(i+1)%8
                f.append((k,n,n+8,k+8))
    f.append(tuple(range(24,32)))
    add(v,f,c,[f for f in [.47,.71,.94,1.17] for _ in range(8)])

def tree(x,y,h):
    begin()
    place(x,y)
    block(x,y,.64,.64,h*.43)
    rng=random.Random(int((x+51)*3511+(y+49)*241))
    bark=['40352f','51443b','69574b','463b36','594a42']
    leaf=['96502b','a66934','c67b3b','753a26','52311f','793923','8c5129']
    surface(BARK)
    def limb(points,radii,n,roots=False):
        """Joined rings along a swept centreline. Vary the ribs along the trunk."""
        axis=(points[-1]-points[0]).normalized()
        a=axis.orthogonal().normalized()
        b=axis.cross(a)
        v=[]; f=[]; shade=[]
        profile=[rng.uniform(.87,1.11)*(.81 if i%3==0 and n>=9 else 1.) for i in range(n)]
        for k,p in enumerate(points):
            for i in range(n):
                angle=tau*i/n+.125*k
                v.append(p+radii[k]*profile[i]*(cos(angle)*a+sin(angle)*b))
                shade.append((.43 if n>=8 and i%3==0 else 1.)*(.47 if roots else .77 if k==0 else 1.))
                if k:
                    r=(k-1)*n+i
                    q=(k-1)*n+(i+1)%n
                    f.append((r,q,q+n,r+n))
        if radii[-1]>.029: f.append(tuple(range(len(v)-n,len(v))))
        add(v,f,rng.choice(bark),shade)
    def leaves(p):
        surface(CLOTH)
        # Small russet sprays near the outer twigs, with open spaces between them.
        for i in range(rng.randint(6,12)):
            a=rng.random()*tau
            off=V((cos(a),sin(a),rng.uniform(-.9,.4)))
            w=V((-sin(a),cos(a),.2))*rng.uniform(.037,.076)
            root=p+off*rng.uniform(0,.129)
            end=root+off*rng.uniform(.145,.287)
            middle=root.lerp(end,.52)
            add([root,middle+w,end,middle-w,middle+V((0,0,.047))],
                [(0,3,4),(4,3,2),(2,1,4),(0,4,1)],rng.choice(leaf),[.44,.79,1.15,.68,1.16])
        surface(BARK)
    def twig(p,angle,s,width,it):
        v=V((cos(angle)*s,sin(angle)*s,u(.45,1.4)*s))
        if it==4: v=V((.21,.15,h*.36))
        end=p+v
        mid=p+v*.55+V((u(-.22,.22)*s,u(-.2,.2)*s,.075))
        if it==4:
            limb([p,mid*.29,mid*.67,mid,mid.lerp(end,.65),end],
                 [.615,.446,.372,.326,.277,.234],18)
        elif it>=2:
            bend=p.lerp(mid,.52)+V((.054*sin(angle),-.081*cos(angle),-.067))
            limb([p,bend,mid,end],[width*1.22,width,.82*width,width*.58],9 if it==3 else 6)
        else:
            limb([p,mid,end],[width,.59*width,.34*width if it else .003],4 if it else 3)
            if it==0 and rng.random()<.31: leaves(end)
        if it:
            for j in [-1,1]:
                twig(end,angle+j*u(.42,1.53),s*u(.49,.8),width*.54,it-1)
            if it>=2: twig(mid,angle+2,s*.58,width*.51,it-1)
    twig(V((0,0,0)),u(0,6),h*.31,.408,4)
    for i in range(9):
        a=tau*i/9
        r=V((cos(a),sin(a),0))
        limb([r*.18+V((0,0,rng.uniform(.55,1.11))),r*.39+V((0,0,.27)),
              r*.66+V((0,0,.083)),r*rng.uniform(.95,1.38)+V((.13,-.07,-.064))],
             [.15,.183,.109,.014],7,True)
    surface(TIMBER)
    # Old branch scars and bracket fungi.
    for k in range(3):
        a=rng.uniform(3.94,5.61)
        q=V((cos(a),sin(a),.57))
        start=V((.076,.041,.56+.44*k))+q*.213
        end=start+q*rng.uniform(.17,.27)
        beam(start,end,.107,'382d26',.075,8)
        beam(end,end+q*.011,.058,'977356',.051,8)
    for j in range(5):
        a=4.1+.45*cos(6.8*j)
        ball(.05+.325*cos(a),.032+.324*sin(a),.45+.102*j,.133,.096,.043,'875d3c')
    surface(1.)
    trunk=finish('Ash'+str(len(obs)))
    trunk.data.shade_smooth()

def barrel(x,y,z=0):
    # Individual oak staves follow a convex profile between the two chimes.
    wood_a,wood_b=pick(woods),pick(woods)
    rng=random.Random(int(510*x+439*y))
    offset=rng.random()*tau
    def point(a,r,h):
        return (x+r*cos(a+offset),y+r*sin(a+offset),z+h)
    def radius(t): return .337+.071*sin(pi*t/1.08)
    surface(TIMBER)
    pot(x,y,z,.33,1.041,'2c1e17',n=16)
    for k in range(16):
        a=k*tau/16+.007; b=a+tau/16-.014
        tip=1.092+rng.uniform(-.006,.011)
        vs=[]; faces_b=[]
        for j,t in enumerate([.008,.235,.51,.77,1.045,tip]):
            r=radius(t)
            if j==5: r-=.012
            vs.extend([point(a,r-.008,t),point((a+b)*.5,r+.001,t),point(b,r-.008,t)])
            if j:
                for i in range(3*j-3,3*j-1):
                    faces_b.append((i,i+1,i+4,i+3))
        add(vs,faces_b,rng.choice([wood_a,wood_b,'8b5630','906344','734d31','a1724b']),
            [v*q for v in [.44,.83,1.07,.93,.83,1.27] for q in [.66,1.,.82]])
        panel([vs[-3],vs[-1],point(b,.298,tip),point(a,.298,tip)],'a97b4d')
    # Recessed lid, seams and a wooden stopper.
    for j in range(7):
        a=-.304+j*.087
        b=a+.082
        l=sqrt(.313**2-a*a); r=sqrt(.313**2-b*b)
        panel([(x+a,y-l,z+1.052),(x+b,y-r,z+1.052),(x+b,y+r,z+1.052),(x+a,y+l,z+1.052)],
              rng.choice(['976640','795033','815836','90603b']))
    pot(x+.153,y-.114,z+1.05,.055,.024,'543524',n=9)
    surface(IRON)
    for h in [.048,.286,.79,1.012]:
        # Open bands, leaving the lid and the surrounding wood visible.
        for k in range(16):
            a=tau*k/16; b=tau*(k+1)/16
            path=[(h-.034,.004),(h-.022,.014),(h+.025,.014),(h+.034,.004)]
            for j in range(3):
                lo,hi=path[j:j+2]
                panel([point(angle,radius(t)+d,t) for angle,(t,d) in [(a,lo),(b,lo),(b,hi),(a,hi)]],
                      ['332c25','49413a','938070'][j])
            if k%2==0:
                ball(*point(a,radius(h)+.014,h),.019,.019,.019,'ae8553')
    surface(1.)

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
    barrel(.24,.48,.892)
    finish('Wagon'+str(len(obs)))
def monument(x,y):
    begin()
    place(x,y,0,-.52)
    block(x,y,2.7,2.7,4.38,-.52)
    rock='81796e'; chalk='b2a591'; white='c8bca4'; slate='47464b'; bronze='956436'
    surface(MASON)
    for i in range(4):
        span=3-.35*i
        blockwork(0,0,.127+.26*i,span,span,.252,pick(stones),.21,.033)
        blockwork(0,0,.195+.26*i,span+.031,span+.031,.065,rock,.209,.016)
    blockwork(0,0,1.77,1.593,1.593,1.55,slate,.152)
    for z,w,t,c in [(1.105,1.956,.163,rock),(1.23,1.811,.084,bronze),
                    (2.304,1.772,.083,bronze),(2.405,1.858,.126,rock),
                    (2.513,2.028,.092,chalk),(2.611,1.94,.104,'726b61')]:
        blockwork(0,0,z,w,w,t,c,.142,.023)
    for a in range(4):
        place(x,y,0,-.52+a*pi/2)
        for j in range(3):
            X=(j-1)*.361
            panel(vault_pts(X,-.812,1.274,.167,.968)[::-1],rock)
            panel(vault_pts(X,-.828,1.314,.14,.889)[::-1],'302d30')
            frame(vault_pts(X,-.853,1.293,.161,.946),.021,chalk,5)
            board((X,-.854,1.452),(X,-.854,2.067),.043,.038,bronze)
            ball(X,-.872,1.905,.075,.045,.102,bronze)
        taper(.732,-.732,[(1.202,.161,.161),(1.349,.161,.161),(1.432,.096,.096),
                         (2.113,.096,.096),(2.264,.169,.169),(2.399,.169,.169)],chalk,12,.1)
        taper(.732,-.732,[(2.652,.147,.147),(2.741,.151,.151),(2.852,.099,.099),
                         (2.937,.123,.123),(3.277,.006,.006)],slate,8)
        for t in [1.419,2.123,2.879]:
            pot(.732,-.732,t,.129,.054,bronze,n=8)
    place(x,y,0,-.52)
    # Robed guardian. Folded fabric fans out over a circular carved plinth.
    for z,r,h,c in [(2.665,.742,.072,slate),(2.737,.677,.057,chalk),(2.795,.59,.034,bronze)]:
        pot(0,0,z,r,h,c,n=24)
    taper(0,0,[(2.82,.47,.329),(2.895,.458,.34),(3.216,.359,.31),
               (3.562,.302,.239),(3.729,.291,.241)],rock,32,.102)
    for k in range(14):
        a=tau*k/14
        frame([(sin(a+.14)*.304,-cos(a+.14)*.247,3.648),
               (sin(a+.042)*.389,-cos(a+.042)*.329,3.199),
               (sin(a)*.496,-cos(a)*.369,2.89)],.021,chalk,5)
    taper(0,0,[(3.532,.304,.275),(3.712,.322,.275),(3.992,.454,.351),
               (4.135,.413,.298),(4.272,.20,.217)],chalk,18,.061)
    for z in [3.656,3.75,3.844]:
        taper(0,0,[(z,.341+(z-3.65)*.39,.314),(z+.046,.339+(z-3.65)*.39,.312)],rock,16)
    # Broad stone feathers with ridged vanes and recessed channels.
    def feather(start,end,r,c):
        A=V(start); B=V(end)
        D=B-A
        N=V((D.z,0,-D.x)).normalized()
        levels=[(0,.21),(.26,.89),(.58,1),(.818,.676),(1,.015)]
        vs=[]; fs=[]
        for j,(t,w) in enumerate(levels):
            P=A.lerp(B,t)+N*(.063*sin(pi*t))
            vs.extend([P-N*w*r,P+V((0,-.099*w,0)),P+N*w*r,P+V((0,.025,0))])
            if j:
                for k in range(4):
                    i=(j-1)*4+k; n=(j-1)*4+(k+1)%4
                    fs.append((i,n,n+4,i+4))
        add(vs,fs,c,[q*f for f in [.4,.78,.91,1.08,1.29] for q in [.59,1.14,.82,.46]])
    for i in [-1,1]:
        for j in range(12):
            f=j/11
            feather((i*(.221+.48*f),.27,3.793+.572*f),
                    (i*(.738+1.13*sin(f*2.239)),.199+.313*f,3.06+2.597*f),
                    .118+.047*sin(f*pi),pick(stones))
        for j in range(12):
            f=j/11
            feather((i*(.28+.202*f),.176,3.837+.363*f),
                    (i*(.612+ .801*sin(f*2.166)),.037+.17*f,3.422+1.745*f),
                    .129,[rock,chalk,'a79a85'][j%3])
        for j in range(7):
            feather((i*.29,.071,4.),(i*(.59+.387*sin(j*.45)),.021,3.592+.181*j),.121,white)
        # Cuirass, segmented pauldrons, elbows and gauntlets.
        for j in range(3):
            z=3.94+.079*j
            taper(i*.411,0,[(z,.216,.211),(z+.094,.187,.201),(z+.194,.093,.093)],
                  chalk if j!=1 else rock,12,.087)
        elbow=(i*.469,-.173,3.791)
        beam((i*.423,-.036,4.135),elbow,.163,rock,.111,10)
        beam(elbow,(i*.132,-.49,3.955),.132,chalk,.106,12)
        for f in [.32,.63,.92]:
            p=V(elbow).lerp(V((i*.132,-.49,3.955)),f)
            beam(p,p+V((-.027*i,-.029,.011)),.134,rock,.129,10)
        ball(i*.074,-.512,3.963,.123,.115,.105,white,2)
        for f in range(3):
            beam((i*(.037+f*.043),-.615,3.988),(i*(.037+f*.043),-.618,3.922),.021,chalk)
    # Cowl, inset mask and fluted radiating nimbus.
    taper(0,0,[(4.138,.331,.313),(4.324,.294,.298),(4.559,.233,.235,-.051),
              (4.709,.149,.162,-.021),(4.818,.009,.014,.036)],rock,18,.025)
    ball(0,-.261,4.453,.187,.117,.233,'302c2a',2)
    for i in [-1,1]:
        frame([(0,-.321,4.71),(i*.152,-.318,4.568),(i*.209,-.319,4.336),
               (i*.301,-.249,4.195)],.044,white,7)
        panel([(0,-.398,4.512),(i*.123,-.361,4.559),(i*.098,-.353,4.344),
               (0,-.405,4.251)],chalk)
        line((i*.013,-.416,4.46),(i*.112,-.38,4.504),.015,'3d3731')
    surface(GILT)
    for r in [.426,.493]:
        frame([(r*cos(k*tau/32),.257,4.492+r*sin(k*tau/32)) for k in range(33)],.026,bronze,6)
    for j in range(17):
        a=pi*j/16
        r=.6 if j%2 else .75
        beam((.475*cos(a),.257,4.492+.475*sin(a)),(r*cos(a),.257,4.492+r*sin(a)),.038,'c99444',.001,6)
    # A downward-pointing blade, guarded by a gold crosspiece.
    surface(IRON)
    for i in [-1,1]:
        panel([(0,-.637,2.842),(i*.098,-.562,3.71),(i*.07,-.561,3.843),(0,-.641,3.861)],white)
    surface(GILT)
    frame([(-.413,-.542,3.731),(-.298,-.55,3.847),(0,-.55,3.812),
           (.298,-.55,3.847),(.413,-.542,3.731)],.042,'c59958',7)
    pot(0,-.553,3.831,.042,.41,bronze)
    ball(0,-.55,4.227,.081,.081,.106,gold,2)
    ball(0,-.617,3.813,.087,.052,.119,'a32416',2)
    # Cantilever the pinned seam clear of the 1.014 m cornice.
    for i in [-1,1]:
        beam((i*.521,-.84,2.524),(i*.521,-1.228,2.524),.046,bronze)
    flag(0,-1.224,2.524,1.172,.901)
    surface(1.)
    for i in [-1,1]: brazier(i*1.07,-1.02,.61,.91)
    detail('Shrine'+str(len(obs)),smooth=True)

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
    flag(.92,0,3.25,2.25,.89,True)
    for i in range(4): pot(0,0,.18+i*.94,.134,.078,iron)
place(0,0)
for x,y,a in [(-6,-5.5,-.68),(-1,14,.77),(12,-9,.72),(17,6,-.7),(-17,12,.94),(3.65,-15,.62)]:
    place(x,y,0,a)
    block(x,y,4.39,.23,.89,a)
    for i in range(5):
        pot(i-2,0,0,.108,u(1,1.34),wood,.083)
    for z in [.37,.86]: cube(0,0,z,4.62,.149,.173,pick(woods))
place(0,0)
finish('Courtyard')
# Separate ramparts so a distant wall is culled before its masonry is submitted.
def rampart(a,index):
    if a not in [0,pi]:
        # Reuse the intact north wall, including its stonework and buttresses.
        shared=bpy.data.objects['Rampart0'].copy()
        shared.name='Rampart'+str(index)
        shared.rotation_euler.z=a
        bpy.context.collection.objects.link(shared)
        for _ in range(9*46+41): pick(stones)
        return
    begin()
    place(0,0,0,a)
    surface(MASON)
    rng=random.Random(904+index)
    for j in range(9):
        for k in range(46):
            x=k*1.1-25+(j%2)*.531
            col=pick(stones)
            if a==pi and abs(x)<4: continue
            blockwork(x,24,j*.41,1.089,rng.uniform(.944,1.069),.402,col,rng.uniform(.048,.116),.034)
    # Recessed mortar, scarp and dressed coping, with a real break at the gate.
    for sign in [-1,1]:
        end=3.75 if a==pi else 0.
        width=25.-end
        x=sign*(25.-width/2)
        cube(x,24,1.58,width,.825,3.39,'312f32')
        for z,d,h,c in [(.135,1.31,.25,'565054'),(.413,1.193,.155,rock_color),
                        (2.976,1.163,.11,rock_color),(3.442,1.267,.162,'454249'),
                        (3.534,1.334,.107,'888076')]:
            blockwork(x,24,z,width,d,h,c)
    for k in range(41):
        x=k*1.25-25
        col=pick(stones)
        if a==pi and abs(x)<4: continue
        blockwork(x,24,3.821,.722,.96,.543,col)
        blockwork(x,24,4.165,.807,1.071,.172,rock_color,.081,.043)
        for s in [-1,1]:
            blockwork(x,24+s*.532,3.215,.267,.272,.344,'5e5854')
    for x in [-23,-17,-11,-6,0,6,11,17,23]:
        if a==pi and x==0: continue
        for k in range(8):
            blockwork(x,24,.19+k*.437,1.18 if k<2 else .974,1.871 if k<2 else 1.578,.428,
                      rng.choice(['595655','655f5b','736f6b']),.119)
        for z,d,w,h,c in [(.118,2.06,1.361,.26,rock_color),(.914,1.869,1.199,.146,'7e756d'),
                         (2.931,1.744,1.065,.133,rock_color),(3.48,1.913,1.257,.319,rock_color),
                         (3.814,1.69,1.174,.371,'544d49'),(4.132,1.843,1.36,.252,'877e75')]:
            blockwork(x,24,z,w,d,h,c,.117)
        for s in [-1,1]:
            panel(vault_pts(x,24+s*.801,1.59,.182,1.124)[::s],rock_color)
            panel(vault_pts(x,24+s*.807,1.65,.091,.989)[::s],'241f20')
            blockwork(x,24+s*.87,1.502,.594,.262,.152,'726861')
    # A few trailing vines over the caps. Keep world scatter independent of this dressing.
    state=random.getstate()
    random.seed(864+index)
    for k in [-22,-15,-9,-5,7,14,20]:
        for s in [-1,1]:
            creeper(k,24+.71*s,3.662,u(.93,2.33))
    random.setstate(state)
    surface(1.)
    finish('Rampart'+str(index))
rock_color='81786f'
for index,a in enumerate([0,pi/2,pi,-pi/2]): rampart(a,index)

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
        surface(MASON)
        for j in range(12):
            w=1.88 if j in [0,1,8,11] else 1.62
            col=pick(stones)
            blockwork(x,-24,.21+j*.412,w,w,.408,col,.132,.048)
            if j>1 and j<11:
                for i in [-1,1]:
                    for k in [-1,1]:
                        blockwork(x+i*.787,-24+k*.787,.21+j*.412,.357,.357,.406,
                                  '918575' if j%2 else '827870')
        for h,w,c in [(.12,2.031,'554e49'),(.84,1.948,rock_color),(2.142,1.924,'897a68'),
                      (3.731,1.96,rock_color),(4.592,1.967,'5e5347'),(4.96,2.111,rock_color)]:
            blockwork(x,-24,h,w,w,.143,c,.108)
        for i in [-1,1]:
            panel(vault_pts(x,-24+i*.845,1.051,.309,.994)[::i],'25232a')
            for j in [-1,0,1]: pot(x+j*.106,-24+i*.853,1.04,.026,.813,iron)
            blockwork(x,-24+i*.857,1.009,.789,.303,.139,'a99a7d')
            for j in [-1,1]:
                blockwork(x+i*.708,-24+j*.708,5.28,.524,.524,.565,stones[1])
                blockwork(x+i*.708,-24+j*.708,5.564,.616,.616,.123,rock_color)
                taper(x+i*.708,-24+j*.708,[(5.628,.18,.18),(5.863,.118,.118),
                    (5.936,.158,.158),(6.344,.001,.001)],iron,8)
            beam((x+i*.528,-24.8,4.78),(x+i*.528,-25.263,4.78),.048,'a8895a')
        flag(x,-25.246,4.78,2.48,.92)
        surface(1.)

        brazier(x-sign*.93,-24.77,1.48,1.16)
        for k in range(12):
            X=sign*(6.1+k*.92)
            for j in range(4):
                blockwork(X,-46,.236+j*.472,.91,.634,.46,pick(stones))
        for k in range(24):
            y=-25-k*.888
            for j in range(3):
                blockwork(sign*13,y,.236+j*.472,.72,.863,.46,pick(stones))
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
# Bare-knuckle fighter and cinder hound. Forward in Blender is -Y.
def sweep(centres,widths,heights,c,n=10):
    """Parallel-transported elliptical rings for tapered horns, tails and limbs."""
    pts=list(map(V,centres))
    axis=(pts[-1]-pts[0]).normalized()
    side=V((1,0,0)) if abs(axis.x)<.87 else V((0,1,0))
    vs=[]; fs=[]
    for j,p in enumerate(pts):
        direction=(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)]).normalized()
        side=(side-direction*side.dot(direction)).normalized()
        up=direction.cross(side)
        for i in range(n):
            a=tau*i/n
            vs.append(p+side*(widths[j]*cos(a))+up*(heights[j]*sin(a)))
            if j:
                k=(j-1)*n+i; q=(j-1)*n+(i+1)%n
                fs.append((k,q,q+n,k+n))
    fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
    add(vs,fs,c)

def lock(points,r,c):
    sweep(points,[r,r*.77,.002],[r*.68,r*.46,.002],c,6)

def pugilist():
    """Front/back sheet: 926px tall, 461px wide, chin 431px below crown.
    Work in a two-unit rest pose. Only the rig root is scaled in the game.
    """
    skin='f5cfb0'; trunks='41254e'; edge='b876c7'; cord='efdbf1'
    begin()
    surface(CLOTH)
    profile=[(1.067,.039,.078,-.156),(1.081,.121,.155,-.132),
             (1.107,.218,.239,-.09),(1.146,.29,.286,-.076),
             (1.195,.344,.327,-.058),(1.246,.38,.36,-.044),
             (1.32,.413,.379,-.031),(1.406,.424,.392,-.018),
             (1.538,.432,.397,0),(1.691,.401,.366,0),
             (1.812,.316,.305,0),(1.907,.122,.15,0)]
    taper(0,0,profile,skin,72)
    for s in [-1,1]:
        ball(.384*s,-.054,1.268,.043,.042,.075,skin,3)
        ball(.398*s,-.084,1.264,.021,.016,.041,'df9779',2)

    def face(x,z,offset):
        for a,b in zip(profile,profile[1:]):
            if z<=b[0]:
                w,d,y=[l+(r-l)*(z-a[0])/(b[0]-a[0]) for l,r in zip(a[1:],b[1:])]
                return (x,y-d*sqrt(max(0,1-(x/w)**2))-offset,z)

    # Curved strips, in face space, with separate upper and lower contours.
    def paint(x1,x2,bounds,tint,depth,n=16,rows=2,shading=None):
        vs=[]; fs=[]; sh=[]
        for i in range(n+1):
            u=.5-.5*cos(pi*i/n)
            x=x1+u*(x2-x1)
            lo,hi=bounds(u)
            for j in range(rows+1):
                t=j/rows
                vs.append(face(x,lo+(hi-lo)*t,depth))
                sh.append(shading(u,t) if shading else 1.)
                if i and j:
                    k=len(vs)-1
                    q=(k-rows-2,k-1,k,k-rows-1)
                    fs.append(q if x2>x1 else q[::-1])
        add(vs,fs,tint,sh)

    def oval(x,z,w,h,tint,depth,shading=None):
        def edges(t):
            r=h*sqrt(max(.0001,1-(t*2-1)**2))
            return z-r,z+r
        paint(x-w,x+w,edges,tint,depth,16,5,shading)

    # Almond eyes, heavy upper lids, amber iris gradient and two catchlights.
    def lid(u):
        return 1.294+.048*u+.025*sin(pi*u)
    def eye(u):
        return lid(u)-.143*max(.0001,sin(pi*u))**.45,lid(u)
    for s in [-1,1]:
        paint(s*.071,s*.284,eye,'fffafa',.004,24,7,lambda u,v:1.-.34*v**4)
        oval(.174*s,1.28,.079,.079,'301b21',.007)
        oval(.174*s,1.28,.071,.075,'b45c3a',.009,lambda u,t:.045+.96*(1-t)**2)
        oval(.172*s,1.289,.043,.054,'211013',.011)
        oval(.174*s-.033,1.303,.014,.015,'ffffff',.014)
        oval(.174*s+.033,1.232,.006,.008,'ffe0c4',.014)
        paint(s*.071,s*.294,lambda u:(lid(u)-.004-.01*sin(pi*u),
              lid(u)+.029*sin(pi*u)**.55),'23181d',.017)
        paint(s*.082,s*.252,lambda u:(1.363+.04*u,1.367+.035*u+.025*sin(pi*u)**.57),'362529',.007)
    paint(-.172,-.148,lambda u:(1.118+.084*u,1.207-.002*u),'bd735d',.005)
    paint(-.026,.026,lambda u:(1.118+.006*sin(pi*u),1.119+.011*sin(pi*u)),'744239',.005)
    ball(0,-.38,1.18,.011,.008,.006,skin,2)

    # Hair flows in overlapping, asymmetrical arcs. Keep a darker cap beneath
    # the fringe and a separate layer of short tapered locks at the nape.
    def dome(a,b,r):
        return (r*.445*sin(b)*sin(a),.017-r*.429*sin(b)*cos(a),1.55+r*.438*cos(b))
    def grid(points,sh,n,color):
        fs=[]
        for k in range(n,len(points)):
            if k%n: fs.append((k-n-1,k-1,k,k-n))
        add(points,fs,color,sh)
    pts=[]; shades=[]
    for j in range(15):
        for k in range(49):
            a=tau*k/48
            b=.001+(1.783+.96*min(1.,max(0.,(.72-cos(a))*1.42)))*j/14
            pts.append(dome(a,b,1.))
            shades.append(1.-.57*(j/14)**2)
    grid(pts,shades,49,'6845a2')

    def tuft(root,tip,b,width,curve,layer,flip,tint,start=.006):
        pts=[]; sh=[]
        for j in range(22):
            t=j/21
            polar=start+(b-start)*t
            heading=root+(tip-root)*t**1.45+curve*sin(pi*t)
            spread=width*(1.-.998*t**4.2)
            for k in range(15):
                u=k/7.-1
                arch=max(0.,1.-u*u)
                ridge=sin(pi*t)**.53
                grain=.051*cos(15*u+1.3*t)+.027*cos(25*u-t)
                r=1.001+ridge*(layer+.097*arch-.093*u*u+grain*.034)+flip*t**8
                # Turn the pointed fringe back outwards under the main sweep.
                if start<.01 and tip<1.5:
                    polar=start+(b-start)*t-.055*t**12
                    heading=root+(tip-root)*t**1.45+curve*sin(pi*t)+.155*t**8
                elif start<.01:
                    polar=start+(b-start)*t+.069*u*sin(t*pi)
                pts.append(dome(heading+spread*u,polar,r))
                glint=.285*exp(-((polar-.94+.06*cos(5*u))/.18)**2)
                sh.append((.63+.44*arch+grain+glint)*(1.04-.58*t**2))
        grid(pts,sh,15,tint)
    for i in range(10):
        a=1.28+i*.402
        tuft(a-.2,a+.21,2.811+.148*sin(i*2.6),.37,-.13,.022,.145,'8056c0',1.22)
    for i in range(11):
        a=1.21+i*.393
        tuft(a-.19,a+.29,2.16+.29*sin(3.97*i),.375,-.25,.043,.191,
             ['9267d9','8960d3','9a6fde'][i%3])
    for s in [-1,1]:
        tuft(s*1.38,s*1.05,2.339,.3,s*.05,.024,.037,'7149a7',.81)
    for arc in [(-1.27,-1.655,1.625,.36,.27,.036,.151),
                (-1.13,-1.033,2.024,.34,-.215,.052,.087),
                (-.94,-.454,1.973,.418,-.114,.066,.098),
                (.65,1.28,1.823,.421,-.09,.065,.166),
                (.115,.826,1.946,.471,-.091,.084,.131),
                (-.449,.262,2.025,.579,-.157,.105,.162)]:
        tuft(*arc,'9265dc')
    detail('Head',(0,0,1.55),True)

    begin()
    surface(CLOTH)
    taper(0,0,[(.646,.148,.115),(.733,.142,.114),(.802,.134,.11),
        (.873,.136,.108),(.945,.158,.116),(.989,.171,.117),
        (1.02,.138,.105),(1.049,.064,.066),(1.13,.064,.07)],skin,32)
    detail('Chest',(0,0,.673),True)

    begin()
    surface(CLOTH)
    taper(0,0,[(.485,.12,.068),(.519,.171,.111),(.573,.197,.138),
              (.622,.19,.139),(.682,.163,.126),(.731,.15,.114)],trunks,36)
    taper(0,0,[(.675,.156,.123),(.685,.169,.136),(.704,.166,.134),(.71,.16,.131),
               (.721,.166,.133),(.751,.165,.127),(.759,.155,.119)],'53305d',36)
    for s in [-1,1]:
        pts=[(0,-.143,.698),(s*.023,-.152,.697),(s*.053,-.156,.668),
             (s*.059,-.161,.641),(s*.048,-.16,.632),(s*.03,-.155,.649),(0,-.149,.698),
             (s*.012,-.158,.642),(s*.022,-.16,.59+s*.009)]
        sweep(pts,[.007]*9,[.007]*9,cord,9)
        ball(s*.022,-.16,.589+s*.009,.009,.009,.014,edge,2)
    ball(0,-.152,.699,.014,.013,.013,cord,3)
    detail('Shorts',(0,0,.598),True)

    for i,s in [(-1,'L'),(1,'R')]:
        x=.113*i
        begin()
        surface(CLOTH)
        taper(x,0,[(.296,.126,.131,0,i*.027),(.345,.13,.135,0,i*.023),
              (.404,.122,.129,0,i*.023),(.516,.111,.125,0,i*.007),
              (.572,.102,.126),(.628,.083,.103)],trunks,32)
        for z,c in [(.289,edge),(.311,'331939'),(.333,edge)]:
            taper(x+i*(.027-(z-.289)*.066),0,[(z,.126,.131),
                  (z+.004,.133,.139),(z+.02,.133,.139),(z+.023,.128,.133)],c,32)
        detail('Thigh'+s,(x,0,.587),True)
        begin()
        surface(CLOTH)
        taper(x,0,[(.056,.058,.061),(.118,.062,.069),(.18,.068,.073,.007),
                   (.25,.079,.081,.009),(.314,.083,.087),(.36,.069,.074)],skin,22)
        detail('Shin'+s,(x,0,.322),True)
        begin()
        surface(CLOTH)
        taper(x,0,[(.0,.071,.105,-.045),(.014,.085,.118,-.048),
                   (.045,.087,.114,-.046),(.075,.075,.099,-.027),
                   (.108,.062,.068),(.126,.058,.056)],skin,22)
        for j in range(5):
            ball(x+i*(-.059+j*.03),-.173+j*.007,.026,.025-.001*j,.041,.026,skin,2)
        detail('Foot'+s,(x,0,.082),True)

        x=.14*i
        begin()
        surface(CLOTH)
        taper(x,0,[(.754,.032,.038),(.773,.06,.061),(.809,.06,.062),
            (.922,.065,.07),(.967,.065,.072),(1.002,.056,.061,0,-i*.007),
            (1.027,.027,.035,0,-i*.022)],skin,24)
        detail('Shoulder'+s,(x,0,.965),True)
        begin()
        surface(CLOTH)
        taper(x,0,[(.577,.055,.052),(.622,.059,.063),(.717,.066,.068),
                   (.77,.061,.062),(.797,.054,.057),(.819,.041,.04)],skin,22)
        detail('Elbow'+s,(x,0,.781),True)
        begin()
        surface(CLOTH)
        ball(x,0,.555,.077,.08,.089,skin,3)
        for j in range(4):
            ball(x-i*.013,-.049+.032*j,.513,.056,.027,.041,skin,2)
        ball(x-i*.055,-.049,.548,.037,.041,.045,skin,3)
        detail('Fist'+s,(x,0,.607),True)
pugilist()
export('fighter')
def hound():
    coat='4a3440'; pitch='2b2430'; fur='674249'; horn='b39d7b'
    ridge='8f7770'; ivory='e3cfa4'; fire='ff8527'; ember='dd4121'
    begin()
    surface(CLOTH)
    # Neck, withers, deep chest, tucked belly, hips.
    sweep([(0,.738,.707),(0,.623,.727),(0,.449,.742),(0,.22,.716),
           (0,-.048,.739),(0,-.272,.782),(0,-.428,.866),(0,-.608,.959)],
          [.088,.208,.244,.2,.24,.307,.271,.22],
          [.112,.197,.256,.199,.268,.359,.352,.211],coat,18)
    for i in [-1,1]:
        for j in range(8):
            y=-.49+.092*j
            x=i*(.203+.044*cos(5*y))
            lock([(x,y,.927),(x*1.26,y+.095,.81),(x*1.29,y+.17,.557+.032*j)],.089,[fur,coat,pitch][j%3])
        for j in range(5):
            y=-.379+.114*j
            sweep([(i*.126,y,1.03),(i*.269,y+.021,.935),(i*.304,y+.076,.772),
                   (i*.265,y+.131,.664)],[.047,.041,.023,.002],[.053,.047,.039,.003],ridge,7)
        for j in range(6):
            z=.605+j*.09
            lock([(i*.17,-.507,z),(i*.332,-.451,z+.032),(i*(.328+j*.016),-.268,z-.082)],.098,[fur,coat,pitch][j%3])
    # A layered charcoal mane with split ember seams.
    for j in range(11):
        y=-.553+j*.105
        z=1.137-.18*sin(j*.178)
        for i in [-1,1]:
            r=.215-.009*j
            lock([(i*.046,y,z-.075),(i*r*.85,y+.098,z+.12),(i*r,y+.29,z+.256-.015*j)],.115,pitch)
            lock([(i*.074,y-.012,z+.014),(i*.132,y+.024,z+.083),(i*.16,y+.128,z+.117)],.029,fire if j%2==0 else ember)
        lock([(0,y,z-.058),(0,y+.053,z+.085),(0,y+.233,z+.335-.018*j)],.087,fur)
    detail('Spine',(0,0,.73),True)
    begin()
    surface(CLOTH)
    sweep([(0,.602,.78),(0,.852,.762),(0,1.067,.673),(0,1.248,.523),(0,1.48,.564)],
          [.09,.084,.087,.065,.01],[.087,.112,.122,.128,.008],pitch)
    for s in [-1,1]:
        for j in range(4):
            y=.873+.102*j
            lock([(0,y,.756-j*.05),(s*.087,y+.115,.659-j*.031),
                  (s*.101,y+.293,.614-j*.044)],.067,fur)
    lock([(0,1.292,.534),(0,1.462,.559),(0,1.631,.694)],.066,fire)
    detail('Tail',(0,.634,.77),True)

    begin()
    surface(CLOTH)
    sweep([(0,-.526,.938),(0,-.747,1.023),(0,-.869,.997),(0,-.993,.958),
           (0,-1.123,.892),(0,-1.25,.889)],
          [.205,.257,.243,.185,.131,.107],[.191,.247,.242,.168,.103,.061],pitch,16)
    ball(0,-1.244,.912,.111,.076,.068,'211a20',2)
    for i in [-1,1]:
        ball(i*.049,-1.304,.926,.021,.019,.016,'0c0910')
        # Ear, cheek ruff, slanted brow and inset iris.
        lock([(i*.144,-.669,1.068),(i*.221,-.574,1.197),(i*.32,-.469,1.45)],.121,coat)
        panel([(i*.165,-.694,1.164),(i*.273,-.589,1.199),(i*.305,-.502,1.392)],'883e36')
        for j in range(5):
            y=-.926+.081*j
            lock([(i*.136,y,1.02),(i*.258,y,.935),(i*.338,y+.121,.62+.027*j)],.107,[ridge,fur,coat][j%3])
        sweep([(i*.102,-1.099,.942),(i*.229,-.946,.969),(i*.274,-.75,1.034)],
              [.026,.059,.067],[.048,.073,.006],horn,8)
        ball(i*.156,-1.008,1.05,.083,.064,.065,'21171d',2)
        beam((i*.116,-1.071,1.029),(i*.209,-1.018,1.074),.027,fire,.021)
        ball(i*.155,-1.069,1.05,.021,.021,.023,'fff58a',2)
        sweep([(i*.067,-1.097,1.067),(i*.175,-1.007,1.124),(i*.256,-.771,1.196)],
              [.025,.069,.005],[.032,.054,.01],ivory,9)
        for j in range(4):
            y=-1.207+j*.063
            beam((i*(.092+.016*j),y,.856),(i*(.099+.02*j),y+.024,.679 if j==1 else .761),.032,ivory,.002)
        # Swept, ridged ram horns.
        pts=[(i*.134,-.866,1.165),(i*.244,-.783,1.283),(i*.338,-.63,1.361),
             (i*.376,-.468,1.419),(i*.382,-.335,1.538),(i*.359,-.316,1.651)]
        radii=[.11,.105,.081,.059,.036,.003]
        sweep(pts,radii,radii,horn,10)
        for k in range(4):
            a,b=V(pts[k]),V(pts[k+1])
            for f in [.1,.54]:
                r=(radii[k]*(1-f)+radii[k+1]*f)*1.06
                beam(a.lerp(b,f),a.lerp(b,f+.103),r,'705649',r*.98,10)
        lock([(i*.025,-.878,1.171),(i*.082,-.771,1.23),(i*.09,-.522,1.405)],.064,fur)
    sweep([(0,-1.214,.943),(0,-1.09,1.009),(0,-.984,1.118),(0,-.839,1.225),(0,-.71,1.24)],
        [.027,.063,.096,.126,.031],[.012,.043,.052,.048,.002],horn,10)
    lock([(0,-1.013,1.151),(0,-.927,1.205),(0,-.814,1.281)],.037,fire)
    detail('Skull',(0,-.561,.941),True)
    begin()
    surface(CLOTH)
    sweep([(0,-.804,.841),(0,-1.003,.771),(0,-1.197,.766)],
          [.137,.123,.084],[.076,.062,.04],fur,12)
    ball(0,-1.021,.815,.114,.182,.022,'8e262d',2)
    for i in [-1,1]:
        for k in range(3):
            y=-1.177+.071*k
            beam((i*.106,y,.791),(i*.119,y-.019,.885 if k==0 else .851),.018,ivory,.002)
    detail('Jaw',(0,-.832,.827),True)
    for i in [-1,1]:
        for front in [True,False]:
            begin()
            surface(CLOTH)
            x=i*.211; y=-.332 if front else .464
            knee=y+(.093 if front else -.115)
            joint=y+(.034 if front else .153)
            name=('Fore' if front else 'Hind')+('L' if i<0 else 'R')
            sweep([(x,y,.995),(x,y,.824),(x,y,.688),(x,knee,.469),(x,knee,.401)],
                  [.071,.148,.132,.075,.056],[.085,.189,.17,.091,.069],coat,12)
            for k in range(3):
                lock([(x*1.29,y-.096,.896-k*.077),(x*1.61,y,.827-k*.074),
                      (x*1.71,y+.139,.731-k*.076)],.062,[ridge,fur,pitch][k])
            detail(name,(x,y,.781),True)
            begin()
            surface(CLOTH)
            sweep([(x,knee,.509),(x,knee,.426),(x,joint,.269),(x,y,.091)],
                [.067,.081,.059,.062],[.063,.092,.059,.076],pitch,10)
            ball(x,y-.04,.088,.112,.147,.091,coat,2)
            for j in [-1,0,1]:
                ball(x+j*.062,y-.119,.066,.048,.082,.055,fur,2)
                beam((x+j*.062,y-.178,.071),(x+j*.069,y-.26,.017),.026,ivory,.004)
            detail(name+'Paw',(x,knee,.449),True)
hound()
export('hound')
for name in ['town','sentinel','fighter','hound']:
    bpy.ops.import_scene.gltf(filepath=art+name+'.glb')
    for ob in bpy.context.selected_objects:
        if name=='hound': ob.location.y-=33
        if name=='sentinel': ob.location.x-=3
bpy.ops.mesh.primitive_plane_add(size=100)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D': area.spaces.active.shading.color_type='VERTEX'
bpy.ops.wm.save_as_mainfile(filepath=out+'/source/Ashfall.blend',compress=True)
