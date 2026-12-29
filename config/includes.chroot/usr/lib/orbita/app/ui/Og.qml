import QtQuick

// Un oggetto 3D di Orbita (ui/3d, li fa strumenti/app3d.py): si alza un filo quando ci passi sopra
Image {
    property string nome
    property bool su: false
    source: nome !== "" ? Qt.resolvedUrl("3d/" + nome + ".png") : ""
    smooth: true; mipmap: true; fillMode: Image.PreserveAspectFit
    transformOrigin: Item.Bottom; scale: su ? 1.07 : 1
    Behavior on scale { NumberAnimation { duration: Ui.breve; easing.type: Easing.OutBack } }
}
