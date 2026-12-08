import QtQuick
import Woofix.Backend
import QtQuick.Controls.Basic
import QtQuick.Layouts

PageBase {
    title: "Условия использования"
    lead: "Пять коротких пунктов. Прочитай их до установки."

    Rectangle {
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.maximumWidth: 700
        radius: Theme.radius
        color: Theme.panel
        Flickable {
            id: text
            anchors.fill: parent
            anchors.margins: 20
            contentHeight: column.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {
                policy: text.contentHeight > text.height ? ScrollBar.AlwaysOn : ScrollBar.AsNeeded
            }
            ColumnLayout {
                id: column
                width: text.width - 12
                spacing: 4
                Repeater {
                    model: Backend.terms
                    delegate: ColumnLayout {
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true
                        Layout.topMargin: index ? 12 : 0
                        spacing: 4
                        Text {
                            text: modelData.title
                            color: Theme.text
                            font.family: Theme.font
                            font.pixelSize: Theme.body
                            font.weight: Font.DemiBold
                            Accessible.role: Accessible.Heading
                        }
                        Text {
                            Layout.fillWidth: true
                            text: modelData.body
                            color: Theme.muted
                            font.family: Theme.font
                            font.pixelSize: Theme.body - 1
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }
        }
    }
    ChoiceCard {
        Layout.maximumWidth: 700
        Layout.fillWidth: true
        multi: true
        text: "Принимаю условия использования"
        checked: Backend.get("accepted_terms")
        onToggled: Backend.set("accepted_terms", checked)
    }
}
