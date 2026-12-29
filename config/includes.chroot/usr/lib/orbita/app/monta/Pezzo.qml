import QtQuick
import "../ui"

// Un pezzo sulla linea del tempo: si sposta, si accorcia dai bordi, mostra miniature e onda
Item {
    id: pz        // non «z»: dentro i Loader vincerebbe la proprietà z degli oggetti
    property var win
    property var linea
    required property var c
    readonly property var m: win.mat[c.m] || null
    readonly property int riga: linea.rigaDi(c.tr)
    readonly property var tr: linea.tracce[riga] || {}
    readonly property bool suono: tr.t === "a"
    readonly property bool scelto: win.sel.includes(c.id)
    readonly property bool chiusa: !!tr.chiusa
    readonly property string tipo: c.titolo ? "titolo" : suono ? "audio" : m ? m.tipo : "video"
    readonly property color tinta: win.tinte[tipo] || win.tinte.video
    readonly property string nome: c.titolo ? c.titolo.testo.split("\n")[0] || Ui.t("Titolo") : m ? m.nome : "?"
    // mentre si trascina valgono questi, senza toccare il progetto
    property int dA: 0
    property int dN: 0
    property real pesoDa: 0
    readonly property bool mio: linea.muove && scelto
    readonly property real pf: linea.pf
    readonly property int a0: c.a + dA + (mio ? linea.delta : 0)
    readonly property int n0: c.n - dA + dN
    readonly property real da0: Math.max(0, c.da + dA * c.vel)
    readonly property bool inVista: x + width > linea.vx - 200 && x < linea.vx + linea.vw + 200
    x: a0 * pf; width: Math.max(3, n0 * pf)
    y: mio && linea.sola ? linea.yMira : linea.yDi(riga); height: linea.hDi(riga)
    z: mio ? 20 : scelto ? 5 : 1
    visible: inVista && riga >= 0
    opacity: tr.nascosta || (suono && tr.muta) ? 0.45 : 1
    Behavior on y { enabled: pz.mio; NumberAnimation { duration: 90 } }
    Rectangle {
        id: corpo
        anchors.fill: parent; anchors.topMargin: 2; anchors.bottomMargin: 2; anchors.rightMargin: 1
        radius: Math.min(9, width / 2); color: pz.tinta; clip: true
        // miniature
        Loader {
            active: pz.inVista && !pz.suono && pz.m !== null && !pz.m.manca && pz.m.min > 0; anchors.fill: parent; anchors.topMargin: 17
            sourceComponent: Item {
                id: str
                clip: true
                readonly property real tw: height * Math.max(0.5, Math.min(2, (pz.m.w || 16) / Math.max(1, pz.m.h || 9)))
                readonly property int primo: Math.max(0, Math.floor((pz.linea.vx - pz.x) / tw) - 1)
                Repeater {
                    model: Math.max(0, Math.min(Math.ceil(pz.width / str.tw), str.primo + Math.ceil(pz.linea.vw / str.tw) + 3) - str.primo)
                    Image {
                        required property int index
                        readonly property int k: str.primo + index
                        readonly property real quando: (pz.da0 + k * str.tw / pz.pf * pz.c.vel) / Mnt.fps
                        x: k * str.tw; width: str.tw + 1; height: str.height; fillMode: Image.PreserveAspectCrop; asynchronous: true
                        source: { const n = pz.m.tipo === "foto" ? 0 : Math.max(0, Math.min(pz.m.min - 1, Math.floor(quando / Math.max(0.01, pz.m.dur) * pz.m.nmin))); return pz.m.dove + "/m" + (n < 10 ? "0" : "") + n + ".jpg"; }
                    }
                }
            }
        }
        // onda del suono: sotto le miniature nei video, tutta l'altezza nelle tracce audio (mai «asynchronous»: il filo di Qt e Python si aspetterebbero a vicenda, e la finestra si pianterebbe)
        Loader {
            active: pz.inVista && pz.m !== null && pz.m.onda && !pz.c.muto && !pz.m.manca && pz.m.tipo !== "foto"
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: pz.suono ? parent.height - 17 : 15
            sourceComponent: Item {
                id: on
                clip: true
                readonly property real pps: pz.pf * Mnt.fps / pz.c.vel
                readonly property real via: pz.da0 * pz.pf / pz.c.vel
                readonly property int primo: Math.max(0, Math.floor((via + Math.max(0, pz.linea.vx - pz.x)) / 256))
                Rectangle { visible: !pz.suono; anchors.fill: parent; color: Qt.darker(pz.tinta, 1.25) }
                Repeater {
                    model: Math.max(0, Math.min(Math.ceil((on.via + pz.width) / 256), Math.ceil((on.via + pz.linea.vx + pz.linea.vw - pz.x) / 256) + 1) - on.primo)
                    Image { required property int index; readonly property int k: on.primo + index; x: k * 256 - on.via; width: 256; height: on.height; opacity: 0.35 + Math.min(1, pz.c.vol) * 0.6; source: "image://onda/" + pz.c.m + "/" + on.pps.toFixed(3) + "/" + k + "/" + Math.round(on.height) + "/FFFFFF" }
                }
            }
        }
        // dissolvenze: un triangolo scuro
        Repeater { model: [pz.c.fin, pz.c.fout]
            Item { required property int index; required property int modelData; visible: modelData > 0; width: modelData * pz.pf; height: corpo.height; x: index ? corpo.width - width : 0; clip: true
                Rectangle { color: "#8C0B1020"; width: Math.hypot(parent.width, parent.height); height: width; transformOrigin: Item.BottomLeft; x: parent.index ? 0 : 0; y: parent.index ? -height : parent.height - height; rotation: parent.index ? 0 : -Math.atan2(parent.height, parent.width) * 180 / Math.PI; visible: !parent.index }
                Rectangle { color: "#8C0B1020"; width: Math.hypot(parent.width, parent.height); height: width; transformOrigin: Item.BottomLeft; y: -height; rotation: Math.atan2(parent.height, parent.width) * 180 / Math.PI; visible: parent.index === 1 } } }
        Rectangle { width: parent.width; height: 17; color: pz.tinta }
        Row { x: 8; height: 17; spacing: 5
            Ic { visible: pz.c.muto && !pz.suono; anchors.verticalCenter: parent.verticalCenter; name: "volOff"; size: 11; color: "white" }
            Text { anchors.verticalCenter: parent.verticalCenter; width: Math.max(0, corpo.width - 16 - (velo.visible ? velo.width + 5 : 0)); elide: Text.ElideRight; textFormat: Text.PlainText; text: pz.nome; color: "white"; font.family: Ui.font; font.pixelSize: 11; font.weight: Font.Bold }
        }
        Text { id: velo; visible: Math.abs(pz.c.vel - 1) > 0.001 && corpo.width > 70; anchors.right: parent.right; anchors.rightMargin: 9; height: 17; verticalAlignment: Text.AlignVCenter; text: "×" + pz.c.vel.toLocaleString(Ui.loc, "f", 2).replace(/[.,]?0+$/, ""); color: "white"; font.family: Ui.font; font.pixelSize: 11; font.weight: Font.ExtraBold }
        Rectangle { visible: !!pz.m && pz.m.manca; anchors.fill: parent; anchors.topMargin: 17; color: "#B3261E"; Text { anchors.centerIn: parent; visible: parent.width > 60; text: Ui.t("Non c'è più"); color: "white"; font.family: Ui.font; font.pixelSize: 11; font.weight: Font.Bold } }
    }
    Rectangle { visible: pz.scelto; anchors.fill: corpo; anchors.margins: -1; radius: corpo.radius + 1; color: "transparent"; border.width: 3; border.color: Ui.dark ? "#FFD45C" : "#131A26" }
    Rectangle { visible: pz.scelto && pz.width > 26; x: 4; anchors.verticalCenter: parent.verticalCenter; width: 4; height: 18; radius: 2; color: "white" }
    Rectangle { visible: pz.scelto && pz.width > 26; x: parent.width - 9; anchors.verticalCenter: parent.verticalCenter; width: 4; height: 18; radius: 2; color: "white" }
    // passaggio dal pezzo prima
    Rectangle { visible: pz.c.pas !== "" && pz.linea.attaccato(pz.c) && !pz.mio; x: -11; y: (parent.height - 22) / 2 + 6; width: 22; height: 22; radius: 7; color: "white"; border.width: 1; border.color: "#33101828"; z: 6
        Rectangle { visible: pz.c.pas !== "nero"; x: 4; y: 7; width: 9; height: 9; radius: 2; color: Ui.accent; opacity: 0.55 } Rectangle { x: pz.c.pas === "nero" ? 5 : 9; y: pz.c.pas === "nero" ? 5 : 6; width: pz.c.pas === "nero" ? 12 : 9; height: width; radius: 3; color: pz.c.pas === "nero" ? "#101828" : Ui.accent } }
    Tasto { anchors.margins: -1; radius: 9; nome: pz.nome + ", " + pz.win.orario(pz.c.a) + ", " + pz.win.durataBreve(pz.c.n / Mnt.fps); acceso: pz.scelto; onPremuto: pz.win.scegli(pz.c.id, false); onActiveFocusChanged: if (activeFocus) pz.linea.mostra(pz.c.a, pz.c.a + pz.c.n) }

    MouseArea {
        id: ma
        property point da
        property bool tira: false
        property bool gia: false
        anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; preventStealing: true
        cursorShape: pz.chiusa ? Qt.ArrowCursor : tira ? Qt.ClosedHandCursor : Qt.OpenHandCursor
        onPressed: e => { pz.win.base(); da = mapToItem(pz.linea.piano, e.x, e.y); tira = false; gia = pz.scelto; const piu = e.modifiers & (Qt.ControlModifier | Qt.ShiftModifier); if (!gia || piu) pz.win.scegli(pz.c.id, piu); }
        onPositionChanged: e => {
            if (!(e.buttons & Qt.LeftButton) || pz.chiusa) return;
            const q = mapToItem(pz.linea.piano, e.x, e.y);
            if (!tira && Math.hypot(q.x - da.x, q.y - da.y) > 5) { tira = true; pz.linea.cominciaMossa(pz.c); }
            if (tira) pz.linea.mossa(pz.c, q.x - da.x, q.y, e.modifiers & Qt.AltModifier);
        }
        onReleased: e => { if (tira) { tira = false; pz.linea.finisciMossa(pz.c); } else if (e.button === Qt.LeftButton && gia && !(e.modifiers & (Qt.ControlModifier | Qt.ShiftModifier)) && pz.win.sel.length > 1) pz.win.scegli(pz.c.id, false); }
        onCanceled: { tira = false; pz.linea.muove = false; }
        onClicked: e => { if (e.button === Qt.RightButton) { const q = mapToItem(pz.win.contentItem, e.x, e.y); pz.win.menuPezzo(q.x, q.y, pz.c); } }
        onDoubleClicked: Mnt.vai(pz.c.a)
    }
    component Bordo: MouseArea {
        id: bo
        property string lato
        property var lim
        property real x0
        width: Math.min(9, pz.width / 3); height: pz.height; enabled: !pz.chiusa; preventStealing: true; hoverEnabled: true; cursorShape: Qt.SizeHorCursor
        onPressed: e => { pz.win.base(); if (!pz.scelto) pz.win.scegli(pz.c.id, false); lim = Mnt.confini(pz.c.id); x0 = mapToItem(pz.linea.piano, e.x, 0).x; pz.linea.preparaCalamita([pz.c.id]); }
        onPositionChanged: e => {
            if (!pressed) return;
            const d = Math.round((mapToItem(pz.linea.piano, e.x, 0).x - x0) / pz.pf), era = lato === "sx" ? pz.c.a : pz.c.a + pz.c.n;
            const t = Math.max(lim.sx, Math.min(lim.dx, pz.linea.calamita(era + d, e.modifiers & Qt.AltModifier)));
            if (lato === "sx") pz.dA = Math.min(pz.c.n - 1, t - pz.c.a); else pz.dN = Math.max(1 - pz.c.n, t - pz.c.a - pz.c.n);
            pz.linea.dice(t, (lato === "sx" ? -pz.dA : pz.dN) / Mnt.fps);
        }
        onReleased: { const a = pz.dA, n = pz.dN; pz.linea.zitta(); pz.dA = 0; pz.dN = 0; if (a || n) Mnt.bordo(pz.c.id, lato, lato === "sx" ? pz.c.a + a : pz.c.a + pz.c.n + n); }
        onCanceled: { pz.dA = 0; pz.dN = 0; pz.linea.zitta(); }
    }
    Bordo { lato: "sx" }
    Bordo { lato: "dx"; x: pz.width - width }
}
