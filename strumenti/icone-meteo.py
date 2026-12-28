"""Icone meteo 3D. Uso: blender -b --factory-startup -P icone_meteo.py -- [res] [samples] [nome,nome|all] [final]
Animazioni: ... -- [res] [samples] [nomi] anim [cartella_fotogrammi] [passo]   (aggiungere "final" per GLB e .blend animati)"""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
RES = int(A[0]) if A else 1024
SPP = int(A[1]) if len(A) > 1 else 128
ONLY = A[2].split(',') if len(A) > 2 and A[2] != 'all' else None
FINAL = 'final' in A; ANIM = 'anim' in A
OUT = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = None; ROOT = None

# ---------- materiali ----------
def srgb(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
GR = {}
OPACO = True  # False = finitura lucida
def mat(name, lo, hi=None, rough=.32, sss=0, coat=.35, emit=0, glass=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree
    p = next(n for n in T.nodes if n.type == 'BSDF_PRINCIPLED'); b = p.inputs
    a = T.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'
    T.links.new(a.outputs['Color'], b['Base Color'])
    if OPACO: rough, coat, glass = .9, 0, 0; b['Specular IOR Level'].default_value = .12
    if emit: T.links.new(a.outputs['Color'], b['Emission Color'])
    b['Emission Strength'].default_value = emit
    b['Roughness'].default_value = rough; b['Transmission Weight'].default_value = glass; b['IOR'].default_value = 1.4
    b['Coat Weight'].default_value = coat; b['Coat Roughness'].default_value = .12
    b['Subsurface Weight'].default_value = sss
    b['Subsurface Radius'].default_value = (.35, .3, .4); b['Subsurface Scale'].default_value = .3
    GR[m.name] = (srgb(lo), srgb(hi or lo)); m.diffuse_color = srgb(hi or lo)
    return m
M = dict(
    sole=mat('Sole', 'FF7A00', 'FFD21F', .25, coat=.8, emit=.22), raggi=mat('Raggi', 'FF6A00', 'FFB81C', .25, coat=.8, emit=.2),
    luna=mat('Luna', 'F59A2E', 'FFE58A', .4, .1, emit=.14), stella=mat('Stella', 'FFB52E', 'FFF0A0', .25, coat=.8, emit=.25),
    nuvola=mat('Nuvola', 'A9B9F5', 'FFFFFF', .5, .2, .15, .05), grigia=mat('Nuvola grigia', '5F78C4', 'A9C2F2', .45, 0, .25),
    scura=mat('Nuvola scura', '352F78', '7488CC', .4, 0, .35), goccia=mat('Goccia', '0A55F0', '6FD6FF', .08, coat=1, emit=.12),
    fulmine=mat('Fulmine', 'FFAE00', 'FFEE4A', .2, coat=.8, emit=.5), neve=mat('Neve', '7CCBFF', 'FFFFFF', .2, coat=.8, emit=.22),
    palla=mat('Palla di neve', 'BFD8FF', 'FFFFFF', .5, .2, .1, .08),
    vento=mat('Vento', '1D8DF0', '5FE0EE', .22, coat=.8, emit=.08), vento2=mat('Vento chiaro', '8CCBFF', 'E2FAFF', .22, coat=.8, emit=.08),
    nebbia=mat('Nebbia', '8FA8EA', 'DCE8FF', .38, coat=.5, glass=.55, emit=.08))
RB = [mat('Arco %d' % i, a, b, .24, coat=.7, emit=.1) for i, (a, b) in enumerate([('F0234F', 'FF5A5A'), ('FF7A00', 'FFA63A'), ('FFB800', 'FFE24A'), ('12B25A', '5BE07F'), ('1672F5', '4FB4FF'), ('6A32E0', 'A274FF')])]

# ---------- geometria ----------
def obj(name, v, f, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.validate(); me.update()
    o = bpy.data.objects.new(name, me); COL.objects.link(o); o.parent = ROOT
    if m: me.materials.append(m)
    if smooth: me.shade_smooth()
    return o
def rings(rs, cap=True):
    """anelli di vertici -> vertici, facce"""
    n = len(rs[0]); v = [p for r in rs for p in r]
    f = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(rs)-1) for j in range(n)]
    if cap: f += [tuple(range(n))[::-1], tuple(range((len(rs)-1)*n, len(rs)*n))]
    return v, f
def ball_geo(c, r, sc=(1, 1, 1), n=48):
    c = Vector(c)
    return rings([[c+Vector((r*sc[0]*math.sin(t)*math.cos(a), r*sc[1]*math.sin(t)*math.sin(a), -r*sc[2]*math.cos(t)))
        for a in np.linspace(0, 2*math.pi, n, endpoint=False)] for t in np.linspace(.02, math.pi-.02, n//2)])
def ball(name, c, r, m, sc=(1, 1, 1)): return obj(name, *ball_geo(c, r, sc), m)
def tube(name, pts, r, m, n=28, raw=False, r1=None, c0=None):
    """tubo con estremita' arrotondate; pts nel piano XZ"""
    P = [Vector(p) for p in pts]; k = 10; rs = []
    T = [(P[min(i+1, len(P)-1)]-P[max(i-1, 0)]).normalized() for i in range(len(P))]
    st = [(P[0]-T[0]*r*math.cos(a), T[0], r*math.sin(a)) for a in np.linspace(.05, math.pi/2, k)]
    st += [(p, t, r) for p, t in zip(P[1:-1], T[1:-1])]
    st += [(P[-1]+T[-1]*r*math.sin(a), T[-1], r*math.cos(a)) for a in np.linspace(0, math.pi/2-.05, k)]
    Y = Vector((0, 1, 0))
    for i, (p, t, q) in enumerate(st):
        if r1: q *= 1+(r1/r-1)*i/len(st)
        s = t.cross(Y).normalized()
        rs.append([p+(s*math.cos(a)+Y*math.sin(a))*q for a in np.linspace(0, 2*math.pi, n, endpoint=False)])
    o = obj(name, *rings(rs), m)
    return o if raw else tint(o, c0)
def apply(o, *mods):
    for typ, kw in mods:
        d = o.modifiers.new(typ, typ)
        for k, x in kw.items(): setattr(d, k, x)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear()
    old = o.data; o.data = me; bpy.data.meshes.remove(old); me.shade_smooth()
    return o
def fuse(o, vox, it): return apply(o, ('REMESH', dict(mode='VOXEL', voxel_size=vox)), ('SMOOTH', dict(factor=.5, iterations=it)))
def merged(name, geos, m):
    V, F = [], []
    for v, f in geos: F += [tuple(i+len(V) for i in q) for q in f]; V += v
    return obj(name, V, F, m)
def extrude(name, poly, d, m):
    return obj(name, *rings([[Vector((x, y, z)) for x, z in poly] for y in (-d/2, d/2)]), m)
def tint(o, c0=None):
    """sfumatura verticale sul pezzo"""
    me = o.data; n = len(me.vertices); c = np.empty(n*3, np.float32); me.vertices.foreach_get('co', c); z = c.reshape(-1, 3)[:, 2] if c0 is None else np.linalg.norm(c.reshape(-1, 3)-np.array(c0), axis=1)
    t = np.clip((z-z.min())/(np.ptp(z)+1e-6)*1.15-.05, 0, 1)[:, None]; t = t*t*(3-2*t)
    lo, hi = map(np.array, GR[me.materials[0].name]); at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', (lo*(1-t)+hi*t).astype(np.float32).ravel()); return o
def place(o, loc=(0, 0, 0), s=1, rot=0):
    tint(o); o.data.transform(Matrix.Translation(loc) @ Matrix.Rotation(rot, 4, 'Y') @ Matrix.Scale(s, 4)); return o

# ---------- elementi ----------
PUFFS = dict(  # x, y, z, raggio
 a=[(-1.0,0,-.2,.40),(-.52,.05,.16,.52),(.12,.05,.36,.66),(.74,.05,.06,.50),(1.12,0,-.24,.36),(-.62,-.32,-.22,.38),(-.1,-.42,-.14,.44),(.48,-.36,-.2,.42),(.86,-.24,-.32,.30),(-.98,-.2,-.36,.26),(-.28,.4,.1,.5),(.5,.4,.1,.5)],
 b=[(-1.08,0,-.24,.36),(-.66,.05,.1,.50),(-.1,.1,.42,.62),(.44,.02,.26,.52),(.9,0,-.08,.44),(1.22,0,-.32,.28),(-.36,-.38,-.16,.46),(.24,-.44,-.18,.42),(.68,-.3,-.26,.36),(-.84,-.26,-.32,.32),(0,.42,.06,.52),(.6,.35,0,.42)],
 c=[(-.8,0,-.12,.48),(-.18,.05,.24,.62),(.5,.05,.1,.54),(.94,0,-.2,.38),(-.48,-.36,-.2,.40),(.08,-.42,-.16,.44),(.56,-.32,-.26,.34),(.2,.38,.05,.5),(-.4,.35,0,.45)])
def cloud(loc=(0, 0, 0), s=1, m='nuvola', name='Nuvola', v='a', flip=False):
    k = -1 if flip else 1
    g = [ball_geo((k*x, y, z), q, n=40) for x, y, z, q in PUFFS[v]]
    if flip: g = [(p, f) for p, f in g]
    return place(fuse(merged(name, g, M[m]), .032, 6), loc, s)
def sun(loc=(0, 0, 0), s=1, n=12):
    place(ball('Sole', (0, 0, 0), .82, M['sole']), loc, s)
    for i in range(n):
        a = 2*math.pi*i/n + math.pi/2; d = Vector((math.cos(a), 0, math.sin(a))); big = i % 2 == 0
        L = 1.52 if big else 1.32; q = .15 if big else .115
        tube('Raggio', [(Vector(loc)+d*x*s) for x in np.linspace(1.12, L, 8)], q*s, M['raggi'], r1=q*s*.55, c0=loc)
def moon(loc=(0, 0, 0), s=1, rot=-.45):
    R, r, c = 1.15, .90, .50; q = lambda t: c*math.cos(t)+math.sqrt(r*r-(c*math.sin(t))**2)
    ts = [t for t in np.linspace(0, 2*math.pi, 721) if R-q(t) > .15][::4]; rs = []
    for t in ts:
        w = (R-q(t))/2; k = R-w; d = Vector((math.cos(t), 0, math.sin(t)))
        rs.append([d*(k+w*math.cos(a))+Vector((0, 1, 0))*w*.95*math.sin(a) for a in np.linspace(0, 2*math.pi, 40, endpoint=False)])
    caps = [ball_geo((math.cos(t)*(R-(R-q(t))/2), 0, math.sin(t)*(R-(R-q(t))/2)), (R-q(t))/2*1.0, n=24) for t in (ts[0], ts[-1])]
    o = fuse(merged('Luna', [rings(rs)]+caps, M['luna']), .022, 6)
    for a, k, e in ((2.75, .80, .15), (3.35, .92, .10), (3.75, .72, .13), (2.3, .9, .085), (4.3, .86, .08)):  # crateri
        w = (R-q(a))/2; dz = (k-(R-w))/w; y = -w*.95*math.sqrt(max(0, 1-dz*dz)); C0 = Vector((k*math.cos(a), y, k*math.sin(a)))
        for p in o.data.vertices:
            x = (p.co-C0).length/e
            if x < 1.6: p.co.y += e*(.42*max(0, 1-x*x)**1.2 - .10*math.exp(-((x-1.08)/.2)**2))
    o.data.update(); place(o, loc, s, rot)
def star(loc, s, rot=0):
    p = [((1 if i % 2 == 0 else .52)*math.cos(math.pi/2+i*math.pi/5), (1 if i % 2 == 0 else .52)*math.sin(math.pi/2+i*math.pi/5)) for i in range(10)]
    place(fuse(extrude('Stella', p, .55, M['stella']), .04, 14), loc, s, rot)
def drop(loc, s, rot=.22):
    g = rings([[Vector((.62*math.sin(t)*math.sin(t/2)**1.5*math.cos(a), .62*math.sin(t)*math.sin(t/2)**1.5*math.sin(a), math.cos(t)))
        for a in np.linspace(0, 2*math.pi, 40, endpoint=False)] for t in np.linspace(.03, math.pi-.03, 40)])
    place(obj('Goccia', *g, M['goccia']), loc, s, rot)
def bolt(loc, s):
    p = [(.18, 1), (-.52, -.12), (-.06, -.12), (-.30, -1.0), (-.18, -1.04), (.56, .24), (.08, .24), (.46, 1)]
    o = extrude('Fulmine', p, .46, M['fulmine'])
    place(fuse(o, .012, 24), loc, s)
def tube_geo(p, q):
    o = tube('tmp', p, q, M['neve'], raw=True); me = o.data
    g = ([v.co.copy() for v in me.vertices], [tuple(f.vertices) for f in me.polygons]); bpy.data.objects.remove(o); return g
def flake(loc, s, rot=0):
    G = [ball_geo((0, 0, 0), .2, n=24)]
    for i in range(6):
        a = i*math.pi/3+math.pi/2+rot; d = Vector((math.cos(a), 0, math.sin(a)))
        G.append(tube_geo([d*0, d*.5, d*.95], .125))
        for g in (-1, 1):
            e = Vector((math.cos(a+g*.85), 0, math.sin(a+g*.85)))
            G.append(tube_geo([d*.5, d*.5+e*.15, d*.5+e*.34], .105))
    place(fuse(merged('Fiocco', G, M['neve']), .03, 3), loc, s)
def swirl(x0, x1, z, R, up, m, r=.14, y=0, turn=1.4):
    p = [(x, y+.12*math.sin(2.2*(x-x1)), z+.05*math.sin(2.6*(x-x1))) for x in np.linspace(x0, x1, 40)]
    for a in np.linspace(0, turn*math.pi, 70)[1:]:
        q = R*(1-.2*a/math.pi); p.append((x1+q*math.sin(a), y, z+up*(R-q*math.cos(a))))
    tube('Vento', p, r*.55, M[m], r1=r*.98)
def glow(loc, w, col, size=.25):
    l = bpy.data.lights.new('Bagliore', 'POINT'); l.energy = w; l.color = col; l.shadow_soft_size = size
    o = bpy.data.objects.new('Bagliore', l); COL.objects.link(o); o.parent = ROOT; o.location = loc

# ---------- icone ----------
def i_sole(): sun(s=1.08)
def i_luna(): moon((-.1, 0, -.05), 1.12); star((.55, -.15, .38), .36, .18); star((1.05, 0, -.22), .22, -.2); star((.98, .1, .95), .15, .1)
def i_poco_nuvoloso(): sun((.52, .85, .52), .88); cloud((-.2, -.1, -.42), 1.02)
def i_poco_nuvoloso_notte(): moon((.45, .8, .62), .92, -.95); star((1.25, .3, .95), .22, -.2); star((.78, .3, 1.28), .15, .15); cloud((-.1, -.1, -.45), 1.02, v='b')
def i_coperto(): cloud((.55, .85, .42), .82, 'grigia', 'Nuvola dietro', 'c'); cloud((-.2, -.1, -.24), 1.05, v='b', flip=True)
def i_pioggia():
    cloud((0, 0, .5), 1.1, v='b')
    for x, y, z, s in ((-.82, -.1, -.62, .36), (-.28, -.3, -.98, .42), (.30, 0, -.60, .32), (.82, -.2, -.92, .38)): drop((x, y, z), s)
def i_rovescio():
    sun((.55, .85, .92), .74); cloud((-.12, -.1, .26), 1.0, v='c')
    for x, y, z, s in ((-.72, -.1, -.74, .35), (-.08, -.3, -.98, .41), (.58, -.1, -.74, .35)): drop((x, y, z), s)
def i_temporale():
    cloud((.72, .8, .92), .72, 'grigia', 'Nuvola dietro', 'c'); cloud((0, 0, .42), 1.12, 'scura', flip=True)
    bolt((.02, -.3, -.66), .86); glow((.05, .12, -.36), 9, (1, .78, .25), .12)
    drop((-.80, -.1, -.72), .36); drop((.86, -.1, -.78), .36)
def i_neve():
    cloud((0, 0, .52), 1.1, v='a', flip=True)
    flake((-.84, -.1, -.72), .40, .15); flake((.02, -.2, -1.02), .46, .05); flake((.88, -.1, -.72), .38, -.15)
    for x, y, z, q in ((-.56, -.2, -1.26, .08), (.62, -.2, -1.26, .09)): place(ball('Palla di neve', (0, 0, 0), q, M['palla']), (x, y, z))
def i_vento():
    swirl(-1.45, .25, .42, .46, 1, 'vento', .16); swirl(-1.1, 1.05, 0, .38, 1, 'vento2', .15, y=-.15); swirl(-1.45, .4, -.42, .40, -1, 'vento', .16)
def i_nebbia():
    cloud((0, .25, .46), 1.1, v='c')
    for a, b, z, y in ((-1.25, .85, -.18, -.45), (-.75, 1.25, -.54, -.5), (-1.1, .55, -.90, -.45)):
        tube('Nebbia', [(x, y, z) for x in np.linspace(a, b, 12)], .15, M['nebbia'])
    tube('Nebbia', [(x, -.45, -.90) for x in np.linspace(.98, 1.1, 5)], .15, M['nebbia'])
def i_arcobaleno():
    for i, m in enumerate(RB):
        R = 1.45-.165*i
        tube('Arco', [(R*math.cos(a), .15, -.55+R*math.sin(a)) for a in np.linspace(math.pi, 0, 96)], .092, m, n=36)
    cloud((-1.02, -.2, -.55), .60, v='c'); cloud((1.02, -.2, -.60), .54, v='b')
ICONS = ['sole', 'luna', 'poco_nuvoloso', 'poco_nuvoloso_notte', 'coperto', 'pioggia', 'rovescio', 'temporale', 'neve', 'vento', 'nebbia', 'arcobaleno']

cols = {}
for i, n in enumerate(ICONS):
    COL = bpy.data.collections.new(n); S.collection.children.link(COL)
    ROOT = bpy.data.objects.new('ICONA_'+n, None); COL.objects.link(ROOT)
    globals()['i_'+n]()
    ROOT.location = ((i % 4)*4, 0, -(i//4)*4); cols[n] = (COL, ROOT)

# ---------- animazioni (loop di T fotogrammi: il fotogramma T+1 coincide con l'1) ----------
T = 60; S.render.fps = 25; S.frame_start = 1; S.frame_end = T
TAU = 2*math.pi
def origin(o, c=None):
    v = np.array([p.co for p in o.data.vertices]); c = Vector(c) if c is not None else Vector((v.min(0)+v.max(0))/2)
    o.data.transform(Matrix.Translation(-c)); o.location = c; return c
def bake(o, fn):
    """fn(t) -> dx, dy, dz, rotazione Y, scala"""
    c = o.location.copy()
    for f in range(T+1):
        x, y, z, a, k = fn(f/T)
        o.location = c+Vector((x, y, z)); o.rotation_euler = (0, a, 0); o.scale = (k, k, k)
        for p in ('location', 'rotation_euler', 'scale'): o.keyframe_insert(p, frame=f+1)
def ease(x): x = min(max(x, 0), 1); return x*x*(3-2*x)
def fall(ph, up, down, sway=0, spin=0, acc=1.0):
    def fn(t):
        u = (t+ph) % 1; k = max(.001, ease(u/.22)*ease((1-u)/.2))
        return sway*math.sin(TAU*u), 0, up-(up+down)*u**acc, spin*(u-.5), k
    return fn
FL = [0, .10, .16, .26, .30, .55, 1]; FV = [0, 0, 1, .15, .8, 0, 0]   # doppio lampo
flash = lambda t: float(np.interp(t, FL, FV))
def animate(n):
    obs = list(cols[n][0].objects); base = lambda o: o.name.split('.')[0]
    sc = [origin(o) for o in obs if base(o) == 'Sole']; cnt = {}
    for o in obs:
        b = base(o); i = cnt.get(b, 0); cnt[b] = i+1; S1 = lambda t, p=0: math.sin(TAU*(t+p))
        if b == 'Sole': bake(o, lambda t: (0, 0, 0, 0, 1+.03*S1(t)))
        elif b == 'Raggio': origin(o, sc[0]); bake(o, lambda t: (0, 0, 0, t*TAU/6, 1+.035*S1(t, .5)))
        elif b == 'Luna': origin(o); bake(o, lambda t: (0, 0, .03*S1(t), .07*S1(t, .1), 1))
        elif b == 'Stella': origin(o); bake(o, lambda t, i=i: (0, 0, .02*S1(t, i/3), .22*S1(t, i/3), 1+.2*S1(t, .37*i+.2)))
        elif b == 'Nuvola': origin(o); bake(o, lambda t, i=i: (.035*S1(t, .25+i*.5), 0, .035*S1(t, i*.35), 0, 1+.012*S1(t, .5+i*.35)))
        elif b == 'Nuvola dietro': origin(o); bake(o, lambda t: (.09*S1(t, .6), 0, .03*S1(t, .4), 0, 1))
        elif b == 'Nuvola scura': pass
        elif b == 'Goccia': origin(o); bake(o, fall([0, .4, .7, .2][i], .30, .28, acc=1.35))
        elif b == 'Fiocco': origin(o); bake(o, fall([0, .36, .68][i], .26, .24, .03, (1, -1, 1)[i]*1.5))
        elif b == 'Palla di neve': origin(o); bake(o, fall([.55, .15][i], .5, .1, .07))
        elif b == 'Nebbia':
            origin(o); j = (0, 1, 2, 2)[i]; bake(o, lambda t, j=j: ((.16, -.18, .14)[j]*S1(t, j*.12), 0, 0, 0, 1))
        elif b == 'Arco': origin(o, (0, .15, -.55)); bake(o, lambda t, i=i: (0, 0, 0, 0, 1+.028*S1(t, -i*.09)))
        elif b == 'Vento':   # onda che viaggia lungo il nastro: due forme in quadratura
            o.shape_key_add(name='Base'); P = [v.co.copy() for v in o.data.vertices]; ks = []
            for nm, fn in (('Onda A', math.sin), ('Onda B', math.cos)):
                k = o.shape_key_add(name=nm); k.slider_min = -1; k.slider_max = 1; ks.append(k)
                for v, p in zip(k.data, P): v.co = p+Vector((0, 0, .075*fn(3.0*p.x+i*.35)))
            for f in range(T+1):
                a = TAU*f/T; ks[0].value = math.cos(a); ks[1].value = -math.sin(a)
                for k in ks: k.keyframe_insert('value', frame=f+1)
            bake(o, lambda t, i=i: (.08*S1(t, i*.06), 0, 0, 0, 1))
        elif b == 'Fulmine':
            origin(o); bake(o, lambda t: (0, 0, 0, 0, 1+.13*flash(t)))
            e = next(q for q in o.data.materials[0].node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']; e0 = e.default_value
            for f in range(T+1): e.default_value = e0+.9*flash(f/T); e.keyframe_insert('default_value', frame=f+1)
        elif b == 'Bagliore':
            for f in range(T+1): o.data.energy = 9+110*flash(f/T); o.data.keyframe_insert('energy', frame=f+1)
if ANIM:
    for n in ICONS: animate(n)

# ---------- luci e camera (si spostano di icona in icona) ----------
RC = bpy.data.collections.new('Studio'); S.collection.children.link(RC)
rig = bpy.data.objects.new('Studio', None); RC.objects.link(rig)
def aim(o, loc, tgt=(0, 0, 0)):
    o.location = loc; o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.parent = rig; RC.objects.link(o)
def light(n, loc, w, size, col):
    l = bpy.data.lights.new(n, 'AREA'); l.energy = w; l.size = size; l.color = col; aim(bpy.data.objects.new(n, l), loc)
light('Principale', (-3.4, -3.6, 5.0), 520, 2.2, (1, .95, .88))
light('Riempimento', (4.8, -3.6, -.6), 70, 4, (.55, .68, 1))
light('Controluce viola', (3.4, 3.2, 2.4), 520, 2, (.78, .5, 1))
light('Controluce azzurro', (-4, 3, .2), 220, 2, (.4, .75, 1))
cam = bpy.data.cameras.new('Camera'); cam.lens = 85
co = bpy.data.objects.new('Camera', cam); aim(co, (-3.0, -8.6, 2.1)); S.camera = co
w = bpy.data.worlds.new('Mondo'); S.world = w; w.use_nodes = True
bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None)
bg.inputs[0].default_value = (.72, .82, 1, 1); bg.inputs[1].default_value = .42

S.render.engine = 'CYCLES'; S.cycles.samples = SPP; S.cycles.use_denoising = True
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = True
    S.cycles.device = 'GPU'
except Exception as e: print('GPU non disponibile:', e)
S.render.film_transparent = True
S.render.resolution_x = S.render.resolution_y = RES
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
S.view_settings.view_transform = 'Khronos PBR Neutral'

from bpy_extras.object_utils import world_to_camera_view
def center(n):
    cam.shift_x = cam.shift_y = 0; cam.lens = 85; rig.location = cols[n][1].location; bpy.context.view_layer.update()
    uv = []
    for f in (range(1, T+1, 4) if ANIM else [1]):
        S.frame_set(f)
        for o in cols[n][0].objects:
            if o.type == 'MESH': uv += [world_to_camera_view(S, co, o.matrix_world @ v.co)[:2] for v in list(o.data.vertices)[::9 if ANIM else 1]]
    uv = np.array(uv)
    a, b = uv.min(0), uv.max(0); k = (.90 if ANIM else .88)/max(b-a) * (.95 if n == 'vento' and ANIM else 1); cam.lens = 85*k; cam.shift_x, cam.shift_y = ((a+b)/2-.5)*k
def show(names):
    for n, (c, _) in cols.items(): c.hide_render = n not in names
if ANIM:
    import time
    j = A.index('anim'); D = A[j+1] if len(A) > j+1 and A[j+1] != 'final' else None; step = int(A[j+2]) if len(A) > j+2 else 1
    S.render.use_persistent_data = True
    for n in ([] if ONLY == ['none'] else ONLY or ICONS):
        show([n]); center(n); t0 = time.time()
        for f in range(1, T+1, step):
            S.frame_set(f); S.render.filepath = f'{D}/{n}/{f:03d}.png'; bpy.ops.render.render(write_still=True)
        print('TEMPO', n, round(time.time()-t0, 1), flush=True)
    if FINAL:
        show(ICONS); os.makedirs(f'{OUT}/glb_animati', exist_ok=True)
        for n, (c, r) in cols.items():
            for o in bpy.data.objects: o.select_set(o.name in c.objects and o.type != 'LIGHT')
            S.frame_set(1); S.frame_end = T+1; l = r.location.copy(); r.location = (0, 0, 0)
            bpy.ops.export_scene.gltf(filepath=f'{OUT}/glb_animati/{n}.glb', use_selection=True, export_format='GLB', export_animation_mode='SCENE'); r.location = l
        S.frame_end = T; center('sole'); S.frame_set(1); S.render.filepath = '//render/'
        bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/icone_meteo_animate.blend')
    sys.exit()
todo = [] if ONLY == ['none'] else ONLY or ICONS
for n in todo:
    show([n]); center(n)
    S.render.filepath = f'{OUT}/png/{n}.png'; bpy.ops.render.render(write_still=True)

# ---------- anteprima d'insieme + controllo bordi ----------
have = [] if 'nosheet' in A else [n for n in ICONS if os.path.exists(f'{OUT}/png/{n}.png')]
C = 480; W, H = 4*C, 3*C
sheet = np.ones((H, W, 4), np.float32); g = np.linspace(0, 1, H)[:, None, None]
sheet[..., :3] = np.array([.56, .66, .97])*(1-g)+np.array([.30, .42, .86])*g
for n in have:
    im = bpy.data.images.load(f'{OUT}/png/{n}.png'); im.alpha_mode = 'STRAIGHT'
    a = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)
    ys, xs = np.where(a[..., 3] > .02); k = im.size[0]
    print('BBOX', n, *(round(float(q)/k, 3) for q in (xs.min(), xs.max(), ys.min(), ys.max())))
    im.scale(C, C); a = np.empty(C*C*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(C, C, 4)
    i = ICONS.index(n); x = (i % 4)*C; y = (2-i//4)*C; t = a[..., 3:]
    sheet[y:y+C, x:x+C, :3] = sheet[y:y+C, x:x+C, :3]*(1-t)+a[..., :3]*t
    bpy.data.images.remove(im)
if have: im = bpy.data.images.new('anteprima', W, H); im.pixels.foreach_set(sheet.ravel()); im.filepath_raw = f'{OUT}/anteprima.png'; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)

if FINAL:
    show(ICONS)
    for n, (c, r) in cols.items():
        for o in bpy.data.objects: o.select_set(o.name in c.objects)
        l = r.location.copy(); r.location = (0, 0, 0)
        bpy.ops.export_scene.gltf(filepath=f'{OUT}/glb/{n}.glb', use_selection=True, export_format='GLB'); r.location = l
    center('sole')
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/icone_meteo.blend')
