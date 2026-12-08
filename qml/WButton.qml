import QtQuick
import QtQuick.Controls.Basic

// Action button. `primary` is the one accent button per page.
Button {
    id: control
    property bool primary: false
    font.family: Theme.font
    font.pixelSize: Theme.body
    font.weight: Font.DemiBold
    padding: 10
    leftPadding: 20
    rightPadding: 20
    contentItem: Text {
        text: control.text
        font: control.font
        color: control.primary ? Theme.accentText : Theme.text
        opacity: control.enabled ? 1 : 0.5
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }
    background: Rectangle {
        radius: Theme.radius
        color: control.primary ? Theme.accent : (control.down ? Theme.panel : "transparent")
        border.color: control.primary ? Theme.accent : Theme.line
        opacity: control.enabled ? 1 : 0.5
        Rectangle {
            anchors.fill: parent
            anchors.margins: -4
            radius: Theme.radius + 4
            color: "transparent"
            border.color: Theme.accent
            border.width: 2
            visible: control.visualFocus
        }
    }
    Keys.onReturnPressed: clicked()
    Keys.onEnterPressed: clicked()
}
