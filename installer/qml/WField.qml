import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Labelled text field with the error under it, as in the design board.
ColumnLayout {
    id: field
    property alias label: caption.text
    property alias text: input.text
    property alias echoMode: input.echoMode
    property alias input: input
    property string error: ""
    spacing: 6
    Text {
        id: caption
        color: Theme.text
        font.family: Theme.font
        font.pixelSize: Theme.body
    }
    TextField {
        id: input
        Layout.fillWidth: true
        font.family: Theme.font
        font.pixelSize: Theme.body
        color: Theme.text
        selectionColor: Theme.accent
        selectedTextColor: Theme.accentText
        padding: 10
        Accessible.name: caption.text
        Accessible.description: field.error
        background: Rectangle {
            radius: Theme.radius
            color: Theme.bg
            border.color: field.error !== "" ? Theme.error : (input.activeFocus ? Theme.accent : Theme.line)
            border.width: input.activeFocus ? 2 : 1
        }
    }
    Text {
        Layout.fillWidth: true
        visible: field.error !== ""
        text: field.error
        color: Theme.error
        font.family: Theme.font
        font.pixelSize: 13
        wrapMode: Text.WordWrap
    }
}
