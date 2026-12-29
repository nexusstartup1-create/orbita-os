import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Shapes
import QtQuick.Window
import "ui"

// Il Monitor: come sta il computer, detto a parole; sotto, chi lo sta usando
Window {
    id: win
    width: 1040; height: 760
    minimumWidth: 560; minimumHeight: 460
    visible: true
    title: Ui.t("Monitor")
    color: Ui.side
    readonly property bool stretta: width < 860
    property var ora: Mon.ora
    property var st: Mon.storia
    property var lista: []
    property string per: "cpu"
    property string scelta: ""
    readonly property bool inVista: visible && visibility !== Window.Minimized
    onInVistaChanged: Mon.guarda(inVista)
    onPerChanged: { Mon.ordina(per); aggiorna(true); }
    // mentre il puntatore è sull'elenco le righe non si scambiano di posto: si clicca quella che si vede
    function aggiorna(sciolto) {
        const n = Mon.app;
        if (sciolto || !sopra.hovered) { lista = n; return; }
        const m = {}; for (const a of n) m[a.id] = a;
        lista = lista.filter(a => m[a.id]).map(a => m[a.id]).concat(n.filter(a => !lista.some(b => b.id === a.id)));
    }
    Connections { target: Mon; function onLetto() { win.aggiorna(false); } }
    Component.onCompleted: aggiorna(true)
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W", "Escape"]; onActivated: win.close() }
    function peso(b) { const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0; while (b >= 1000 && i < 4) { b /= 1000; i++; } return (i > 2 && b < 100 ? b.toFixed(1).replace(".", Ui.loc.decimalPoint) : Math.round(b)) + " " + u[i]; }
    function tempo(s) { const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60); return h >= 48 ? Ui.t("acceso da %1 giorni", Math.floor(h / 24)) : h > 0 ? Ui.t("acceso da %1 h %2 min", h, m) : Ui.t("acceso da %1 min", m); }
    readonly property real media: { const v = (st.cpu || [0]).slice(-8); return v.reduce((a, b) => a + b, 0) / v.length; }
    readonly property var stato: {
        const g = ora.gradi || {}, primo = lista.find(a => a.mio);
        if (ora.mem > 0.92) return ["cassa", Ui.t("La memoria è quasi piena"), Ui.t("Chiudi qualche app per farle posto.")];
        if (ora.discoTot && ora.disco / ora.discoTot > 0.95) return ["disco", Ui.t("Il disco è quasi pieno"), Ui.t("Svuota il cestino o sposta qualcosa.")];
        if ((g.cpu || 0) > 90) return ["sole", Ui.t("Il computer scotta"), Ui.t("Lascia libere le prese d'aria.")];
        if (media > 0.75) return ["razzo", Ui.t("Sta lavorando parecchio"), primo ? Ui.t("Soprattutto %1.", Ui.t(primo.nome)) : ""];
        return ["chip", Ui.t("Va tutto bene"), Ui.t("Il computer ha spazio per fare altro.")];
    }

    component Orbita: Item {
        id: o
        property string nome
        property real valore: 0
        property string sotto: ""
        property color tinta: "#FFFFFF"
        width: 142; height: 178
        property real v: valore; Behavior on v { NumberAnimation { duration: 700; easing.type: Easing.OutCubic } }
        Shape {
            width: 130; height: 130; x: 6; preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeColor: Qt.rgba(1, 1, 1, 0.2); strokeWidth: 9; fillColor: Qt.rgba(1, 1, 1, 0.07); PathAngleArc { centerX: 65; centerY: 65; radiusX: 56; radiusY: 56; startAngle: 0; sweepAngle: 360 } }
            ShapePath { strokeColor: o.tinta; strokeWidth: 9; fillColor: "transparent"; capStyle: ShapePath.RoundCap; PathAngleArc { centerX: 65; centerY: 65; radiusX: 56; radiusY: 56; startAngle: -90; sweepAngle: Math.max(0.5, 359.9 * o.v) } }
        }
        Rectangle { width: 19; height: 19; radius: height / 2; color: Ui.soleChiaro; border.width: 3; border.color: "white"; readonly property real a: (o.v * 360 - 90) * Math.PI / 180; x: 71 + 56 * Math.cos(a) - 9.5; y: 65 + 56 * Math.sin(a) - 9.5 }
        Text { x: 6; width: 130; y: 45; horizontalAlignment: Text.AlignHCenter; text: Math.round(o.valore * 100) + "%"; color: "white"; font.family: Ui.display; font.pixelSize: Ui.tTestata; font.weight: Font.Bold }
        Text { width: parent.width; y: 137; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: o.nome; color: "white"; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold }
        Text { width: parent.width; y: 157; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: o.sotto; color: Qt.rgba(1, 1, 1, 0.88); font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Medium }
    }
    component Onda: Shape {
        id: w
        property var valori: []
        property real tetto: 1
        property color tinta: Ui.accent
        property bool piena: true
        preferredRendererType: Shape.CurveRenderer
        readonly property var punti: { const v = valori || [], n = Math.max(1, v.length - 1); return v.map((y, i) => Qt.point(i * w.width / n, w.height - 2 - (w.height - 4) * Math.min(1, y / Math.max(1e-9, tetto)))); }
        ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: w.piena ? Ui.alpha(w.tinta, 0.16) : "transparent"; PathPolyline { path: w.punti.length ? [Qt.point(0, w.height)].concat(w.punti, [Qt.point(w.width, w.height), Qt.point(0, w.height)]) : [] } }
        ShapePath { strokeColor: w.tinta; strokeWidth: 2.2; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; PathPolyline { path: w.punti } }
    }
    component Riquadro: Rectangle {
        id: r
        property string oggetto
        property string nome
        property var voci: []                 // [[colore, testo], …]
        property var a: []
        property var b: []
        property real base: 1                 // il fondo scala più piccolo
        radius: Ui.rXl; color: Ui.card; border.width: 1; border.color: Ui.line; height: 142; clip: true
        readonly property real tetto: Math.max(base, ...(a || []), ...(b || [])) * 1.1
        Og { x: 14; y: 11; width: 34; height: 34; nome: r.oggetto }
        Text { x: 56; y: 18; text: r.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold }
        Row { x: 18; y: 50; spacing: 14; Repeater { model: r.voci; Row { id: vo; required property var modelData; spacing: 6; Rectangle { width: 8; height: 8; radius: height / 2; color: vo.modelData[0]; anchors.verticalCenter: parent.verticalCenter } Text { text: vo.modelData[1]; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold } } } }
        Onda { x: 1; y: 76; width: parent.width - 2; height: 65; valori: r.a; tetto: r.tetto }
        Onda { visible: r.b.length > 0; x: 1; y: 76; width: parent.width - 2; height: 65; valori: r.b; tetto: r.tetto; tinta: Ui.sole; piena: false }
    }

    Cielo {
        id: testa
        x: 10; y: 10; width: parent.width - 20; height: win.stretta ? 220 : 236; radius: Ui.rFinestra; cx: width - 60; cy: height * 0.4; passo: 130; pianeta: false
        Column {
            id: dice
            visible: win.width > 740; x: 28; anchors.verticalCenter: parent.verticalCenter; width: parent.width - anelli.width - 70; spacing: 6
            Og { width: 74; height: 74; nome: win.stato[0] }
            Text { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; text: win.stato[1]; color: "white"; font.family: Ui.display; font.pixelSize: Ui.tTestata; font.weight: Font.Bold }
            Text { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; text: win.stato[2]; color: Qt.rgba(1, 1, 1, 0.92); font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Medium }
            Text { width: parent.width; elide: Text.ElideRight; text: [win.ora.modello, win.tempo(win.ora.acceso || 0)].filter(x => x).join(" · "); color: Qt.rgba(1, 1, 1, 0.78); font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Medium }
        }
        Row {
            id: anelli
            anchors.verticalCenter: parent.verticalCenter; anchors.right: dice.visible ? parent.right : undefined; anchors.rightMargin: 26; anchors.horizontalCenter: dice.visible ? undefined : parent.horizontalCenter; spacing: 14
            readonly property var g: win.ora.gradi || ({})
            Orbita { nome: Ui.t("Processore"); valore: win.ora.cpu || 0; sotto: anelli.g.cpu ? Math.round(anelli.g.cpu) + "°" : (win.ora.nuclei || []).length ? Ui.t("%1 nuclei", win.ora.nuclei.length) : "" }
            Orbita { nome: Ui.t("Memoria"); valore: win.ora.mem || 0; sotto: win.ora.memTot ? Ui.t("%1 su %2", win.peso(win.ora.memUsata), win.peso(win.ora.memTot)) : "" }
            Orbita { visible: !!win.ora.scheda && win.ora.scheda.uso !== undefined; nome: Ui.t("Scheda video"); valore: visible ? win.ora.scheda.uso : 0; sotto: anelli.g.gpu ? Math.round(anelli.g.gpu) + "°" : "" }
        }
    }
    Row {
        id: riq
        visible: win.height > 620; x: 10; y: testa.y + testa.height + 10; width: parent.width - 20; spacing: 10
        readonly property int n: win.stretta ? 2 : 3
        Riquadro { visible: riq.n === 3; width: (riq.width - 20) / 3; oggetto: "chip"; nome: Ui.t("Ultimo minuto"); voci: [[Ui.accent, Ui.t("Processore")], [Ui.sole, Ui.t("Memoria")]]; a: win.st.cpu || []; b: win.st.mem || [] }
        Riquadro { width: (riq.width - 10 * (riq.n - 1)) / riq.n; oggetto: "wifi"; nome: Ui.t("Rete"); base: 50000; voci: [[Ui.accent, "↓ " + win.peso(win.ora.giu || 0) + "/s"], [Ui.sole, "↑ " + win.peso(win.ora.su || 0) + "/s"]]; a: win.st.giu || []; b: win.st.su || [] }
        Riquadro { width: (riq.width - 10 * (riq.n - 1)) / riq.n; oggetto: "disco"; nome: win.ora.discoTot ? Ui.t("Disco: %1 liberi", win.peso(win.ora.discoTot - win.ora.disco)) : Ui.t("Disco"); base: 500000; voci: [[Ui.accent, Ui.t("legge") + " " + win.peso(win.ora.leggi || 0) + "/s"], [Ui.sole, Ui.t("scrive") + " " + win.peso(win.ora.scrivi || 0) + "/s"]]; a: win.st.leggi || []; b: win.st.scrivi || [] }
    }
    Foglio {
        x: 10; y: (riq.visible ? riq.y + riq.height : testa.y + testa.height) + 10; width: parent.width - 20; height: parent.height - y - 10; radius: Ui.rXl; clip: true
        Text { x: 22; y: 17; text: Ui.t("App aperte"); color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tPagina; font.weight: Font.Bold }
        Rectangle {
            anchors.right: parent.right; anchors.rightMargin: 16; y: 13; width: sw.width + 8; height: 36; radius: height / 2; color: Ui.side
            Row { id: sw; x: 4; y: 4; Repeater { model: [["cpu", Ui.t("Processore")], ["mem", Ui.t("Memoria")]]; Rectangle { id: s; required property var modelData; readonly property bool on: win.per === modelData[0]; width: sx.implicitWidth + 28; height: 28; radius: height / 2; color: on ? Ui.card : "transparent"; border.width: on ? 1 : 0; border.color: Ui.line; Text { id: sx; anchors.centerIn: parent; text: s.modelData[1]; color: s.on ? Ui.ink : Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold } MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.per = s.modelData[0] } Tasto { ruolo: Accessible.RadioButton; nome: s.modelData[1]; acceso: s.on; onPremuto: win.per = s.modelData[0] } } } }
        }
        HoverHandler { id: sopra }
        ListView {
            id: lv
            x: 8; y: 58; width: parent.width - 16; height: parent.height - 64; clip: true; model: 40; boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Scorri { }
            delegate: Rectangle {
                id: p
                required property int index
                readonly property var a: win.lista[index] || null
                readonly property real q: a ? (win.per === "cpu" ? a.cpu : a.mem / Math.max(1, win.ora.memTot || 1)) : 0
                visible: !!a; width: lv.width; height: a ? 50 : 0; radius: Ui.rM; color: pm.hovered ? Ui.hover : "transparent"
                HoverHandler { id: pm }
                Image { id: pi; visible: !!p.a && p.a.icona !== ""; x: 12; width: 32; height: 32; anchors.verticalCenter: parent.verticalCenter; source: visible ? "image://tema/" + encodeURIComponent(p.a.icona) : ""; sourceSize: Qt.size(64, 64) }
                Rectangle { visible: !!p.a && p.a.icona === ""; x: 12; width: 32; height: 32; radius: Ui.rS; anchors.verticalCenter: parent.verticalCenter; color: Ui.alpha(Ui.accent, 0.15); Ic { anchors.centerIn: parent; name: "term"; size: 17; color: Ui.accent } }
                Text { x: 56; width: Math.max(80, parent.width - 56 - 340); anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; textFormat: Text.PlainText; text: p.a ? Ui.t(p.a.nome) : ""; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.DemiBold }
                Rectangle { id: pb; visible: win.width > 700; anchors.right: pv.left; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; width: 130; height: 7; radius: height / 2; color: Ui.alpha(Ui.accent, 0.13); Rectangle { height: 7; radius: height / 2; width: Math.max(p.q > 0.002 ? 7 : 0, Math.min(1, p.q * (win.per === "cpu" ? 1 : 2)) * 130); color: p.q > 0.6 ? Ui.sole : Ui.accent; Behavior on width { NumberAnimation { duration: Ui.lungo } } } }
                Text { id: pv; anchors.right: parent.right; anchors.rightMargin: 58; width: 74; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter; text: !p.a ? "" : win.per === "cpu" ? (p.a.cpu < 0.0995 ? (p.a.cpu * 100).toFixed(1).replace(".", Ui.loc.decimalPoint) : Math.round(p.a.cpu * 100)) + "%" : win.peso(p.a.mem); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold }
                IconBtn { visible: !!p.a && p.a.mio && pm.hovered; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; implicitWidth: Ui.hPiccolo; implicitHeight: Ui.hPiccolo; icon: "close"; over: Ui.alpha(Ui.danger, 0.16); ink: Ui.danger; onClicked: win.chiudi(p.a) }
            }
        }
    }
    function chiudi(a) { ask.show(Ui.t("Chiudere %1?", a.nome), Ui.t("Quello che non hai salvato va perso."), Ui.t("Chiudi"), null, () => { Mon.termina(a.id, false); ultimo = a.id; testardo.restart(); }, true); }
    property string ultimo: ""
    Timer { id: testardo; interval: 4000; onTriggered: { const a = win.lista.find(x => x.id === win.ultimo); if (a && a.mio && !ask.visible) ask.show(Ui.t("%1 non si chiude", a.nome), Ui.t("Posso fermarla di forza."), Ui.t("Ferma"), null, () => Mon.termina(a.id, true), true); } }
    Ask { id: ask }
}
