import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// A card that is a checkbox (multi = true) or a radio button.
AbstractButton {
    id: card
    property bool multi: false
    property string summary: ""
    property string tag: ""
    property bool tagWarn: false
    checkable: true
    focusPolicy: Qt.StrongFocus
    padding: 16
    Accessible.role: multi ? Accessible.CheckBox : Accessible.RadioButton
    Accessible.name: text
    Accessible.description: summary

    background: Rectangle {
        radius: Theme.radius
        color: Theme.panel
        border.color: card.checked ? Theme.accent : "transparent"
        Rectangle {
            anchors.fill: parent
            anchors.margins: -4
            radius: Theme.radius + 4
            color: "transparent"
            border.color: Theme.accent
            border.width: 2
            visible: card.visualFocus
        }
    }
    contentItem: RowLayout {
        id: body
        spacing: 12
        Rectangle {
            Layout.alignment: Qt.AlignTop
            Layout.topMargin: 1
            width: 20; height: 20
            radius: card.multi ? 5 : 10
            color: card.checked && card.multi ? Theme.accent : "transparent"
            border.color: card.checked ? Theme.accent : Theme.line
            border.width: card.checked && !card.multi ? 6 : 2
            Text {
                anchors.centerIn: parent
                visible: card.multi && card.checked
                text: "✓"
                color: Theme.accentText
                font.pixelSize: 14
                font.weight: Font.Bold
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 4
            RowLayout {
                spacing: 8
                Text {
                    text: card.text
                    textFormat: Text.PlainText
                    color: Theme.text
                    font.family: Theme.font
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                }
                Rectangle {
                    visible: card.tag !== ""
                    radius: 10
                    implicitWidth: tagText.implicitWidth + 16
                    implicitHeight: tagText.implicitHeight + 4
                    color: card.tagWarn ? "transparent" : Theme.accent
                    border.color: card.tagWarn ? Theme.warn : Theme.accent
                    Text {
                        id: tagText
                        anchors.centerIn: parent
                        text: card.tag
                        color: card.tagWarn ? Theme.warn : Theme.accentText
                        font.family: Theme.font
                        font.pixelSize: Theme.small
                        font.weight: Font.DemiBold
                    }
                }
            }
            Text {
                Layout.fillWidth: true
                visible: card.summary !== ""
                text: card.summary
                textFormat: Text.PlainText
                color: Theme.muted
                font.family: Theme.font
                font.pixelSize: 13
                wrapMode: Text.WordWrap
            }
        }
    }
    Keys.onReturnPressed: toggle()
    Keys.onEnterPressed: toggle()
}
