import QtQuick
import Woofix.Backend
import QtQuick.Controls.Basic
import QtQuick.Layouts

PageBase {
    title: "Клавиатура и время"
    lead: "Раскладку и часовой пояс можно поменять и потом, в настройках."

    ButtonGroup { id: layoutGroup }
    Repeater {
        model: Backend.layouts
        delegate: ChoiceCard {
            required property var modelData
            Layout.maximumWidth: 600
            Layout.fillWidth: true
            ButtonGroup.group: layoutGroup
            text: modelData.title
            summary: modelData.hint
            checked: Backend.get("keymap") === modelData.id
            onClicked: Backend.set("keymap", modelData.id)
        }
    }
    Text {
        Layout.topMargin: 12
        text: "Часовой пояс"
        color: Theme.text
        font.family: Theme.font
        font.pixelSize: Theme.body
    }
    ComboBox {
        id: zone
        Layout.maximumWidth: 600
        Layout.fillWidth: true
        model: Backend.zones
        font.family: Theme.font
        font.pixelSize: Theme.body
        Accessible.name: "Часовой пояс"
        Component.onCompleted: currentIndex = Math.max(0, find(Backend.get("timezone")))
        onActivated: Backend.set("timezone", currentText)
        displayText: currentText.replace(/_/g, " ").replace("/", " / ")
        contentItem: Text {
            leftPadding: 12
            text: zone.displayText
            color: Theme.text
            font: zone.font
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            implicitHeight: 40
            radius: Theme.radius
            color: Theme.bg
            border.color: zone.activeFocus ? Theme.accent : Theme.line
            border.width: zone.activeFocus ? 2 : 1
        }
    }
    Item { Layout.fillHeight: true }
}
