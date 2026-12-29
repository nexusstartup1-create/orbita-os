import QtQuick
import QtQuick.Dialogs
import QtQuick.Effects
import QtQuick.Window
import "ui"

// Impostazioni → Schermata di blocco. In alto la schermata in piccolo: l'orario è lo stesso pezzo che disegna quella vera
// (OraBlocco.qml della shell, alla misura di questo schermo) e si ingrandisce tirandone un angolo.
Column {
    id: pg
    property var fin                               // la finestra di Impostazioni
    readonly property var dati: fin.data_.blocco || ({ scelte: { ora: 1, posto: "centro", cifre: "piene", colore: "blu", sfondo: "pianeta", data: true, luna: true, musica: true, batteria: true }, nome: "", scrivania: "orizzonti", conf: "", tasti: "IT", batteria: false, shell: "" })
    property var s: dati.scelte                    // quello che si vede adesso, anche a metà di un trascinamento
    onDatiChanged: if (!attesa.running && !tira.mano) s = dati.scelte
    width: parent ? parent.width : 0; spacing: 20

    readonly property bool dentro: orologio.item !== null
    readonly property real massimo: dentro ? orologio.item.mis.massimo : 2
    readonly property real ora: Math.min(s.ora, massimo)
    readonly property bool cambiata: s.ora !== 1 || s.posto !== "centro" || s.cifre !== "piene" || s.colore !== "blu" || s.sfondo !== "pianeta" || !s.data || !s.luna || !s.musica || !s.batteria
    // vicino alla grandezza di fabbrica si ferma lì
    function giusta(v) { v = Math.max(0.4, Math.min(massimo, v)); return Math.abs(v - 1) < 0.03 ? 1 : Math.round(v * 100) / 100; }
    function metti(o) { s = Object.assign({}, s, o); }
    property real volta: 0
    function salva() { attesa.restart(); volta = Math.max(Date.now(), volta + 1); fin.act("salva", [JSON.stringify(s), volta]); }
    function scegli(o) { metti(o); salva(); }
    Timer { id: attesa; interval: 700; onTriggered: if (!tira.mano) pg.s = pg.dati.scelte }            // le risposte in ritardo non riportano indietro quello che si è appena scelto

    component T: Text { color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; textFormat: Text.PlainText }

    Group {
        note: Ui.t("Trascina un angolo dell'orario per cambiarne la grandezza. La password resta sempre libera.")
        Item {
            width: parent.width; height: quadro.height + 32
            Item {
                id: quadro
                // le misure vere di questo schermo, poi tutto in piccolo
                readonly property real largo: Screen.width >= 640 ? Screen.width : 1920
                readonly property real alto: Screen.height >= 480 ? Screen.height : 1080
                readonly property real k: Math.min((pg.width - 32) / largo, 420 / alto)
                readonly property real u: Math.max(0.68, Math.min(1.25, alto / 1080))
                readonly property string foto: pg.s.sfondo === "pianeta" ? "" : pg.s.sfondo === "scrivania" ? pg.scrivania() : Sys.url(pg.dati.conf + "/" + pg.s.sfondo.slice(4))
                readonly property bool pianeta: foto === "" || fondo.status === Image.Error
                readonly property bool vivo: pg.fin.active && !tira.mano
                x: Math.round((parent.width - width) / 2); y: 16; width: Math.round(largo * k); height: Math.round(alto * k)
                clip: true
                Accessible.role: Accessible.Graphic; Accessible.name: Ui.t("Anteprima")
                Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: "#050A1C" } GradientStop { position: 0.45; color: "#0B1A45" } GradientStop { position: 0.8; color: "#1B4099" } } }
                Item {
                    width: quadro.largo; height: quadro.alto; scale: quadro.k; transformOrigin: Item.TopLeft
                    Loader { anchors.fill: parent; active: quadro.pianeta && pg.dati.shell !== ""; source: Sys.url(pg.dati.shell + "/Stelle.qml") }
                }
                Loader {      // il pianetino, con le stesse proporzioni di Lock.qml ma disegnato già piccolo
                    id: mondo
                    anchors.fill: parent; active: quadro.pianeta && pg.dati.shell !== ""
                    source: Sys.url(pg.dati.shell + "/Mondo.qml")
                    onLoaded: {
                        item.notte = true; item.buio = 1;
                        item.raggio = Qt.binding(() => Math.max(860 * quadro.u, quadro.largo * 0.45) * quadro.k);
                        item.cima = Qt.binding(() => pg.dentro ? orologio.item.mis.cima * quadro.k : quadro.height * 0.79); item.grandezza = Qt.binding(() => 0.62 * quadro.u * quadro.k);
                    }
                    NumberAnimation { target: mondo.item; property: "angolo"; from: 346; to: 706; duration: 150000; loops: Animation.Infinite; running: mondo.item !== null; paused: running && (!quadro.vivo || Ui.fermo) }
                }
                Image {
                    id: fondo
                    anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false; source: quadro.foto; sourceSize.width: 1360; mipmap: true; visible: status === Image.Ready
                    Rectangle { anchors.fill: parent; color: "#050A1C"; opacity: pg.s.sfondo === "scrivania" && !String(pg.dati.scrivania).startsWith("mia:") ? 0.3 : 0.6 }
                }
                Item {
                    id: schermo
                    width: quadro.largo; height: quadro.alto; scale: quadro.k; transformOrigin: Item.TopLeft
                    Loader {
                        id: orologio
                        anchors.fill: parent; active: pg.dati.shell !== ""; source: Sys.url(pg.dati.shell + "/OraBlocco.qml")
                        onLoaded: {
                            item.scelte = Qt.binding(() => pg.s); item.adesso = Qt.binding(() => minuto.adesso); item.fontUi = Ui.font; item.gira = Qt.binding(() => quadro.vivo);
                            item.giorno = Qt.binding(() => pg.giorno(minuto.adesso));
                        }
                    }
                    Timer { id: minuto; property date adesso: new Date(); interval: 5000; repeat: true; running: true; onTriggered: adesso = new Date() }
                    // l'accesso, com'è in Lock.qml: qui è solo un disegno
                    Column {
                        anchors.horizontalCenter: parent.horizontalCenter; spacing: 13 * quadro.u
                        y: pg.dentro ? orologio.item.mis.accessoY : quadro.alto * 0.335
                        Item { anchors.horizontalCenter: parent.horizontalCenter; width: 118 * quadro.u; height: width
                            Image { anchors.fill: parent; source: pg.dati.shell !== "" ? Sys.url(pg.dati.shell + "/img/mondo/oblo.png") : ""; sourceSize: Qt.size(240, 240); smooth: true; mipmap: true }
                            T { anchors.centerIn: parent; text: (Array.from(pg.dati.nome)[0] || "").toUpperCase(); color: "white"; font.family: Ui.display; font.pixelSize: Math.round(44 * quadro.u); font.weight: Font.Bold } }
                        T { anchors.horizontalCenter: parent.horizontalCenter; text: pg.dati.nome; color: "#F4F7FC"; font.family: Ui.display; font.pixelSize: Math.round(25 * quadro.u); font.weight: Font.Bold }
                        Rectangle { width: 340; height: 58; radius: height / 2; color: Qt.rgba(0.03, 0.07, 0.2, !quadro.pianeta || (pg.dentro && orologio.item.mis.spinto) ? 0.82 : 0.62); border.width: 1.5; border.color: Qt.rgba(1, 1, 1, 0.26)
                            Ic { x: 21; anchors.verticalCenter: parent.verticalCenter; name: "lock"; size: 19; color: Qt.rgba(0.92, 0.95, 1, 0.68) }
                            T { x: 52; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Password"); color: Qt.rgba(0.92, 0.95, 1, 0.68); font.pixelSize: Ui.tCapo; font.weight: Font.DemiBold }
                            Rectangle { width: 42; height: 42; radius: height / 2; anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter; color: Qt.rgba(1, 1, 1, 0.16); Ic { anchors.centerIn: parent; name: "arrow"; rotation: 45; color: "white"; size: 19; stroke: 2.5 } } }
                    }
                    Item {
                        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 28 }
                        height: 48
                        Lastra { width: st.implicitWidth + 36
                            Row { id: st; anchors.centerIn: parent; spacing: 13
                                Voce { text: pg.dati.tasti }
                                Ic { anchors.verticalCenter: parent.verticalCenter; name: "wifi"; size: 19; color: "#F4F7FC" }
                                Ic { visible: pg.dati.batteria && pg.s.batteria; anchors.verticalCenter: parent.verticalCenter; name: "battery"; size: 21; color: "#F4F7FC" } } }
                        Lastra { visible: pg.s.musica; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; width: 330; height: 66
                            Rectangle { x: 9; anchors.verticalCenter: parent.verticalCenter; width: 48; height: 48; radius: height / 2; color: "#FF8A1E"; Ic { anchors.centerIn: parent; name: "music"; size: 22; color: "white" } }
                            Voce { x: 70; text: Ui.t("Musica"); font.pixelSize: 15 }
                            Rectangle { width: 42; height: 42; radius: height / 2; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; color: Qt.rgba(1, 1, 1, 0.16); Ic { anchors.centerIn: parent; name: "play"; size: 18; color: "white" } } }
                        Row { anchors.right: parent.right; spacing: 8
                            Repeater { model: [[Ui.t("Riposo"), "moon"], [Ui.t("Riavvia"), "restart"], [Ui.t("Spegni"), "power"]]
                                Lastra { id: la; required property var modelData; width: lr.implicitWidth + 32; Row { id: lr; anchors.centerIn: parent; spacing: 9; Ic { anchors.verticalCenter: parent.verticalCenter; name: la.modelData[1]; size: 17; color: "#F4F7FC" } Voce { text: la.modelData[0] } } } } }
                    }
                }
                // ── la cornice dell'orario: si tira dagli angoli, nelle misure della finestra così le maniglie sono sempre uguali ──
                Item {
                    id: tira
                    property bool mano: false
                    readonly property rect r: pg.dentro ? orologio.item.riquadro : Qt.rect(0, 0, 0, 0)
                    readonly property real verso: pg.s.posto === "sinistra" ? 0 : pg.s.posto === "destra" ? 1 : 0.5      // il lato che sta fermo
                    visible: pg.dentro
                    x: r.x * quadro.k - 6; y: r.y * quadro.k; width: r.width * quadro.k + 12; height: r.height * quadro.k
                    Rectangle { anchors.fill: parent; radius: 8; color: "transparent"; border.width: 1.5; border.color: Qt.rgba(1, 1, 1, tira.mano ? 0.95 : 0.5) }
                    Repeater {
                        model: [[0, 0], [1, 0], [0, 1], [1, 1]]
                        Item {
                            id: ang
                            required property var modelData
                            visible: modelData[0] !== tira.verso
                            x: modelData[0] * tira.width - width / 2; y: modelData[1] * tira.height - height / 2; width: 30; height: 30
                            Rectangle { anchors.centerIn: parent; width: 14; height: 14; radius: height / 2; color: "white"; border.width: 3; border.color: Ui.accent; scale: am.pressed ? 1.25 : am.containsMouse ? 1.12 : 1; Behavior on scale { NumberAnimation { duration: Ui.rapido } } }
                            MouseArea {
                                id: am
                                anchors.fill: parent; hoverEnabled: true; preventStealing: true
                                cursorShape: ang.modelData[0] === ang.modelData[1] ? Qt.SizeFDiagCursor : Qt.SizeBDiagCursor
                                property real parte; property point fermo; property point leva
                                // quanto si è allungata la diagonale fra il punto fermo e l'angolo preso
                                onPressed: m => { const p = mapToItem(quadro, m.x, m.y); parte = pg.ora; fermo = Qt.point(tira.x + tira.width * tira.verso, tira.y + tira.height / 2); leva = Qt.point(p.x - fermo.x, p.y - fermo.y); tira.mano = true; }
                                onPositionChanged: m => { if (!pressed) return; const p = mapToItem(quadro, m.x, m.y), q = leva.x * leva.x + leva.y * leva.y; if (q > 0) pg.metti({ ora: pg.giusta(parte * ((p.x - fermo.x) * leva.x + (p.y - fermo.y) * leva.y) / q) }); }
                                onReleased: { tira.mano = false; if (pg.s.ora !== parte) pg.salva(); }
                                onCanceled: { tira.mano = false; pg.metti({ ora: parte }); }
                            }
                        }
                    }
                }
                Rectangle { anchors.fill: parent; anchors.margins: -10; radius: 24; color: "transparent"; border.width: 10; border.color: Ui.card }      // angoli tondi
            }
        }
        Line {
            icon: "clock"; title: Ui.t("Grandezza dell'orario")
            Item {
                id: cur
                width: 250; height: 28; anchors.verticalCenter: parent.verticalCenter
                // da tastiera: frecce, Pag su e giù, Inizio e Fine
                property real value: pg.ora
                readonly property real minimumValue: 0.4
                readonly property real maximumValue: pg.massimo
                readonly property real stepSize: 0.05
                activeFocusOnTab: true
                Accessible.role: Accessible.Slider; Accessible.name: Ui.t("Grandezza dell'orario"); Accessible.description: Math.round(pg.ora * 100) + "%"; Accessible.focusable: true; Accessible.focused: activeFocus
                Accessible.onIncreaseAction: va(pg.ora + stepSize)
                Accessible.onDecreaseAction: va(pg.ora - stepSize)
                function va(v) { v = Math.max(0.4, Math.min(pg.massimo, Math.round(v * 100) / 100)); if (v !== pg.s.ora) pg.scegli({ ora: v }); }
                Keys.onPressed: e => {
                    const d = e.key === Qt.Key_Right || e.key === Qt.Key_Up ? stepSize : e.key === Qt.Key_Left || e.key === Qt.Key_Down ? -stepSize : e.key === Qt.Key_PageUp ? 0.25 : e.key === Qt.Key_PageDown ? -0.25 : 0;
                    if (d !== 0) va(pg.ora + d); else if (e.key === Qt.Key_Home) va(0.4); else if (e.key === Qt.Key_End) va(pg.massimo); else return;
                    e.accepted = true;
                }
                Rectangle { anchors.fill: parent; anchors.margins: -3; radius: Ui.rL; color: "transparent"; border.width: cur.activeFocus ? 2 : 0; border.color: Ui.fuoco }
                Bar { id: bar; anchors.fill: parent; from: 0.4; to: pg.massimo; onMoved: v => pg.metti({ ora: pg.giusta(v) }); onReleased: { value = pg.ora; pg.salva(); } }
                Binding { target: bar; property: "value"; value: pg.ora; restoreMode: Binding.RestoreNone }
            }
            T { width: 46; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter; text: Math.round(pg.ora * 100) + "%"; color: Ui.muted; font.pixelSize: Ui.tVoce }
        }
        Line { icon: "fit"; title: Ui.t("Posizione")
            Repeater { model: [["sinistra", Ui.t("A sinistra")], ["centro", Ui.t("Al centro")], ["destra", Ui.t("A destra")]]
                Btn { required property var modelData; text: modelData[1]; main: pg.s.posto === modelData[0]; onClicked: pg.scegli({ posto: modelData[0] }) } } }
        Line { height: 66; icon: "text"; title: Ui.t("Cifre")
            Repeater { model: [["piene", Ui.t("Piene"), Ui.display, 700, 27], ["sottili", Ui.t("Sottili"), Ui.display, 300, 27], ["alte", Ui.t("Alte"), "Bebas Neue", 700, 31]]
                Rectangle { id: ci; required property var modelData; readonly property bool on: pg.s.cifre === modelData[0]; width: 74; height: 46; radius: Ui.rM; color: cm.containsMouse ? Ui.hover : Ui.bg; border.width: on ? 3 : 1; border.color: on ? Ui.accent : Ui.line
                    T { anchors.centerIn: parent; text: "24"; font.family: ci.modelData[2]; font.weight: ci.modelData[3]; font.pixelSize: ci.modelData[4] }
                    Tasto { anchors.margins: -3; ruolo: Accessible.RadioButton; nome: ci.modelData[1]; acceso: ci.on; onPremuto: pg.scegli({ cifre: ci.modelData[0] }) }
                    MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pg.scegli({ cifre: ci.modelData[0] }) } } } }
        Line { icon: "brush"; title: Ui.t("Colore dei minuti")
            Repeater { model: [["blu", "#7DB4FF", Ui.t("Blu")], ["bianco", "#F4F7FC", Ui.t("Bianco")], ["arancio", "#FF9A3D", Ui.t("Arancio")], ["verde", "#74D39C", Ui.t("Verde")], ["rosa", "#FF9FBC", Ui.t("Rosa")]]
                Rectangle { id: co; required property var modelData; readonly property bool on: pg.s.colore === modelData[0]; width: 28; height: 28; radius: height / 2; color: modelData[1]; border.width: 1; border.color: modelData[0] === "bianco" ? Ui.line : "transparent"
                    Ic { visible: co.on; anchors.centerIn: parent; name: "check"; size: 17; stroke: 2.6; color: "#131A26" }
                    Tasto { anchors.margins: -3; ruolo: Accessible.RadioButton; nome: co.modelData[2]; acceso: co.on; onPremuto: pg.scegli({ colore: co.modelData[0] }) }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: pg.scegli({ colore: co.modelData[0] }) } } } }
    }

    // ── sfondo ──
    function scrivania() {      // gli sfondi di Orbita nella versione di notte, come fa Lock.qml
         const w = String(dati.scrivania); return Sys.url(w.startsWith("mia:") ? w.slice(4) : "/usr/share/backgrounds/orbita/" + w + "-notte.jpg"); }
    function sfondo(quale) { if (quale === "mia") scegliFoto.open(); else scegli({ sfondo: quale }); }
    component Tonda: Item {      // immagine che riempie, con gli angoli tondi
        property alias source: ti.source
        Image { id: ti; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false; sourceSize.width: 480; visible: false; layer.enabled: true }
        Rectangle { id: tm; anchors.fill: parent; radius: Ui.rM; visible: false; layer.enabled: true }
        MultiEffect { visible: ti.status === Image.Ready; anchors.fill: parent; source: ti; maskEnabled: true; maskSource: tm; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
    }
    Group {
        title: Ui.t("Sfondo"); note: Ui.t("La foto si vede prima della password: scegline una che possono guardare tutti.")
        Item { width: parent.width; height: sfondi.height + 32
            Row { id: sfondi; x: 16; y: 16; spacing: 14
                Repeater { model: [["pianeta", Ui.t("Pianetino")], ["scrivania", Ui.t("Quello della scrivania")], ["mia", Ui.t("Una tua foto")]]
                    Column { id: sf; required property var modelData; readonly property string w: pg.s.sfondo; readonly property bool mine: modelData[0] === "mia"; readonly property bool on: mine ? w.startsWith("mia:") : w === modelData[0]; spacing: 9
                        Rectangle { width: (pg.width - 60) / 3; height: width * 0.5625; radius: Ui.rL; color: "transparent"; border.width: sf.on ? 3 : 0; border.color: Ui.accent
                            Item { anchors.fill: parent; anchors.margins: 5
                                Rectangle { visible: sf.mine ? !sf.on : sf.modelData[0] === "pianeta"; anchors.fill: parent; radius: Ui.rM; color: sf.mine ? Ui.hover : "#0B1A45"; Ic { visible: sf.mine; anchors.centerIn: parent; name: "plus"; size: 28; color: Ui.accent } }
                                Item { visible: sf.modelData[0] === "pianeta"; anchors.fill: parent; clip: true
                                    Image { width: parent.width * 1.5; height: width; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height * 0.2; sourceSize.width: 480; mipmap: true; asynchronous: true; source: sf.modelData[0] === "pianeta" && pg.dati.shell !== "" ? Sys.url(pg.dati.shell + "/img/mondo/notte.png") : "" }
                                    Rectangle { anchors.fill: parent; anchors.margins: -10; radius: 24; color: "transparent"; border.width: 10; border.color: Ui.card } }
                                Tonda { visible: String(source) !== ""; anchors.fill: parent; source: sf.mine ? (sf.on ? Sys.url(pg.dati.conf + "/" + sf.w.slice(4)) : "") : sf.modelData[0] === "scrivania" ? pg.scrivania() : "" } }
                            Tasto { ruolo: Accessible.RadioButton; nome: sf.modelData[1]; acceso: sf.on; onPremuto: pg.sfondo(sf.modelData[0]) }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: pg.sfondo(sf.modelData[0]) } }
                        T { width: (pg.width - 60) / 3; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: sf.modelData[1]; font.pixelSize: Ui.tVoce; font.weight: sf.on ? Font.Bold : Font.Medium } } } } }
    }
    FileDialog { id: scegliFoto; title: Ui.t("Scegli una foto"); nameFilters: [Ui.t("Immagini (*.jpg *.jpeg *.png *.webp *.JPG *.JPEG *.PNG)")]; onAccepted: pg.fin.act("foto", [Sys.path(String(selectedFile))], Ui.t("Un momento…")) }

    // ── cosa mostrare ──
    Group {
        title: Ui.t("Cosa mostrare")
        Repeater { model: [["data", "note", Ui.t("Data"), ""], ["luna", "moon", Ui.t("Luna"), Ui.t("Al posto dei due punti dell'orario")], ["musica", "music", Ui.t("Musica"), Ui.t("Il brano che stai ascoltando")], ["batteria", "battery", Ui.t("Batteria"), Ui.t("La carica, sui portatili")]]
            Line { id: cm2; required property var modelData; required property int index; first: index === 0; icon: modelData[1]; title: modelData[2]; sub: modelData[3]
                Toggle { on: pg.s[cm2.modelData[0]]; onToggled: w => { const o = {}; o[cm2.modelData[0]] = w; pg.scegli(o); } } } }
    }
    Row {
        spacing: 10
        Btn { text: Ui.t("Blocca lo schermo"); icon: "lock"; onClicked: pg.fin.act("prova") }
        Btn { text: Ui.t("Rimetti com'era"); icon: "undo"; enabled: pg.cambiata; onClicked: pg.scegli({ ora: 1, posto: "centro", cifre: "piene", colore: "blu", sfondo: "pianeta", data: true, luna: true, musica: true, batteria: true }) }
    }

    function giorno(d) {      // come Tr.data(…, "dddd d MMMM") della shell
        const c = Sys.lingua.slice(0, 2), g = x => d.toLocaleString(Ui.loc, x);
        if (c === "zh" || c === "ja" || c === "yu") return Ui.data(d, "d MMMM") + " " + g("dddd");
        return c === "ko" ? Ui.data(d, "d MMMM") + " " + g("dddd") : Sys.lingua === "en" ? g("dddd") + ", " + g("MMMM") + " " + g("d") : g("dddd d MMMM");
    }

    component Lastra: Rectangle { height: 48; radius: height / 2; color: Qt.rgba(0.03, 0.07, 0.2, 0.74); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.16) }
    component Voce: T { anchors.verticalCenter: parent ? parent.verticalCenter : undefined; color: "#F4F7FC"; font.weight: Font.Bold }
}
