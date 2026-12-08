import QtQuick
import Woofix.Backend
import QtQuick.Layouts

PageBase {
    id: page
    property var rows: []
    property bool erase: Backend.get("disk_mode") === "erase"
    title: "Всё готово к установке"
    lead: "Проверь. После нажатия «Установить» вернуться назад нельзя."

    function refresh() {
        rows = Backend.summary()
        erase = Backend.get("disk_mode") === "erase"
    }

    GridLayout {
        Layout.maximumWidth: 680
        columns: 2
        columnSpacing: 16
        rowSpacing: 10
        Repeater {
            model: page.rows.length * 2
            delegate: Text {
                required property int index
                Layout.preferredWidth: index % 2 === 0 ? 160 : 500
                text: page.rows[Math.floor(index / 2)][index % 2]
                color: index % 2 === 0 ? Theme.muted : Theme.text
                font.family: Theme.font
                font.pixelSize: Theme.body
                wrapMode: Text.WordWrap
            }
        }
    }
    Rectangle {
        Layout.topMargin: 20
        Layout.maximumWidth: 680
        Layout.fillWidth: true
        implicitHeight: warning.implicitHeight + 28
        radius: Theme.radius
        color: "transparent"
        border.color: page.erase ? Theme.error : Theme.warn
        Text {
            id: warning
            anchors.fill: parent
            anchors.margins: 14
            textFormat: Text.StyledText
            text: page.erase
                ? "<font color='" + Theme.error + "'><b>Всё на выбранном диске удалится.</b></font> Если там есть нужные файлы, сначала скопируй их."
                : "<font color='" + Theme.warn + "'><b>Woofix займёт свободное место.</b></font> Остальные разделы не тронем, но копия важного всё равно не помешает."
            color: Theme.text
            font.family: Theme.font
            font.pixelSize: Theme.body
            wrapMode: Text.WordWrap
        }
    }
    Item { Layout.fillHeight: true }
}
