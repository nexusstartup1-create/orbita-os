import QtQuick

Rectangle {
    id: f
    property alias text: input.text
    property alias input: input
    property string hint: ""
    property string icon: ""
    signal accepted()
    signal escaped()
    implicitWidth: 220; implicitHeight: Ui.hNormale; radius: height / 2
    color: Ui.card; border.width: input.activeFocus ? 2 : 1; border.color: input.activeFocus ? Ui.accent : Ui.line
    Ic { id: ic; visible: f.icon !== ""; x: 13; anchors.verticalCenter: parent.verticalCenter; name: f.icon; size: 16; color: Ui.subtle }
    TextInput {
        id: input
        anchors.fill: parent; anchors.leftMargin: f.icon !== "" ? 37 : 16; anchors.rightMargin: 14
        verticalAlignment: TextInput.AlignVCenter; clip: true; selectByMouse: true
        color: Ui.ink; selectionColor: Ui.accent; selectedTextColor: "white"
        font.family: Ui.font; font.pixelSize: Ui.tTesto
        activeFocusOnTab: true; Accessible.role: Accessible.EditableText; Accessible.name: f.hint; Accessible.passwordEdit: echoMode !== TextInput.Normal
        onAccepted: f.accepted()
        Keys.onEscapePressed: f.escaped()
        Destro { campo: input }
        Text { visible: input.text === ""; anchors.verticalCenter: parent.verticalCenter; text: f.hint; color: Ui.subtle; font: input.font }
    }
}
