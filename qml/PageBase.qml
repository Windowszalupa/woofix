import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Title, one lead line and the page body.
ColumnLayout {
    property alias title: heading.text
    property alias lead: leadText.text
    default property alias content: body.data
    spacing: 0

    // Scroll so that `item`, a part of the body, is in view.
    function reveal(item) {
        const bottom = item.mapToItem(body, 0, item.height).y
        if (bottom > flick.contentY + flick.height)
            flick.contentY = Math.min(bottom - flick.height, flick.contentHeight - flick.height)
    }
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
    // Scrolls when the page is taller than the window, so it never pushes
    // the buttons below it out of sight.
    Flickable {
        id: flick
        Layout.fillWidth: true
        Layout.fillHeight: true
        contentHeight: body.height
        clip: true
        interactive: contentHeight > height
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {
            policy: flick.interactive ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff
        }
        ColumnLayout {
            id: body
            width: flick.width - (flick.interactive ? 14 : 0)
            height: Math.max(flick.height, implicitHeight)
            spacing: 12
        }
    }
}
