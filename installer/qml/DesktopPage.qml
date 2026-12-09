import QtQuick
import Woofix.Backend
import QtQuick.Controls.Basic
import QtQuick.Layouts

PageBase {
    title: "Выбери рабочий стол"
    lead: "Пока в образе только KDE Plasma. niri и XFCE появятся в следующих версиях Woofix."

    ButtonGroup { id: desktopGroup }
    RowLayout {
        Layout.fillWidth: true
        spacing: 12
        Repeater {
            model: [
                { id: "kde", title: "KDE Plasma", text: "Похож на Windows: меню внизу слева, окна как обычно. Подходит почти всем.", ready: true },
                { id: "niri", title: "niri", text: "Окна встают лентой и не перекрывают друг друга. Для тех, кто любит клавиатуру.", ready: false },
                { id: "xfce", title: "XFCE", text: "Самый лёгкий. Для старых и слабых компьютеров.", ready: false }
            ]
            delegate: ChoiceCard {
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                Layout.alignment: Qt.AlignTop
                ButtonGroup.group: desktopGroup
                enabled: modelData.ready
                opacity: enabled ? 1 : 0.55
                text: modelData.title
                summary: modelData.text
                tag: modelData.ready ? "советуем" : "скоро"
                tagWarn: !modelData.ready
                checked: Backend.get("desktop") === modelData.id
                onClicked: Backend.set("desktop", modelData.id)
            }
        }
    }
    Item { Layout.fillHeight: true }
}
