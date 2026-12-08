import QtQuick
import Woofix.Backend
import QtQuick.Layouts

PageBase {
    title: "Что поставить сразу"
    lead: "Браузер, файлы и магазин программ будут в любом случае. Наборы скачиваются из интернета, их можно добавить и позже."

    GridLayout {
        Layout.fillWidth: true
        columns: 3
        columnSpacing: 12
        rowSpacing: 12
        Repeater {
            model: Backend.sets
            delegate: ChoiceCard {
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                Layout.fillHeight: true
                multi: true
                text: modelData.title
                summary: modelData.summary
                tag: modelData.nonfree ? "есть несвободные" : ""
                tagWarn: true
                checked: Backend.get("sets").indexOf(modelData.id) >= 0
                onToggled: {
                    let chosen = Backend.get("sets").filter(id => id !== modelData.id)
                    if (checked)
                        chosen.push(modelData.id)
                    Backend.set("sets", chosen)
                }
            }
        }
    }
    Item { Layout.fillHeight: true }
}
