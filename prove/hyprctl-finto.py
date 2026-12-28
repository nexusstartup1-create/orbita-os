#!/usr/bin/python3
# hyprctl finto sopra sway, per le prove di Astro
import json, subprocess, sys
a=sys.argv[1:]
def sm(*x): return json.loads(subprocess.run(["swaymsg","-r",*x],capture_output=True,text=True).stdout or "null")
def nodi(n,o=None):
    for k in n.get("nodes",[])+n.get("floating_nodes",[]):
        if k.get("pid") and k.get("type") in("con","floating_con"): o.append(k)
        nodi(k,o)
    return o
def c(k): r,w=k["rect"],k["window_rect"]; return {"address":str(k["id"]),"class":k.get("app_id") or "","title":k["name"] or "","pid":k["pid"],"at":[r["x"]+w["x"],r["y"]+w["y"]+0],"size":[w["width"],w["height"]],"mapped":True,"focusHistoryID":0 if k["focused"] else 1}
if "clients" in a: print(json.dumps([c(k) for k in nodi(sm("-t","get_tree"),[])]))
elif "activewindow" in a: print(json.dumps(next((c(k) for k in nodi(sm("-t","get_tree"),[]) if k["focused"]),{})))
elif "monitors" in a: print(json.dumps([{"x":0,"y":0,"width":1440,"height":900,"scale":1,"focused":True}]))
elif "cursorpos" in a: print('{"x":700,"y":20}')
elif "focuswindow" in a: subprocess.run(["swaymsg","[con_id=%s] focus"%a[-1].split(":")[1]])
elif "keyword" in a: open("/tmp/chiamate","a").write("hyprctl "+" ".join(a)+"\n"); print("ok")
else: open("/tmp/chiamate","a").write("hyprctl "+" ".join(a)+"\n"); print("ok" if "goccia" not in " ".join(a) else "no")
