import QtQuick

// L'icona di un file o di una cartella, disegnata da Orbita in 3D (strumenti/app3d.py). Le app (.desktop) tengono la loro.
Item {
    id: f
    property string nome
    property string icona: ""              // nome dell'icona del tema: dice il tipo quando l'estensione non basta
    property string segno: ""              // per le cartelle speciali: home, desk, doc, down, img, music, video
    property bool cartella: false
    readonly property string est: cartella || nome.lastIndexOf(".") < 1 ? "" : nome.split(".").pop().toLowerCase()
    readonly property string tipo: {
        const e = est, i = icona, c = l => l.split(" ").indexOf(e) >= 0;
        return e === "pdf" ? "pdf" : c("doc docx odt rtf pages epub") ? "scritto" : c("xls xlsx ods csv numbers") ? "tabella" : c("ppt pptx odp key") ? "slide" : i.startsWith("audio") ? "audio" : i.startsWith("video") ? "video" : i.startsWith("image") ? "immagine"
            : c("zip 7z rar tar gz xz zst bz2 tgz deb rpm") ? "archivio" : c("iso img dmg") ? "disco" : c("exe msi appimage bat run") ? "programma" : c("js ts py c h cpp hpp rs go java html css qml sh json xml yml yaml toml lua rb php swift kt sql") ? "codice" : c("txt md log ini conf") || i.startsWith("text") ? "testo" : "altro";
    }
    Image {
        anchors.fill: parent; smooth: true; mipmap: true; fillMode: Image.PreserveAspectFit; sourceSize: f.est === "desktop" ? Qt.size(192, 192) : undefined
        source: f.est === "desktop" && f.icona ? "image://tema/" + encodeURIComponent(f.icona) : "3d/" + (f.cartella ? "cartella" + (f.segno && f.segno !== "trash" ? "-" + f.segno : "") : "f-" + f.tipo) + ".png"
    }
}
