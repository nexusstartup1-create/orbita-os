"""Gira i filmati del terminale (il comando «pianeta»): scene vere, con luce vera, che poi diventano caratteri.
  Blender -b -P strumenti/film-stella.py -- CARTELLA SCENA [primo ultimo passo]      scene: orbita alba anelli fuoco
Ogni fotogramma finisce in CARTELLA/SCENA-0001.npy (colori lineari in float16 e, nel quarto canale, quanto è pieno)."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; DOVE, SCENA = A[0], A[1]; os.makedirs(DOVE, exist_ok=True)
L, H = 384, 216; FPS = 20; DURATA = {"orbita": 360, "alba": 240, "anelli": 240, "fuoco": 240}[SCENA]; INCROCIO = 20
primo, ultimo, passo = (int(x) for x in A[2:5]) if len(A) > 4 else (0, DURATA + INCROCIO - 1, 1)
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; sin, cos, pi = math.sin, math.cos, math.pi
try:
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; s.cycles.device = "GPU"
except Exception as e: print("senza scheda grafica:", e)
s.cycles.samples = 32; s.cycles.use_denoising = False; s.cycles.use_adaptive_sampling = False; s.cycles.max_bounces = 3; s.cycles.transparent_max_bounces = 16; s.cycles.sample_clamp_direct = 60
s.render.resolution_x, s.render.resolution_y = L, H; s.render.film_transparent = True; s.render.use_persistent_data = True; s.view_settings.view_transform = "Raw"
s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_mode = "RGBA"; s.render.image_settings.color_depth = "16"
s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True
for n in s.world.node_tree.nodes:
    if n.type == "BACKGROUND": n.inputs[0].default_value = (0, 0, 0, 1)
TEMPO = []      # (presa, funzione del tempo in secondi): si aggiornano a ogni fotogramma
MUOVI = []


class M:
    """un materiale scritto come una formula"""
    def __init__(self, nome):
        self.m = bpy.data.materials.new(nome); self.m.use_nodes = True; self.t = self.m.node_tree; self.t.nodes.clear(); self.out = self.t.nodes.new("ShaderNodeOutputMaterial")
    def n(self, tipo, **k):
        x = self.t.nodes.new("ShaderNode" + tipo); [setattr(x, a, b) for a, b in k.items()]; return x
    def metti(self, presa, v):
        if hasattr(v, "is_output"): self.t.links.new(v, presa)
        elif callable(v): TEMPO.append((presa, v))
        else: presa.default_value = v
    def op(self, o, a, b=0.0, c=None, clamp=False):
        x = self.n("Math", operation=o, use_clamp=clamp); self.metti(x.inputs[0], a); self.metti(x.inputs[1], b)
        if c is not None: self.metti(x.inputs[2], c)
        return x.outputs[0]
    def vop(self, o, a, b=None, scala=None):
        x = self.n("VectorMath", operation=o); self.metti(x.inputs[0], a)
        if b is not None: self.metti(x.inputs[1], b)
        if scala is not None: self.metti(x.inputs["Scale"], scala)
        return x.outputs["Value"] if o in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else x.outputs[0]
    def rumore(self, v, scala, det=8, ruv=0.55, w=0.0, dist=0.0, colore=False):
        x = self.n("TexNoise", noise_dimensions="4D"); self.metti(x.inputs["Vector"], v); self.metti(x.inputs["W"], w)
        for k, q in (("Scale", scala), ("Detail", det), ("Roughness", ruv), ("Distortion", dist)): self.metti(x.inputs[k], q)
        return x.outputs["Color" if colore else 0]
    def rampa(self, v, stops):
        x = self.n("ValToRGB"); e = x.color_ramp.elements
        while len(e) < len(stops): e.new(0.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        self.metti(x.inputs[0], v); return x.outputs[0]
    def mix(self, k, a, b):
        x = self.n("Mix", data_type="RGBA"); self.metti(x.inputs[0], k); self.metti(x.inputs[6], a if hasattr(a, "is_output") else (*a, 1)); self.metti(x.inputs[7], b if hasattr(b, "is_output") else (*b, 1)); return x.outputs[2]
    def tra(self, v, a, b): return self.op("SMOOTHSTEP" if False else "MULTIPLY", self.gradino(v, a, b), 1.0)
    def gradino(self, v, a, b):
        x = self.n("MapRange", interpolation_type="SMOOTHSTEP"); self.metti(x.inputs[0], v); x.inputs[1].default_value, x.inputs[2].default_value = a, b; return x.outputs[0]
    def luce(self, col, forza):
        x = self.n("Emission"); self.metti(x.inputs[0], col if hasattr(col, "is_output") else (*col, 1)); self.metti(x.inputs[1], forza); return x.outputs[0]
    def somma(self, a, b): x = self.n("AddShader"); self.t.links.new(a, x.inputs[0]); self.t.links.new(b, x.inputs[1]); return x.outputs[0]
    def vetro(self): return self.n("BsdfTransparent").outputs[0]
    def fine(self, sh): self.t.links.new(sh, self.out.inputs[0]); return self.m


def palla(nome, r, mat, seg=128):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1); o = bpy.context.object; o.name = nome; o.scale = (r, r, r); bpy.ops.object.shade_smooth(); o.data.materials.append(mat); return o
def solo_vista(o):
    for k in ("visible_shadow", "visible_diffuse", "visible_glossy"): setattr(o, k, False)


def stella(r=1.0, grana=1.0, forza=1.0):
    """la superficie: granelli che ribollono, filamenti chiari, macchie; il bordo è più scuro e più rosso, come nel Sole vero"""
    m = M("stella"); co = m.n("TexCoord").outputs["Object"]; t = lambda v: (lambda s: s * v)
    piega = m.vop("ADD", co, m.vop("SCALE", m.vop("SUBTRACT", m.rumore(co, 2.2 * grana, 4, 0.5, t(0.05), 0, True), (0.5, 0.5, 0.5)), scala=0.34))
    grandi = m.rumore(piega, 2.6 * grana, 6, 0.62, t(0.07), 0.6); fini = m.rumore(piega, 11 * grana, 7, 0.68, t(0.28), 1.1); crespe = m.op("ABSOLUTE", m.op("SUBTRACT", m.rumore(piega, 6.0 * grana, 5, 0.6, t(0.14), 0.8), 0.5))
    fili = m.op("POWER", m.op("SUBTRACT", 1.0, m.op("MULTIPLY", crespe, 5.0, clamp=True), clamp=True), 2.2)
    v = m.op("ADD", m.op("MULTIPLY", grandi, 0.95), m.op("ADD", m.op("MULTIPLY", fini, 0.75), m.op("MULTIPLY", fili, 0.26)))
    macchie = m.gradino(m.rumore(co, 1.7, 3, 0.45, t(0.015)), 0.345, 0.27); v = m.op("SUBTRACT", v, m.op("MULTIPLY", macchie, 0.8))
    taglio = m.vop("DOT_PRODUCT", m.n("NewGeometry").outputs["Normal"], m.n("NewGeometry").outputs["Incoming"]); taglio = m.op("POWER", m.op("MAXIMUM", taglio, 0.0), 0.50)
    v = m.op("MULTIPLY", m.gradino(v, 0.50, 1.52), m.op("ADD", 0.26, m.op("MULTIPLY", taglio, 0.80)))
    col = m.rampa(v, [(0.0, (0.05, 0.004, 0.001)), (0.22, (0.42, 0.035, 0.004)), (0.42, (1.0, 0.16, 0.012)), (0.62, (1.0, 0.40, 0.05)), (0.82, (1.0, 0.70, 0.22)), (1.0, (1.0, 0.93, 0.66))])
    o = palla("stella", r, m.fine(m.luce(col, m.op("MULTIPLY", m.op("POWER", v, 1.5), 2.9 * forza))), 192); solo_vista(o); return o


def corona(r, cam, forza=1.0, grande=6.0):
    """un velo rivolto alla telecamera: la luce che si perde nel vuoto, con i pennacchi"""
    m = M("corona"); co = m.n("TexCoord").outputs["Object"]; d = m.vop("LENGTH", co); dire = m.vop("NORMALIZE", co)
    raggi = m.rumore(m.vop("SCALE", dire, scala=1.0), 2.6, 6, 0.62, lambda s: s * 0.045, 0.3); fini = m.rumore(m.vop("ADD", m.vop("SCALE", dire, scala=1.0), m.vop("SCALE", co, scala=0.05)), 9, 4, 0.6, lambda s: s * 0.08)
    q = m.op("DIVIDE", r, m.op("MAXIMUM", d, r)); f = m.op("ADD", m.op("MULTIPLY", m.op("POWER", q, 9.0), 1.3), m.op("MULTIPLY", m.op("POWER", q, 2.9), m.op("ADD", 0.04, m.op("MULTIPLY", m.op("POWER", m.gradino(raggi, 0.34, 0.74), 1.7), m.op("ADD", 0.25, m.op("MULTIPLY", fini, 1.0))))))
    f = m.op("MULTIPLY", f, m.gradino(d, grande * 0.5, r * 1.2)); col = m.mix(m.op("POWER", q, 2.0), (0.55, 0.20, 0.13), (1.0, 0.56, 0.20))
    bpy.ops.mesh.primitive_plane_add(size=grande); o = bpy.context.object; o.data.materials.append(m.fine(m.somma(m.vetro(), m.luce(col, m.op("MULTIPLY", f, 0.95 * forza))))); solo_vista(o)
    MUOVI.append(lambda t: setattr(o, "rotation_euler", cam.rotation_euler)); return o


def arco(ang, largo, alto, spess, periodo, sfasa, cam, r=1.0, n=48, forza=2.6):
    """un getto di plasma lungo una linea del campo magnetico: sale dal bordo e ricade"""
    cu = bpy.data.curves.new("arco", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = spess; cu.bevel_resolution = 2; sp = cu.splines.new("POLY"); sp.points.add(n - 1)
    for i, p in enumerate(sp.points):
        e = i / (n - 1); f = r * 0.985 + alto * sin(pi * e) ** 0.9; b = (e - 0.5) * largo * (1 + 0.5 * sin(pi * e)) + 0.006 * sin(e * 9 + sfasa * 5); p.co = (f * cos(b), f * sin(b), 0.02 * sin(e * 5 + sfasa), 1); p.radius = 1.5 - 0.9 * sin(pi * e)
    m = M("arco"); co = m.n("TexCoord").outputs["Object"]; k = m.gradino(m.rumore(co, 7, 5, 0.65, lambda t: t * 0.5, 0.6), 0.36, 0.72)
    o = bpy.data.objects.new("arco", cu); s.collection.objects.link(o); vita = lambda t: max(0.0, sin(pi * (((t / periodo) + sfasa) % 1)) ** 0.7)
    cu.materials.append(m.fine(m.somma(m.vetro(), m.luce((1.0, 0.20, 0.03), m.op("MULTIPLY", k, lambda t: forza * vita(t)))))); solo_vista(o); o.parent = CIELO
    def muovi(t): v = vita(t); o.rotation_euler = (0, 0, ang); o.scale = (1 - 0.30 * alto * (1 - v),) * 3
    MUOVI.append(muovi); return o


def sole_dir(m):
    """quanto il punto guarda verso la stella (che sta nell'origine): 1 mezzogiorno, 0 tramonto, sotto zero notte"""
    g = m.n("NewGeometry"); return m.vop("DOT_PRODUCT", g.outputs["Normal"], m.vop("NORMALIZE", m.vop("SCALE", g.outputs["Position"], scala=-1.0)))


def terra(r, dett=1.0, citta=1.0, aria=1.0):
    """un pianeta azzurro: oceani lucidi, continenti, nuvole che fanno ombra, città accese di notte e il filo blu dell'aria"""
    m = M("suolo"); co = m.n("TexCoord").outputs["Object"]; g = sole_dir(m)
    alt = m.rumore(co, 1.55, 14, 0.57, 3.1, 0.35); terre = m.gradino(alt, 0.515, 0.535); z = m.n("SeparateXYZ"); m.metti(z.inputs[0], co); polo = m.op("ADD", m.op("ABSOLUTE", z.outputs[2]), m.op("MULTIPLY", m.op("SUBTRACT", m.rumore(co, 5, 6), 0.5), 0.35))
    suolo = m.mix(m.rumore(co, 3.2, 8, 0.6, 9.0), (0.035, 0.085, 0.022), (0.40, 0.27, 0.13)); suolo = m.mix(m.gradino(alt, 0.60, 0.70), suolo, (0.30, 0.24, 0.19)); mare = m.mix(m.gradino(alt, 0.36, 0.52), (0.004, 0.018, 0.075), (0.012, 0.11, 0.20))
    c = m.mix(terre, mare, suolo); c = m.mix(m.gradino(polo, 0.84, 0.92), c, (0.86, 0.91, 0.95)); b = m.n("BsdfPrincipled"); m.metti(b.inputs["Base Color"], c); m.metti(b.inputs["Roughness"], m.op("ADD", 0.30, m.op("MULTIPLY", terre, 0.6)))
    vor = m.n("TexVoronoi"); m.metti(vor.inputs["Vector"], co); vor.inputs["Scale"].default_value = 34 * dett; punti = m.gradino(vor.outputs["Distance"], 0.30, 0.02); gente = m.gradino(m.rumore(co, 4.6, 5, 0.6, 21.0), 0.50, 0.66); fili = m.gradino(m.op("ABSOLUTE", m.op("SUBTRACT", m.rumore(co, 9 * dett, 5, 0.6, 5.0), 0.5)), 0.035, 0.0)
    lumi = m.op("MULTIPLY", m.op("MULTIPLY", m.op("ADD", punti, m.op("MULTIPLY", fili, 0.5)), gente), m.op("MULTIPLY", terre, m.gradino(g, 0.04, -0.14)))
    o = palla("terra", r, m.fine(m.somma(b.outputs[0], m.luce((1.0, 0.55, 0.20), m.op("MULTIPLY", lumi, 1.5 * citta)))))
    n = M("nuvole"); co = n.n("TexCoord").outputs["Object"]; pi_ = n.vop("ADD", co, n.vop("SCALE", n.vop("SUBTRACT", n.rumore(co, 1.8, 3, 0.5, 2.0, 0, True), (0.5, 0.5, 0.5)), scala=0.75)); ma = n.n("Mapping"); n.metti(ma.inputs[0], pi_); ma.inputs["Scale"].default_value = (1, 1, 1.9)
    k = n.gradino(n.rumore(ma.outputs[0], 2.5, 13, 0.60, lambda t: 1.0 + t * 0.012, 0.25), 0.50, 0.72); d = n.n("BsdfDiffuse"); d.inputs[0].default_value = (0.93, 0.95, 0.98, 1); x = n.n("MixShader"); n.metti(x.inputs[0], n.op("MULTIPLY", k, 0.95)); n.t.links.new(n.vetro(), x.inputs[1]); n.t.links.new(d.outputs[0], x.inputs[2])
    nu = palla("nuvole", r * 1.012, n.fine(x.outputs[0])); a = M("aria"); g = sole_dir(a); ge = a.n("NewGeometry"); f = a.op("ABSOLUTE", a.vop("DOT_PRODUCT", ge.outputs["Normal"], ge.outputs["Incoming"])); giorno = a.gradino(g, -0.22, 0.45)
    # più si guarda di taglio più aria si attraversa; proprio sul filo torna vuoto. Al tramonto diventa arancione
    spes = a.op("MULTIPLY", a.op("POWER", a.op("SUBTRACT", 1.0, f), 3.2), a.gradino(f, 0.0, 0.26)); col = a.mix(a.gradino(g, -0.24, -0.04), (1.0, 0.33, 0.12), (0.16, 0.42, 1.0))
    ar = palla("aria", r * 1.045, a.fine(a.somma(a.vetro(), a.luce(col, a.op("MULTIPLY", a.op("MULTIPLY", spes, giorno), a.op("ADD", 0.0, a.op("MULTIPLY", 7.0 * aria, a.op("SUBTRACT", 1.0, ge.outputs["Backfacing"]))))))), 192); solo_vista(ar); return o, nu, ar


def sasso(r):
    m = M("luna"); co = m.n("TexCoord").outputs["Object"]; b = m.n("BsdfDiffuse"); m.metti(b.inputs[0], m.mix(m.gradino(m.rumore(co, 1.6, 8, 0.6), 0.42, 0.60), (0.13, 0.125, 0.125), (0.42, 0.40, 0.38))); return palla("luna", r, m.fine(b.outputs[0]), 64)


CIELO = bpy.data.objects.new("cielo", None); s.collection.objects.link(CIELO)
def telecamera(dove, verso, lente, rollio=0.0):
    c = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", c); s.collection.objects.link(cam); c.lens = lente; c.clip_end = 1000; s.camera = cam
    def punta(d, v, ro=rollio): cam.location = d; q = (Vector(v) - Vector(d)).to_track_quat("-Z", "Y").to_matrix().to_4x4(); from mathutils import Matrix; cam.rotation_euler = (q @ Matrix.Rotation(ro, 4, "Z")).to_euler()
    punta(dove, verso); return cam, punta
def faro(watt, r=0.02):
    l = bpy.data.lights.new("l", "POINT"); l.energy = watt; l.shadow_soft_size = r; l.color = (1, 0.93, 0.84); o = bpy.data.objects.new("l", l); s.collection.objects.link(o); return o


AL, AR = 1.4, 0.0      # quanta luce si sparge nell'obiettivo
if SCENA == "orbita":
    al = math.radians(13); cam, punta = telecamera((0, -12 * cos(al), 12 * sin(al)), (0, 0, 0), 77, math.radians(-9)); stella(1.0); corona(1.0, cam, 1.0, 5.2); faro(560); MUOVI.append(lambda t: setattr(CIELO, "rotation_euler", cam.rotation_euler))
    for a in ((0.65, 0.42, 0.26, 0.012, 9, 0.1), (0.70, 0.30, 0.17, 0.010, 6, 0.5), (2.5, 0.52, 0.34, 0.013, 18, 0.0), (2.58, 0.40, 0.24, 0.010, 9, 0.35), (3.9, 0.34, 0.22, 0.012, 9, 0.7), (5.3, 0.48, 0.30, 0.012, 18, 0.55), (5.25, 0.32, 0.18, 0.010, 6, 0.2)): arco(*a, cam)
    T = terra(0.33, 0.55); lu = sasso(0.085); D = 1.93; giro = lambda t: 2 * pi * t / 18 + 2.45
    def va(t):
        a = giro(t); p = (D * cos(a), D * sin(a), 0)
        for i, o in enumerate(T): o.location = p; o.rotation_euler = (0.4, 0, 2 * pi * t / 18 + 0.6 + i * 0.05)
        b = 2 * pi * t / 6; lu.location = (p[0] + 0.62 * cos(b), p[1] + 0.62 * sin(b), 0.16 * sin(b + 1))
    MUOVI.append(va)
elif SCENA == "alba":
    # da vicino, sul lato notte: la stella esce da dietro il pianeta e l'aria si accende
    X = 60.0; T = terra(1.0, 1.15, 0.9, 2.6); st = stella(3.2, 1, 7.0); faro(560 * (X / 1.93) ** 2 * 2.6, 1.0); AL = 2.2
    [setattr(o, "location", (0, -X, 0)) for o in T]; cam, punta = telecamera((0, -X - 3, 0), (0, -X, 0), 40); corona(3.2, cam, 2.0, 30.0)
    def va(t):
        q = t / 12 * 2 * pi; a = 0.45 + 0.15 * cos(q); d = 2.6; c = Vector((0.0, -X, 0)); pos = c + Vector((d * sin(a) * -0.80, -d * cos(a), d * sin(a) * 0.60)); punta(pos, c + Vector((-0.80, 0, 0.55)), math.radians(-14))
        for i, o in enumerate(T): o.rotation_euler = (0.5, 0.2, 1.1 + t * (0.022 + 0.005 * i))
    MUOVI.append(va)
elif SCENA == "anelli":
    X = 40.0; faro(560 * (X / 1.93) ** 2 * 0.95, 0.6); m = M("gigante"); co = m.n("TexCoord").outputs["Object"]; z = m.n("SeparateXYZ"); m.metti(z.inputs[0], m.vop("ADD", co, m.vop("SCALE", m.vop("SUBTRACT", m.rumore(co, 3.4, 7, 0.6, lambda t: t * 0.02, 0.5, True), (0.5, 0.5, 0.5)), scala=0.085)))
    cb = m.n("CombineXYZ"); m.metti(cb.inputs[2], z.outputs[2]); f = m.rumore(cb.outputs[0], 5.2, 6, 0.72, 4.0); fini = m.rumore(co, 9, 8, 0.6, lambda t: t * 0.03, 1.5)
    c = m.rampa(m.op("ADD", f, m.op("MULTIPLY", m.op("SUBTRACT", fini, 0.5), 0.10)), [(0.28, (0.26, 0.115, 0.045)), (0.42, (0.62, 0.36, 0.18)), (0.50, (0.86, 0.68, 0.45)), (0.58, (0.55, 0.31, 0.17)), (0.70, (0.93, 0.82, 0.63))]); b = m.n("BsdfDiffuse"); m.metti(b.inputs[0], c); G = palla("gigante", 1.0, m.fine(b.outputs[0]), 192); G.scale = (1, 1, 0.92)
    r = M("anelli"); co = r.n("TexCoord").outputs["Object"]; d = r.vop("LENGTH", co); cb = r.n("CombineXYZ"); r.metti(cb.inputs[0], d); fa = r.rumore(cb.outputs[0], 9.0, 9, 0.74, 1.0); pieno = r.op("MULTIPLY", r.gradino(d, 1.26, 1.42), r.gradino(d, 2.32, 2.28)); buco = r.op("SUBTRACT", 1.0, r.op("MULTIPLY", r.gradino(d, 1.93, 1.945), r.gradino(d, 2.02, 2.005)))
    k = r.op("MULTIPLY", r.op("MULTIPLY", pieno, buco), r.gradino(fa, 0.30, 0.62), clamp=True); co_ = r.mix(r.gradino(fa, 0.35, 0.68), (0.36, 0.25, 0.17), (0.95, 0.85, 0.70)); di = r.n("BsdfDiffuse"); tr = r.n("BsdfTranslucent"); [r.metti(q.inputs[0], co_) for q in (di, tr)]; me = r.n("MixShader"); me.inputs[0].default_value = 0.35; r.t.links.new(di.outputs[0], me.inputs[1]); r.t.links.new(tr.outputs[0], me.inputs[2]); x = r.n("MixShader"); r.metti(x.inputs[0], r.op("MULTIPLY", k, 0.96)); r.t.links.new(r.vetro(), x.inputs[1]); r.t.links.new(me.outputs[0], x.inputs[2])
    bpy.ops.mesh.primitive_plane_add(size=5); an = bpy.context.object; an.data.materials.append(r.fine(x.outputs[0])); C = Vector((X * 0.86, X * 0.34, -X * 0.30)); G.location = an.location = C; tilt = (math.radians(21), math.radians(13), 0); an.rotation_euler = tilt; lune = [(sasso(0.055), 2.75, 12, 0.2), (sasso(0.035), 3.15, 24, 2.6)]
    cam, punta = telecamera((0, 0, 0), C, 70)
    def va(t):
        q = 2 * pi * t / 12; pos = C + Vector((0.55 + 0.22 * sin(q), -9.2, 2.15 + 0.12 * cos(q))); punta(pos, C + Vector((0.05, 0, 0)), math.radians(4)); G.rotation_euler = (tilt[0], tilt[1], t * 0.16)
        from mathutils import Euler
        for o, rr, per, fa_ in lune: b = 2 * pi * t / per + fa_; o.location = C + Euler(tilt).to_matrix() @ Vector((rr * cos(b), rr * sin(b), 0))
    MUOVI.append(va)
else:
    # a un passo dalla superficie: il bordo della stella e i getti di plasma
    cam, punta = telecamera((0, -6.2, 0), (0, 0, 0), 60, 0); MUOVI.append(lambda t: setattr(CIELO, "rotation_euler", cam.rotation_euler)); st = stella(1.0, 1.9, 0.9); corona(1.0, cam, 1.0, 5.0); punta((0.95, -4.4, 0.62), (0.62, 0, 0.60), 0); cam.data.lens = 62; AL = 1.6
    for i, (a, la, al_, sp, pe, sf) in enumerate(((0.72, 0.30, 0.30, .008, 12, .05), (0.73, 0.25, 0.24, .006, 12, .10), (0.71, 0.19, 0.17, .005, 6, .0), (0.74, 0.35, 0.37, .005, 12, .02), (1.32, 0.20, 0.16, .006, 12, .55), (1.31, 0.14, 0.11, .005, 6, .3), (1.33, 0.26, 0.21, .004, 12, .6), (0.22, 0.24, 0.20, .006, 12, .4), (0.23, 0.17, 0.13, .005, 6, .75), (0.21, 0.30, 0.26, .004, 12, .45), (1.02, 0.12, 0.09, .005, 4, .2), (0.48, 0.10, 0.07, .004, 4, .6))): arco(a, la, al_, sp, pe, sf, cam, forza=3.2)
    MUOVI.append(lambda t: setattr(st, "rotation_euler", (0, 0, t * 0.012)))

for f in range(primo, ultimo + 1, passo):
    t = f / FPS
    for presa, v in TEMPO: presa.default_value = v(t)
    for g in MUOVI: g(t)
    s.render.filepath = f"{DOVE}/{SCENA}-tmp.exr"; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(s.render.filepath, check_existing=False); im.colorspace_settings.name = "Non-Color"; a = np.empty(L * H * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); np.save(f"{DOVE}/{SCENA}-{f:04}.npy", a.reshape(H, L, 4)[::-1].astype(np.float16))
os.path.exists(s.render.filepath) and os.unlink(s.render.filepath)
