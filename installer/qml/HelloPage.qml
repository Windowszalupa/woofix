import QtQuick
import Woofix.Backend
import QtQuick.Layouts

PageBase {
    title: "Установим Woofix"
    lead: "Займёт около 15 минут. Сначала проверим, подходит ли компьютер."

    Repeater {
        model: Backend.checks
        delegate: Rectangle {
            required property var modelData
            Layout.maximumWidth: 600
            Layout.fillWidth: true
            implicitHeight: 40
            radius: Theme.radius
            color: Theme.panel
            Accessible.role: Accessible.StaticText
            Accessible.name: modelData.title + ": " + modelData.detail
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 14
                anchors.rightMargin: 14
                spacing: 12
                Text {
                    text: modelData.ok ? "✓" : "!"
                    color: modelData.ok ? Theme.accent : Theme.warn
                    font.family: Theme.font
                    font.pixelSize: Theme.body
                    font.weight: Font.Bold
                    Layout.preferredWidth: 14
                }
                Text {
                    text: modelData.title
                    color: Theme.text
                    font.family: Theme.font
                    font.pixelSize: Theme.body
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: modelData.detail
                    color: Theme.muted
                    font.family: Theme.font
                    font.pixelSize: 13
                }
            }
        }
    }
    Text {
        visible: !Backend.canInstall
        Layout.topMargin: 8
        text: "Не нашлось диска, на который можно поставить Woofix. Подключи диск от 22 ГБ и запусти установку снова."
        color: Theme.error
        font.family: Theme.font
        font.pixelSize: Theme.body
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }
    Item { Layout.fillHeight: true }
}
