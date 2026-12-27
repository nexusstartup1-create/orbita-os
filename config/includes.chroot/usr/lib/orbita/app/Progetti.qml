import QtQuick
import QtQuick.Window
import "ui"

// Progetti: tutto quello che stai programmando, con lo stato di git, cosa è acceso e gli attrezzi che mancano. (Off = officina.py)
Window {
    id: win
    width: 1040; height: 720; minimumWidth: 620; minimumHeight: 460
    visible: true
    title: Ui.t("Progetti")
    color: Ui.side
    property string pagina: "progetti"
    property var tutti: []
    property var porte: []
    property var attrezzi: []
    property bool letto: false
    readonly property bool vuoto: letto && tutti.length === 0
    readonly property var visti: { const q = cerca.text.trim().toLowerCase(); return q === "" ? tutti : tutti.filter(p => (p.nome + " " + p.lingua + " " + p.ramo).toLowerCase().includes(q)); }
    function porta(d) { return porte.find(p => p.cartella === d || p.cartella.startsWith(d + "/")) || null; }
    readonly property int accesi: tutti.filter(p => porta(p.cartella)).length
    function quando(t) {
        const s = Date.now() / 1000 - t;
        return s < 3600 ? Ui.t("Adesso") : s < 86400 && new Date().getDate() === new Date(t * 1000).getDate() ? Ui.t("Oggi") : s < 172800 ? Ui.t("Ieri") : Ui.data(new Date(t * 1000), "d MMM");
    }
    function vai(p) { pagina = p; if (p === "attrezzi") Off.leggiAttrezzi(); if (p === "git") Off.leggiChi(); if (p === "kali") Off.leggiKali(); }
    property var kali: ({ pronta: false, gruppi: [], strumenti: [] })
    property string gruppo: "tutti"
    property bool vscode: true
    readonly property var arnesi: { const q = cerca.text.trim().toLowerCase(); return kali.strumenti.filter(x => (gruppo === "tutti" || (gruppo === "forense" ? x.forense : x.gruppo === gruppo)) && (q === "" || x.nome.includes(q) || x.cmd.toLowerCase().includes(q) || x.cosa.toLowerCase().includes(q) || x.altri.some(y => y.toLowerCase().includes(q)))); }
    property var chi: ({})
    Connections {
        target: Off
        function onProgetti(l) { win.tutti = l; win.letto = true; }
        function onPorte(l) { win.porte = l; }
        function onAttrezzi(l) { win.attrezzi = l; }
        function onKali(k) { win.kali = k; }
        function onEditori(c) { win.vscode = c; }
        function onChi(c) { win.chi = c; if (!gn.input.activeFocus) gn.text = c.nome; if (!ge.input.activeFocus) ge.text = c.email; }
        function onCreato(ok, m) { nuovo.lavora = false; if (ok) { nuovo.visible = false; win.vai("progetti"); Off.leggi(); } else nuovo.errore = m !== "" ? Ui.t(m) : Ui.t("Non ha funzionato. Riprova."); }
    }
    onActiveChanged: if (active) { Off.leggi(); Off.leggiEditor(); if (pagina === "kali") Off.leggiKali(); if (pagina === "attrezzi") Off.leggiAttrezzi(); }
    Component.onCompleted: { Off.leggi(); Off.leggiEditor(); if (["porte", "attrezzi", "git", "kali"].includes(Sys.arg)) vai(Sys.arg); if (Sys.arg === "nuovo") nuovo.apri(); }
    Timer { interval: 3000; repeat: true; running: win.active && win.visibility !== Window.Hidden; onTriggered: Off.leggiPorte() }

    Foglio { anchors.fill: parent; anchors.margins: 8 }
    Scena {
        id: testa
        x: 22; y: 22; width: parent.width - 44; height: 176
        oggetto: win.pagina === "porte" ? "presa" : win.pagina === "attrezzi" ? "officina" : win.pagina === "git" ? "chiave" : win.pagina === "kali" ? "monitor" : "razzo"; grande: 166
        titolo: Ui.t("Progetti")
        sotto: !win.letto ? " " : win.vuoto ? Ui.t("Qui troverai tutto quello che programmi") : win.accesi > 0 ? Ui.t("%1 progetti, %2 accesi", win.tutti.length, win.accesi) : Ui.t("%1 progetti", win.tutti.length)
        Item { width: 1; height: 8 }
        Row { spacing: 8
            Btn { bianco: true; implicitHeight: 40; icon: "plus"; text: Ui.t("Nuovo progetto"); onClicked: nuovo.apri() }
            Btn { bianco: true; implicitHeight: 40; icon: "download"; text: Ui.t("Scarica da internet"); onClicked: nuovo.apri("clona") }
            Btn { bianco: true; implicitHeight: 40; icon: win.vscode ? "code" : "download"; text: win.vscode ? Ui.t("Apri VS Code") : Ui.t("Installa VS Code"); onClicked: Off.vscode() } }
    }
    // ── linguette e ricerca ──
    Rectangle {
        id: linguette
        x: 22; y: 212; width: lr.implicitWidth + 8; height: 42; radius: 21; color: Ui.dark ? Ui.alpha("#FFFFFF", 0.05) : Ui.side
        Row {
            id: lr
            x: 4; y: 4; spacing: 2
            Repeater {
                model: [["progetti", Ui.t("Progetti"), "code"], ["porte", Ui.t("Porte"), "port"], ["attrezzi", Ui.t("Attrezzi"), "gear"], ["git", "Git", "ramo"], ["kali", "Kali", "term"]]
                Rectangle {
                    id: l
                    required property var modelData
                    readonly property bool on: win.pagina === modelData[0]
                    width: lt.implicitWidth + 32; height: 34; radius: 17
                    color: on ? Ui.card : lm.containsMouse ? Ui.alpha(Ui.accent, 0.08) : "transparent"; border.width: on ? 1 : 0; border.color: Ui.line
                    Row { id: lt; anchors.centerIn: parent; spacing: 8
                        Ic { name: l.modelData[2]; size: 16; color: l.on ? Ui.accent : Ui.muted; anchors.verticalCenter: parent.verticalCenter }
                        Text { text: l.modelData[1]; color: l.on ? Ui.ink : Ui.muted; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold; anchors.verticalCenter: parent.verticalCenter } }
                    MouseArea { id: lm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.vai(l.modelData[0]) }
                }
            }
        }
    }
    Field { id: cerca; visible: win.pagina === "progetti" && !win.vuoto || win.pagina === "kali"; anchors.right: parent.right; anchors.rightMargin: 24; y: 214; width: Math.min(240, parent.width - linguette.width - 80); implicitHeight: 38; icon: "search"; hint: win.pagina === "kali" ? Ui.t("Cerca uno strumento") : Ui.t("Cerca"); onEscaped: text = "" }

    // ── i progetti ──
    GridView {
        id: g
        visible: win.pagina === "progetti" && !win.vuoto
        x: 15; y: 264; width: parent.width - 30; height: parent.height - y - 14; clip: true; boundsBehavior: Flickable.StopAtBounds
        cellWidth: Math.floor(width / Math.max(2, Math.floor(width / 310))); cellHeight: 180
        model: win.visti
        delegate: Item {
            id: c
            required property var modelData
            readonly property var p: modelData
            readonly property var acceso: win.porta(p.cartella)
            width: g.cellWidth; height: g.cellHeight
            Rectangle {
                anchors.fill: parent; anchors.margins: 7; radius: 22
                color: cm.containsMouse ? Ui.hover : Ui.dark ? Ui.alpha("#FFFFFF", 0.03) : Ui.bg; border.width: 1; border.color: c.acceso ? Ui.alpha("#1FA36A", 0.6) : Ui.line
                MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; acceptedButtons: Qt.LeftButton | Qt.RightButton
                    onClicked: m => { if (m.button === Qt.LeftButton) return Off.editor(c.p.cartella); const q = mapToItem(null, m.x, m.y); menu.show(q.x, q.y, [
                        [Ui.t("Apri nell'editor"), "pencil", () => Off.editor(c.p.cartella)], [Ui.t("Terminale"), "term", () => Off.terminale(c.p.cartella)], [Ui.t("Mostra nella cartella"), "folder", () => Off.cartella(c.p.cartella)], null,
                        [Ui.t("Lancia i test"), "check", () => Off.prova(c.p.cartella)]]); } }
                Rectangle {              // la lingua del progetto
                    id: tessera
                    x: 16; y: 16; width: 42; height: 42; radius: 13; color: Ui.alpha(c.p.colore, Ui.dark ? 0.24 : 0.2)
                    Text { anchors.centerIn: parent; text: ({ "JavaScript": "JS", "TypeScript": "TS", "C / C++": "C", "Next.js": "N", "React": "Re", "Python": "Py", "Rust": "Rs", "Go": "Go", "Java": "Ja", "Docker": "Do", "Web": "</>" })[c.p.lingua] || (c.p.lingua || "·").slice(0, 2); color: Ui.dark ? Qt.lighter(c.p.colore, 1.25) : Qt.darker(c.p.colore, 1.9); font.family: Ui.mono; font.pixelSize: 15; font.weight: Font.Bold }
                }
                Text { horizontalAlignment: Text.AlignLeft; x: 70; y: 17; width: parent.width - 70 - (vivo.visible ? vivo.width + 24 : 16); elide: Text.ElideRight; textFormat: Text.PlainText; text: c.p.nome; color: Ui.ink; font.family: Ui.display; font.pixelSize: 17; font.weight: Font.Bold }
                Text { horizontalAlignment: Text.AlignLeft; x: 70; y: 40; width: parent.width - 86; elide: Text.ElideRight; text: (c.p.lingua ? c.p.lingua + "  ·  " : "") + win.quando(c.p.ora); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Medium }
                Rectangle {              // acceso: un clic apre la pagina
                    id: vivo
                    visible: !!c.acceso; anchors.right: parent.right; anchors.rightMargin: 14; y: 15; width: vt.implicitWidth + 32; height: 25; radius: 13; color: Ui.alpha("#1FA36A", vm.containsMouse ? 0.3 : 0.17)
                    Rectangle { x: 11; anchors.verticalCenter: parent.verticalCenter; width: 7; height: 7; radius: 4; color: "#1FA36A"; SequentialAnimation on opacity { running: vivo.visible && win.active; loops: Animation.Infinite; NumberAnimation { to: 0.3; duration: 900 } NumberAnimation { to: 1; duration: 900 } } }
                    Text { id: vt; x: 23; anchors.verticalCenter: parent.verticalCenter; text: c.acceso ? c.acceso.porta : ""; color: Ui.dark ? "#7FE0B0" : "#0F7A4B"; font.family: Ui.mono; font.pixelSize: 12; font.weight: Font.Bold }
                    MouseArea { id: vm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Off.web(c.acceso.porta) }
                }
                Row {                    // git
                    x: 16; y: 72; spacing: 7
                    Ic { name: "ramo"; size: 15; color: Ui.muted; anchors.verticalCenter: parent.verticalCenter; visible: c.p.git }
                    Text { width: Math.min(implicitWidth, 130); elide: Text.ElideRight; textFormat: Text.PlainText; text: c.p.git ? c.p.ramo : Ui.t("Senza git"); color: Ui.muted; font.family: c.p.git ? Ui.mono : Ui.font; font.pixelSize: 12; anchors.verticalCenter: parent.verticalCenter }
                    Repeater {
                        model: [["●", c.p.cambiati, "#E8790C"], ["↑", c.p.avanti, "#2468EE"], ["↓", c.p.indietro, "#2468EE"]].filter(x => x[1] > 0)
                        Rectangle { id: ct; required property var modelData; width: cx.implicitWidth + 14; height: 20; radius: 10; color: Ui.alpha(modelData[2], 0.16); anchors.verticalCenter: parent.verticalCenter
                            Text { id: cx; anchors.centerIn: parent; text: ct.modelData[0] + " " + ct.modelData[1]; color: Ui.dark ? Qt.lighter(ct.modelData[2], 1.4) : Qt.darker(ct.modelData[2], 1.15); font.family: Ui.mono; font.pixelSize: 11; font.weight: Font.Bold } }
                    }
                }
                Text { horizontalAlignment: Text.AlignLeft; x: 16; y: 95; width: parent.width - 32; elide: Text.ElideRight; textFormat: Text.PlainText; text: c.p.ultimo; color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12 }
                Row {
                    anchors.right: parent.right; anchors.rightMargin: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; spacing: 2
                    Btn { visible: win.vscode; implicitHeight: 32; icon: "code"; text: "VS Code"; onClicked: Off.editor(c.p.cartella) }
                    IconBtn { visible: !win.vscode; implicitWidth: 32; implicitHeight: 32; icon: "pencil"; ink: Ui.muted; tip: Ui.t("Apri nell'editor"); onClicked: Off.editor(c.p.cartella) }
                    IconBtn { implicitWidth: 32; implicitHeight: 32; icon: "term"; ink: Ui.muted; tip: Ui.t("Terminale"); onClicked: Off.terminale(c.p.cartella) }
                    IconBtn { implicitWidth: 32; implicitHeight: 32; icon: "folder"; ink: Ui.muted; tip: Ui.t("Mostra nella cartella"); onClicked: Off.cartella(c.p.cartella) }
                }
                Btn {
                    visible: c.p.avvia !== "" || !!c.acceso; x: 14; anchors.bottom: parent.bottom; anchors.bottomMargin: 11; implicitHeight: 30; main: !c.acceso
                    icon: c.acceso ? "stop" : "play"; text: c.acceso ? Ui.t("Ferma") : Ui.t("Avvia")
                    onClicked: c.acceso ? Off.ferma(c.acceso.porta) : Off.avvia(c.p.cartella)
                }
            }
        }
    }
    Text { visible: g.visible && win.letto && win.visti.length === 0; anchors.centerIn: g; text: Ui.t("Nessun risultato"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 15 }
    Column {
        visible: win.vuoto && win.pagina === "progetti"; anchors.horizontalCenter: parent.horizontalCenter; y: 262 + Math.max(0, (parent.height - 262 - height) / 2 - 10); spacing: 10; width: Math.min(440, parent.width - 80)
        Og { anchors.horizontalCenter: parent.horizontalCenter; width: 170; height: 170; nome: "officina" }
        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Ui.t("Crea il primo progetto"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 24; font.weight: Font.Bold }
        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Ui.t("Nasce già pronto da avviare, con git e i test. Quelli che hai già compaiono da soli."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 14 }
    }

    // ── porte ──
    Flickable {
        visible: win.pagina === "porte"; x: 22; y: 268; width: parent.width - 44; height: parent.height - y - 16; clip: true; contentHeight: pg.height; boundsBehavior: Flickable.StopAtBounds
        Group {
            id: pg
            visible: win.porte.length > 0
            note: Ui.t("Sono i tuoi programmi in ascolto. Quelli segnati in arancione si raggiungono anche dagli altri dispositivi della rete.")
            Repeater {
                model: win.porte
                Line {
                    id: pl
                    required property var modelData
                    required property int index
                    first: index === 0; title: modelData.programma; sub: modelData.cartella.replace(Sys.home, "~") || " "
                    Rectangle { visible: pl.modelData.fuori; anchors.verticalCenter: parent.verticalCenter; width: ft.implicitWidth + 20; height: 24; radius: 12; color: Ui.alpha("#FF8A1E", 0.18); Text { id: ft; anchors.centerIn: parent; text: Ui.t("Visibile in rete"); color: Ui.dark ? "#FFB877" : "#A85200"; font.family: Ui.font; font.pixelSize: 11; font.weight: Font.Bold } }
                    Text { anchors.verticalCenter: parent.verticalCenter; rightPadding: 8; text: pl.modelData.porta; color: Ui.accent; font.family: Ui.mono; font.pixelSize: 16; font.weight: Font.Bold }
                    Btn { implicitHeight: 32; text: Ui.t("Apri"); onClicked: Off.web(pl.modelData.porta) }
                    Btn { implicitHeight: 32; text: Ui.t("Ferma"); onClicked: ask.show(Ui.t("Fermare «%1»?", pl.modelData.programma), Ui.t("Quello che non hai salvato va perso."), Ui.t("Ferma"), null, () => Off.ferma(pl.modelData.porta), true) }
                }
            }
        }
    }
    Column {
        visible: win.pagina === "porte" && win.porte.length === 0; anchors.horizontalCenter: parent.horizontalCenter; y: 340; spacing: 8; width: 420
        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: Ui.t("Niente acceso"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 24; font.weight: Font.Bold }
        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Ui.t("Quando avvii un progetto, la sua porta compare qui."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 14 }
    }

    // ── attrezzi ──
    GridView {
        id: ga
        visible: win.pagina === "attrezzi"; x: 15; y: 264; width: parent.width - 30; height: parent.height - y - 14; clip: true; boundsBehavior: Flickable.StopAtBounds
        cellWidth: Math.floor(width / Math.max(2, Math.floor(width / 310))); cellHeight: 94
        model: win.attrezzi
        delegate: Item {
            id: t
            required property var modelData
            readonly property bool ok: modelData.ci === modelData.su
            width: ga.cellWidth; height: ga.cellHeight
            Rectangle {
                anchors.fill: parent; anchors.margins: 7; radius: 20; color: Ui.dark ? Ui.alpha("#FFFFFF", 0.03) : Ui.bg; border.width: 1; border.color: Ui.line
                Rectangle { x: 16; anchors.verticalCenter: parent.verticalCenter; width: 36; height: 36; radius: 18; color: Ui.alpha(t.ok ? "#1FA36A" : Ui.accent, 0.16); Ic { anchors.centerIn: parent; name: t.ok ? "check" : "download"; size: 18; color: t.ok ? "#1FA36A" : Ui.accent } }
                Column { x: 64; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 64 - (ib.visible ? ib.width + 26 : 16); spacing: 2
                    Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; text: ({ php: "PHP", github: "GitHub", vscode: "VS Code", node: "Node.js", base: Ui.t("Base"), terminale: Ui.t("Terminale"), database: "Database" })[t.modelData.nome] || t.modelData.nome.charAt(0).toUpperCase() + t.modelData.nome.slice(1); color: Ui.ink; font.family: Ui.display; font.pixelSize: 16; font.weight: Font.Bold }
                    Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; text: t.ok ? Ui.t("Installato") : Ui.t("Mancano %1", t.modelData.manca.join(", ")); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 } }
                Btn { id: ib; visible: !t.ok; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; implicitHeight: 32; text: Ui.t("Installa"); onClicked: Off.installa(t.modelData.nome) }
            }
        }
    }

    // ── gli strumenti di Kali ── a sinistra gli argomenti, a destra i comandi
    Item {
        visible: win.pagina === "kali"; x: 22; y: 268; width: parent.width - 44; height: parent.height - y - 16
        ListView {
            id: gk0
            width: 212; height: parent.height; clip: true; boundsBehavior: Flickable.StopAtBounds; spacing: 2
            model: [["tutti", Ui.t("Tutti")], ...win.kali.gruppi.map(x => [x[0], Ui.t(x[1])])]
            delegate: Rectangle {
                id: gd
                required property var modelData
                readonly property bool on: win.gruppo === modelData[0]
                width: gk0.width; height: 36; radius: 12; color: on ? Ui.alpha(Ui.accent, 0.16) : gm.containsMouse ? Ui.hover : "transparent"
                Text { horizontalAlignment: Text.AlignLeft; x: 14; width: parent.width - 28; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; text: gd.modelData[1]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: gd.on ? Font.Bold : Font.Medium }
                MouseArea { id: gm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.gruppo = gd.modelData[0] }
            }
        }
        Item {
            id: kd
            x: 232; width: parent.width - 232; height: parent.height
            Row {
                id: kt
                width: parent.width; height: 44; spacing: 10
                Text { horizontalAlignment: Text.AlignLeft; width: parent.width - kb.width - (ki.visible ? ki.width + 10 : 0) - 10; anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; text: win.kali.pronta ? Ui.t("Nel terminale basta scrivere il nome: se manca, si installa da solo. Usali solo su sistemi tuoi o con un'autorizzazione.") : Ui.t("La Kali vera, a parte: non tocca i programmi di Orbita. Si prepara la prima volta, circa 200 MB."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 }
                Btn { id: ki; visible: win.kali.pronta && !["tutti", "altro"].includes(win.gruppo); implicitHeight: 34; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Installa il gruppo"); onClicked: Off.installaKali(win.gruppo) }
                Btn { id: kb; main: true; implicitHeight: 34; anchors.verticalCenter: parent.verticalCenter; icon: win.kali.pronta ? "term" : "download"; text: win.kali.pronta ? Ui.t("Apri Kali") : Ui.t("Prepara Kali"); onClicked: Off.apriKali("") }
            }
            ListView {
                id: kl
                y: 54; width: parent.width; height: parent.height - y; clip: true; boundsBehavior: Flickable.StopAtBounds; model: win.arnesi; cacheBuffer: 400
                delegate: Item {
                    id: kr
                    required property var modelData
                    required property int index
                    width: kl.width; height: 56
                    Rectangle { visible: kr.index > 0; x: 12; width: parent.width - 24; height: 1; color: Ui.line }
                    Rectangle { anchors.fill: parent; anchors.topMargin: 2; anchors.bottomMargin: 2; radius: 12; color: km.containsMouse ? Ui.hover : "transparent" }
                    MouseArea { id: km; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton }
                    Column { x: 12; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 24 - ko.width - 12; spacing: 2
                        Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: kr.modelData.cmd + (kr.modelData.altri.length > 0 ? "   +" + kr.modelData.altri.length : ""); color: Ui.ink; font.family: Ui.mono; font.pixelSize: 14; font.weight: Font.Bold }
                        Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: kr.modelData.cosa; color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 } }
                    Btn { id: ko; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; implicitHeight: 32; text: Ui.t("Apri"); onClicked: Off.apriKali(kr.modelData.cmd) }
                }
            }
            Text { visible: win.kali.strumenti.length > 0 && win.arnesi.length === 0; anchors.centerIn: kl; text: Ui.t("Nessun risultato"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 15 }
        }
    }

    // ── git: chi sei, e la chiave per GitHub ──
    Flickable {
        visible: win.pagina === "git"; x: 22; y: 268; width: parent.width - 44; height: parent.height - y - 16; clip: true; contentHeight: gcol.height; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: gcol
            width: Math.min(720, parent.width); spacing: 22
            Group {
                title: Ui.t("La tua firma"); note: Ui.t("Git la scrive accanto a ogni modifica che salvi. Se pubblichi un progetto la vedono tutti.")
                Line { first: true; title: Ui.t("Nome"); Field { id: gn; anchors.verticalCenter: parent.verticalCenter; width: Math.min(300, gcol.width * 0.55); implicitHeight: 36; onAccepted: ge.input.forceActiveFocus() } }
                Line { title: Ui.t("Posta"); Field { id: ge; anchors.verticalCenter: parent.verticalCenter; width: Math.min(300, gcol.width * 0.55); implicitHeight: 36; onAccepted: gs.salva() } }
                Line { id: gs
                    function salva() { if (gb.enabled) Off.salvaChi(gn.text.trim(), ge.text.trim()); }
                    title: gb.uguale && gn.text !== "" ? Ui.t("Salvato") : " "
                    Btn { id: gb; readonly property bool uguale: gn.text.trim() === (win.chi.nome || "") && ge.text.trim() === (win.chi.email || ""); anchors.verticalCenter: parent.verticalCenter; implicitHeight: 34; main: true; text: Ui.t("Salva"); enabled: !uguale && gn.text.trim() !== "" && /^[^\s@]+@[^\s@]+$/.test(ge.text.trim()); onClicked: gs.salva() } }
            }
            Group {
                title: Ui.t("La chiave per GitHub"); note: Ui.t("Copiala, apri GitHub e incollala lì: da quel momento questo computer può scaricare e caricare i tuoi progetti senza password. La parte segreta non esce mai da qui.")
                Line { first: true; icon: "lock"; strong: !!win.chi.chiave; title: win.chi.chiave ? Ui.t("La chiave è pronta") : Ui.t("Non hai ancora una chiave"); sub: win.chi.chiave ? win.chi.chiave : ""
                    Btn { visible: !win.chi.chiave; anchors.verticalCenter: parent.verticalCenter; implicitHeight: 34; main: true; text: Ui.t("Crea"); onClicked: Off.creaChiave() }
                    Btn { id: gk; property bool fatto: false; visible: !!win.chi.chiave; anchors.verticalCenter: parent.verticalCenter; implicitHeight: 34; text: fatto ? Ui.t("Copiata") : Ui.t("Copia"); onClicked: { Off.copia(win.chi.chiave); fatto = true; } }
                    Btn { visible: !!win.chi.chiave; anchors.verticalCenter: parent.verticalCenter; implicitHeight: 34; main: gk.fatto; text: Ui.t("Apri GitHub"); onClicked: Off.github() } }
            }
        }
    }

    // ── nuovo progetto ──
    Rectangle {
        id: nuovo; objectName: "nuovo"
        property string tipo: "web"
        property string errore: ""
        property bool lavora: false
        function apri(t) { tipo = t || (tipo === "clona" ? "web" : tipo); nome.text = ""; errore = ""; lavora = false; visible = true; nome.input.forceActiveFocus(); }
        function crea() { if (nome.text.trim() === "" || lavora) return; errore = ""; lavora = true; Off.crea(tipo, nome.text.trim()); }
        anchors.fill: parent; visible: false; z: 80; color: Qt.rgba(0.01, 0.03, 0.09, 0.45)
        MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} onClicked: if (!nuovo.lavora) nuovo.visible = false }
        Rectangle {
            anchors.centerIn: parent; width: Math.min(600, parent.width - 40); height: nc.implicitHeight + 52; radius: 28; color: Ui.card; border.width: 1; border.color: Ui.line
            MouseArea { anchors.fill: parent }
            Og { nome: "razzo"; width: 120; height: 120; anchors.right: parent.right; anchors.rightMargin: 22; y: -48; rotation: nuovo.lavora ? 12 : 0; Behavior on rotation { NumberAnimation { duration: 500; easing.type: Easing.InOutQuad } } }
            Column {
                id: nc
                x: 26; y: 26; width: parent.width - 52; spacing: 16
                Text { text: nuovo.tipo === "clona" ? Ui.t("Scarica da internet") : Ui.t("Nuovo progetto"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 25; font.weight: Font.Bold }
                Field { id: nome; width: parent.width; implicitHeight: 44; radius: 22; hint: nuovo.tipo === "clona" ? "github.com/…" : Ui.t("Come si chiama?"); onAccepted: nuovo.crea(); onEscaped: nuovo.visible = false }
                Text { horizontalAlignment: Text.AlignLeft; visible: nuovo.tipo === "clona"; width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Incolla l'indirizzo del progetto: GitHub, GitLab o qualsiasi altro. Finisce nella cartella Progetti."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 }
                Grid {
                    visible: nuovo.tipo !== "clona"; columns: 5; spacing: 10
                    Repeater {
                        model: [["web", Ui.t("Sito web"), "</>", "#FF7A2E"], ["python", "Python", "Py", "#4B8BD8"], ["node", "Node.js", "JS", "#E0B400"], ["react", "React", "Re", "#1FA3CF"], ["c", "C", "C", "#6D8FC9"], ["go", "Go", "Go", "#1FA3CF"], ["rust", "Rust", "Rs", "#DE7A4A"], ["gioco", Ui.t("Gioco"), "▶", "#5A4BC4"], ["vuoto", Ui.t("Vuoto"), "+", "#8A96AC"]]
                        Rectangle {
                            id: tp
                            required property var modelData
                            readonly property bool on: nuovo.tipo === modelData[0]
                            width: (nc.width - 40) / 5; height: 88; radius: 18; color: on ? Ui.alpha(Ui.accent, 0.12) : tm.containsMouse ? Ui.hover : Ui.bg; border.width: on ? 2 : 1; border.color: on ? Ui.accent : Ui.line
                            Text { anchors.horizontalCenter: parent.horizontalCenter; y: 17; text: tp.modelData[2]; color: Ui.dark ? Qt.lighter(tp.modelData[3], 1.15) : Qt.darker(tp.modelData[3], 1.2); font.family: Ui.mono; font.pixelSize: 23; font.weight: Font.Bold }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; y: 56; width: parent.width - 12; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: tp.modelData[1]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                            MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { nuovo.tipo = tp.modelData[0]; nome.input.forceActiveFocus(); } }
                        }
                    }
                }
                Text { horizontalAlignment: Text.AlignLeft; visible: nuovo.errore !== ""; width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: nuovo.errore; color: Ui.danger; font.family: Ui.font; font.pixelSize: 13 }
                Row { anchors.right: parent.right; spacing: 8
                    Btn { implicitHeight: 40; text: Ui.t("Annulla"); enabled: !nuovo.lavora; onClicked: nuovo.visible = false }
                    Btn { implicitHeight: 40; main: true; enabled: nome.text.trim() !== "" && !nuovo.lavora; text: nuovo.lavora ? nuovo.tipo === "clona" ? Ui.t("Lo scarico…") : Ui.t("Lo preparo…") : nuovo.tipo === "clona" ? Ui.t("Scarica") : Ui.t("Crea"); onClicked: nuovo.crea() } }
            }
        }
    }
    Menu { id: menu }
    Ask { id: ask }
}
