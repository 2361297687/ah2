"""Blender 4.3 background builder. X east, Y north, Z up, metres."""
import bpy, bmesh, random, os, json, sys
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
    surface(1.)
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
woods=['bc6730','e8883d','bf622a','d67932','ab5427']
stones=['e2e7ee','f4edd5','d1dfea','f4f6de','ecdfc6','e1eff2']
iron='554453'; steel='96c9de'; oak='843912'; gold='f3ad28'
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

def detail(name,p=(0,0,0),smooth=False,reach=.111):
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
            # Keep folds legible along the lower edge.
            wear=u(.96,1.06) if j==5 else 1.
            color='ad772e' if k in [1,17] else pick(['791420','861424','700f19'])
            start=len(verts)
            add([point(i,t) for i,t in pair],[(0,3,2,1)],color,[1,1,wear,wear])
            for n,(i,t) in enumerate(pair):
                fabric[start+n]=((4 if free else 2)+i/19,1-t)
    surface(old)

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


# The same builder is used for the GLB, navigation data and the editable scene.
def build_village():
    scene_path=os.path.join(out, 'source', 'village.py')
    with open(scene_path) as src:
        exec(compile(src.read(), scene_path, 'exec'), globals())
build_village()
export('town')
for name,rows in [('walls',obs),('lights',fires)]:
    with open(art+name+'.json','w') as f: json.dump(rows,f)

# Cinder hound. Forward in Blender is -Y.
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
if '--map-only' not in sys.argv:
    hound()
    export('hound')
if '--preview' in sys.argv:
    raise SystemExit(0)
bpy.context.preferences.filepaths.save_version=0
for name in ['town','hound']:
    bpy.ops.import_scene.gltf(filepath=art+name+'.glb')
    for ob in bpy.context.selected_objects:
        if name=='hound': ob.location.y-=33
# Also keep the same rest mesh in the editable Blender scene.
import runpy
runpy.run_path(out+'/source/hero/rest.py')['add_hero'](art+'fighter.bin')
bpy.ops.mesh.primitive_plane_add(size=100)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D': area.spaces.active.shading.color_type='VERTEX'
bpy.ops.wm.save_as_mainfile(filepath=out+'/source/Ashfall.blend',compress=True)
