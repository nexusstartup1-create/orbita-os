import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Window
import QtQuick.Shapes
import "ui"

// Il Negozio: a sinistra i reparti, a destra gli scaffali. Le app si installano per l'utente, senza password
Window {
    id: win
    width: 1180; height: 780
    minimumWidth: 620; minimumHeight: 460
    visible: true
    title: Ui.t("Negozio")
    color: Ui.side
    readonly property bool stretta: width < 900
    readonly property bool pronto: Neg.stato === "pronto"
    property string reparto: "casa"             // casa, mie, o uno dei reparti
    property string parole: ""
    property int quante: 48
    property var scheda: null                   // l'app aperta
    property var corse: ({})                    // cosa si sta installando: id → { q, s }
    readonly property var reparti: [["casa", "borsa", Ui.t("Scelte per te")], ["creare", "tavolozza", Ui.t("Creare")], ["video", "musica", Ui.t("Musica e video")], ["giochi", "gioco", Ui.t("Giochi")], ["lavoro", "u-scrivi", Ui.t("Ufficio")],
        ["parlare", "fumetto", Ui.t("Parlare e navigare")], ["studio", "globo", Ui.t("Studiare")], ["sviluppo", "chip", Ui.t("Sviluppo")], ["attrezzi", "ingranaggio", Ui.t("Attrezzi")], ["mie", "scatola", Ui.t("Le mie app")]]
    readonly property color blu: Ui.dark ? Qt.lighter(Ui.accent, 1.32) : Ui.accent     // scritte e segni che si cliccano
    function ogReparto(r) { return (reparti.find(x => x[0] === r) || ["", ""])[1]; }
    function nomeReparto(a) { const r = reparti.find(x => a && a.reparti && a.reparti.indexOf(x[0]) >= 0); return r ? r[2] : ""; }
    readonly property bool casa: reparto === "casa" && parole === ""
    readonly property var elenco: { Neg.stato; return casa || reparto === "mie" && parole === "" ? [] : Neg.cerca(parole, reparto === "casa" || reparto === "mie" ? "" : reparto, quante); }
    function vai(r) { scheda = null; reparto = r; q.text = ""; parole = ""; quante = 48; }
    function chiede(t) { if (t.startsWith("cerca ")) { scheda = null; reparto = "casa"; q.text = t.slice(6); parole = q.text; } else if (t.startsWith("app ")) attesa = t.slice(4); else if (t.startsWith("reparto ") && reparti.some(r => r[0] === t.slice(8))) vai(t.slice(8)); mostra(); }
    property string attesa: ""
    function mostra() { if (attesa !== "" && pronto) { const a = Neg.una(attesa); attesa = ""; if (a.id) scheda = a; } }
    property var vetrina: []                    // si legge una volta sola: a ogni installazione gli scaffali tornerebbero all'inizio
    onProntoChanged: { vetrina = Neg.vetrina; mostra(); }
    onActiveChanged: if (active) { const t = Neg.richiesta(); if (t !== "") chiede(t); }
    Component.onCompleted: { if (pronto) vetrina = Neg.vetrina; if (Sys.arg !== "") chiede(Sys.arg); }
    function togli(a) { ask.show(Ui.t("Togliere «%1»?", a.nome), Ui.t("L'app se ne va. I documenti che hai creato restano."), Ui.t("Togli"), null, () => Neg.fai("togli", a.id), true); }
    Connections {
        target: Neg
        function onLavora(i, q, s) { const c = Object.assign({}, win.corse); c[i] = { q: q, s: s }; win.corse = c; }
        function onFinito(i, cosa, e) {
            const c = Object.assign({}, win.corse); delete c[i]; win.corse = c;
            if (e === "" || e === "fermato") return;
            ask.show(Ui.t("Non è riuscito"), e === "rete" ? Ui.t("Internet non risponde. Controlla la rete e riprova.") : e === "spazio" ? Ui.t("Il disco è pieno: libera un po' di spazio e riprova.") : Ui.t("Qualcosa è andato storto. Riprova fra poco."), Ui.t("Riprova"), null, () => Neg.fai(cosa, i));
        }
    }
    Shortcut { sequences: ["Ctrl+F", "Ctrl+K"]; onActivated: { q.input.forceActiveFocus(); q.input.selectAll(); } }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }
    Shortcut { sequence: "Escape"; onActivated: if (foto.visible) foto.visible = false; else if (win.scheda) win.scheda = null; else if (win.parole !== "") { q.text = ""; win.parole = ""; } }

    // il pulsante di ogni app: Installa → un anello che si riempie (al centro si ferma) → Apri
    component Azione: Item {
        id: z
        property var app
        property bool grande: false
        property bool chiaro: false            // sopra un colore
        readonly property var corsa: win.corse[app ? app.id : ""] || null
        readonly property bool mia: !!app && !!Neg.installate[app.id]
        readonly property bool nuova: !!app && mia && Neg.nuove.indexOf(app.id) >= 0
        readonly property color segno: chiaro ? "white" : win.blu
        implicitWidth: Math.max(grande ? 96 : 76, zt.implicitWidth + 30); implicitHeight: grande ? 34 : 30
        Rectangle {
            visible: !z.corsa; anchors.fill: parent; radius: height / 2
            color: z.chiaro ? (zm.containsMouse ? "#E4EDFF" : "white") : z.grande ? (zm.containsMouse ? Qt.darker(Ui.accent, 1.1) : Ui.accent) : zm.containsMouse ? Ui.alpha(Ui.accent, Ui.dark ? 0.34 : 0.18) : Ui.dark ? Qt.rgba(1, 1, 1, 0.11) : "#EDF1F8"
            Behavior on color { ColorAnimation { duration: 110 } }
            scale: zm.pressed ? 0.95 : 1; Behavior on scale { NumberAnimation { duration: 90 } }
            Text { id: zt; anchors.centerIn: parent; text: z.nuova ? Ui.t("Aggiorna") : z.mia ? Ui.t("Apri") : Ui.t("Installa"); color: z.chiaro ? "#0B3FB8" : z.grande ? "white" : win.blu; font.family: Ui.font; font.pixelSize: z.grande ? 14 : 13; font.weight: Font.Bold }
        }
        Item {
            visible: !!z.corsa; width: 30; height: 30; anchors.centerIn: parent
            Rectangle { anchors.fill: parent; radius: 15; color: "transparent"; border.width: 3; border.color: Ui.alpha(z.segno, 0.24) }
            Shape {
                anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
                ShapePath { strokeColor: z.segno; strokeWidth: 3; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                    PathAngleArc { centerX: 15; centerY: 15; radiusX: 13.5; radiusY: 13.5; startAngle: -90; sweepAngle: 360 * Math.max(0.03, z.corsa ? z.corsa.q : 0); Behavior on sweepAngle { NumberAnimation { duration: 300 } } } }
            }
            Rectangle { anchors.centerIn: parent; width: 9; height: 9; radius: 2; color: z.segno }
        }
        MouseArea { id: zm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: z.corsa ? Neg.ferma(z.app.id) : z.nuova ? Neg.fai("aggiorna", z.app.id) : z.mia ? Neg.apri(z.app.id) : Neg.fai("installa", z.app.id) }
    }
    component Icona: Item {
        property var app
        Image { id: im; anchors.fill: parent; source: parent.app && parent.app.icona ? "file://" + parent.app.icona : ""; sourceSize: Qt.size(128, 128); asynchronous: true; smooth: true; mipmap: true; fillMode: Image.PreserveAspectFit }
        Og { visible: im.status !== Image.Ready && im.status !== Image.Loading; anchors.fill: parent; nome: "scatola" }
    }
    // una riga degli scaffali: icona, nome, frase, pulsante. Niente riquadri, solo un filo fra una e l'altra
    component Riga: Item {
        id: k
        property var app
        property bool filo: true
        MouseArea { id: km; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.scheda = k.app }
        Icona { width: 58; height: 58; anchors.verticalCenter: parent.verticalCenter; app: k.app }
        Column {
            x: 72; width: parent.width - 72 - ka.width - 14; anchors.verticalCenter: parent.verticalCenter; spacing: 2
            Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: k.app ? k.app.nome : ""; color: km.containsMouse ? win.blu : Ui.ink; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.DemiBold }
            Text { width: parent.width; elide: Text.ElideRight; wrapMode: Text.Wrap; maximumLineCount: 2; textFormat: Text.PlainText; text: k.app ? k.app.frase : ""; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
        }
        Azione { id: ka; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; app: k.app }
        Rectangle { visible: k.filo; x: 72; width: parent.width - 72; height: 1; anchors.bottom: parent.bottom; color: Ui.line }
    }
    // il titolo di una pagina, con il suo oggetto
    component Testa: Item {
        id: tt
        property string oggetto
        property string testo
        property real margine: 0
        height: 104
        Og { id: to; x: tt.margine - 6; y: 14; width: 76; height: 76; nome: tt.oggetto }
        Text { x: to.x + 88; width: parent.width - x - tt.margine; anchors.verticalCenter: to.verticalCenter; elide: Text.ElideRight; textFormat: Text.PlainText; text: tt.testo; color: Ui.ink; font.family: Ui.display; font.pixelSize: 34; font.weight: Font.Bold }
    }
    component Titolo: Text { color: Ui.ink; font.family: Ui.display; font.pixelSize: 22; font.weight: Font.Bold }
    component Vedi: Text {
        id: ve
        signal scelto()
        text: Ui.t("Vedi tutte"); color: win.blu; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold; font.underline: vm.containsMouse
        MouseArea { id: vm; anchors.fill: parent; anchors.margins: -8; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ve.scelto() }
    }
    // le frecce per scorrere uno scaffale di lato: compaiono passandoci sopra, solo se c'è altro da vedere
    component Freccia: Rectangle {
        id: fr
        property ListView di
        property int verso: 1
        readonly property bool serve: verso > 0 ? !di.atXEnd : !di.atXBeginning
        width: 38; height: 38; radius: 19; color: Ui.card; border.width: 1; border.color: Ui.line; z: 4
        anchors.verticalCenter: di.verticalCenter; x: verso > 0 ? di.x + di.width - width - 6 : di.x + 6
        opacity: serve && (sopra.hovered || fm.containsMouse) ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 130 } }
        HoverHandler { id: sopra; parent: fr.di }
        Ic { anchors.centerIn: parent; name: "chevron"; rotation: fr.verso > 0 ? 0 : 180; size: 18; color: Ui.ink }
        NumberAnimation { id: corri; target: fr.di; property: "contentX"; duration: 320; easing.type: Easing.OutCubic }
        MouseArea { id: fm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { const d = fr.di, p = d.passo, n = Math.max(1, Math.floor((d.width + 20) / p)); corri.stop(); corri.to = Math.max(0, Math.min(d.contentWidth - d.width, (Math.round(d.contentX / p) + fr.verso * n) * p)); corri.start(); } }
    }
    // uno scaffale: colonne di tre app che scorrono di lato
    component Scaffale: Column {
        id: sc
        property string titolo
        property string oggetto: win.ogReparto(dove)
        property string dove: ""               // il reparto, per "Vedi tutte"
        property var app: []
        readonly property int col: width > 980 ? 3 : width > 600 ? 2 : 1
        spacing: 6; visible: app.length > 0
        Item { width: parent.width; height: 44
            Og { x: -4; width: 44; height: 44; nome: sc.oggetto }
            Titolo { x: 50; anchors.verticalCenter: parent.verticalCenter; text: sc.titolo }
            Vedi { visible: sc.dove !== ""; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; onScelto: win.vai(sc.dove) } }
        Item { width: parent.width; height: Math.min(3, sc.app.length) * 84
            ListView {
                id: lv
                readonly property real passo: (width + 28) / sc.col
                anchors.fill: parent; orientation: ListView.Horizontal; clip: true; spacing: 28; snapMode: ListView.SnapToItem; boundsBehavior: Flickable.StopAtBounds
                model: Math.ceil(sc.app.length / 3)
                delegate: Column { id: co; required property int index; width: lv.passo - 28
                    Repeater { model: sc.app.slice(co.index * 3, co.index * 3 + 3); Riga { required property var modelData; required property int index; width: co.width; height: 84; app: modelData; filo: index < 2 } } }
            }
            Freccia { di: lv; verso: -1 }
            Freccia { di: lv }
        }
    }
    // il racconto di un'app: la sua frase in grande e com'è fatta dentro
    component Storia: Rectangle {
        id: g
        property var app
        color: ({ blu: "#0B3FB8", verde: "#0A6A4A", arancio: "#B94A0C", notte: "#101C4A" })[app.colore] || "#0B3FB8"
        MouseArea { id: gm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.scheda = g.app }
        Column {
            id: gt
            x: 26; y: 22; width: parent.width - 52; spacing: 3
            Text { width: parent.width; elide: Text.ElideRight; text: win.nomeReparto(g.app); color: Qt.rgba(1, 1, 1, 0.82); font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
            Text { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; lineHeight: 1.04; textFormat: Text.PlainText; text: g.app.frase; color: "white"; font.family: Ui.display; font.pixelSize: 27; font.weight: Font.Bold }
        }
        Item {
            x: 26; width: parent.width - 52; y: gt.y + gt.height + 20; height: parent.height - y - 76; clip: true
            Image { id: sf; width: parent.width; height: Math.max(parent.height, width * 0.6); source: g.app.foto.length ? g.app.foto[0] : ""; asynchronous: true; smooth: true; mipmap: true; fillMode: Image.PreserveAspectCrop; verticalAlignment: Image.AlignTop; scale: gm.containsMouse ? 1.025 : 1; transformOrigin: Item.Top; Behavior on scale { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
                Tondo { raggio: 12; sfondo: g.color } }
            Icona { visible: sf.status !== Image.Ready; width: 150; height: 150; anchors.horizontalCenter: parent.horizontalCenter; y: 4; app: g.app }
        }
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 76; color: Qt.darker(g.color, 1.28)
            Icona { x: 26; width: 46; height: 46; anchors.verticalCenter: parent.verticalCenter; app: g.app }
            Column { x: 86; width: parent.width - 86 - ga.width - 40; anchors.verticalCenter: parent.verticalCenter
                Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: g.app.nome; color: "white"; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.Bold }
                Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: g.app.chi; visible: text !== ""; color: Qt.rgba(1, 1, 1, 0.82); font.family: Ui.font; font.pixelSize: 12 } }
            Azione { id: ga; anchors.right: parent.right; anchors.rightMargin: 26; anchors.verticalCenter: parent.verticalCenter; app: g.app; chiaro: true } }
        Tondo { raggio: 20; sfondo: Ui.card }
    }

    // ── i reparti ──
    Item {
        id: lato
        width: win.stretta ? 64 : 232; height: parent.height
        Column {
            x: win.stretta ? 10 : 12; y: win.stretta ? 14 : 66; width: parent.width - 2 * x; spacing: 2
            Repeater { model: win.reparti
                Rectangle {
                    id: vo
                    required property var modelData
                    readonly property bool on: win.reparto === modelData[0] && win.parole === ""
                    width: parent.width; height: 42; radius: 12; color: on ? Ui.alpha(Ui.accent, Ui.dark ? 0.26 : 0.13) : vm2.containsMouse ? Ui.hover : "transparent"
                    Og { x: win.stretta ? (parent.width - width) / 2 : 8; anchors.verticalCenter: parent.verticalCenter; width: 32; height: 32; nome: vo.modelData[1]; su: vm2.containsMouse }
                    Text { visible: !win.stretta; x: 49; width: parent.width - 49 - (cn.visible ? 38 : 8); anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; text: vo.modelData[2]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: vo.on ? Font.Bold : Font.Medium }
                    Rectangle { id: cn; visible: vo.modelData[0] === "mie" && Neg.nuove.length > 0; anchors.right: parent.right; anchors.rightMargin: win.stretta ? 0 : 9; y: win.stretta ? 0 : 11; width: Math.max(20, ct2.implicitWidth + 11); height: 20; radius: 10; color: Ui.accent; Text { id: ct2; anchors.centerIn: parent; text: String(Neg.nuove.length); color: "white"; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold } }
                    MouseArea { id: vm2; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.vai(vo.modelData[0]) }
                } }
        }
    }
    Foglio { anchors.fill: foglio }
    Field { id: q; x: win.stretta ? foglio.x + 20 : 12; y: win.stretta ? 22 : 16; z: 5; visible: !win.stretta || !win.scheda; width: win.stretta ? foglio.width - 40 : 208; icon: "search"; hint: Ui.t("Cerca un'app"); onEscaped: { text = ""; win.parole = ""; } input.onTextEdited: fra.restart(); onAccepted: { fra.stop(); win.parole = text.trim(); win.scheda = null; } }
    Timer { id: fra; interval: 180; onTriggered: { win.quante = 48; win.parole = q.text.trim(); win.scheda = null; } }
    Item {
        id: foglio
        anchors.left: lato.right; anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.margins: 8; anchors.leftMargin: 0
        readonly property int su: win.stretta ? 62 : 6          // sotto la ricerca, quando sta qui

        // ── la prima pagina ──
        Flickable {
            id: vet
            visible: win.casa && win.pronto; anchors.fill: parent; anchors.topMargin: foglio.su; anchors.bottomMargin: 6; contentHeight: cv.height + 34; clip: true; boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: C.ScrollBar { contentItem: Rectangle { implicitWidth: 6; radius: 3; color: Ui.alpha(Ui.ink, 0.2) } }
            Column {
                id: cv
                x: win.stretta ? 20 : 32; width: vet.width - 2 * x; spacing: 26; topPadding: win.stretta ? 0 : 8
                Testa { width: parent.width; height: 84; oggetto: "borsa"; testo: Ui.t("Scelte per te") }
                Item { width: parent.width; height: 372
                    ListView {
                        id: st
                        readonly property int col: width > 700 ? 2 : 1
                        readonly property real passo: (width + 20) / col
                        anchors.fill: parent; orientation: ListView.Horizontal; clip: true; spacing: 20; snapMode: ListView.SnapToItem; boundsBehavior: Flickable.StopAtBounds
                        model: win.vetrina
                        delegate: Storia { required property var modelData; required property int index; width: st.passo - 20; height: st.height; app: Object.assign({ colore: index % 4 === 3 ? "notte" : modelData.tinta }, modelData) }
                    }
                    Freccia { di: st; verso: -1 }
                    Freccia { di: st }
                }
                // i reparti, uno per riquadro
                Grid {
                    id: gg
                    columns: width > 760 ? 4 : 2; spacing: 14; width: parent.width
                    Repeater { model: win.reparti.slice(1, 9)
                        Rectangle {
                            id: ri
                            required property var modelData
                            required property int index
                            width: (gg.width - gg.spacing * (gg.columns - 1)) / gg.columns; height: 112; radius: 20; clip: true
                            color: Ui.dark ? Ui.alpha(["#5AB0FF", "#6D8CFF", "#FF9A2E"][index % 3], 0.13) : ["#E3F0FF", "#E6EAFC", "#FFF0DE"][index % 3]
                            Og { width: 92; height: 92; anchors.right: parent.right; anchors.rightMargin: 6; anchors.bottom: parent.bottom; anchors.bottomMargin: 4; nome: ri.modelData[1]; su: rm.containsMouse }
                            Text { x: 16; y: 15; width: Math.max(90, parent.width - 116); wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; lineHeight: 1.02; text: ri.modelData[2]; color: Ui.ink; font.family: Ui.display; font.pixelSize: 17; font.weight: Font.Bold }
                            MouseArea { id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.vai(ri.modelData[0]) }
                        } }
                }
                Repeater { model: [["", Ui.t("Le più amate")], ["creare", Ui.t("Per creare")], ["giochi", Ui.t("Per giocare")], ["lavoro", Ui.t("Per lavorare")]]
                    Scaffale { required property var modelData; width: cv.width; titolo: modelData[1]; dove: modelData[0]; oggetto: modelData[0] === "" ? "razzo" : win.ogReparto(modelData[0]); app: win.pronto ? Neg.cerca("", modelData[0], 18) : [] } }
            }
        }
        // ── un reparto, o quello che hai cercato ──
        GridView {
            id: gv
            readonly property int col: width > 1000 ? 3 : width > 620 ? 2 : 1
            visible: !win.casa && win.pronto && (win.reparto !== "mie" || win.parole !== ""); anchors.fill: parent; anchors.topMargin: foglio.su; anchors.bottomMargin: 6; anchors.leftMargin: win.stretta ? 6 : 18; anchors.rightMargin: anchors.leftMargin; clip: true
            cellWidth: Math.floor(width / col); cellHeight: 88; model: visible ? win.elenco : []; boundsBehavior: Flickable.StopAtBounds
            onAtYEndChanged: if (atYEnd && count >= win.quante) { const y = contentY; win.quante += 48; contentY = y; }
            header: Testa { width: gv.width; margine: 14; oggetto: win.parole !== "" ? "lente" : win.ogReparto(win.reparto); testo: win.parole !== "" ? Ui.t("Per «%1»", win.parole) : (win.reparti.find(r => r[0] === win.reparto) || ["", "", ""])[2] }
            C.ScrollBar.vertical: C.ScrollBar { contentItem: Rectangle { implicitWidth: 6; radius: 3; color: Ui.alpha(Ui.ink, 0.2) } }
            delegate: Item { id: d; required property var modelData; width: gv.cellWidth; height: gv.cellHeight; Riga { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; app: d.modelData } }
        }
        // ── le mie ──
        ListView {
            id: mie
            visible: win.reparto === "mie" && win.parole === "" && Neg.stato !== "carico"; anchors.fill: parent; anchors.topMargin: foglio.su; anchors.bottomMargin: 6; anchors.leftMargin: win.stretta ? 20 : 32; anchors.rightMargin: anchors.leftMargin; clip: true; model: visible ? Neg.mie : []; bottomMargin: 20
            header: Testa { width: mie.width; oggetto: "scatola"; testo: Ui.t("Le mie app")
                Btn { visible: Neg.nuove.length > 1; anchors.right: parent.right; y: 34; main: true; text: Ui.t("Aggiorna tutte"); onClicked: { for (const i of Neg.nuove) Neg.fai("aggiorna", i); } } }
            delegate: Item {
                id: mm
                required property var modelData
                width: mie.width; height: 84
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.scheda = mm.modelData }
                Icona { width: 58; height: 58; anchors.verticalCenter: parent.verticalCenter; app: mm.modelData }
                Column { x: 72; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 72 - mr.width - 14; spacing: 2
                    Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: mm.modelData.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.DemiBold }
                    Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: { const x = Neg.installate[mm.modelData.id]; return (x ? x.peso : "") + (mm.modelData.versione ? " · " + mm.modelData.versione : ""); } color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 } }
                Row { id: mr; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8; IconBtn { anchors.verticalCenter: parent.verticalCenter; icon: "trash"; tip: Ui.t("Togli"); onClicked: win.togli(mm.modelData) } Azione { anchors.verticalCenter: parent.verticalCenter; app: mm.modelData } }
                Rectangle { x: 72; width: parent.width - 72; height: 1; anchors.bottom: parent.bottom; color: Ui.line }
            }
        }
        // ── niente da mostrare: perché, e cosa fare ──
        Column {
            readonly property bool vuote: win.reparto === "mie" && win.parole === "" && Neg.stato !== "carico" && Neg.mie.length === 0
            readonly property bool nulla: win.pronto && win.parole !== "" && win.elenco.length === 0
            visible: Neg.stato === "carico" || Neg.stato === "rete" && win.reparto !== "mie" || vuote || nulla
            anchors.centerIn: parent; spacing: 8; width: Math.min(400, parent.width - 60)
            Og { anchors.horizontalCenter: parent.horizontalCenter; width: 180; height: 180; nome: Neg.stato === "rete" ? "b-wifi-no" : parent.nulla ? "satellite" : parent.vuote ? "scatola" : "borsa" }
            Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; color: Ui.ink; font.family: Ui.display; font.pixelSize: 22; font.weight: Font.Bold; text: parent.nulla ? Ui.t("Niente per «%1»", win.parole) : parent.vuote ? Ui.t("Qui trovi le app che installi") : Neg.stato === "rete" ? Ui.t("Serve internet") : Ui.t("Sistemo gli scaffali…") }
            Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; color: Ui.muted; font.family: Ui.font; font.pixelSize: 14; text: parent.nulla ? Ui.t("Prova con meno parole, o con il nome in inglese.") : parent.vuote ? "" : Neg.stato === "rete" ? Ui.t("Collega il computer e riapri il Negozio.") : Ui.t("La prima volta ci vuole un minuto.") }
        }

        // ── la pagina di un'app ──
        Rectangle {
            id: pag
            property var a: ({ nome: "", frase: "", testo: "", chi: "", foto: [], reparti: [] })
            property bool lungo: false
            Connections { target: win; function onSchedaChanged() { if (win.scheda) { pag.a = win.scheda; pag.lungo = false; pf.contentY = 0; } } }
            visible: !!win.scheda; anchors.fill: parent; anchors.margins: 1; radius: 21; color: Ui.card; z: 3
            MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
            Flickable {
                id: pf
                anchors.fill: parent; anchors.topMargin: 6; anchors.bottomMargin: 6; contentHeight: pc.height + 40; clip: true; boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: C.ScrollBar { contentItem: Rectangle { implicitWidth: 6; radius: 3; color: Ui.alpha(Ui.ink, 0.2) } }
                Column {
                    id: pc
                    readonly property real m: win.stretta ? 20 : 32
                    x: m; width: pf.width - 2 * m; spacing: 24; topPadding: 62
                    Item { width: parent.width; height: 128
                        Icona { id: qi; width: 128; height: 128; app: pag.a }
                        Column {
                            x: 154; width: parent.width - 154; anchors.verticalCenter: parent.verticalCenter; spacing: 3
                            Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: pag.a.nome; color: Ui.ink; font.family: Ui.display; font.pixelSize: 30; font.weight: Font.Bold }
                            Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: pag.a.frase; color: Ui.muted; font.family: Ui.font; font.pixelSize: 15 }
                            Item { width: 1; height: 9 }
                            Row { spacing: 10
                                Azione { app: pag.a; grande: true }
                                IconBtn { visible: !!Neg.installate[pag.a.id || ""] && !win.corse[pag.a.id]; anchors.verticalCenter: parent.verticalCenter; icon: "trash"; tip: Ui.t("Togli"); onClicked: win.togli(pag.a) } }
                        }
                    }
                    // chi l'ha fatta e com'è, in una striscia
                    Item { width: parent.width; height: 100
                        Rectangle { width: parent.width; height: 1; color: Ui.line }
                        Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: Ui.line }
                        Row { id: fatti; anchors.fill: parent
                            readonly property var v: [[pag.a.chi !== "", "persona", pag.a.chi], [pag.a.vera, "scudo", Ui.t("Autore verificato")], [pag.a.libera, "f-codice", Ui.t("Codice aperto")], [win.nomeReparto(pag.a) !== "", (win.reparti.find(r => r[2] === win.nomeReparto(pag.a)) || ["", ""])[1], win.nomeReparto(pag.a)], [!!pag.a.versione, "scarica", Ui.t("Versione %1", pag.a.versione || "")]].filter(x => x[0]).slice(0, win.stretta ? 3 : 5)
                            Repeater { model: fatti.v
                                Item { id: ch; required property var modelData; required property int index; width: fatti.width / fatti.v.length; height: 100
                                    Rectangle { visible: ch.index > 0; width: 1; height: 52; anchors.verticalCenter: parent.verticalCenter; color: Ui.line }
                                    Column { anchors.centerIn: parent; width: parent.width - 18; spacing: 4
                                        Og { anchors.horizontalCenter: parent.horizontalCenter; nome: ch.modelData[1]; width: 46; height: 46 }
                                        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; textFormat: Text.PlainText; text: ch.modelData[2]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold } } } } }
                    }
                    Item { visible: pag.a.foto.length > 0; width: parent.width; height: Math.min(360, win.height * 0.44)
                        ListView {
                            id: fl
                            readonly property real passo: height * 1.6 + 14
                            anchors.fill: parent; orientation: ListView.Horizontal; spacing: 14; clip: true; model: pag.a.foto; boundsBehavior: Flickable.StopAtBounds
                            delegate: Rectangle { id: fo; required property var modelData; height: fl.height; width: fi.status === Image.Ready ? height * fi.implicitWidth / fi.implicitHeight : height * 1.6; radius: 14; color: Ui.side
                                Image { id: fi; anchors.fill: parent; source: fo.modelData; asynchronous: true; smooth: true; mipmap: true; fillMode: Image.PreserveAspectFit }
                                Tondo { raggio: 14; sfondo: Ui.card }
                                Rectangle { anchors.fill: parent; radius: 14; color: "transparent"; border.width: 1; border.color: Ui.line }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { foto.source = fo.modelData; foto.visible = true; } } }
                        }
                        Freccia { di: fl; verso: -1 }
                        Freccia { di: fl }
                    }
                    Column { width: Math.min(720, parent.width); spacing: 8
                        Text { id: te; width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: pag.a.testo; maximumLineCount: pag.lungo ? 999 : 5; elide: Text.ElideRight; color: Ui.ink; font.family: Ui.font; font.pixelSize: 15; lineHeight: 1.35 }
                        Row { spacing: 22
                            Vedi { visible: te.truncated && !pag.lungo; text: Ui.t("Altro"); onScelto: pag.lungo = true }
                            Vedi { visible: !!pag.a.sito; text: Ui.t("Sito dell'app"); onScelto: Qt.openUrlExternally(pag.a.sito) } }
                    }
                    Rectangle { width: parent.width; height: 1; color: Ui.line }
                    Scaffale { width: parent.width; titolo: win.nomeReparto(pag.a); dove: pag.a.reparti.length ? (win.reparti.find(r => pag.a.reparti.indexOf(r[0]) >= 0) || [""])[0] : ""; app: win.scheda && dove !== "" ? Neg.cerca("", dove, 19).filter(x => x.id !== pag.a.id).slice(0, 18) : [] }
                }
            }
            IconBtn { x: pc.m - 8; y: 16; icon: "chevron"; rotation: 180; onClicked: win.scheda = null }
        }
    }
    Rectangle { id: foto; property alias source: fg.source; visible: false; anchors.fill: parent; z: 20; color: Qt.rgba(0.01, 0.03, 0.09, 0.86); Image { id: fg; anchors.fill: parent; anchors.margins: 40; asynchronous: true; fillMode: Image.PreserveAspectFit; smooth: true; mipmap: true } MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: foto.visible = false; onWheel: {} } }
    Ask { id: ask }
}
