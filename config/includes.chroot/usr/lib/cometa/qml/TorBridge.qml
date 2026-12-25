import QtQuick
import QtQuick.Controls.Basic

// I ponti: entrate di Tor che non sono nell'elenco pubblico, per le reti che lo bloccano
Column {
    id: tb
    signal done
    property bool mine: tor.bridge === "miei"
    property string bad: ""
    spacing: 4
    function set(k) { mine = false; bad = tor.setBridge(k, ""); if (bad === "") done(); }
    TorChoice { title: "Nessun ponte"; sub: "Collegamento diretto, il più veloce"; on: !tb.mine && tor.bridge === "no"; onClicked: tb.set("no") }
    TorChoice { title: "Snowflake"; sub: "Sembra una videochiamata: è il più difficile da bloccare"; on: !tb.mine && tor.bridge === "snowflake"; onClicked: tb.set("snowflake") }
    TorChoice { title: "obfs4"; sub: "Traffico che non somiglia a niente"; on: !tb.mine && tor.bridge === "obfs4"; onClicked: tb.set("obfs4") }
    TorChoice { title: "Un ponte mio"; sub: "Righe prese da bridges.torproject.org"; on: tb.mine; onClicked: tb.mine = true }
    Rectangle {
        visible: tb.mine; width: parent.width; height: 74; radius: 14; color: Qt.rgba(0, 0, 0, 0.28)
        ScrollView { anchors.fill: parent; anchors.margins: 6
            TextArea { id: rows; text: tor.myBridges; color: "white"; font.family: "JetBrains Mono"; font.pixelSize: 12; background: null; wrapMode: TextEdit.NoWrap; placeholderText: "obfs4 1.2.3.4:443 …"; placeholderTextColor: Qt.rgba(1, 1, 1, 0.4) } }
    }
    Text { visible: tb.bad !== ""; width: parent.width; wrapMode: Text.WordWrap; text: tb.bad; font.family: P.ui; font.pixelSize: 13; color: "#FFC27A" }
    TorBtn { visible: tb.mine; primary: true; label: "Usa questo ponte"; onClicked: { tb.bad = tor.setBridge("miei", rows.text); if (tb.bad === "") tb.done(); } }
}
