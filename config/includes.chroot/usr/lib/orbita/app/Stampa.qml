import QtQuick
import QtQuick.Window
import "ui"

// Stampa: che cosa, dove, quante copie. Il resto è facoltativo.   orbita-stampa FILE
Window {
    id: win
    width: 520; height: 600
    minimumWidth: 420; minimumHeight: 480
    visible: true
    title: Ui.t("Stampa")
    color: Ui.side
    readonly property string file: Sys.arg
    readonly property string nome: file.split("/").pop()
    property var st: null
    property string scelta: ""
    property int copie: 1
    property bool fronte: false
    property bool grigio: false
    property bool lavora: false
    property string nota: ""
    property bool male: false
    readonly property bool puo: st !== null && st.pronta && st.stampanti.length > 0 && file !== "" && !lavora
    function via() { if (!puo) return; lavora = true; nota = ""; Sta.manda(file, scelta, copie, pag.text, fronte, grigio); }
    Component.onCompleted: Sta.leggi()
    onClosing: Sta.usato(file)
    onActiveChanged: if (active && st !== null && st.stampanti.length === 0) Sta.leggi()
    Timer { interval: 4000; repeat: true; running: win.active && win.st !== null && win.st.pronta && win.st.stampanti.length === 0; onTriggered: Sta.leggi() }
    Timer { id: chiudi; interval: 1400; onTriggered: win.close() }
    Connections {
        target: Sta
        function onLetto(s) { win.st = s; if (!s.stampanti.some(p => p.id === win.scelta)) win.scelta = (s.stampanti.find(p => p.scelta) || s.stampanti[0] || { id: "" }).id; }
        function onFatto(e) { win.lavora = false; win.male = e !== ""; win.nota = e !== "" ? e : Ui.t("Mandato alla stampante."); if (e === "") chiudi.start(); }
    }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W", "Escape"]; onActivated: win.close() }
    Shortcut { sequences: ["Return", "Enter", "Ctrl+P"]; onActivated: win.via() }

    component T: Text { color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; textFormat: Text.PlainText }
    Foglio { anchors.fill: parent; anchors.margins: Ui.margine }
    T { id: tit; x: 32; y: 28; text: Ui.t("Stampa"); font.family: Ui.display; font.pixelSize: Ui.tTestata; font.weight: Font.Bold }
    T { x: 32; y: 68; width: parent.width - 64; elide: Text.ElideMiddle; text: win.nome || Ui.t("Nessun file scelto"); color: Ui.muted }

    // senza stampante: una cosa sola da fare
    Vuoto {
        visible: win.st !== null && (!win.st.pronta || win.st.stampanti.length === 0); anchors.centerIn: parent
        titolo: win.st && !win.st.pronta ? Ui.t("Per stampare manca un componente") : Ui.t("Non trovo stampanti")
        sotto: win.st && !win.st.pronta ? Ui.t("Si installa una volta sola, dalle Impostazioni.") : Ui.t("Accendila e controlla che sia sulla stessa rete, oppure collegala col cavo: compare qui da sola.")
        Btn { implicitHeight: Ui.hGrande; main: true; text: Ui.t("Apri le impostazioni di stampa"); onClicked: Sys.openWith("orbita-impostazioni", "stampa") }
    }
    T { visible: win.st === null; anchors.centerIn: parent; text: Ui.t("Cerco le stampanti…"); color: Ui.muted }

    Column {
        visible: win.st !== null && win.st.pronta && win.st.stampanti.length > 0
        x: 28; y: 108; width: parent.width - 56; spacing: 16
        Group {
            Line { first: true; title: Ui.t("Stampante"); Pick { menu: menu_; options: win.st ? win.st.stampanti.map(p => [p.id, p.nome]) : []; value: win.scelta; onPicked: v => win.scelta = v } }
            Line { title: Ui.t("Copie")
                Row { spacing: 4
                    IconBtn { icon: "minus"; tip: Ui.t("Meno"); enabled: win.copie > 1; onClicked: win.copie -= 1 }
                    T { width: 34; height: 34; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: win.copie; font.weight: Font.Bold; font.pixelSize: Ui.tCapo }
                    IconBtn { icon: "plus"; tip: Ui.t("Più"); enabled: win.copie < 99; onClicked: win.copie += 1 } } }
            Line { title: Ui.t("Pagine"); Field { id: pag; implicitWidth: 170; hint: Ui.t("Tutte, o 1-3, 7"); onAccepted: win.via() } }
        }
        Group {
            Line { first: true; title: Ui.t("Fronte e retro"); Toggle { on: win.fronte; onToggled: w => win.fronte = w } }
            Line { title: Ui.t("Bianco e nero"); Toggle { on: win.grigio; onToggled: w => win.grigio = w } }
        }
    }
    T { visible: win.nota !== ""; x: 32; width: parent.width - 64; anchors.bottom: giu.top; anchors.bottomMargin: 12; wrapMode: Text.Wrap; text: win.nota; color: win.male ? Ui.danger : Ui.accent; font.weight: Font.DemiBold }
    Row {
        id: giu
        anchors.right: parent.right; anchors.rightMargin: 30; anchors.bottom: parent.bottom; anchors.bottomMargin: 28; spacing: 10
        Btn { implicitHeight: Ui.hGrande; text: Ui.t("Annulla"); onClicked: win.close() }
        Btn { implicitHeight: Ui.hGrande; main: true; enabled: win.puo; text: win.lavora ? Ui.t("Mando…") : Ui.t("Stampa"); onClicked: win.via() }
    }
    Menu { id: menu_ }
}
