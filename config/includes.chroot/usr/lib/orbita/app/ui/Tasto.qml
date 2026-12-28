import QtQuick

// Si mette dentro a qualcosa che si clicca: ci si arriva con Tab, si preme con Spazio o Invio e i lettori di schermo
// ne leggono il nome. Il bordo si vede solo quando si usa la tastiera (con il mouse non prende mai il fuoco).
Rectangle {
    id: t
    property string nome
    property string spiega: ""
    property int ruolo: Accessible.Button
    property bool acceso: false             // per interruttori e scelte
    property bool chiaro: false             // sopra un fondo colorato: bordo bianco
    property Item dopo: null                // dove porta Tab, se non al prossimo
    property Item prima: null
    signal premuto()
    anchors.fill: parent
    radius: parent && parent.radius !== undefined ? parent.radius : 10
    color: "transparent"; border.width: activeFocus ? 2 : 0; border.color: chiaro ? "white" : Ui.fuoco
    activeFocusOnTab: true
    KeyNavigation.tab: dopo; KeyNavigation.backtab: prima
    Keys.onPressed: e => { if (e.key === Qt.Key_Space || e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { e.accepted = true; if (!e.isAutoRepeat) t.premuto(); } }
    Accessible.role: ruolo; Accessible.name: nome; Accessible.description: spiega
    Accessible.focusable: true; Accessible.focused: activeFocus
    Accessible.checkable: ruolo === Accessible.CheckBox; Accessible.checked: acceso; Accessible.selected: acceso
    Accessible.onPressAction: premuto()
    Accessible.onToggleAction: premuto()
}
