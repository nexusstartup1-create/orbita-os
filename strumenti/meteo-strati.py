"""Dalle icone del meteo (icone_meteo.blend, fatto da strumenti/icone-meteo.py) ai pezzi che MeteoIcona.qml muove: stessa camera e stesse luci dell'icona intera, un pezzo per volta.
  blender -b --disable-autoexec icone_meteo.blend -P strumenti/meteo-strati.py -- USCITA [icona…]"""
import bpy, json, os, sys
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
OUT, *SOLO = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(OUT, exist_ok=True)
S = bpy.context.scene; co = S.camera; cam = co.data; rig = bpy.data.objects["Studio"]
S.render.resolution_x = S.render.resolution_y = 512; S.cycles.samples = 64; S.cycles.use_denoising = True; S.render.film_transparent = True
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
for d in p.devices: d.use = d.type == "METAL"
S.cycles.device = "GPU"
base = lambda o: o.name.split(".")[0]
INSIEME = {"Raggio": "raggi", "Arco": "arco"}          # i pezzi che si muovono insieme
centri = {}
for c in S.collection.children:
    if c.name == "Studio" or SOLO and c.name not in SOLO: continue
    for k in S.collection.children: k.hide_render = k is not c and k.name != "Studio"
    cam.shift_x = cam.shift_y = 0; cam.lens = 85; rig.location = bpy.data.objects["ICONA_" + c.name].location; bpy.context.view_layer.update()
    vista = lambda o: np.array([world_to_camera_view(S, co, o.matrix_world @ v.co)[:2] for v in o.data.vertices])
    pezzi = [o for o in c.objects if o.type == "MESH"]; uv = np.concatenate([vista(o) for o in pezzi]); a, b = uv.min(0), uv.max(0); k = .88 / max(b - a); cam.lens = 85 * k; cam.shift_x, cam.shift_y = ((a + b) / 2 - .5) * k
    bpy.context.view_layer.update(); luce = [o for o in c.objects if o.type == "LIGHT"]; gruppi, conta = {}, {}
    for o in pezzi:
        n = INSIEME.get(base(o))
        if not n: n = base(o).lower().replace(" ", "-"); conta[n] = conta.get(n, 0) + 1; n += "" if conta[n] == 1 else str(conta[n])
        gruppi.setdefault(n, []).append(o)
    if luce: gruppi["lampo"] = gruppi["nuvola"]          # la nuvola illuminata da dentro
    for n, g in gruppi.items():
        for o in pezzi: o.hide_render = o not in g
        for l in luce: l.hide_render = n not in ("lampo", "fulmine"); l.data.energy = 119 if n == "lampo" else 9
        v = np.concatenate([vista(o) for o in g]); m = (v.min(0) + v.max(0)) / 2; centri[f"{c.name}/{n}"] = [round(float(m[0]), 3), round(1 - float(m[1]), 3)]
        S.render.filepath = os.path.join(OUT, f"{c.name}.{n}.png"); bpy.ops.render.render(write_still=True)
print("CENTRI " + json.dumps(centri))
