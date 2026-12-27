import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Effects
import QtQuick.Window
import "ui"

// Giochi: una libreria sola per tutti i giochi, i controller e quello che serve per farli andare bene. Si usa anche con il controller. (Gio = giochi.py)
Window {
    id: win
    width: 1180; height: 780
    minimumWidth: 620; minimumHeight: 460
    visible: true
    title: Ui.t("Giochi")
    color: Ui.side
    readonly property bool stretta: width < 900
    property string pagina: "giochi"
    property string parole: ""
    property int scelto: -1                     // il gioco evidenziato con tastiera o controller
    property var tasti: ({})
    readonly property var pagine: [["giochi", "cartuccia", Ui.t("I tuoi giochi")], ["controller", "gioco", Ui.t("Controller")], ["prestazioni", "chip", Ui.t("Prestazioni")]]
    readonly property var visti: { const p = parole.toLowerCase(); return p === "" ? Gio.giochi : Gio.giochi.filter(g => g.nome.toLowerCase().includes(p)); }
    readonly property var ultimo: parole === "" && Gio.giochi.length > 0 && Gio.giochi[0].ultima > 0 ? Gio.giochi[0] : null
    readonly property bool pronto: !!(Gio.sistema.potenza && Gio.sistema.gamemode && Gio.sistema.mangohud && Gio.sistema.regole)
    readonly property color blu: Ui.dark ? Qt.lighter(Ui.accent, 1.32) : Ui.accent
    readonly property var tinte: ["#1E4FC4", "#14286A", "#2F7FD6", "#5A4BC4", "#C95A12", "#16755A"]
    function tinta(n) { let s = 0; for (let i = 0; i < n.length; i++) s = (s * 31 + n.charCodeAt(i)) % 9973; return tinte[s % tinte.length]; }
    function quando(t) { const g = Math.floor((new Date().setHours(0, 0, 0, 0) - new Date(t * 1000).setHours(0, 0, 0, 0)) / 86400000); return g <= 0 ? Ui.t("Oggi") : g === 1 ? Ui.t("Ieri") : Ui.data(new Date(t * 1000), "d MMMM"); }
    property string partito: ""
    function gioca(g) { if (!g || partito !== "") return; if (Gio.avvia(g.id)) { partito = g.nome; riposa.restart(); } else ask.show(Ui.t("Non è riuscito"), Ui.t("Il gioco non è partito. Prova ad aprirlo dal programma da cui l'hai installato."), Ui.t("Va bene"), null, () => {}); }
    Timer { id: riposa; interval: 5000; onTriggered: win.partito = "" }
    onActiveChanged: { Gio.attiva(active); if (active) { Gio.leggi(); Gio.guardaPad(); } }
    readonly property var lez: Gio.lezione
    readonly property bool impara: !!lez.tasto
    readonly property var primoPad: Gio.pad.find(p => p.inUso) || Gio.pad[0] || null
    onParoleChanged: scelto = -1
    Component.onCompleted: if (["controller", "prestazioni"].includes(Sys.arg)) pagina = Sys.arg
    function muovi(dx, dy) {
        if (pagina !== "giochi" || visti.length === 0) return;
        const n = Math.max(1, Math.floor(gg.width / gg.cellWidth));
        scelto = scelto < 0 ? 0 : Math.max(0, Math.min(visti.length - 1, scelto + dx + dy * n)); lib.mostra(Math.floor(scelto / n));
    }
    // con il controller: croce o levetta per scegliere, A per giocare, L e R per cambiare pagina
    property string verso: ""
    function premuto(t) {
        const p = k => t[k] === 1 && win.tasti[k] !== 1, x = (t.cx || t.lx || 0) + (t.dx || 0) - (t.sx || 0), y = (t.cy || t.ly || 0) + (t.giu || 0) - (t.su || 0);
        const v = x > 0.6 ? "dx" : x < -0.6 ? "sx" : y > 0.6 ? "giu" : y < -0.6 ? "su" : "", nuovo = v !== verso; verso = v; const prima = tasti;
        if (active && !ask.visible) {
            const i = pagine.findIndex(q => q[0] === pagina);
            if (pagina !== "controller" && nuovo && v !== "") muovi(v === "dx" ? 1 : v === "sx" ? -1 : 0, v === "giu" ? 1 : v === "su" ? -1 : 0);
            if (pagina === "giochi" && p("a") && scelto >= 0) gioca(visti[scelto]);
            if (pagina !== "controller" && p("r")) pagina = pagine[Math.min(pagine.length - 1, i + 1)][0]; else if (p("l") && pagina !== "controller") pagina = pagine[Math.max(0, i - 1)][0];
        }
        tasti = t;
    }
    Connections { target: Gio; function onPremuti(t) { win.premuto(t); } }
    Shortcut { sequences: ["Ctrl+F", "Ctrl+K"]; onActivated: { win.pagina = "giochi"; q.input.forceActiveFocus(); q.input.selectAll(); } }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }
    Shortcut { sequence: "Right"; enabled: !q.input.activeFocus; onActivated: win.muovi(1, 0) }
    Shortcut { sequence: "Left"; enabled: !q.input.activeFocus; onActivated: win.muovi(-1, 0) }
    Shortcut { sequence: "Down"; onActivated: win.muovi(0, 1) }
    Shortcut { sequence: "Up"; onActivated: win.muovi(0, -1) }
    Shortcut { sequences: ["Return", "Enter"]; enabled: win.scelto >= 0; onActivated: win.gioca(win.visti[win.scelto]) }

    component Titolo: Text { color: Ui.ink; font.family: Ui.display; font.pixelSize: 21; font.weight: Font.Bold }
    component Testa: Item {
        property string oggetto
        property string testo
        width: parent ? parent.width : 0; height: 104
        Og { id: to; x: -6; y: 14; width: 76; height: 76; nome: parent.oggetto }
        Text { x: 82; width: parent.width - x; anchors.verticalCenter: to.verticalCenter; elide: Text.ElideRight; text: parent.testo; color: Ui.ink; font.family: Ui.display; font.pixelSize: 34; font.weight: Font.Bold }
    }
    // la copertina: quella vera se c'è, altrimenti un colore pieno con l'icona e il nome
    component Copertina: Rectangle {
        id: co
        property var g
        property bool scritta: true
        radius: 14; color: ci.visible ? "transparent" : g ? win.tinta(g.nome) : Ui.side
        Image { id: ci; anchors.fill: parent; visible: status === Image.Ready; source: co.g && co.g.copertina ? "file://" + co.g.copertina : ""; sourceSize: Qt.size(400, 600); asynchronous: true; fillMode: Image.PreserveAspectCrop; smooth: true; mipmap: true
            layer.enabled: true; layer.effect: MultiEffect { maskEnabled: true; maskSource: sagoma; maskThresholdMin: 0.5; maskSpreadAtMin: 1 } }
        Rectangle { id: sagoma; anchors.fill: parent; radius: co.radius; visible: false; layer.enabled: true }
        Image { id: ii; visible: !ci.visible && status === Image.Ready && implicitWidth > 1; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height * (co.scritta ? 0.2 : 0.5) - (co.scritta ? 0 : height / 2); width: Math.min(84, parent.width * 0.56); height: width; source: co.g && co.g.icona ? (co.g.icona.startsWith("/") ? "file://" + co.g.icona : "image://tema/" + co.g.icona) : ""; sourceSize: Qt.size(168, 168); fillMode: Image.PreserveAspectFit; smooth: true; mipmap: true }
        Og { visible: !ci.visible && !ii.visible; anchors.horizontalCenter: parent.horizontalCenter; y: ii.y; width: ii.width; height: width; nome: "cartuccia" }
        Text { visible: !ci.visible && co.scritta; x: 12; width: parent.width - 24; anchors.bottom: parent.bottom; anchors.bottomMargin: 16; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; textFormat: Text.PlainText; text: co.g ? co.g.nome : ""; color: "white"; font.family: Ui.display; font.pixelSize: 17; font.weight: Font.Bold }
    }

    // ── la colonna ──
    Item {
        id: lato
        width: win.stretta ? 76 : 232; height: parent.height
        Field { id: q; visible: !win.stretta; x: 12; y: 16; width: parent.width - 24; implicitHeight: 36; icon: "search"; hint: Ui.t("Cerca un gioco"); onTextChanged: { win.parole = text; if (text !== "") win.pagina = "giochi"; } onEscaped: text = "" }
        Column {
            x: 12; y: win.stretta ? 16 : 66; width: parent.width - 24; spacing: 2
            Repeater {
                model: win.pagine
                Rectangle {
                    id: v
                    required property var modelData
                    readonly property bool on: win.pagina === modelData[0]
                    width: parent.width; height: 42; radius: 12; color: on ? Ui.alpha(Ui.accent, Ui.dark ? 0.3 : 0.16) : vm.containsMouse ? Ui.alpha(Ui.accent, 0.08) : "transparent"
                    Og { x: win.stretta ? (parent.width - width) / 2 : 8; anchors.verticalCenter: parent.verticalCenter; width: 32; height: 32; nome: v.modelData[1]; su: vm.containsMouse }
                    Text { visible: !win.stretta; x: 49; width: parent.width - 57 - (np.visible ? 30 : 0); anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; text: v.modelData[2]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: v.on ? Font.Bold : Font.Medium }
                    Rectangle { id: np; visible: !win.stretta && (v.modelData[0] === "controller" ? Gio.pad.length > 0 : v.modelData[0] === "prestazioni" && Gio.sistema.scheda !== undefined && !win.pronto); anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; width: 9; height: 9; radius: 5; color: v.modelData[0] === "controller" ? "#1FA36A" : "#FF8A1E" }
                    MouseArea { id: vm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.pagina = v.modelData[0] }
                }
            }
        }
    }
    Foglio { id: foglio; x: lato.width; y: 8; width: parent.width - x - 8; height: parent.height - 16 }

    // ── la libreria ──
    Flickable {
        id: lib
        visible: win.pagina === "giochi"
        x: foglio.x + 1; y: foglio.y + 1; width: foglio.width - 2; height: foglio.height - 2; clip: true
        contentWidth: width; contentHeight: lc.height + 60; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: C.ScrollBar {}
        function mostra(r) { const y = lc.y + gg.y + r * gg.cellHeight; if (y < contentY + 20) contentY = Math.max(0, y - 20); else if (y + gg.cellHeight > contentY + height) contentY = Math.min(contentHeight - height, y + gg.cellHeight - height + 20); }
        Behavior on contentY { enabled: win.scelto >= 0; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
        Column {
            id: lc
            x: 32; y: 14; width: parent.width - 64; spacing: 18
            Testa { oggetto: "cartuccia"; testo: Ui.t("I tuoi giochi") }

            // l'ultimo a cui hai giocato
            Rectangle {
                visible: !!win.ultimo; width: parent.width; height: 206; radius: 20; color: "#0B3FB8"
                Copertina { id: uc; x: 22; y: 22; width: 108; height: 162; g: win.ultimo; scritta: false }
                Column {
                    x: 154; width: parent.width - x - 28; anchors.verticalCenter: parent.verticalCenter; spacing: 5
                    Text { text: win.ultimo ? Ui.t("Continua") + "  ·  " + win.quando(win.ultimo.ultima) : ""; color: Qt.rgba(1, 1, 1, 0.8); font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
                    Text { width: parent.width; elide: Text.ElideRight; maximumLineCount: 2; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: win.ultimo ? win.ultimo.nome : ""; color: "white"; font.family: Ui.display; font.pixelSize: 29; font.weight: Font.Bold }
                    Item { width: 1; height: 7 }
                    Btn { bianco: true; implicitHeight: 40; icon: "play"; text: win.partito !== "" ? Ui.t("Sta partendo…") : Ui.t("Gioca"); onClicked: win.gioca(win.ultimo) }
                }
            }

            Item {
                visible: win.visti.length > 0; width: parent.width; height: 32
                Titolo { anchors.verticalCenter: parent.verticalCenter; text: win.parole !== "" ? Ui.t("Risultati") : Ui.t("Tutti") }
                Btn { visible: win.parole === "" && Gio.daWindows.length > 0; anchors.right: parent.right; implicitHeight: 32; icon: "plus"; text: Ui.t("Aggiungi da Windows"); onClicked: agg.visible = true }
            }
            GridView {
                id: gg
                visible: win.visti.length > 0; x: -8; width: parent.width + 16; height: contentHeight; interactive: false
                cellWidth: Math.floor(width / Math.max(2, Math.floor(width / 176))); cellHeight: (cellWidth - 16) * 1.5 + 60
                model: win.visti
                delegate: Item {
                    id: ca
                    required property var modelData
                    required property int index
                    readonly property bool su: cm.containsMouse || win.scelto === index
                    width: gg.cellWidth; height: gg.cellHeight
                    Item {
                        x: 8; y: 6; width: parent.width - 16; height: width * 1.5
                        scale: cm.pressed ? 0.98 : ca.su ? 1.025 : 1; Behavior on scale { NumberAnimation { duration: 130; easing.type: Easing.OutCubic } }
                        Copertina { anchors.fill: parent; g: ca.modelData }
                        Rectangle { anchors.fill: parent; anchors.margins: -4; radius: 18; color: "transparent"; border.width: 3; border.color: Ui.accent; visible: win.scelto === ca.index }
                        Rectangle { visible: ca.su; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 10; width: 44; height: 44; radius: 22; color: "white"; Ic { anchors.centerIn: parent; name: "play"; size: 20; color: "#0B3FB8" } }
                    }
                    Column {
                        x: 10; width: parent.width - 20; anchors.bottom: parent.bottom; anchors.bottomMargin: 8; spacing: 1
                        Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: ca.modelData.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold }
                        Text { width: parent.width; elide: Text.ElideRight; text: ca.modelData.da || Ui.t("Negozio"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
                    }
                    MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.gioca(ca.modelData) }
                }
            }
            Column {
                visible: Gio.pronto && win.visti.length === 0; width: parent.width; spacing: 8; topPadding: 6; bottomPadding: 14
                Text { width: parent.width; wrapMode: Text.Wrap; text: win.parole !== "" ? Ui.t("Nessun risultato") : Ui.t("Ancora nessun gioco"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 24; font.weight: Font.Bold }
                Text { visible: win.parole === ""; width: Math.min(560, parent.width); wrapMode: Text.Wrap; text: Ui.t("Installa un gioco da uno di questi programmi o dal Negozio: compare qui da solo."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 15 }
                Item { width: 1; height: 4 }
                Btn { visible: win.parole === ""; main: true; implicitHeight: 40; text: Ui.t("Sfoglia i giochi del Negozio"); onClicked: Gio.apri("negozio") }
            }

            // da dove arrivano
            Column {
                visible: win.parole === ""; width: parent.width; spacing: 6
                Titolo { text: Ui.t("Dove trovarne altri") }
                Repeater {
                    model: Gio.negozi
                    Item {
                        id: ne
                        required property var modelData
                        required property int index
                        width: parent.width; height: 66
                        Image { id: ni; width: 46; height: 46; anchors.verticalCenter: parent.verticalCenter; source: "image://tema/" + ne.modelData.id; sourceSize: Qt.size(92, 92); smooth: true; mipmap: true; visible: ne.modelData.ci && status === Image.Ready && implicitWidth > 1 }
                        Og { visible: !ni.visible; width: 46; height: 46; anchors.verticalCenter: parent.verticalCenter; nome: "borsa" }
                        Column { x: 62; anchors.verticalCenter: parent.verticalCenter; width: parent.width - x - nb.width - 16; spacing: 2
                            Text { width: parent.width; elide: Text.ElideRight; text: ne.modelData.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.DemiBold }
                            Text { width: parent.width; elide: Text.ElideRight; text: Ui.t(ne.modelData.frase); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 } }
                        Btn { id: nb; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; implicitHeight: 32; text: ne.modelData.ci ? Ui.t("Apri") : Ui.t("Installa"); onClicked: Gio.negozio(ne.modelData.id) }
                        Rectangle { visible: ne.index > 0; x: 62; width: parent.width - 62; height: 1; color: Ui.line }
                    }
                }
            }
        }
    }

    // ── i controller ──
    Flickable {
        visible: win.pagina === "controller"
        x: foglio.x + 1; y: foglio.y + 1; width: foglio.width - 2; height: foglio.height - 2; clip: true
        contentWidth: width; contentHeight: cc.height + 60; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: C.ScrollBar {}
        Column {
            id: cc
            x: 32; y: 26; width: parent.width - 64; spacing: 14
            Item {
                width: parent.width; height: Math.min(430, width * 0.72)
                Og {
                    id: pi
                    readonly property bool c: Gio.pad.length > 0
                    anchors.centerIn: parent; height: parent.height * 1.08; width: height; nome: "gioco"; opacity: c ? 1 : 0.55
                    // si accende quello che premi: posizioni misurate sul disegno
                    Repeater {
                        model: [["a", 0.768, 0.478, 0.085], ["b", 0.838, 0.412, 0.085], ["x", 0.701, 0.408, 0.085], ["y", 0.772, 0.342, 0.085], ["via", 0.708, 0.307, 0.06], ["indietro", 0.271, 0.289, 0.06], ["l", 0.223, 0.224, 0.11], ["r", 0.789, 0.247, 0.11], ["ls", 0.336, 0.527, 0.15], ["rs", 0.602, 0.537, 0.15], ["su", 0.205, 0.343, 0.07], ["giu", 0.202, 0.431, 0.07], ["sx", 0.159, 0.385, 0.07], ["dx", 0.248, 0.389, 0.07], ["casa", 0.473, 0.51, 0.08], ["zl", 0.213, 0.204, 0.14], ["zr", 0.799, 0.227, 0.14]]
                        Rectangle {
                            required property var modelData
                            readonly property bool chiesto: win.impara && (modelData[0] === win.lez.tasto || (modelData[0] === "ls" && win.lez.tasto[0] === "l" && win.lez.tasto.length === 2 && "xy".includes(win.lez.tasto[1])) || (modelData[0] === "rs" && win.lez.tasto[0] === "r" && win.lez.tasto.length === 2 && "xy".includes(win.lez.tasto[1])))
                            readonly property int scr: ["a", "b", "x", "y"].indexOf(modelData[0])
                            readonly property real v: { if (win.impara) return chiesto ? 1 : 0; const t = win.tasti, k = modelData[0]; return k === "su" ? Math.max(t.su || 0, -(t.cy || 0)) : k === "giu" ? Math.max(t.giu || 0, t.cy || 0) : k === "sx" ? Math.max(t.sx || 0, -(t.cx || 0)) : k === "dx" ? Math.max(t.dx || 0, t.cx || 0) : t[k] || 0; }
                            width: pi.width * modelData[3]; height: width; radius: width / 2; x: pi.width * modelData[1] - width / 2; y: pi.height * modelData[2] - height / 2
                            color: Ui.alpha("#FF8A1E", 0.55 * v); border.width: v > 0.05 ? 3 : 0; border.color: Ui.alpha("#FF8A1E", v)
                            Text { visible: parent.scr >= 0 && win.primoPad !== null; anchors.centerIn: parent; text: visible ? win.primoPad.scritte[parent.scr] : ""; color: "#3A4A73"; font.family: "Space Grotesk"; font.pixelSize: parent.width * 0.5; font.weight: Font.Bold }
                            SequentialAnimation on scale { running: chiesto; loops: Animation.Infinite; onStopped: scale = 1; NumberAnimation { to: 1.25; duration: 450; easing.type: Easing.InOutQuad } NumberAnimation { to: 1; duration: 450; easing.type: Easing.InOutQuad } }
                        }
                    }
                    Repeater {
                        model: [["lx", "ly", 0.336, 0.527], ["rx", "ry", 0.602, 0.537]]
                        Rectangle { required property var modelData; readonly property real h: win.tasti[modelData[0]] || 0; readonly property real k: win.tasti[modelData[1]] || 0; visible: Math.abs(h) + Math.abs(k) > 0.05; width: 18; height: 18; radius: 9; color: "#FF8A1E"; border.width: 3; border.color: "white"; x: pi.width * (modelData[2] + h * .05) - 9; y: pi.height * (modelData[3] + k * .05) - 9 }
                    }
                }
            }
            Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: win.impara ? (["lx", "rx"].includes(win.lez.tasto) ? Ui.t("Spingi la levetta accesa a destra") : ["ly", "ry"].includes(win.lez.tasto) ? Ui.t("Spingi la levetta accesa in basso") : Ui.t("Premi il tasto acceso")) : win.primoPad && !win.primoPad.noto ? Ui.t("Questo controller è nuovo") : win.primoPad ? Ui.t("Premi un tasto") : Ui.t("Nessun controller collegato"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 27; font.weight: Font.Bold }
            Text { width: Math.min(600, parent.width); anchors.horizontalCenter: parent.horizontalCenter; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: win.impara ? win.lez.n + " / " + win.lez.di + "  ·  " + Ui.t("Se il tuo controller non ce l'ha, salta.") : win.primoPad && !win.primoPad.noto ? Ui.t("Insegnaci i suoi tasti una volta sola: poi va qui e nei giochi.") : win.primoPad ? Ui.t("Quello che premi si accende sul disegno. Nella libreria: levetta per scegliere, tasto in basso per giocare.") : Ui.t("Collegalo con il cavo, oppure tieni premuto il suo tasto di abbinamento e cercalo nel Bluetooth. Vanno quelli di ogni marca."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 15 }
            Btn { visible: Gio.pad.length === 0; anchors.horizontalCenter: parent.horizontalCenter; main: true; implicitHeight: 40; icon: "bt"; text: Ui.t("Cerca con il Bluetooth"); onClicked: Gio.apri("bluetooth") }
            Row { visible: win.impara; anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
                Btn { implicitHeight: 40; text: Ui.t("Annulla"); onClicked: Gio.smetti() }
                Btn { main: true; implicitHeight: 40; text: Ui.t("Salta"); onClicked: Gio.salta() } }
            Item { width: 1; height: 4 }
            Group {
                visible: Gio.pad.length > 0 && !win.impara; width: Math.min(620, parent.width); anchors.horizontalCenter: parent.horizontalCenter
                Repeater {
                    model: Gio.pad
                    Line { id: pl; required property var modelData; required property int index; first: index === 0; icon: modelData.filo ? "cable" : "bt"; title: modelData.nome; sub: modelData.filo ? Ui.t("Con il cavo") : Ui.t("Senza fili")
                        Btn { visible: pl.modelData.mio; anchors.verticalCenter: parent.verticalCenter; implicitHeight: 32; text: Ui.t("Dimentica i tasti"); onClicked: Gio.dimentica(pl.modelData.id) }
                        Btn { anchors.verticalCenter: parent.verticalCenter; implicitHeight: 32; main: !pl.modelData.noto; text: Ui.t("Insegna i tasti"); onClicked: Gio.insegna(pl.modelData.id) }
                        Text { visible: pl.modelData.carica >= 0; anchors.verticalCenter: parent.verticalCenter; text: pl.modelData.carica + "%" + (pl.modelData.incarica ? "  ·  " + Ui.t("In carica") : ""); color: pl.modelData.carica <= 20 && !pl.modelData.incarica ? "#D9480F" : Ui.muted; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold } }
                }
            }
        }
    }

    // ── le prestazioni ──
    Flickable {
        visible: win.pagina === "prestazioni"
        x: foglio.x + 1; y: foglio.y + 1; width: foglio.width - 2; height: foglio.height - 2; clip: true
        contentWidth: width; contentHeight: pc.height + 60; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: C.ScrollBar {}
        Column {
            id: pc
            x: 32; y: 14; width: Math.min(760, parent.width - 64); spacing: 20
            Testa { oggetto: "chip"; testo: Ui.t("Prestazioni") }
            Rectangle {
                visible: Gio.sistema.scheda !== undefined && !win.pronto; width: parent.width; height: Math.max(92, mt.height + 36); radius: 18; color: Ui.dark ? "#3A2410" : "#FFEFD9"
                Column { id: mt; x: 20; width: parent.width - 40 - mb.width - 16; anchors.verticalCenter: parent.verticalCenter; spacing: 3
                    Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Manca ancora qualcosa per giocare al meglio"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.Bold }
                    Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Sono pochi MB. Serve la password."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 } }
                Btn { id: mb; main: true; anchors.right: parent.right; anchors.rightMargin: 20; anchors.verticalCenter: parent.verticalCenter; implicitHeight: 38; text: Ui.t("Prepara"); onClicked: Gio.prepara() }
            }
            Group {
                title: Ui.t("Mentre giochi")
                Line { first: true; icon: "bell0"; title: Ui.t("Modalità Gioco automatica"); sub: Ui.t("A tutto schermo: niente avvisi, niente effetti, processore al massimo"); Toggle { anchors.verticalCenter: parent.verticalCenter; on: Gio.auto; onToggled: w => Gio.scegli("auto", w) } }
                Line { icon: "pc"; title: Ui.t("Mostra i fotogrammi al secondo"); sub: Gio.sistema.mangohud === false ? Ui.t("Prima premi Prepara") : Ui.t("Con le temperature, in alto a sinistra"); Toggle { enabled: Gio.sistema.mangohud !== false; opacity: enabled ? 1 : 0.4; anchors.verticalCenter: parent.verticalCenter; on: Gio.contatore; onToggled: w => Gio.scegli("contatore", w) } }
            }
            Group {
                title: Ui.t("Questo computer")
                Repeater {
                    model: { const s = Gio.sistema; return [["pc", Ui.t("Scheda video"), s.scheda || " ", s.vulkan], ["sparkle", Ui.t("Processore al massimo"), Ui.t("Quando si gioca, poi torna come prima"), s.potenza], ["play", Ui.t("Precedenza al gioco"), Ui.t("Gli altri programmi aspettano"), s.gamemode], ["bt", Ui.t("Controller riconosciuti"), "PlayStation, Xbox, Switch, Steam", s.regole]].concat(s.intel ? [["box", Ui.t("Giochi per Windows"), s.windows ? Ui.t("Pronto") : Ui.t("Si prepara dall'app Programmi Windows"), s.windows]] : []); }
                    Line { id: sl; required property var modelData; required property int index; first: index === 0; icon: modelData[0]; title: modelData[1]; sub: modelData[2]
                        Rectangle { anchors.verticalCenter: parent.verticalCenter; width: 26; height: 26; radius: 13; color: Ui.alpha(sl.modelData[3] ? "#1FA36A" : "#FF8A1E", 0.18); Ic { anchors.centerIn: parent; name: sl.modelData[3] ? "check" : "minus"; size: 15; color: sl.modelData[3] ? "#1FA36A" : "#D9680F" } } }
                }
            }
        }
    }

    // ── scegliere i giochi fra i programmi Windows ──
    Rectangle {
        id: agg
        anchors.fill: parent; visible: false; z: 80; color: Qt.rgba(0.01, 0.03, 0.09, 0.45)
        MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} onClicked: agg.visible = false }
        Rectangle {
            anchors.centerIn: parent; width: Math.min(520, parent.width - 40); height: Math.min(parent.height - 60, 150 + wl.contentHeight); radius: 26; color: Ui.card; border.width: 1; border.color: Ui.line
            MouseArea { anchors.fill: parent }
            Titolo { x: 24; y: 22; text: Ui.t("Quali di questi sono giochi?") }
            ListView { id: wl; x: 12; y: 66; width: parent.width - 24; height: parent.height - 142; clip: true; model: Gio.daWindows; boundsBehavior: Flickable.StopAtBounds
                delegate: Line { id: wd; required property var modelData; required property int index; width: wl.width; first: index === 0; title: modelData.nome; Toggle { anchors.verticalCenter: parent.verticalCenter; on: wd.modelData.si; onToggled: w => Gio.aggiungi(wd.modelData.id, w) } } }
            Btn { anchors.right: parent.right; anchors.rightMargin: 22; anchors.bottom: parent.bottom; anchors.bottomMargin: 20; main: true; implicitHeight: 40; text: Ui.t("Fatto"); onClicked: agg.visible = false }
        }
    }
    Ask { id: ask }
}
