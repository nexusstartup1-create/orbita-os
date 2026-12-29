import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// Tutte le pagine sul tavolo: si scelgono, si trascinano, si girano, si tolgono
Rectangle {
    id: t
    required property var fin
    property var scelte: ({})                // numero di pagina → true
    property int ultima: 0
    property int qui: 0                      // dove sta la tastiera
    property int mira: -1                    // prima di quale pagina finirebbe quello che si trascina
    property bool tira: false
    property point mano: Qt.point(0, 0)
    readonly property var elenco: Object.keys(scelte).map(Number).filter(i => i < fin.pagine.length).sort((a, b) => a - b)
    color: Ui.dark ? "#121824" : "#E4ECF7"
    function apri(i) { visible = true; const s = {}; s[i] = true; scelte = s; ultima = qui = i; gr.positionViewAtIndex(i, GridView.Center); gr.forceActiveFocus(); }
    function scegli(i, mod) {
        const s = Object.assign({}, mod & (Qt.ControlModifier | Qt.ShiftModifier) ? scelte : {});
        if (mod & Qt.ShiftModifier) for (let j = Math.min(ultima, i); j <= Math.max(ultima, i); j++) s[j] = true;
        else { if (s[i]) delete s[i]; else s[i] = true; ultima = i; }
        qui = i; scelte = s;
    }
    function fila(a, n) { const s = {}; for (let j = 0; j < n; j++) s[a + j] = true; scelte = s; ultima = qui = a; gr.positionViewAtIndex(a, GridView.Contain); }
    function sposta(dove) { const n = elenco.length; if (n) fila(Leg.sposta(elenco, dove), n); }
    function togli() { const a = elenco[0], n = elenco.length; if (!n) return; if (!Leg.togli(elenco)) { fin.di(Ui.t("Almeno una pagina deve restare.")); return; } const q = Math.min(a, fin.pagine.length - 1); fila(q, 1); fin.di(n === 1 ? Ui.t("Pagina tolta. Ctrl+Z la rimette.") : Ui.t("%1 pagine tolte. Ctrl+Z le rimette.", String(n))); }
    function vuole() { const r = [], a = Math.floor(gr.contentY / gr.cellHeight) * gr.fila, b = Math.min(fin.pagine.length, a + (Math.ceil(gr.height / gr.cellHeight) + 1) * gr.fila); for (let i = Math.max(0, a); i < b; i++) r.push(fin.piccola(fin.pagine[i])); return r; }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onClicked: { t.scelte = {}; gr.forceActiveFocus(); } }

    GridView {
        id: gr
        readonly property int fila: Math.max(1, Math.floor(width / 176))
        anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 14; topMargin: 14; bottomMargin: 92
        cellWidth: Math.floor(width / fila); cellHeight: 226; clip: true; boundsBehavior: Flickable.StopAtBounds; interactive: !t.tira
        model: t.fin.pagine.length; cacheBuffer: 240
        onContentYChanged: if (t.fin) t.fin.chiediPresto(); onWidthChanged: if (t.fin) t.fin.chiediPresto(); onHeightChanged: if (t.fin) t.fin.chiediPresto()
        C.ScrollBar.vertical: C.ScrollBar { policy: C.ScrollBar.AsNeeded }
        Accessible.role: Accessible.List; Accessible.name: Ui.t("Pagine")
        Keys.onPressed: e => {
            const n = t.fin.pagine.length, v = { [Qt.Key_Left]: -1, [Qt.Key_Right]: 1, [Qt.Key_Up]: -fila, [Qt.Key_Down]: fila }[e.key]; e.accepted = true;
            if (v !== undefined && e.modifiers & Qt.AltModifier) { const a = t.elenco[0], b = t.elenco[t.elenco.length - 1]; if (a !== undefined) t.sposta(v < 0 ? Math.max(0, a + v) : Math.min(n, b + 1 + v)); }
            else if (v !== undefined) { const i = Math.max(0, Math.min(n - 1, t.qui + v)); if (e.modifiers & Qt.ShiftModifier) t.scegli(i, Qt.ShiftModifier); else { t.scelte = { [i]: true }; t.ultima = t.qui = i; } positionViewAtIndex(i, GridView.Contain); }
            else if (e.key === Qt.Key_Delete || e.key === Qt.Key_Backspace) t.togli();
            else if (e.key === Qt.Key_A && e.modifiers & Qt.ControlModifier) { const s = {}; for (let i = 0; i < n; i++) s[i] = true; t.scelte = s; }
            else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) t.fin.lasciaTavolo(t.qui);
            else if (e.key === Qt.Key_Escape) t.fin.lasciaTavolo(-1);
            else e.accepted = false;
        }
        delegate: Item {
            id: c
            required property int index
            readonly property var p: t.fin.pagine[index] || null
            readonly property bool scelta: t.scelte[index] === true
            readonly property string chiave: p ? t.fin.piccola(p) : ""
            property string vista: ""
            function guarda() { vista = chiave !== "" && Leg.ce(chiave) ? chiave : ""; }
            onChiaveChanged: guarda()
            Component.onCompleted: guarda()
            Connections { target: Leg; function onVisto(k, ok) { if (ok && k === c.chiave) c.vista = k; } }
            width: gr.cellWidth; height: gr.cellHeight; opacity: t.tira && scelta ? .35 : 1
            Accessible.role: Accessible.ListItem; Accessible.name: Ui.t("Pagina %1", String(index + 1)); Accessible.selected: scelta
            Rectangle { anchors.fill: parent; anchors.margins: 5; radius: 16; color: c.scelta ? Ui.alpha(Ui.accent, .16) : m.containsMouse ? Ui.hover : "transparent"; border.width: c.scelta ? 2 : gr.activeFocus && t.qui === c.index ? 1 : 0; border.color: Ui.accent }
            Item {
                id: posto
                anchors.horizontalCenter: parent.horizontalCenter; y: 14; width: 132; height: 168
                readonly property bool storta: c.p !== null && c.p.g % 180 !== 0
                readonly property real pw: c.p ? c.p.w : 1
                readonly property real ph: c.p ? c.p.h : 1
                readonly property real k: Math.min(width / (storta ? ph : pw), height / (storta ? pw : ph))
                Rectangle { anchors.centerIn: parent; width: posto.pw * posto.k; height: posto.ph * posto.k; rotation: c.p ? c.p.g : 0; color: "white"; border.width: 1; border.color: Ui.dark ? "#0A0E16" : "#BFCDE0"; Behavior on rotation { RotationAnimation { duration: 180; direction: RotationAnimation.Shortest } }
                    Image { anchors.fill: parent; anchors.margins: 1; source: c.vista !== "" ? "image://leggio/" + c.vista : ""; cache: false; smooth: true; mipmap: true } }
            }
            Text { anchors.horizontalCenter: parent.horizontalCenter; y: 190; text: String(c.index + 1); color: c.scelta ? Ui.accent : Ui.muted; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
            Rectangle { visible: t.tira && t.mira === c.index; x: -3; y: 14; width: 5; height: 172; radius: 3; color: "#FF7A1A" }
            Rectangle { visible: t.tira && t.mira === c.index + 1 && ((c.index + 1) % gr.fila === 0 || c.index === t.fin.pagine.length - 1); anchors.right: parent.right; anchors.rightMargin: -2; y: 14; width: 5; height: 172; radius: 3; color: "#FF7A1A" }
            MouseArea {
                id: m
                property point da
                anchors.fill: parent; anchors.margins: 5; hoverEnabled: true; preventStealing: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
                onPressed: e => { gr.forceActiveFocus(); da = Qt.point(e.x, e.y); if (e.button === Qt.RightButton && !c.scelta) t.scegli(c.index, 0); }
                onPositionChanged: e => {
                    if (!(pressedButtons & Qt.LeftButton) || !t.fin.puo) return;
                    if (!t.tira) { if (Math.hypot(e.x - da.x, e.y - da.y) < 8) return; if (!c.scelta) { t.scelte = { [c.index]: true }; t.ultima = t.qui = c.index; } t.tira = true; }
                    t.mano = mapToItem(t, e.x, e.y); t.punta();
                }
                onReleased: e => { if (t.tira) { t.tira = false; if (t.mira >= 0) t.sposta(t.mira); t.mira = -1; } else if (e.button === Qt.RightButton) t.menu(mapToItem(null, e.x, e.y)); else t.scegli(c.index, e.modifiers); }
                onDoubleClicked: t.fin.lasciaTavolo(c.index)
                onCanceled: { t.tira = false; t.mira = -1; }
            }
        }
    }
    function punta() { const x = mano.x - gr.x, y = mano.y - gr.y + gr.contentY, r = Math.max(0, Math.floor(y / gr.cellHeight)), col = Math.max(0, Math.min(gr.fila, Math.round(x / gr.cellWidth))); mira = Math.max(0, Math.min(fin.pagine.length, r * gr.fila + col)); }
    Timer { interval: 16; repeat: true; running: t.tira && (t.mano.y < 50 || t.mano.y > t.height - 130); onTriggered: { gr.contentY = Math.max(-gr.topMargin, Math.min(Math.max(-gr.topMargin, gr.contentHeight + gr.bottomMargin - gr.height), gr.contentY + (t.mano.y < 50 ? -9 : 9))); t.punta(); } }
    Rectangle { visible: t.tira; x: t.mano.x + 12; y: t.mano.y + 10; width: q.implicitWidth + 24; height: 30; radius: 15; color: Ui.accent; Text { id: q; anchors.centerIn: parent; text: t.elenco.length === 1 ? Ui.t("Pagina %1", String(t.elenco[0] + 1)) : Ui.t("%1 pagine", String(t.elenco.length)); color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold } }

    function menu(p) {
        const n = elenco.length > 0, v = [];
        if (fin.puo) v.push([Ui.t("Ruota a destra"), "rotate", () => Leg.gira(elenco, 90)], [Ui.t("Ruota a sinistra"), "undo", () => Leg.gira(elenco, 270)]);
        v.push([Ui.t("Estrai in un nuovo PDF"), "open", () => Leg.estrai(elenco)]);
        if (fin.puo) v.push(null, [Ui.t("Aggiungi pagine qui dopo…"), "plus", () => fin.scegliDaAggiungere((elenco[elenco.length - 1] ?? -1) + 1)], [Ui.t("Togli"), "trash", () => togli(), true]);
        if (n) fin.menu.show(p.x, p.y, v);
    }
    // ── azioni ──
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 16
        width: az.implicitWidth + 20; height: 54; radius: 27; color: Ui.card; border.width: 1; border.color: Ui.line
        MouseArea { anchors.fill: parent }
        Row {
            id: az
            anchors.centerIn: parent; spacing: 2
            Attrezzo { icona: "rotate"; nome: Ui.t("Ruota a destra"); enabled: t.fin.puo && t.elenco.length > 0; opacity: enabled ? 1 : .35; onClicked: Leg.gira(t.elenco, 90) }
            Attrezzo { icona: "trash"; nome: Ui.t("Togli"); lettera: Ui.t("Canc"); enabled: t.fin.puo && t.elenco.length > 0; opacity: enabled ? 1 : .35; onClicked: t.togli() }
            Attrezzo { icona: "open"; nome: Ui.t("Estrai in un nuovo PDF"); enabled: t.elenco.length > 0 && Leg.dati.copia === true; opacity: enabled ? 1 : .35; onClicked: Leg.estrai(t.elenco) }
            Attrezzo { icona: "grid"; nome: Ui.t("Dividi in più file"); enabled: t.fin.pagine.length > 1 && Leg.dati.copia === true; opacity: enabled ? 1 : .35; onClicked: t.fin.chiediDividi() }
            Item { width: 6; height: 1 }
            Btn { anchors.verticalCenter: parent.verticalCenter; icon: "plus"; text: t.width > 520 ? Ui.t("Aggiungi PDF o foto") : Ui.t("Aggiungi"); enabled: t.fin.puo; onClicked: t.fin.scegliDaAggiungere(t.elenco.length ? t.elenco[t.elenco.length - 1] + 1 : t.fin.pagine.length) }
            Item { width: 4; height: 1 }
            Btn { anchors.verticalCenter: parent.verticalCenter; main: true; text: Ui.t("Fatto"); onClicked: t.fin.lasciaTavolo(-1) }
        }
    }
}
