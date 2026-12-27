# scrive() venti volte di fila in una finestra: devono arrivare tutte, una volta sola e in ordine (SOLO=incolla)
cat > /tmp/campo.qml <<'X'
import QtQuick
import Quickshell
import Quickshell.Io
ShellRoot { FloatingWindow { implicitWidth: 700; implicitHeight: 200; TextEdit { id: t; anchors.fill: parent; focus: true; font.pixelSize: 18; wrapMode: TextEdit.Wrap; onTextChanged: f.setText(text) } }
    FileView { id: f; path: "/tmp/dettato"; atomicWrites: false } }
X
qs -p /tmp/campo.qml >/dev/null 2>&1 & sleep 2.5
printf 'roba mia' | wl-copy; sleep .3
cat > /tmp/i.py <<'X'
import importlib.machinery, importlib.util, time
l = importlib.machinery.SourceFileLoader("v", "/usr/local/bin/orbita-astro"); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("v", l)); l.exec_module(m)
for i in range(20): t = time.time(); r = m.scrivi(f"così {i} "); print(i, r, round(time.time() - t, 2), repr(open("/tmp/dettato").read()[-12:]) if __import__("os").path.exists("/tmp/dettato") else "niente", flush=True)
X
python3 -B /tmp/i.py; sleep .5; a=$(cat /tmp/dettato); b=$(for i in $(seq 0 19); do printf 'così %s ' $i; done); [ "$a" = "$b" ]; verifica "venti dettature di fila arrivano tutte" $?; [ "$(wl-paste -n)" = 'roba mia' ]; verifica "gli appunti tornano com'erano" $?
