"""Sfondi di Orbita in 3D opaco, di giorno e di notte.  Blender -b -P strumenti/sfondi3d.py -- CARTELLA [nome…]   (LATO=larghezza, CAMPIONI)"""
import bpy, math, os, sys
A = sys.argv[sys.argv.index("--") + 1:]; OUT = A[0]; LARGO = int(os.environ.get("LATO", 2560))
lin = lambda h: tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))) + (1,)
def mat(c, c2=None, rough=.75, emit=0):
    m = bpy.data.materials.new("m"); m.use_nodes = True; n = m.node_tree; b = n.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = .2
    if c2:                                                          # sfumatura morbida dall'alto (c) al basso (c2)
        t = n.nodes.new("ShaderNodeTexCoord"); s = n.nodes.new("ShaderNodeSeparateXYZ"); r = n.nodes.new("ShaderNodeValToRGB"); n.links.new(t.outputs["Generated"], s.inputs[0]); n.links.new(s.outputs[1], r.inputs[0]); n.links.new(r.outputs[0], b.inputs["Base Color"])
        r.color_ramp.elements[0].color = lin(c2); r.color_ramp.elements[1].color = lin(c); r.color_ramp.interpolation = "EASE"
    else: b.inputs["Base Color"].default_value = lin(c)
    if emit: b.inputs["Emission Color"].default_value = lin(c); b.inputs["Emission Strength"].default_value = emit
    return m
def ball(x, y, z, r, m): bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=80, radius=r, location=(x, y, z)); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o
def arc(r, w, m, a0=0, a1=360, loc=(0, 0, 0), rot=(0, 0, 0), flat=1.0, n=260):
    c = bpy.data.curves.new("c", "CURVE"); c.dimensions = "3D"; c.bevel_depth = w; c.bevel_resolution = 14; full = a1 - a0 >= 360; k = n if full else n + 1; s = c.splines.new("POLY"); s.points.add(k - 1); s.use_cyclic_u = full; c.use_fill_caps = True
    for i in range(k): a = math.radians(a0 + (a1 - a0) * i / n); s.points[i].co = (r * math.cos(a), r * math.sin(a), 0, 1)
    o = bpy.data.objects.new("a", c); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(v) for v in rot]; o.scale.z = flat; c.materials.append(m)
    if not full:
        for a in (a0, a1): b = ball(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0, w, m); b.parent = o
    return o
def disc(x, y, z, r, h, m, bev=.05):
    bpy.ops.mesh.primitive_cylinder_add(vertices=300, radius=r, depth=h, location=(x, y, z)); o = bpy.context.object; b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 6; bpy.ops.object.shade_smooth_by_angle(angle=.6); o.data.materials.append(m); return o
def wall(m): bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); bpy.context.object.data.materials.append(m)
def light(x, y, z, p, s, c="FFFFFF"):
    bpy.ops.object.light_add(type="AREA", location=(x, y, z)); o = bpy.context.object; o.data.energy = p; o.data.size = s; o.data.color = lin(c)[:3]; d = -o.location; o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
def scene(night):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.render.resolution_x, s.render.resolution_y = LARGO, LARGO * 9 // 16; s.cycles.samples = int(os.environ.get("CAMPIONI", 90)); s.cycles.use_denoising = True; s.view_settings.view_transform = "Standard"
    p = bpy.context.preferences.addons["cycles"].preferences
    try: p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; s.cycles.device = "GPU"
    except Exception: pass
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = lin("8FB4FF" if night else "EAF3FF"); w.node_tree.nodes["Background"].inputs[1].default_value = .5 if night else .62
    light(-6, 7, 10, 1000 if night else 900, 5, "FFF1E2" if night else "FFF6EA")
    bpy.ops.object.camera_add(location=(0, 0, 20)); c = bpy.context.object; c.data.type = "ORTHO"; c.data.ortho_scale = 16; s.camera = c; return c
# colori: (giorno, notte)
K = dict(muro=("DCE9F8", "0B1738"), chiaro=("FFFFFF", "C9DAFF"), blu=("4AA0FF", "3B86F5"), blu2=("1449C9", "0D2F8F"), aran=("FF9A2E", "FF8A1E"), cielo=("9CCBFF", "2A5CC4"), navy=("17357F", "16306E"))
def segno(n):
    c = lambda k: K[k][n]; wall(mat(c("muro"))); u = 2.25; at = (0, .35, 1.1)
    arc(u, .3, mat(c("chiaro")), 72, 378, at); ball(at[0], at[1], at[2], 1.1, mat(c("blu"), c("blu2"))); m = math.radians(45)
    ball(at[0] + u * math.cos(m), at[1] + u * math.sin(m), at[2], .47, mat(c("aran")))
def orbite(n):
    # gradini tondi come una cava attorno al pianeta, con le palline che ci corrono dentro
    wall(mat(K["muro"][n])); G = ("E9F2FC", "D3E5F9", "B4D3F6", "86B6F2", "4E90EC", "2466D8") if not n else ("0E1C44", "10234F", "132C66", "173881", "1D48A3", "2560CB"); x, y = 3.1, -1.4
    for i, g in enumerate(G): disc(x, y, .16 + i * .34, 8.6 - i * 1.35, .34, mat(g))
    ball(x, y, 2.75, 1.05, mat(K["aran"][n], "F0650F")); z = lambda i: .33 + i * .34
    for i, a, r, k in ((0, 152, .34, "chiaro"), (2, 118, .42, "blu"), (3, 205, .27, "chiaro"), (1, 74, .25, "navy")): R = 8.6 - i * 1.35 - .68; ball(x + R * math.cos(math.radians(a)), y + R * math.sin(math.radians(a)), z(i) + r, r, mat(K[k][n]))
def anelli(n):
    c = lambda k: K[k][n]; wall(mat(c("muro"))); L = (3.4, -2.2, 3.6); ball(*L, 3.5, mat(c("blu"), c("blu2")))
    for r, w, k in ((5.0, .2, "chiaro"), (5.75, .34, "aran"), (6.6, .16, "cielo")): arc(r, w, mat(c(k)), 0, 360, L, (62, 0, 24), .4)
    ball(-4.6, 2.3, 1.6, .62, mat(c("chiaro"))); ball(-6.1, -2.6, 1.1, .26, mat(c("aran"))); ball(-1.9, 3.5, 1.2, .2, mat(c("cielo")))
def alba(n):
    # il pianeta visto da vicino, con il bordo che prende la luce, e la luna che sorge
    c = lambda k: K[k][n]; wall(mat(c("muro")))
    for i, k in enumerate((("F4F8FE", "E2EDFA", "CBDFF7"), ("0D1B42", "10214F", "132860"))[n]): disc(0, -9.2, .1 + i * .2, 13.2 - i * 1.15, .2, mat(k), .03)
    ball(0, -11.6, -4.2, 12.6, mat(c("blu"), c("blu2"))); ball(2.4, 1.05, 1.6, .85, mat(c("aran"), "F0650F")); ball(-4.2, 2.1, 1.0, .24, mat(c("chiaro")))
ALL = dict(segno=segno, orbite=orbite, anelli=anelli, alba=alba)
for name in A[1:] or ALL:
    for n in (0, 1):
        scene(n); ALL[name](n); r = bpy.context.scene.render; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 90; r.filepath = os.path.join(OUT, f"{name}-{('giorno', 'notte')[n]}.jpg"); bpy.ops.render.render(write_still=True)
