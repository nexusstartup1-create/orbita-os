import QtQuick
import QtQuick.Controls.Basic

// Il pannello Tor: da dove passa questo sito, quanto essere severi, ricominciare da capo
Popup {
    id: pop
    property string host: ""
    property string tab: "percorso"
    signal circuit
    signal identity
    signal levelChanged
    property double shut: 0
    function toggle() { if (Date.now() - shut > 250) open(); }
    onAboutToHide: shut = Date.now()
    onAboutToShow: { tab = "percorso"; if (host !== "") tor.look(host); }
    focus: true
    width: 380; padding: 16
    background: Rectangle { radius: P.rXl; color: "#13234F"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12) }
    function land(cc) { return cc === "" ? "Paese sconosciuto" : nomi[cc] || cc; }
    readonly property var nomi: ({ DE: "Germania", FR: "Francia", NL: "Paesi Bassi", US: "Stati Uniti", CH: "Svizzera", SE: "Svezia", FI: "Finlandia", RO: "Romania", AT: "Austria", GB: "Regno Unito", CA: "Canada", PL: "Polonia", LU: "Lussemburgo", NO: "Norvegia", DK: "Danimarca", IT: "Italia", ES: "Spagna", CZ: "Cechia", BE: "Belgio", IS: "Islanda", LT: "Lituania", LV: "Lettonia", EE: "Estonia", HU: "Ungheria", BG: "Bulgaria", UA: "Ucraina", MD: "Moldavia", SG: "Singapore", JP: "Giappone", AU: "Australia", BR: "Brasile", IN: "India", ZA: "Sudafrica", PT: "Portogallo", GR: "Grecia", IE: "Irlanda", SK: "Slovacchia", SI: "Slovenia", HR: "Croazia", RS: "Serbia", TR: "Turchia", RU: "Russia", HK: "Hong Kong", KR: "Corea del Sud", TW: "Taiwan", MX: "Messico", AR: "Argentina", CL: "Cile", IL: "Israele", NZ: "Nuova Zelanda" })

    contentItem: Column {
        spacing: 12
        Row {
            width: parent.width
            Repeater {
                model: [["percorso", "Percorso"], ["livello", "Sicurezza"], ["ponte", "Ponti"]]
                Rectangle {
                    required property var modelData
                    width: pop.availableWidth / 3; height: 34; radius: height / 2
                    color: pop.tab === modelData[0] ? Qt.rgba(1, 1, 1, 0.16) : "transparent"
                    Text { anchors.centerIn: parent; text: modelData[1]; font.family: P.ui; font.pixelSize: P.tVoce; font.weight: Font.Bold; color: pop.tab === modelData[0] ? "white" : Qt.rgba(1, 1, 1, 0.65) }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: pop.tab = modelData[0] }
                }
            }
        }

        // ── percorso ──
        Column {
            visible: pop.tab === "percorso"; width: parent.width
            Repeater {
                model: [{ ruolo: "Questo computer", paese: "", ip: "" }].concat(tor.circuit, tor.circuit.length ? [{ ruolo: pop.host.replace(/^www\./, ""), paese: "", ip: "" }] : [])
                Item {
                    id: hop
                    required property var modelData
                    required property int index
                    readonly property bool end: modelData.ip === ""
                    width: pop.availableWidth; height: 46
                    Rectangle { visible: hop.index > 0; x: 14; y: -17; width: 2; height: 34; color: Qt.rgba(1, 1, 1, 0.22) }
                    Rectangle { x: hop.end ? 7 : 9; anchors.verticalCenter: parent.verticalCenter; width: hop.end ? 16 : 12; height: width; radius: width / 2; color: hop.end ? "#FF9A2E" : ["#7CC8FF", "#3D92FF", "#FFFFFF"][(hop.index - 1) % 3] }
                    Column { x: 42; width: parent.width - 42; anchors.verticalCenter: parent.verticalCenter
                        Text { width: parent.width; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: hop.end ? hop.modelData.ruolo : pop.land(hop.modelData.paese); font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.Bold; color: "white" }
                        Text { visible: !hop.end; text: hop.modelData.ruolo + "  ·  " + hop.modelData.ip; font.family: P.ui; font.pixelSize: P.tNota; color: Qt.rgba(1, 1, 1, 0.62) } }
                }
            }
            Text { visible: tor.circuit.length === 0; width: parent.width; topPadding: 4; bottomPadding: 6; wrapMode: Text.WordWrap; font.family: P.ui; font.pixelSize: P.tVoce; color: Qt.rgba(1, 1, 1, 0.7); text: pop.host === "" ? "Apri un sito per vedere da quali computer passa." : "Il percorso di questo sito non è ancora pronto. Riapri il pannello tra poco." }
        }
        Row { visible: pop.tab === "percorso" && pop.host !== ""; TorBtn { label: "Cambia percorso"; onClicked: { pop.close(); pop.circuit(); } } }

        // ── livello ──
        Column {
            visible: pop.tab === "livello"; width: parent.width; spacing: 4
            Repeater {
                model: [["standard", "Normale", "Tutti i siti funzionano"], ["sicuro", "Più sicuro", "Niente grafica 3D e JavaScript più lento ma meno attaccabile. Qualche sito si vede peggio"], ["massimo", "Massimo", "JavaScript spento: molti siti non funzionano"]]
                TorChoice { required property var modelData; title: modelData[1]; sub: modelData[2]; on: tor.level === modelData[0]; onClicked: if (!on) { tor.setLevel(modelData[0]); pop.levelChanged(); } }
            }
            Text { visible: tor.levelPending; width: parent.width; topPadding: 6; wrapMode: Text.WordWrap; font.family: P.ui; font.pixelSize: P.tVoce; color: "#FFC27A"; text: "Vale del tutto dalla prossima identità." }
        }

        // ── ponti ──
        TorBridge { visible: pop.tab === "ponte"; width: parent.width; onDone: pop.close() }

        Rectangle { width: parent.width; height: 1; color: Qt.rgba(1, 1, 1, 0.13) }
        Item {
            width: parent.width; height: 44
            Column { anchors.verticalCenter: parent.verticalCenter
                Text { text: "Nuova identità"; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.Bold; color: "white" }
                Text { text: "Chiude le schede e cancella tutto"; font.family: P.ui; font.pixelSize: P.tNota; color: Qt.rgba(1, 1, 1, 0.62) } }
            TorBtn { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; primary: true; label: "Ricomincia"; onClicked: pop.identity() }
        }
    }
}
