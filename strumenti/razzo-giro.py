"""Il razzo degli aggiornamenti che gira su sé stesso: 48 pose, illuminate anche dal fuoco dei motori.
  Blender -b -P strumenti/razzo-giro.py -- USCITA      poi   python3 strumenti/razzo-giro-monta.py USCITA"""
import os, sys, math
_q = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_q, "app3d.py")).read().split("for n in ONLY or TUTTI:")[0])
POSE = int(os.environ.get("POSE", 48))
camera(ombra=False, alto=17); s = bpy.context.scene
with gira(0, 0, 0, 1, (0, 0, 0)): razzo_dritto()
perno = [o for o in bpy.data.objects if o.type == "EMPTY" and not o.parent][0]; perno.rotation_mode = "XYZ"
def scatta(n, lato): s.render.resolution_x = s.render.resolution_y = lato; s.render.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True)
scatta("freddo", 1024)
# la luce del fuoco, da sotto e da davanti
for loc, size, p, c in (((0, -2.2, 1.1), .8, 150, (1, .42, .10)), ((-1.3, -1.9, .4), .8, 45, (1, .5, .16))):
    d = bpy.data.lights.new("f", "AREA"); d.size = size; d.energy = p; d.color = c; o = bpy.data.objects.new("f", d); s.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, -.2, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
scatta("caldo", 1024); s.cycles.samples = 64
for i in range(POSE): perno.rotation_euler = (0, math.tau * i / POSE, 0); scatta("g%02d" % i, 768)
