import QtQuick
import "../ui"

// La tavolozza: tinta piena o sfumatura, trasparenza, colori del disegno.  apri(chi, vernice, dove, funzione)
Item {
    id: v
    anchors.fill: parent; visible: false; z: 70
    property var ora: null                       // la vernice che si sta cambiando
    property var fn: null
    property int tappa: 0
    property real h: 0
    property real s: 0
    property real l: 0
    property real alfa: 1
    property string titolo
    property bool nessuno: true
    property Item da: null
    readonly property color tinta: Qt.hsva(h, s, l, 1)
    readonly property var base: ["#1F7CF0", "#7652F0", "#DB3F78", "#E2434A", "#EA6A0C", "#FFB91F", "#14995A", "#12A5A5", "#101828", "#3B4658", "#6B7789", "#A9B6C9", "#DCE6F3", "#FFFFFF", "#F7E7CE", "#8A5A3B"]
    function apri(t, x, y, vernice, puoNessuno, f) { titolo = t; nessuno = puoNessuno; fn = f; ora = vernice; tappa = 0; leggi(); da = Window.activeFocusItem; visible = true; box.x = Math.max(8, x - box.width - 10); box.y = Math.max(8, Math.min(y - 60, height - box.height - 8)); chiusura.forceActiveFocus(); }
    function via() { if (!visible) return; visible = false; win.allaTela(); }
    function leggi() {
        if (!ora) return;
        const q = ora.t === "pieno" ? [0, ora.c, ora.a] : ora.s[Math.min(tappa, ora.s.length - 1)], c = Qt.color(q[1]);
        if (Qt.colorEqual(c, tinta)) { alfa = q[2]; return; }
        if (c.hsvHue >= 0) h = c.hsvHue; s = c.hsvSaturation; l = c.hsvValue; alfa = q[2];
    }
    function manda(x) { ora = x; fn(x); }
    function colora() {
        const c = String(tinta), a = Number(alfa.toFixed(3));
        if (!ora || ora.t === "pieno") manda({ t: "pieno", c: c, a: a });
        else { const st = ora.s.map(x => x.slice()); st[tappa] = [st[tappa][0], c, a]; manda(Object.assign({}, ora, { s: st })); }
    }
    function daHex(t) { if (/^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.test(t.trim())) { const c = Qt.color((t.trim()[0] === "#" ? "" : "#") + t.trim()); if (c.hsvHue >= 0) h = c.hsvHue; s = c.hsvSaturation; l = c.hsvValue; colora(); } }
    function tipo(t) {
        const uno = !ora ? { c: "#1F7CF0", a: 1 } : ora.t === "pieno" ? ora : { c: ora.s[0][1], a: ora.s[0][2] };
        if (t === "") manda(null);
        else if (t === "pieno") manda({ t: "pieno", c: String(uno.c), a: uno.a });
        else manda({ t: t, s: ora && ora.s ? ora.s : [[0, String(uno.c), uno.a], [1, String(Qt.lighter(uno.c, 1.7)), uno.a]], p: t === "lin" ? [0.5, 0, 0.5, 1] : [0.5, 0.5, 1, 0.5], gm: [1, 0, 0, 1, 0, 0] });
        tappa = 0; leggi();
    }
    function gira(g) { const a = (g - 90) * Math.PI / 180, x = Math.cos(a) / 2, y = Math.sin(a) / 2; manda(Object.assign({}, ora, { p: [0.5 - x, 0.5 - y, 0.5 + x, 0.5 + y], gm: [1, 0, 0, 1, 0, 0] })); }
    readonly property int gradi: { if (!ora || ora.t !== "lin") return 0; const m = ora.gm, p = ora.p, X = (x, y) => [m[0] * x + m[2] * y, m[1] * x + m[3] * y], a = X(p[2] - p[0], p[3] - p[1]); return (Math.round(Math.atan2(a[1], a[0]) * 180 / Math.PI) + 450) % 360; }

    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onPressed: v.via(); onWheel: {} }
    Rectangle {
        id: box
        width: 268; height: col.implicitHeight + 28; radius: 20; color: Ui.card; border.width: 1; border.color: Ui.line
        Accessible.role: Accessible.Dialog; Accessible.name: v.titolo
        Item { id: chiusura; Keys.onEscapePressed: v.via() }
        Keys.onEscapePressed: v.via()
        MouseArea { anchors.fill: parent }
        Column {
            id: col
            x: 14; y: 14; width: parent.width - 28; spacing: 11
            Item { width: parent.width; height: 26
                Text { anchors.verticalCenter: parent.verticalCenter; text: v.titolo; color: Ui.ink; font.family: Ui.display; font.pixelSize: 16; font.weight: Font.Bold }
                IconBtn { anchors.right: parent.right; width: 26; height: 26; radius: 13; icon: "close"; tip: Ui.t("Chiudi"); onClicked: v.via() } }
            Spicchi { width: parent.width; value: v.ora ? v.ora.t : ""; onScelto: t => v.tipo(t); voci: (v.nessuno ? [["", Ui.t("Nessuno")]] : []).concat([["pieno", Ui.t("Pieno")], ["lin", Ui.t("Dritta"), "", Ui.t("Sfumatura dritta")], ["rad", Ui.t("Tonda"), "", Ui.t("Sfumatura tonda")]]) }
            // le tappe della sfumatura
            Item {
                id: tp
                visible: !!v.ora && v.ora.t !== "pieno"; width: parent.width; height: 34
                readonly property var st: visible ? v.ora.s : []
                Rectangle { x: 9; width: parent.width - 18; height: 14; radius: 7; clip: true; color: "white"
                    Repeater { model: Math.max(0, tp.st.length - 1); Rectangle { required property int index; readonly property var a: tp.st[index]; readonly property var b: tp.st[index + 1] || a; x: a[0] * parent.width; width: (b[0] - a[0]) * parent.width; height: 14; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Ui.alpha(a[1], a[2]) } GradientStop { position: 1; color: Ui.alpha(b[1], b[2]) } } } }
                    Rectangle { anchors.fill: parent; radius: 7; color: "transparent"; border.width: 1; border.color: Ui.line } }
                MouseArea { x: 9; width: parent.width - 18; height: 16; cursorShape: Qt.PointingHandCursor; onClicked: m => { const k = m.x / width, s = tp.st; let i = s.findIndex(q => q[0] > k); if (i < 0) i = s.length; const c = i > 0 ? s[i - 1] : s[0]; const n = s.map(q => q.slice()); n.splice(i, 0, [k, c[1], c[2]]); v.tappa = i; v.manda(Object.assign({}, v.ora, { s: n })); v.leggi(); } }
                Repeater { model: tp.st.length
                    Rectangle {
                        id: pt
                        required property int index
                        readonly property var q: tp.st[index] || [0, "white", 1]
                        x: q[0] * (tp.width - 18); y: 13; width: 18; height: 18; radius: 9; color: Ui.alpha(q[1], 1); border.width: v.tappa === index ? 3 : 2; border.color: v.tappa === index ? Ui.accent : "white"
                        Rectangle { z: -1; anchors.fill: parent; anchors.margins: -1; radius: 10; color: "#8896AC" }
                        Tasto { nome: Ui.t("Tappa %1 della sfumatura", pt.index + 1); onPremuto: { v.tappa = pt.index; v.leggi(); } Keys.onDeletePressed: tp.togli(pt.index) }
                        MouseArea { anchors.fill: parent; anchors.margins: -3; preventStealing: true; cursorShape: Qt.PointingHandCursor; onPressed: { v.tappa = pt.index; v.leggi(); }
                            onDoubleClicked: tp.togli(pt.index)
                            onPositionChanged: m => { const n = tp.st.map(q => q.slice()), i = pt.index, x = mapToItem(tp, m.x, 0).x; n[i][0] = Math.max(i ? n[i - 1][0] : 0, Math.min(i < n.length - 1 ? n[i + 1][0] : 1, (x - 9) / (tp.width - 18))); v.manda(Object.assign({}, v.ora, { s: n })); } }
                    } }
                function togli(i) { if (st.length < 3) return; const n = st.map(q => q.slice()); n.splice(i, 1); v.tappa = Math.max(0, i - 1); v.manda(Object.assign({}, v.ora, { s: n })); v.leggi(); }
            }
            Row { visible: tp.visible; spacing: 6
                Num { width: 104; visible: !!v.ora && v.ora.t === "lin"; label: Ui.t("Verso"); value: v.gradi; dopo: "°"; onCambia: g => v.gira(g) }
                Btn { height: 32; text: Ui.t("Togli tappa"); enabled: tp.st.length > 2; onClicked: tp.togli(v.tappa) } }
            // quadrato: quanto colore e quanta luce
            Rectangle {
                id: sq
                visible: !!v.ora; width: parent.width; height: 116; radius: 12; color: Qt.hsva(v.h, 1, 1, 1)
                Rectangle { anchors.fill: parent; radius: 12; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "white" } GradientStop { position: 1; color: Qt.hsva(v.h, 0, 1, 0) } } }
                Rectangle { anchors.fill: parent; radius: 12; gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: "black" } } }
                Rectangle { x: v.s * sq.width - 9; y: (1 - v.l) * sq.height - 9; width: 18; height: 18; radius: 9; color: v.tinta; border.width: 3; border.color: "white"; Rectangle { anchors.fill: parent; anchors.margins: -1; radius: 10; color: "transparent"; border.width: 1; border.color: "#66000000" } }
                Accessible.role: Accessible.Graphic; Accessible.name: Ui.t("Intensità e luce del colore")
                activeFocusOnTab: true; border.width: activeFocus ? 2 : 0; border.color: Ui.fuoco
                Keys.onPressed: e => { const d = { [Qt.Key_Left]: [-0.02, 0], [Qt.Key_Right]: [0.02, 0], [Qt.Key_Up]: [0, 0.02], [Qt.Key_Down]: [0, -0.02] }[e.key]; if (d) { e.accepted = true; v.s = Math.max(0, Math.min(1, v.s + d[0])); v.l = Math.max(0, Math.min(1, v.l + d[1])); v.colora(); } }
                MouseArea { anchors.fill: parent; preventStealing: true; cursorShape: Qt.CrossCursor; function va(m) { v.s = Math.max(0, Math.min(1, m.x / width)); v.l = 1 - Math.max(0, Math.min(1, m.y / height)); v.colora(); } onPressed: m => va(m); onPositionChanged: m => va(m) }
            }
            component Striscia: Item {
                id: st
                property real valore
                property string nome
                property Gradient sfuma
                signal muovi(real k)
                visible: !!v.ora; width: parent.width; height: 20; activeFocusOnTab: true
                Accessible.role: Accessible.Slider; Accessible.name: nome
                Keys.onPressed: e => { const d = e.key === Qt.Key_Left ? -0.02 : e.key === Qt.Key_Right ? 0.02 : 0; if (d) { e.accepted = true; muovi(Math.max(0, Math.min(1, valore + d))); } }
                Rectangle { y: 3; width: parent.width; height: 14; radius: 7; gradient: st.sfuma; border.width: st.activeFocus ? 2 : 1; border.color: st.activeFocus ? Ui.fuoco : Ui.line }
                Rectangle { x: st.valore * (st.width - 20); width: 20; height: 20; radius: 10; color: "white"; border.width: 1; border.color: "#66000000" }
                MouseArea { anchors.fill: parent; preventStealing: true; cursorShape: Qt.PointingHandCursor; function va(m) { st.muovi(Math.max(0, Math.min(1, (m.x - 10) / (width - 20)))); } onPressed: m => va(m); onPositionChanged: m => va(m) }
            }
            Striscia { nome: Ui.t("Tinta"); valore: v.h; onMuovi: k => { v.h = k; v.colora(); }
                sfuma: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FF0000" } GradientStop { position: 0.167; color: "#FFFF00" } GradientStop { position: 0.333; color: "#00FF00" } GradientStop { position: 0.5; color: "#00FFFF" } GradientStop { position: 0.667; color: "#0000FF" } GradientStop { position: 0.833; color: "#FF00FF" } GradientStop { position: 1; color: "#FF0000" } } }
            Striscia { nome: Ui.t("Trasparenza"); valore: v.alfa; onMuovi: k => { v.alfa = k; v.colora(); }
                sfuma: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Ui.alpha(v.tinta, 0.08) } GradientStop { position: 1; color: v.tinta } } }
            Row { visible: !!v.ora; spacing: 6; width: parent.width
                Rectangle { width: 124; height: 32; radius: 10; color: Ui.bg; border.width: hex.activeFocus ? 2 : 1; border.color: hex.activeFocus ? Ui.accent : Ui.line
                    TextInput { id: hex; anchors.fill: parent; anchors.leftMargin: 11; verticalAlignment: TextInput.AlignVCenter; selectByMouse: true; color: Ui.ink; selectionColor: Ui.accent; font.family: Ui.mono; font.pixelSize: 13; maximumLength: 7; activeFocusOnTab: true
                        text: String(v.tinta).toUpperCase(); Accessible.role: Accessible.EditableText; Accessible.name: Ui.t("Codice del colore")
                        onEditingFinished: { if (text.toUpperCase() !== String(v.tinta).toUpperCase()) v.daHex(text); text = Qt.binding(() => String(v.tinta).toUpperCase()); } } }
                Num { width: parent.width - 130; label: Ui.t("Visibile"); value: Math.round(v.alfa * 100); da: 0; a: 100; dopo: "%"; onCambia: x => { v.alfa = x / 100; v.colora(); } } }
            component Tinte: Grid {
                id: gt
                property var colori
                columns: 8; spacing: 6
                Repeater { model: gt.colori
                    Rectangle { id: qd; required property string modelData; width: 24.7; height: 24; radius: 8; color: modelData; border.width: Qt.colorEqual(modelData, v.tinta) ? 3 : 1; border.color: Qt.colorEqual(modelData, v.tinta) ? Ui.accent : Ui.line
                        Tasto { nome: qd.modelData; onPremuto: v.daHex(qd.modelData) } MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: v.daHex(qd.modelData) } } }
            }
            Tinte { colori: v.base }
            Text { visible: Tra.tinte.length > 0; text: Ui.t("Nel disegno"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
            Tinte { visible: Tra.tinte.length > 0; colori: Tra.tinte.slice(0, 8) }
        }
    }
}
