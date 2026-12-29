import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Il meteo: tiene i dati per il dock (li prende orbita-meteo) e li mostra per esteso in un pannello, in basso a sinistra.
// Finché non si sceglie una città non si contatta nessuno: il pannello la chiede.
PanelWindow {
    id: win
    required property var shell
    property var dati: ({ stato: "senza" })
    readonly property bool ok: dati.stato === "ok"
    readonly property string tipo: !ok ? "poco_nuvoloso" : arco ? "arcobaleno" : ventoso ? "vento" : tipoDi(dati.codice, dati.giorno)
    readonly property string testo: ok ? gradi(dati.gradi) : Tr.t("Meteo")
    readonly property bool americani: Tr.loc.measurementSystem === Locale.ImperialUSSystem
    property bool scegli: false
    readonly property bool cerco: scegli || dati.stato === "senza" || dati.stato === "sconosciuta"

    function gradi(c) { return Math.round(americani ? c * 1.8 + 32 : c) + "°"; }
    function neve(c) { return (c >= 71 && c <= 77) || c === 85 || c === 86; }
    function tipoDi(c, g) { return c <= 0 ? (g ? "sole" : "luna") : c <= 2 ? (g ? "poco_nuvoloso" : "poco_nuvoloso_notte") : c === 3 ? "coperto" : c <= 48 ? "nebbia" : c >= 95 ? "temporale" : neve(c) ? "neve" : c >= 80 && g ? "rovescio" : "pioggia"; }
    // adesso contano anche il vento forte e il sole appena dopo la pioggia
    readonly property bool ventoso: ok && dati.codice <= 3 && dati.vento >= 40
    readonly property bool arco: ok && dati.codice <= 2 && dati.giorno && dati.appena > 0
    function parole(c) { return c <= 0 ? Tr.t("Sereno") : c <= 2 ? Tr.t("Poco nuvoloso") : c === 3 ? Tr.t("Nuvoloso") : c <= 48 ? Tr.t("Nebbia") : c >= 95 ? Tr.t("Temporale") : neve(c) ? Tr.t("Neve") : c >= 80 ? Tr.t("Rovesci") : Tr.t("Pioggia"); }
    function leggi(t) { try { const d = JSON.parse(t); if (d.stato) dati = d; } catch (e) {} }

    Process { id: presa; command: ["orbita-meteo"]; stdout: StdioCollector { onStreamFinished: win.leggi(this.text) } }
    Timer { interval: win.dati.stato === "rete" || win.dati.vecchio ? 60000 : 600000; running: true; repeat: true; triggeredOnStart: true; onTriggered: if (!scelta.running) presa.running = true }
    Process { id: scelta; stdout: StdioCollector { onStreamFinished: { win.leggi(this.text); win.scegli = false; } } }
    Process {
        id: ricerca
        property string di: ""
        stdout: StdioCollector { onStreamFinished: { try { const r = JSON.parse(this.text); win.trovate = r.citta; win.esito = r.stato === "rete" ? Tr.t("Non riesco a collegarmi a internet") : r.citta.length ? "" : Tr.t("Nessuna città con questo nome"); } catch (e) {} } }
        onExited: if (campo.text.trim() !== di) attesa.restart()
    }
    property var trovate: []
    property string esito: ""
    Timer { id: attesa; interval: 350; onTriggered: { const q = campo.text.trim(); if (q.length < 2) { win.trovate = []; win.esito = ""; } else if (!ricerca.running) { ricerca.di = q; ricerca.command = ["orbita-meteo", "cerca", q, Tr.codice]; ricerca.running = true; } } }
    function prendi(c) { if (scelta.running) return; scelta.command = ["orbita-meteo", "citta", c.nome, String(c.lat), String(c.lon)]; scelta.running = true; }

    visible: shell.sheet === "meteo"
    onVisibleChanged: { scegli = false; campo.text = ""; trovate = []; esito = ""; if (visible) { presa.running = true; if (cerco) campo.forceActiveFocus(); } }
    onScegliChanged: if (scegli) { campo.text = ""; campo.forceActiveFocus(); }
    anchors.bottom: true
    anchors.left: true
    margins.bottom: Theme.screenMargin * 2 + Theme.barHeight
    margins.left: Theme.screenMargin
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 404
    implicitHeight: panel.height
    color: "transparent"
    WlrLayershell.namespace: "orbita-quick"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None

    component Scritta: Text { color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; horizontalAlignment: Text.AlignLeft }

    // il pannello è il cielo di adesso, tinta piena: le nuvole bianche si staccano sia col tema chiaro sia con lo scuro
    readonly property bool notte: ok && !dati.giorno
    readonly property bool grigio: ok && dati.codice >= 45
    Rectangle {
        id: panel
        gradient: Gradient {
            GradientStop { position: 0; color: win.notte ? "#15276E" : win.grigio ? "#3F5C9E" : "#2468EE" }
            GradientStop { position: 1; color: win.notte ? "#1D3486" : win.grigio ? "#5470B2" : "#3F7FF2" }
        }
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.22)
        anchors.bottom: parent.bottom
        width: parent.width; height: col.implicitHeight + 40; radius: Theme.rFinestra
        focus: true
        Keys.onEscapePressed: win.shell.closeAll()
        Column {
            id: col
            x: 20; y: 20; width: parent.width - 40; spacing: 18

            // ── adesso ──
            Item {
                visible: !win.cerco && win.ok; width: parent.width; height: 116
                MeteoIcona { id: grande; size: 116; tipo: win.tipo; viva: win.visible }
                Column {
                    anchors { left: grande.right; leftMargin: 18; right: parent.right; verticalCenter: parent.verticalCenter }
                    Scritta { width: parent.width - 38; elide: Text.ElideRight; text: win.dati.citta || ""; font.pixelSize: Theme.tCapo; font.weight: Font.Bold }
                    Scritta { text: win.ok ? win.gradi(win.dati.gradi) : ""; font.family: Theme.fontDisplay; font.pixelSize: 50; font.weight: Font.Bold; lineHeight: 0.95 }
                    Scritta { width: parent.width; elide: Text.ElideRight; text: win.ok ? (win.arco ? Tr.t("Cerca l'arcobaleno") : win.ventoso ? Tr.t("Vento forte") : win.parole(win.dati.codice)) + " · " + Tr.t("percepiti %1", win.gradi(win.dati.percepiti)) : ""; color: Qt.rgba(1, 1, 1, 0.85) }
                }
                Rectangle {
                    id: matita
                    anchors.right: parent.right; width: 34; height: 34; radius: height / 2; color: mm.containsMouse ? Qt.rgba(1, 1, 1, 0.216) : Qt.rgba(1, 1, 1, 0.108)
                    Glyph { anchors.centerIn: parent; path: Icons.pencil; size: 16; color: Qt.rgba(1, 1, 1, 0.85) }
                    MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.scegli = true }
                }
            }

            // ── le prossime ore ──
            Row {
                visible: !win.cerco && win.ok; width: parent.width
                Repeater {
                    model: win.ok ? win.dati.ore.filter((o, i) => i % 2 === 0).slice(0, 6) : []
                    Column {
                        id: ora
                        required property var modelData
                        required property int index
                        width: col.width / 6; spacing: 5
                        Scritta { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: ora.index === 0 ? Tr.t("Ora") : ora.modelData.ora; color: Qt.rgba(1, 1, 1, 0.85); font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
                        MeteoIcona { anchors.horizontalCenter: parent.horizontalCenter; size: 44; tipo: win.tipoDi(ora.modelData.codice, ora.modelData.giorno) }
                        Scritta { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: win.gradi(ora.modelData.gradi); font.weight: Font.Bold }
                    }
                }
            }
            Rectangle { visible: !win.cerco && win.ok; width: parent.width; height: 1; color: Qt.rgba(1, 1, 1, 0.18) }

            // ── i prossimi giorni ──
            Column {
                visible: !win.cerco && win.ok; width: parent.width; spacing: 4
                readonly property var g: win.ok ? win.dati.giorni : []
                readonly property real lo: Math.min(...g.map(x => x.min))
                readonly property real hi: Math.max(...g.map(x => x.max))
                id: giorni
                Repeater {
                    model: giorni.g
                    Item {
                        id: gg
                        required property var modelData
                        required property int index
                        readonly property real am: Math.max(1, giorni.hi - giorni.lo)
                        width: giorni.width; height: 36
                        Scritta { width: 84; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: gg.index === 0 ? Tr.t("Oggi") : new Date(gg.modelData.data + "T12:00:00").toLocaleString(Tr.loc, "dddd").replace(/^./, c => c.toUpperCase()); font.weight: gg.index === 0 ? Font.Bold : Font.DemiBold }
                        MeteoIcona { x: 88; anchors.verticalCenter: parent.verticalCenter; size: 36; tipo: win.tipoDi(gg.modelData.codice, true) }
                        Scritta { x: 128; width: 38; anchors.verticalCenter: parent.verticalCenter; visible: gg.modelData.pioggia >= 20; text: gg.modelData.pioggia + "%"; color: "#CDE9FF"; font.pixelSize: Theme.tNota; font.weight: Font.Bold }
                        Scritta { x: 168; width: 34; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter; text: win.gradi(gg.modelData.min); color: Qt.rgba(1, 1, 1, 0.85) }
                        Rectangle {
                            id: asta
                            x: 212; width: parent.width - x - 44; height: 6; radius: height / 2; anchors.verticalCenter: parent.verticalCenter; color: Qt.rgba(1, 1, 1, 0.18)
                            Rectangle { x: parent.width * (gg.modelData.min - giorni.lo) / gg.am; width: Math.max(6, parent.width * (gg.modelData.max - gg.modelData.min) / gg.am); height: 6; radius: height / 2
                                gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#A9DBFF" } GradientStop { position: 1; color: "#FFB43D" } } }
                        }
                        Scritta { anchors.right: parent.right; width: 36; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter; text: win.gradi(gg.modelData.max); font.weight: Font.Bold }
                    }
                }
            }
            Scritta { visible: !win.cerco && win.ok; width: parent.width; elide: Text.ElideRight; font.pixelSize: Theme.tNota; color: Qt.rgba(1, 1, 1, 0.75)
                text: win.ok ? Tr.t("Umidità %1", win.dati.umido + "%") + "  ·  " + Tr.t("Vento %1", win.americani ? Math.round(win.dati.vento / 1.609) + " mph" : Math.round(win.dati.vento) + " km/h") + "  ·  " + Tr.t("dati di %1", "Open-Meteo") : "" }

            // ── senza rete ──
            Row {
                visible: !win.cerco && win.dati.stato === "rete"; spacing: 16
                MeteoIcona { size: 64; tipo: "nebbia" }
                Column { anchors.verticalCenter: parent.verticalCenter; spacing: 2
                    Scritta { text: win.dati.citta || ""; font.pixelSize: Theme.tCapo; font.weight: Font.Bold }
                    Scritta { width: col.width - 80; wrapMode: Text.Wrap; text: Tr.t("Non riesco a collegarmi a internet"); color: Qt.rgba(1, 1, 1, 0.85) } }
            }

            // ── la città ──
            Row {
                visible: win.cerco; spacing: 16
                MeteoIcona { size: 64; tipo: "poco_nuvoloso"; viva: win.visible && win.cerco }
                Column { anchors.verticalCenter: parent.verticalCenter; spacing: 2
                    Scritta { text: Tr.t("Dove ti trovi?"); font.pixelSize: Theme.tTitolo; font.weight: Font.Bold }
                    Scritta { width: col.width - 80; wrapMode: Text.Wrap; font.pixelSize: Theme.tVoce; color: Qt.rgba(1, 1, 1, 0.85); text: Tr.t("Scrivi la città: Orbita non cerca la tua posizione da sola.") } }
            }
            Rectangle {
                visible: win.cerco; width: parent.width; height: 44; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.108); border.width: campo.activeFocus ? 2 : 1; border.color: campo.activeFocus ? "white" : Qt.rgba(1, 1, 1, 0.252)
                Glyph { x: 15; anchors.verticalCenter: parent.verticalCenter; path: Icons.search; size: 17; color: Qt.rgba(1, 1, 1, 0.75) }
                TextInput {
                    id: campo
                    anchors.fill: parent; anchors.leftMargin: 42; anchors.rightMargin: 16; verticalAlignment: TextInput.AlignVCenter; clip: true
                    color: "white"; selectionColor: "#14286A"; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto
                    onTextChanged: attesa.restart()
                    onAccepted: if (win.trovate.length && ricerca.di === text.trim() && !ricerca.running) win.prendi(win.trovate[0])
                    Keys.onEscapePressed: if (win.scegli) win.scegli = false; else win.shell.closeAll()
                }
            }
            Column {
                visible: win.cerco && (win.trovate.length > 0 || win.esito !== ""); width: parent.width
                Scritta { visible: win.esito !== ""; x: 14; text: win.esito; color: Qt.rgba(1, 1, 1, 0.85) }
                Repeater {
                    model: win.trovate
                    Rectangle {
                        id: tr
                        required property var modelData
                        width: col.width; height: 48; radius: Theme.rM; color: tm.containsMouse ? Qt.rgba(1, 1, 1, 0.2) : "transparent"
                        Column { x: 14; anchors.verticalCenter: parent.verticalCenter
                            Scritta { width: tr.width - 28; elide: Text.ElideRight; text: tr.modelData.nome; font.weight: Font.Bold; color: "white" }
                            Scritta { width: tr.width - 28; elide: Text.ElideRight; text: tr.modelData.dove; font.pixelSize: Theme.tNota; color: Qt.rgba(1, 1, 1, 0.8) } }
                        MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.prendi(tr.modelData) }
                    }
                }
            }
        }
    }
}
