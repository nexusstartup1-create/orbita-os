import QtQuick
import QtQuick.Window

// A schermo intero: frecce, spazio o clic per andare avanti, Esc per uscire, N per gli appunti con l'orologio
Window {
    id: p
    property int ora: 0
    property int prima: -1
    property var quadri: ({})
    property var testi: ({})
    property bool note: false
    property double inizio: 0
    property int secondi: 0
    readonly property var viste: Uff.parti.map((x, i) => x.visibile ? i : -1).filter(i => i >= 0)
    flags: Qt.Window; color: "black"; visible: false
    function parti(n) { quadri = {}; testi = {}; note = false; inizio = Date.now(); prima = -1; ora = viste.includes(n) ? n : viste[0] || 0; visibility = Window.FullScreen; visible = true; chiedi(ora); requestActivate(); tasti.forceActiveFocus(); }
    function chiedi(n) { const w = Math.round(width * Screen.devicePixelRatio) || 1920, h = Math.round(height * Screen.devicePixelRatio) || 1080; if (n >= 0 && n < Uff.parti.length) { Uff.proietta(n, w, h); Uff.appunti(n); } }
    function vai(d) { const i = viste.indexOf(ora) + d; if (i < 0) return; if (i >= viste.length) { visible = false; return; } prima = ora; ora = viste[i]; if (!quadri[ora]) chiedi(ora); entra.restart(); if (i + 1 < viste.length && !quadri[viste[i + 1]]) chiedi(viste[i + 1]); }
    Connections { target: Uff; enabled: p.visible
        function onFotogramma(n, u) { const q = Object.assign({}, p.quadri); q[n] = u; p.quadri = q; if (n === p.ora) { const i = p.viste.indexOf(n); if (i + 1 < p.viste.length && !p.quadri[p.viste[i + 1]]) p.chiedi(p.viste[i + 1]); } }
        function onAppuntiPronti(n, t) { const q = Object.assign({}, p.testi); q[n] = t; p.testi = q; } }
    Image { anchors.fill: parent; fillMode: Image.PreserveAspectFit; source: p.prima >= 0 ? p.quadri[p.prima] || "" : ""; cache: false; smooth: true }
    Image { id: su; anchors.fill: parent; fillMode: Image.PreserveAspectFit; source: p.quadri[p.ora] || ""; cache: false; smooth: true; NumberAnimation on opacity { id: entra; from: 0; to: 1; duration: 320; easing.type: Easing.OutCubic; running: false } }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; hoverEnabled: true; cursorShape: fermo.running ? Qt.ArrowCursor : Qt.BlankCursor; onPositionChanged: fermo.restart(); onClicked: m => p.vai(m.button === Qt.RightButton ? -1 : 1); Timer { id: fermo; interval: 1800 } }
    Item { id: tasti; focus: true; Keys.onPressed: e => { e.accepted = true; switch (e.key) { case Qt.Key_Right: case Qt.Key_Down: case Qt.Key_Space: case Qt.Key_PageDown: case Qt.Key_Return: p.vai(1); break; case Qt.Key_Left: case Qt.Key_Up: case Qt.Key_PageUp: case Qt.Key_Backspace: p.vai(-1); break; case Qt.Key_N: p.note = !p.note; break; case Qt.Key_Escape: case Qt.Key_Q: p.visible = false; break; default: e.accepted = false; } } }
    Timer { interval: 500; repeat: true; running: p.visible && p.note; onTriggered: p.secondi = (Date.now() - p.inizio) / 1000 }
    Rectangle { visible: p.note; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 34; width: Math.min(860, parent.width - 80); height: nt.implicitHeight + 66; radius: 26; color: Qt.rgba(0.04, 0.08, 0.17, 0.92); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12)
        Text { x: 26; y: 18; text: Math.floor(p.secondi / 60) + ":" + String(Math.floor(p.secondi % 60)).padStart(2, "0"); color: "#7AB8FF"; font.family: "Space Grotesk"; font.pixelSize: 17; font.weight: Font.Bold }
        Text { anchors.right: parent.right; anchors.rightMargin: 26; y: 18; text: (p.viste.indexOf(p.ora) + 1) + " / " + p.viste.length; color: "#8FA3C4"; font.family: "Manrope"; font.pixelSize: 15; font.weight: Font.Bold }
        Text { id: nt; x: 26; y: 46; width: parent.width - 52; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: p.testi[p.ora] || "—"; color: "white"; font.family: "Manrope"; font.pixelSize: 19; lineHeight: 1.25 } }
}
