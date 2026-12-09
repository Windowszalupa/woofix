import QtQuick
import QtQuick.Layouts

PageBase {
    id: page
    property real value: 0
    property string step: "Готовлюсь"
    property string error: ""
    property bool done: false
    title: page.error ? "Установка не удалась" : (page.done ? "Woofix установлен" : "Ставим Woofix")
    lead: page.error ? "Диск отключён, можно попробовать снова." : (page.done ? "Перезагрузи компьютер и вынь флешку." : "Не выключай компьютер.")

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 220
        radius: Theme.radius
        color: Theme.panel
        visible: !page.error
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 28
            spacing: 8
            Text {
                text: page.done ? "Что дальше" : "Снимки спасают от неудачных обновлений"
                color: Theme.text
                font.family: Theme.font
                font.pixelSize: 20
                font.weight: Font.DemiBold
            }
            Text {
                Layout.fillWidth: true
                text: page.done
                    ? "После перезагрузки войди под своим именем. Наборы из Flathub (Discord, Spotify и другие) можно будет добавить в магазине программ."
                    : "Woofix хранит снимки системы на диске. Если обновление что-то сломает, систему можно вернуть к снимку."
                color: Theme.muted
                font.family: Theme.font
                font.pixelSize: Theme.body
                wrapMode: Text.WordWrap
            }
            Item { Layout.fillHeight: true }
        }
    }
    Text {
        visible: page.error !== ""
        Layout.fillWidth: true
        text: page.error
        color: Theme.error
        font.family: Theme.font
        font.pixelSize: Theme.body
        wrapMode: Text.WordWrap
    }
    RowLayout {
        Layout.topMargin: 16
        Layout.fillWidth: true
        visible: !page.error && !page.done
        Text { text: page.step; color: Theme.text; font.family: Theme.font; font.pixelSize: Theme.body }
        Item { Layout.fillWidth: true }
        Text { text: Math.round(page.value * 100) + " %"; color: Theme.muted; font.family: Theme.font; font.pixelSize: Theme.body }
    }
    Rectangle {
        Layout.fillWidth: true
        visible: !page.error && !page.done
        implicitHeight: 8
        radius: 4
        color: Theme.panel
        Accessible.role: Accessible.ProgressBar
        Accessible.name: page.step
        Rectangle {
            width: parent.width * page.value
            height: parent.height
            radius: 4
            color: Theme.accent
        }
    }
    Item { Layout.fillHeight: true }
}
