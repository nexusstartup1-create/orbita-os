import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Wayland

// Miniatura della foto (o del video) appena fatta, in basso a sinistra. Un clic la ritocca, si trascina dentro un'altra app,
// con la X si butta. Dopo qualche secondo se ne va da sola: il file resta in Immagini/Screenshot.
PanelWindow {
    id: win
    required property var shell
    property string file: ""
    property string shown: ""
    readonly property bool video: file.endsWith(".mp4")
    property bool out: true
    visible: file !== ""
    anchors { left: true; bottom: true }
    margins { left: 20; bottom: Theme.screenMargin * 2 + Theme.barHeight + 4 }
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 280; implicitHeight: 240
    color: "transparent"
    WlrLayershell.namespace: "orbita-foto"
    WlrLayershell.layer: WlrLayer.Overlay
    mask: Region { item: hit }
    Item { id: hit; x: card.x0; y: card.y; width: card.width; height: card.height }
    function show(f, poster) { file = ""; shown = ""; file = f; shown = "file://" + poster.split("/").map(encodeURIComponent).join("/"); out = false; bye.restart(); }
    function gone() { out = true; }
    function url() { return "file://" + file.split("/").map(encodeURIComponent).join("/"); }
    Timer { id: bye; interval: 7000; onTriggered: if (ma.containsMouse || ma.drag.active) restart(); else win.gone() }
    Timer { interval: 320; running: win.out && win.file !== ""; onTriggered: win.file = "" }

    Rectangle {
        id: card
        readonly property real x0: 6
        readonly property real ratio: pic.status === Image.Ready ? pic.implicitHeight / Math.max(1, pic.implicitWidth) : 0.6
        width: Math.min(236, 176 / ratio) ; height: Math.max(54, Math.min(176, width * ratio)) + 10
        x: win.out ? -width - 30 : x0
        Behavior on x { NumberAnimation { duration: Theme.medio; easing.type: win.out ? Easing.InCubic : Easing.OutBack; easing.overshoot: 0.8 } }
        anchors.bottom: parent.bottom; anchors.bottomMargin: 8
        radius: Theme.rM; color: "white"; border.width: 1; border.color: Qt.rgba(0.05, 0.12, 0.3, 0.18)
        Image {
            id: pic
            anchors.fill: parent; anchors.margins: 5
            source: win.shown; asynchronous: true; cache: false; fillMode: Image.PreserveAspectFit
            sourceSize.width: 520
            layer.enabled: true
            layer.effect: MultiEffect { maskEnabled: true; maskSource: maskItem; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
        }
        Item { id: maskItem; width: pic.width; height: pic.height; visible: false; layer.enabled: true; Rectangle { anchors.fill: parent; radius: Theme.rS } }
        Rectangle { visible: win.video; anchors.centerIn: parent; width: 46; height: 46; radius: height / 2; color: Qt.rgba(0.02, 0.06, 0.2, 0.72); Glyph { anchors.centerIn: parent; path: Icons.play; color: "white"; size: 20 } }
        Item { id: ghost; Drag.active: ma.drag.active; Drag.dragType: Drag.Automatic; Drag.supportedActions: Qt.CopyAction; Drag.mimeData: ({ "text/uri-list": win.url() + "\r\n" }); Drag.imageSource: win.shown; Drag.imageSourceSize: Qt.size(160, 160 * card.ratio); Drag.onDragFinished: a => { if (a !== Qt.IgnoreAction) win.gone(); } }
        MouseArea {
            id: ma
            anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; drag.target: ghost
            onClicked: { win.gone(); Quickshell.execDetached(win.video ? ["gio", "open", win.file] : ["orbita-app", "ritocca", win.file]); }
            onReleased: { ghost.x = 0; ghost.y = 0; }
        }
        component Dot: Rectangle {
            id: dt
            property string path
            property string say
            signal tapped()
            width: 30; height: 30; radius: height / 2; color: dm.containsMouse ? Theme.accent : Qt.rgba(0.02, 0.06, 0.2, 0.78)
            opacity: ma.containsMouse || dm.containsMouse || dm2.hovered ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.breve } }
            HoverHandler { id: dm2 }
            Glyph { anchors.centerIn: parent; path: dt.path; color: "white"; size: 15; stroke: 2.3 }
            MouseArea { id: dm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: dt.tapped() }
        }
        Dot { x: 10; y: 10; path: Icons.close; onTapped: win.gone() }
        Row { anchors.right: parent.right; anchors.rightMargin: 10; y: 10; spacing: 6
            Dot { path: Icons.folder; onTapped: { win.gone(); Quickshell.execDetached(["orbita-file", win.file.replace(/\/[^\/]*$/, "")]); } }
            Dot { path: Icons.trash; onTapped: { win.shell.throwAway([win.file]); win.gone(); } } }
    }
}
