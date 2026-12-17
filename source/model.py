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
def planks(x,y,z,w,h,n):
    for k in range(n):
        cube(x-w/2+(k+.5)*w/n,y,z,w/n-.012,.09,h,pick(woods))
def lancet(x,y,z,w,h):
    for dx,dy,c in [(1.28,.05,iron),(1.14,.1,'342720'),(.93,.15,'ffb451')]:
        a=w*dx/2
        add([(x+i,y-dy,z+j) for i,j in [(-a,0),(a,0),(a,h),(0,h+a*1.4),(-a,h)]],[(0,1,2,3,4)],c)
    for k in [-1,0,1]:
        cube(x+w*k*.239,y-.185,z+h*.51,.04,.06,h,oak)
    for k in range(3):
        cube(x,y-.191,z+h*k*.5,w,.04,.053,iron)
    for i in [-1,1]: line((x+i*w*.49,y-.19,z+h),(x,y-.19,z+h+.68*w),.055,wood)
    cube(x,y-.18,z,w*1.5,.38,.14,'8b826e')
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
def brazier(x,y,z,r):
    pot(x,y,z,.16*r,.65*r,iron,.098*r)
    pot(x,y,z+.5*r,.11*r,.27*r,iron,.299*r)
    pot(x,y,z+.751*r,.31*r,.042*r,gold)
    for i in range(6):
        a=i*tau/6
        beam((x+.21*r*cos(a),y+.21*r*sin(a),z+.61*r),(x+.34*r*cos(a),y+.34*r*sin(a),z+1.034*r),.032,iron,.012)
    flame(x,y,z+.785*r,.59*r)
def house(x,y,a):
    begin()
    place(x,y,0,a)
    block(x,y,7,5.9,6,a)
    cube(0,0,2.56,6.87,5.67,5.12,'887765')
    for i in [-1,1]:
        for j in [-1,1]:
            cube(i*3.39,j*2.84,2.53,.245,.23,5.26,oak)
        for k in range(9):
            for j in range(7):
                X=(j-3)*.98+(.13 if k%2 else -.13)
                cube(X,i*2.858,k*.326+.16,.969,.19,.312,pick(stones))
            for j in range(6):
                cube(i*3.44,(j-2.5)*.93+(.14 if k%2 else -.14),k*.326+.16,.13,.92,.313,pick(stones))
        for k in range(-2,3):
            cube(k*1.57,i*2.89,4,.16,.19,2.2,oak)
            cube(i*3.48,k*1.32,4,.17,.18,2.2,oak)
        for z in [2.96,3.15,5.05]:
            cube(0,i*2.91,z,7.26,.28,.16,oak)
            cube(i*3.47,0,z,.26,5.99,.165,oak)
        for j in [-1,1]:
            line((i*3.5,j*1.32,3.2),(i*3.5,j*2.62,5),.098,wood)
            line((i*3.5,j*2.62,3.2),(i*3.5,j*1.32,5),.098,wood)
            line((i*1.59,j*2.97,3.2),(i*3.11,j*2.97,5),.098,wood)
            line((i*3.11,j*2.97,3.2),(i*1.59,j*2.97,5),.098,wood)
        add([(-3.54,i*2.86,5),(3.54,i*2.86,5),(0,i*2.86,9.79)],[(0,1,2)],'797061')
        cube(0,i*2.91,7,.19,.14,5,oak)
        lancet(i*2.37,-2.97,1.07,.66,1.03)
        lancet(i*.77,-2.97,3.33,.66,1.08)
        for j in range(6): cube(i*1.06,-3,.23+j*.35,.32,.33,.329,pick(stones))
        cube(i*2.14,.83,7.5,.95,1,4.6,'564948')
        cube(i*2.14,.83,9.78,1.17,1.18,.27,iron)
        for j in range(17):
            L=4.08*j/17; H=4.08*(j+1)/17
            def ht(v): return 9.79-1.36*v+.035*v*v
            for k in range(16):
                b=-3.48+.429*k+.089*(j%2)
                add([(i*L,b,ht(L)),(i*L,b+.42,ht(L)),(i*H,b+.42,ht(H)+.086),(i*H,b,ht(H)+.086)],[(0,1,2,3)],pick(tiles),[.5,.5,1,1])
        for j in [-1,1]:
            line((0,j*3.44,9.84),(i*4.12,j*3.44,4.71),.17,wood)
        line((i*4,-3.5,4.76),(i*4,3.5,4.76),.155,oak)
        for j in range(13):
            Y=j*.49-3
            line((i*3.34,Y,5.34),(i*4.04,Y,4.7),.108,wood)
    cube(0,0,7.4,4,6.58,1.01,iron)
    for i in [-1,1]:
        add([(0,-3.35,9.72),(0,3.35,9.72),(i*4.02,3.35,4.6),(i*4.02,-3.35,4.6)],[(0,1,2,3)],'242327')
    line((0,-3.55,9.81),(0,3.55,9.81),.16,oak)
    arch(0,-3,2.05,.91,stones)
    beam((0,-2.92,2.04),(0,-3.04,2.04),.93,oak,n=22)
    planks(0,-3.1,1.14,1.79,2.22,10)
    for z in [.4,1.92]: cube(0,-3.17,z,1.8,.066,.109,iron)
    for i in [-1,1]: ball(i*.17,-3.23,1.18,.087,.084,.085,gold)
    for j in range(3): cube(0,-3.23-j*.25,.12-j*.04,2.59-j*.14,.62,.24-j*.08,pick(stones))
    brazier(1.37,-3.22,.79,.91)
    flag(-1.52,-3.37,4.68,2.32,.78)
    finish('Hall'+str(len(obs)))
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
for x,y,a in [(-10,10,.68),(10.7,11,-.77),(-18,.4,1.18),(19,1,-1.15),(-15,-16,2.21),(15,-16,-2.29),(2,-28,2.97),(19,-21,-2),(-20,21,.78),(21,22,-.5),(-5,23,.14)]:
    house(x,y,a)
monument(6.64,1.77)
cart(-10,-2.4,-.78)
cart(12.6,5.41,.64)
for x,y,h in [(-13.1,4.34,7),(-3.77,10.82,6.7),(12.2,-4,7),(5.4,-12,6),(-6,-8.89,6.7),(3.7,17,9),(-15,-16,7),(17,15,9),(20,-9,7),(-19,-7,7)]:
    tree(x,y,h)
for i in range(10):
    for j in [-1,1]:
        tree(i*6-27,j*27+u(-1,1),u(7,12))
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
for x,y,a in [(-6,-5.5,-.68),(-1,14,.77),(12,-9,.72),(17,6,-.7),(-17,12,.94),(2,-15,.62)]:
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
            cube(k*1.1-25+(j%2)*.4,24,j*.41,.99,.8,.399,pick(stones))
    for k in range(41): cube(k*1.25-25,24,3.77,.77,.78,.89,pick(stones))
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
            add([(X-.03,Y,.0),(X+.04,Y,0),(X+.136*cos(a),Y+.13*sin(a),h)],[(0,1,2)],pick(['948452','766639','494d31','686348','626440']),[.17,.19,1])
finish('Heath')
export('town')
for name,rows in [('walls',obs),('lights',fires)]:
    with open(art+name+'.json','w') as f: json.dump(rows,f)

# Adult sentinel. All parts are centred on their anatomical pivot.
mail='434953'; plate='77808a'; rim='ccaa69'; cloth='761720'; leather='3c2723'
begin()
pot(0,0,.89,.159,.36,mail,.201)
ball(0,0,1.289,.249,.153,.278,plate,2)
for i in [-1,1]:
    ball(i*.097,-.068,1.353,.133,.119,.126,steel,2)
    line((i*.18,-.131,1.428),(0,-.183,1.26),.019,rim)
    for j in range(3): ball(i*.16,0,.928-j*.085,.116,.151,.093,plate,2)
for j in range(3): pot(0,0,1.072+j*.052,.192+j*.006,.046,plate,.177+j*.005)
pot(0,0,.979,.196,.089,leather)
cube(0,-.203,1.021,.111,.031,.083,rim)
ball(0,0,1.529,.266,.183,.095,cloth,2)
ball(0,0,1.688,.15,.165,.201,mail,3)
ball(0,-.06,1.706,.141,.149,.138,'a8a5a0',2)
cube(0,-.194,1.721,.206,.04,.039,'151319')
beam((0,-.21,1.743),(0,-.194,1.57),.026,rim,.009)
beam((0,-.19,1.762),(0,.06,1.926),.038,rim,.017)
for k in range(6):
    beam((0,.05,1.925),(u(-.038,.038),u(.21,.34),u(1.76,1.92)),.046,cloth,.012)
finish('Chest',(0,0,1))
for i,s in [(-1,'L'),(1,'R')]:
    x=i*.119
    begin()
    beam((x,0,.943),(x,0,.539),.119,leather,.086,12)
    ball(x,-.036,.56,.101,.108,.113,plate,2)
    finish('Thigh'+s,(x,0,.944))
    begin()
    beam((x,0,.556),(x,0,.11),.094,mail,.056)
    beam((x,-.06,.472),(x,-.04,.143),.073,plate,.04)
    for z in [.154,.372,.46]: pot(x,0,z,.082+.042*z,.028,rim)
    finish('Shin'+s,(x,0,.539))
    begin()
    ball(x,-.064,.089,.09,.176,.096,leather,2)
    ball(x,-.147,.079,.094,.112,.066,steel,2)
    finish('Boot'+s,(x,0,.117))
    begin()
    beam((i*.245,0,1.418),(i*.297,0,1.104),.099,mail,.072)
    for k in range(3):
        ball(i*(.243+k*.024),0,1.463-k*.045,.135,.171,.087,plate if k!=1 else rim,2)
    finish('Shoulder'+s,(i*.253,0,1.427))
    begin()
    beam((i*.297,0,1.104),(i*.318,0,.829),.096,steel,.056)
    pot(i*.31,0,.867,.082,.047,rim)
    ball(i*.318,0,.786,.076,.077,.094,leather,2)
    if i<0:
        beam((-.32,-.21,.791),(-.32,.27,.791),.032,wood)
        line((-.47,-.159,.791),(-.17,-.159,.791),.023,rim)
        for sign in [-1,1]:
            add([(-.32,-.149,.74),(-.32,-.149,.846),(-.32,-1.115,.795),(-.32+sign*.027,-.149,.793)],[(0,2,3),(1,3,2)],'d4dee8')
        ball(-.32,.26,.791,.056,.063,.056,rim)
    else:
        for r,x,c in [(.349,.369,rim),(.314,.387,'3e3533'),(.276,.4,cloth),(.115,.425,rim)]:
            beam((x-.029,0,.974),(x,0,.974),r,c,n=16)
        ball(.436,0,.974,.068,.122,.122,iron,2)
    finish('Glove'+s,(i*.297,0,1.104))
begin()
for j in range(8):
    for k in range(16):
        def drape(n,m):
            f=m/8
            return ((n-8)*(.026+.014*f),.159+f*.137+sin(n*1.43)*.042,1.519-f*.916+.044*sin(n*.7)*f)
        add([drape(k,j),drape(k+1,j),drape(k+1,j+1),drape(k,j+1)],[(0,1,2,3)],rim if k in [0,15] or j==7 else cloth,[.9,.54,.58,1.1])
finish('Mantle',(0,.15,1.515))
export('sentinel')
for name in ['town','sentinel']: bpy.ops.import_scene.gltf(filepath=art+name+'.glb')
bpy.ops.mesh.primitive_plane_add(size=90)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D': area.spaces.active.shading.color_type='VERTEX'
bpy.ops.wm.save_as_mainfile(filepath=out+'/source/Ashfall.blend',compress=True)
