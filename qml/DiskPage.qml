import QtQuick
import Woofix.Backend
import QtQuick.Controls.Basic
import QtQuick.Layouts

PageBase {
    id: page
    property var errors: ({})
    property var disk: Backend.disks.find(d => d.path === Backend.get("disk")) || null
    property string mode: Backend.get("disk_mode")
    // 1: the manual partitions view, reached with Next from "Разметить самому".
    property int view: 0
    title: view ? "Разделы вручную" : "Куда поставить"
    lead: view ? "Создай или измени разделы в редакторе, потом выбери, какой раздел для чего."
               : "Ничего не стирается, пока ты не нажмёшь «Установить» на последнем шаге."

    function advance() {
        if (view === 0 && mode === "manual") {
            view = 1
            return true
        }
        return false
    }
    function retreat() {
        if (view === 1) {
            view = 0
            return true
        }
        return false
    }

    Component.onCompleted: {
        if (!Backend.get("disk") && Backend.disks.length > 0)
            choose(Backend.disks[0])
    }
    function choose(d) {
        Backend.set("disk", d.path)
        for (const key of ["root_part", "boot_part", "home_part"])
            Backend.set(key, 0)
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
        visible: page.view === 0 && Backend.disks.length > 1
        Repeater {
            model: Backend.disks
            delegate: ChoiceCard {
                required property var modelData
                width: 300
                ButtonGroup.group: diskGroup
                text: modelData.title
                summary: modelData.systems ? "Сейчас на нём: " + modelData.systems : "Пустой или с другой системой"
                checked: page.disk && page.disk.path === modelData.path
                onClicked: page.choose(modelData)
            }
        }
    }
    Text {
        visible: page.view === 0 && Backend.disks.length === 1 && page.disk
        textFormat: Text.PlainText
        text: page.disk ? "Диск: " + page.disk.title + (page.disk.systems ? " (сейчас на нём " + page.disk.systems + ")" : "") : ""
        color: Theme.text
        font.family: Theme.font
        font.pixelSize: Theme.lead
    }

    ChoiceCard {
        Layout.maximumWidth: 640
        Layout.fillWidth: true
        visible: page.view === 0 && page.disk && page.disk.canShare
        ButtonGroup.group: modeGroup
        text: page.disk && page.disk.systems ? "Рядом с " + page.disk.systems : "В свободное место"
        summary: page.disk ? "Займёт свободные " + Math.round(page.disk.free) + " ГБ, остальное не тронем. Систему выберешь при включении." : ""
        checked: page.mode === "free"
        onClicked: page.setMode("free")
    }
    ChoiceCard {
        Layout.maximumWidth: 640
        Layout.fillWidth: true
        visible: page.view === 0
        ButtonGroup.group: modeGroup
        text: "Стереть диск и поставить только Woofix"
        summary: "Всё, что на диске, удалится."
        checked: page.mode === "erase"
        onClicked: page.setMode("erase")
    }
    ChoiceCard {
        Layout.maximumWidth: 640
        Layout.fillWidth: true
        visible: page.view === 0 && page.disk && page.disk.canManual
        ButtonGroup.group: modeGroup
        text: "Разметить самому"
        summary: "Создашь разделы в редакторе и выберешь, какой для чего."
        checked: page.mode === "manual"
        onClicked: page.setMode("manual")
    }
    ManualParts {
        visible: page.view === 1
        Layout.fillWidth: true
        Layout.fillHeight: true
        errors: page.errors
    }
    Text {
        Layout.maximumWidth: 640
        Layout.fillWidth: true
        visible: page.view === 0 && page.disk && page.disk.systems && !page.disk.canShare
        // Windows shrinks its own volume safely; other systems are resized here in the partition editor.
        text: page.disk && page.disk.systems.indexOf("Windows") >= 0
            ? "Чтобы поставить Woofix рядом с " + page.disk.systems + ", освободи от 22 ГБ («Управление дисками» в Windows → «Сжать том») и запусти установку снова."
            : "Чтобы поставить Woofix рядом с " + (page.disk ? page.disk.systems : "") + ", выбери «Разметить самому»: в редакторе уменьши её раздел на 22 ГБ и создай разделы для Woofix."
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
        text: page.view ? "Зашифровать раздел системы" : "Зашифровать диск Woofix"
        summary: "Пароль диска спросим при каждом включении. Если его забыть, файлы не вернуть."
        checked: Backend.get("encrypt")
        onToggled: {
            Backend.set("encrypt", checked)
            if (checked)
                Qt.callLater(page.reveal, passwords)
        }
    }
    RowLayout {
        id: passwords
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
    Item { Layout.fillHeight: true; visible: page.view === 0 }
}
