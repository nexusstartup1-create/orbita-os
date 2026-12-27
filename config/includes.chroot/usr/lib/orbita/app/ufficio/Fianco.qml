import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// A sinistra: la struttura del documento con i commenti, oppure le diapositive
Scheda {
    id: f
    property var app

    // ── Scrivi ──
    ListView {
        id: lt
        visible: f.app.n === "scrivi"; x: 12; y: 16; width: parent.width - 24; height: parent.height - 24 - (Uff.commenti.length ? Math.min(300, parent.height * 0.45) : 0); clip: true; spacing: 1; model: f.app.titoli
        header: Text { text: Ui.t("Struttura"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold; height: 28; x: 8 }
        delegate: Rectangle {
            id: d
            required property var modelData
            width: lt.width; height: tx.implicitHeight + 12; radius: 10; color: tm.containsMouse ? Ui.hover : "transparent"
            Text { id: tx; x: 8 + Math.max(0, d.modelData.livello - 1) * 13; width: parent.width - x - 8; anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; textFormat: Text.PlainText; text: d.modelData.testo; color: d.modelData.livello < 2 ? Ui.ink : Ui.muted; font.family: Ui.font; font.pixelSize: d.modelData.livello === 0 ? 14 : 13; font.weight: d.modelData.livello < 2 ? Font.Bold : Font.Medium }
            MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { Uff.macro("Vai", [d.modelData.n]); f.app.torna(); } }
        }
        Text { visible: f.app.titoli.length === 0; x: 8; y: 30; width: parent.width - 16; wrapMode: Text.Wrap; text: Ui.t("I titoli del documento compaiono qui: un clic e ci arrivi."); color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12; lineHeight: 1.2 }
    }
    ListView {
        id: lc
        visible: f.app.n === "scrivi" && Uff.commenti.length > 0; x: 10; y: lt.y + lt.height; width: parent.width - 20; height: parent.height - y - 8; clip: true; spacing: 8; model: Uff.commenti
        header: Text { text: Ui.t("Commenti"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold; height: 26; x: 8 }
        delegate: Rectangle {
            id: cm
            required property var modelData
            width: lc.width; height: ct.y + ct.implicitHeight + 40; radius: 14; color: Ui.dark ? "#2A2A1E" : "#FFF7DE"; opacity: modelData.risolto ? 0.55 : 1
            Text { x: 12; y: 10; text: cm.modelData.autore || Ui.t("Tu"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
            Text { id: ct; x: 12; y: 29; width: parent.width - 24; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: cm.modelData.testo; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13 }
            Row { x: 6; anchors.bottom: parent.bottom; anchors.bottomMargin: 4; IconBtn { width: 28; height: 28; icon: "check"; onClicked: f.app.uno("ResolveComment", { Id: ["string", cm.modelData.id] }) } IconBtn { width: 28; height: 28; icon: "trash"; onClicked: f.app.uno("DeleteComment", { Id: ["string", cm.modelData.id] }) } }
        }
    }

    // ── Presenta ──
    ListView {
        id: ls
        visible: f.app.n === "presenta"; anchors.fill: parent; anchors.margins: 8; anchors.rightMargin: 4; clip: true; spacing: 4; model: f.app.n === "presenta" ? Uff.parti : []; topMargin: 6; bottomMargin: 12
        property int da: -1
        property int a: -1
        C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 5; radius: 3; color: Ui.alpha(Ui.ink, 0.2) } }
        currentIndex: Uff.parte; onCurrentIndexChanged: positionViewAtIndex(currentIndex, ListView.Contain)
        delegate: Item {
            id: s
            required property int index
            required property var modelData
            readonly property bool on: index === Uff.parte
            property int giro: 0
            width: ls.width - 8; height: q.height + 14
            Connections { target: Uff; function onMiniaturaPronta(n, v) { if (n === s.index) s.giro = v; } }
            Text { width: 22; horizontalAlignment: Text.AlignRight; y: 9; text: s.index + 1; color: s.on ? Ui.accent : Ui.subtle; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
            Rectangle {
                id: q
                x: 30; y: 7; width: parent.width - 34; height: Uff.larga > 0 ? width * Uff.alta / Uff.larga : 90; radius: 9; color: Ui.card; opacity: ls.da === s.index ? 0.4 : s.modelData.visibile ? 1 : 0.4
                Image { anchors.fill: parent; source: s.giro > 0 ? "image://ufficio/mini" + s.index + "?" + s.giro : ""; cache: false; smooth: true; mipmap: true; asynchronous: false }
                Rectangle { anchors.fill: parent; anchors.margins: -3; radius: 11; color: "transparent"; border.width: 3; border.color: f.color }
                Rectangle { anchors.fill: parent; anchors.margins: s.on ? -3 : 0; radius: s.on ? 11 : 9; color: "transparent"; border.width: s.on ? 2.5 : 1; border.color: s.on ? Ui.accent : sm.containsMouse ? Ui.subtle : Ui.line }
            }
            Rectangle { visible: ls.da >= 0 && ls.a === s.index; x: 30; width: q.width; y: ls.a > ls.da ? s.height - 2 : 0; height: 3; radius: 2; color: Ui.accent }
            MouseArea {
                id: sm
                property real y0
                anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton; preventStealing: ls.da >= 0
                onPressed: m => { y0 = m.y; Uff.vaiParte(s.index); f.app.torna(); if (m.button === Qt.RightButton) { const p = sm.mapToItem(f.app.contentItem, m.x, m.y); f.menuDiapositiva(p); } }
                onPositionChanged: m => { if (!(pressedButtons & Qt.LeftButton)) return; if (ls.da < 0 && Math.abs(m.y - y0) > 8) ls.da = s.index; if (ls.da >= 0) { const p = sm.mapToItem(ls.contentItem, m.x, m.y), i = ls.indexAt(20, p.y); if (i >= 0) ls.a = i; } }
                onReleased: { if (ls.da >= 0 && ls.a >= 0 && ls.a !== ls.da) Uff.spostaParte(ls.da, ls.a > ls.da ? ls.a + 1 : ls.a); ls.da = ls.a = -1; }
            }
        }
        footer: Item { width: ls.width; height: 56; Rectangle { x: 30; y: 8; width: parent.width - 42; height: 40; radius: 12; color: fm.containsMouse ? Ui.hover : "transparent"; border.width: 1; border.color: Ui.line; Segno { anchors.centerIn: parent; name: "plus"; size: 18; color: Ui.muted } MouseArea { id: fm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { Uff.vaiParte(Uff.parti.length - 1); f.app.uno("InsertPage"); } } } }
    }
    function menuDiapositiva(p) {
        mm.show(p.x, p.y, [[Ui.t("Diapositiva nuova"), "plus", () => app.uno("InsertPage")], [Ui.t("Duplica"), "copy", () => app.uno("DuplicatePage")], [Ui.t("Nascondi o mostra"), "eye", () => app.uno(Uff.parti[Uff.parte].visibile ? "HideSlide" : "ShowSlide")], null, [Ui.t("Elimina"), "trash", () => { if (Uff.parti.length > 1) app.uno("DeletePage"); }, true]]);
    }
    Menu { id: mm; parent: f.app ? f.app.contentItem : f }
}
