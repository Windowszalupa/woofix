import QtQuick
import QtQuick.Layouts

// Title, one lead line and the page body.
ColumnLayout {
    property alias title: heading.text
    property alias lead: leadText.text
    default property alias content: body.data
    spacing: 0
    Text {
        id: heading
        color: Theme.text
        font.family: Theme.font
        font.pixelSize: Theme.title
        font.weight: Font.DemiBold
        Accessible.role: Accessible.Heading
    }
    Text {
        id: leadText
        Layout.fillWidth: true
        Layout.topMargin: 8
        Layout.bottomMargin: 24
        color: Theme.muted
        font.family: Theme.font
        font.pixelSize: Theme.lead
        wrapMode: Text.WordWrap
        visible: text !== ""
    }
    ColumnLayout {
        id: body
        Layout.fillWidth: true
        Layout.fillHeight: true
        spacing: 12
    }
}
