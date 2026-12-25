# La shell non deve cadere quando le icone vengono eliminate nello stesso istante in cui il launcher si chiude (SOLO=crash)
echo "— stabilità —"
cad() { cat /uscita/qs2.log 2>/dev/null | tr -d "\0" | grep -ac "has crashed"; }
mkdir -p ~/.local/share/applications
for i in $(seq 100 145); do printf '[Desktop Entry]\nType=Application\nName=Prova %s\nExec=true\nIcon=orbita-file\n' $i > ~/.local/share/applications/prova$i.desktop; done
Q=~/.config/quickshell/orbita; kill $(for p in /proc/[0-9]*; do tr '\0' ' ' < $p/cmdline 2>/dev/null | grep -q "^qs -c orbita $" && echo ${p#/proc/}; done); sleep 1
python3 - <<'X'
import os
q=os.path.expanduser("~/.config/quickshell/orbita/")
s=open(q+"Launcher.qml").read(); s=s.replace("    readonly property var apps: {","    property int giro: 0\n    readonly property var apps: {\n        giro;",1); open(q+"Launcher.qml","w").write(s)
s=open(q+"shell.qml").read(); s=s.replace("    Launcher { shell: orbita }","    Launcher { id: lanc; shell: orbita }",1)
s=s.replace("        function launcher(): void {","        function prova(k: int): void { if (k === 0) { lanc.giro++; orbita.launcherOpen = false; } else if (k === 1) { orbita.launcherOpen = false; lanc.giro++; } else lanc.giro++; }\n        function launcher(): void {",1); open(q+"shell.qml","w").write(s)
X
( qs -c orbita >/uscita/qs2.log 2>&1 & ); sleep 5
N=("e launcher chiuso insieme" "subito dopo la chiusura" "a launcher aperto")
for k in 0 1 2; do
  for i in 1 2 3 4; do ipc launcher; sleep 0.7; ipc prova $k; sleep 0.6; [ $k = 2 ] && { ipc launcher; sleep 0.4; ipc prova 2; sleep 0.4; }; done >/dev/null 2>&1
  [ "$(cad)" = 0 ] && stato | grep -q '"launcher"'; r=$?; verifica "icone cambiate ${N[$k]}: la shell resta su" $r
  [ $r = 0 ] || { ( qs -c orbita >/uscita/qs2.log 2>&1 & ); sleep 5; }
done
