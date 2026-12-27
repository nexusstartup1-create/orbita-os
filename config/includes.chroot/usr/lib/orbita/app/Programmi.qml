import QtQuick
import QtQuick.Dialogs
import QtQuick.Window
import "ui"

// Programmi Windows: trascina qui un .exe o un .msi, oppure aprine uno installato.
Window {
    id: win
    width: 860; height: 640
    minimumWidth: 480; minimumHeight: 400
    visible: true
    title: Ui.t("Programmi Windows")
    color: Ui.side
    readonly property bool vuoto: state.programmi.length === 0
    property var state: ({ pronto: true, programmi: [] })
    property bool loaded: false
    Connections { target: Sys; function onProgramsReady(r) { win.state = r; win.loaded = true; } }
    onActiveChanged: if (active) Sys.programs()
    Component.onCompleted: { Sys.programs(); if (Sys.arg !== "") offer(Sys.arg); }
    // un file mai aperto prima: si chiede; un file per Mac: si dice perché no
    function offer(p) {
        const n = p.split("/").pop();
        if (/\.(dmg|pkg)$/i.test(p)) {
            const w = n.replace(/\.(dmg|pkg)$/i, "").replace(/[-_ .]*(v?\d[\d.]*|mac(os)?|osx|universal|arm64|x64|intel|darwin).*$/i, "").replace(/[-_.]/g, " ").trim() || n;
            ask.show(Ui.t("Questa è un'app per Mac"), Ui.t("Le app per Mac funzionano solo su macOS. Quasi sempre però ne esiste una versione per Linux, oppure una per Windows che puoi aprire qui."), Ui.t("Cerca «%1»", w), null, () => Sys.openWith("orbita-negozio", "cerca " + w));
        } else ask.show(Ui.t("Aprire «%1»?", n), Ui.t("È un programma per Windows e potrà leggere e modificare i tuoi file. Aprilo solo se ti fidi di chi l'ha fatto."), Ui.t("Apri"), null, () => { Sys.windows(["--fidati", p]); });
    }

    Foglio { anchors.fill: parent; anchors.margins: 8; color: drop.containsDrag ? Ui.alpha(Ui.accent, 0.12) : Ui.card; border.width: drop.containsDrag ? 2 : 1; border.color: drop.containsDrag ? Ui.accent : Ui.line }
    DropArea { id: drop; anchors.fill: parent; onDropped: e => { win.offer(Sys.path(String(e.urls[0]))); e.accept(); } }
    function scegli() { if (state.pronto) pick.open(); else Sys.windows(["--prepara"]); }
    Text { visible: win.vuoto; x: 32; y: 28; text: Ui.t("Programmi Windows"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 28; font.weight: Font.Bold }
    Scena {
        id: testa
        visible: !win.vuoto; x: 22; y: 22; width: parent.width - 44; height: 196; oggetto: "scatola"; grande: 178; titolo: Ui.t("Programmi Windows"); sotto: Ui.t("Trascina qui un file .exe o .msi")
        Item { width: 1; height: 8 }
        Btn { bianco: true; implicitHeight: 40; icon: "plus"; text: Ui.t("Scegli un file"); onClicked: win.scegli() }
    }
    IconBtn { id: altro; visible: win.state.pronto; anchors.right: parent.right; anchors.rightMargin: win.vuoto ? 26 : 32; y: win.vuoto ? 27 : 32; icon: "list"; tip: Ui.t("Altro"); ink: win.vuoto ? Ui.ink : "white"; over: win.vuoto ? Ui.hover : Qt.rgba(1, 1, 1, 0.2)
        onClicked: menu.show(x - 200, y + 40, [
            [Ui.t("Disinstalla"), "trash", () => Sys.windows(["--rimuovi"])], [Ui.t("Disco C:"), "disk", () => Sys.windows(["--disco"])], null,
            [Ui.t("Chiudi quelli bloccati"), "close", () => ask.show(Ui.t("Chiudere tutti i programmi Windows?"), Ui.t("Quello che non hai salvato va perso."), Ui.t("Chiudi tutto"), null, () => Sys.windows(["--ferma"]), true), true]]) }
    // ancora nessuno: una cosa sola da fare
    Column {
        visible: win.vuoto; anchors.centerIn: parent; anchors.verticalCenterOffset: 16; spacing: 12; width: Math.min(420, parent.width - 80)
        Og { anchors.horizontalCenter: parent.horizontalCenter; width: 230; height: 230; nome: "scatola"; su: drop.containsDrag }
        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: win.state.pronto ? Ui.t("Trascina qui un file .exe o .msi") : Ui.t("Manca il motore per i programmi Windows"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 25; font.weight: Font.Bold }
        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Ui.t("I programmi che installi compaiono qui e fra le app."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 14 }
        Item { width: 1; height: 6 }
        Btn { anchors.horizontalCenter: parent.horizontalCenter; implicitHeight: 44; main: true; text: win.state.pronto ? Ui.t("Scegli un file") : Ui.t("Installa il motore"); onClicked: win.scegli() }
    }
    FileDialog { id: pick; title: Ui.t("Scegli un programma"); nameFilters: [Ui.t("Programmi Windows (*.exe *.msi *.bat *.lnk *.EXE *.MSI)")]; onAccepted: win.offer(Sys.path(String(selectedFile))) }
    GridView {
        id: g
        visible: !win.vuoto
        anchors.fill: parent; anchors.topMargin: 232; anchors.leftMargin: 17; anchors.rightMargin: 17; anchors.bottomMargin: 14; clip: true
        cellWidth: Math.floor(width / Math.max(3, Math.floor(width / 158))); cellHeight: 160
        model: win.vuoto ? [] : win.state.programmi.concat([null])          // l'ultima casella aggiunge
        delegate: Item {
            id: p
            required property var modelData
            readonly property bool piu: !modelData
            width: g.cellWidth; height: g.cellHeight
            Rectangle { anchors.fill: parent; anchors.margins: 6; radius: 22; color: pm.containsMouse ? Ui.hover : Ui.dark ? Ui.alpha("#FFFFFF", 0.03) : Ui.bg; border.width: 1; border.color: Ui.line }
            Image { visible: !p.piu; x: (parent.width - 70) / 2; y: 24; width: 70; height: 70; scale: pm.containsMouse ? 1.06 : 1; Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutBack } } sourceSize: Qt.size(128, 128); source: p.piu ? "" : "image://tema/" + encodeURIComponent(p.modelData.icona) }
            Rectangle { visible: p.piu; x: (parent.width - 64) / 2; y: 27; width: 64; height: 64; radius: 20; color: Ui.alpha(Ui.accent, 0.13); Ic { anchors.centerIn: parent; name: "plus"; size: 26; color: Ui.accent } }
            Text { x: 14; y: 106; width: parent.width - 28; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; wrapMode: Text.Wrap; maximumLineCount: 2; textFormat: Text.PlainText; text: p.piu ? Ui.t("Aggiungi") : p.modelData.nome; color: p.piu ? Ui.accent : Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
            MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: p.piu ? win.scegli() : Sys.windows(["--avvia", p.modelData.file]) }
        }
    }
    Menu { id: menu }
    Ask { id: ask }
}
