"""L'oggetto 3D di Onda: un registratorino con la voce che esce in rilievo.   blender -b -P strumenti/onda3d.py -- USCITA     poi  python3 strumenti/onda-monta.py USCITA"""
import os
_p = os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(_p, "app3d.py")).read().split("\nNUOVI = {")[0].replace("os.path.abspath(__file__)", "os.path.join(_p, 'app3d.py')"))
def onda():
    lastra(-.8, T, .8, .64, .24, -.2, .4, NOTTE(), .08); lastra(-.68, -.36, .68, .53, .15, .19, .04, V("DCE8FA", .6, .1), .015)
    for i, (h, m) in enumerate(((.17, CIELO), (.36, BLU), (.62, ARANCIO), (.44, BLU), (.26, CIELO), (.12, BLU))): x = -.5 + i * .2; lastra(x - .062, .085 - h / 2 - .06, x + .062, .085 + h / 2 + .06, .061, .2, .17, m(), .045)
    tondo(-.45, -.55, .11, .19, .1, ARANCIO(), .04); lastra(-.2, -.605, .28, -.495, .05, .19, .07, CIELO(), .025); tondo(.52, -.55, .085, .19, .08, BIANCO(), .03)
_a = sys.argv[sys.argv.index("--") + 1]; camera(ombra=False)
with gira(0, -17, 0, 1, (0, 0, 0)): onda()
s = bpy.context.scene; s.render.resolution_x = s.render.resolution_y = int(os.environ.get("LATO", 768)); s.render.film_transparent = True; s.render.filepath = os.path.join(_a, "onda.png"); bpy.ops.render.render(write_still=True)
