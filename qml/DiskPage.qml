import QtQuick
import Woofix.Backend
import QtQuick.Controls.Basic
import QtQuick.Layouts

PageBase {
    id: page
    property var errors: ({})
    property var disk: Backend.disks.find(d => d.path === Backend.get("disk")) || null
    property string mode: Backend.get("disk_mode")
    title: "Куда поставить"
    lead: "Ничего не стирается, пока ты не нажмёшь «Установить» на последнем шаге."

    Component.onCompleted: {
        if (!Backend.get("disk") && Backend.disks.length > 0)
            choose(Backend.disks[0])
    }
    function choose(d) {
        Backend.set("disk", d.path)
        page.disk = d
        page.setMode(d.canShare ? "free" : "erase")
    }
    function setMode(m) {
        Backend.set("disk_mode", m)
        page.mode = m
    }

    ButtonGroup { id: diskGroup }
    ButtonGroup { id: modeGroup }

    Flow {
        Layout.fillWidth: true
        spacing: 12
        visible: Backend.disks.length > 1
        Repeater {
            model: Backend.disks
            delegate: ChoiceCard {
                required property var modelData
                width: 300
                ButtonGroup.group: diskGroup
                text: modelData.title
                summary: modelData.systems ? "Сейчас на нём: " + modelData.systems : "Пустой диск или неизвестная система"
                checked: page.disk && page.disk.path === modelData.path
                onClicked: page.choose(modelData)
            }
        }
    }
    Text {
        visible: Backend.disks.length === 1 && page.disk
        text: page.disk ? "Диск: " + page.disk.title + (page.disk.systems ? " (сейчас на нём " + page.disk.systems + ")" : "") : ""
        color: Theme.text
        font.family: Theme.font
        font.pixelSize: Theme.lead
    }

    ChoiceCard {
        Layout.maximumWidth: 640
        Layout.fillWidth: true
        visible: page.disk && page.disk.canShare
        ButtonGroup.group: modeGroup
        text: page.disk && page.disk.systems ? "Рядом с " + page.disk.systems : "В свободное место"
        summary: page.disk ? "Woofix займёт свободные " + Math.round(page.disk.free) + " ГБ, остальное на диске не тронем. При включении можно будет выбрать систему." : ""
        checked: page.mode === "free"
        onClicked: page.setMode("free")
    }
    ChoiceCard {
        Layout.maximumWidth: 640
        Layout.fillWidth: true
        ButtonGroup.group: modeGroup
        text: "Стереть диск и поставить только Woofix"
        summary: "Всё, что на диске, удалится."
        checked: page.mode === "erase"
        onClicked: page.setMode("erase")
    }
    Text {
        Layout.maximumWidth: 640
        Layout.fillWidth: true
        visible: page.disk && page.disk.systems && !page.disk.canShare
        text: "Чтобы поставить Woofix рядом с " + (page.disk ? page.disk.systems : "") + ", освободи в ней от 22 ГБ (например, «Управление дисками» в Windows → «Сжать том») и запусти установку снова."
        color: Theme.muted
        font.family: Theme.font
        font.pixelSize: 13
        wrapMode: Text.WordWrap
    }

    ChoiceCard {
        id: crypt
        Layout.topMargin: 8
        Layout.maximumWidth: 640
        Layout.fillWidth: true
        multi: true
        text: "Зашифровать диск Woofix"
        summary: "Пароль диска спросим при каждом включении. Если его забыть, файлы не вернуть."
        checked: Backend.get("encrypt")
        onToggled: Backend.set("encrypt", checked)
    }
    RowLayout {
        visible: crypt.checked
        Layout.maximumWidth: 640
        spacing: 12
        WField {
            id: pass1
            Layout.fillWidth: true
            label: "Пароль диска"
            echoMode: TextInput.Password
            error: page.errors.disk_password || ""
            onTextChanged: Backend.set("disk_password", text)
        }
        WField {
            id: pass2
            Layout.fillWidth: true
            label: "Ещё раз"
            echoMode: TextInput.Password
            error: text !== "" && text !== pass1.text ? "Пароли не совпадают." : ""
        }
    }
    function blocked() {
        return crypt.checked && pass2.text !== pass1.text
    }
    Item { Layout.fillHeight: true }
}
