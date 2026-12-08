import QtQuick
import Woofix.Backend
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Disk step, "Разметить самому": pick what each partition is for.
ColumnLayout {
    id: root
    property var errors: ({})
    readonly property var roles: [
        {"key": "", "title": "Не трогать"},
        {"key": "root_part", "title": "Система Woofix /"},
        {"key": "boot_part", "title": "Загрузка /boot"},
        {"key": "home_part", "title": "Домашние папки /home"},
    ]
    property int rev: 0
    spacing: 10

    function roleOf(number) {
        rev
        for (const r of roles.slice(1))
            if (Backend.get(r.key) === number)
                return r.key
        return ""
    }
    function assign(number, key) {
        for (const r of roles.slice(1))
            if (Backend.get(r.key) === number || r.key === key)
                Backend.set(r.key, r.key === key ? number : 0)
        rev += 1
    }
    function note(key) {
        if (key === "home_part")
            return Backend.get("keep_home") ? "файлы останутся" : "форматировать"
        return key === "root_part" ? "Btrfs, форматировать" : key === "boot_part" ? "форматировать" : ""
    }

    RowLayout {
        spacing: 10
        WButton { text: "Открыть редактор разделов"; onClicked: Backend.openPartitionEditor() }
        WButton { text: "Обновить список"; onClicked: { Backend.refreshPartitions(); root.rev += 1 } }
        Text {
            text: "KDE Partition Manager меняет диск сразу"
            color: Theme.muted
            font.family: Theme.font
            font.pixelSize: Theme.small
        }
    }
    ListView {
        Layout.fillWidth: true
        Layout.maximumWidth: 720
        Layout.fillHeight: true
        Layout.minimumHeight: 120
        clip: true
        spacing: 5
        model: Backend.partitions
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        delegate: Rectangle {
            id: row
            required property var modelData
            readonly property string role: root.roleOf(modelData.number)
            width: ListView.view.width - 12
            height: 40
            radius: Theme.radius
            color: role ? "#234431" : Theme.panel
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 12
                anchors.rightMargin: 12
                spacing: 12
                Text { Layout.preferredWidth: 96; text: row.modelData.title; color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                Text { Layout.preferredWidth: 60; text: row.modelData.size; color: Theme.text; font.family: Theme.font; font.pixelSize: 13 }
                Text { Layout.fillWidth: true; text: row.modelData.what; textFormat: Text.PlainText; color: Theme.muted; font.family: Theme.font; font.pixelSize: 13; elide: Text.ElideRight }
                WCombo {
                    Layout.preferredWidth: 200
                    model: root.roles
                    textRole: "title"
                    currentIndex: root.roles.findIndex(r => r.key === row.role)
                    onActivated: i => root.assign(row.modelData.number, root.roles[i].key)
                    Accessible.name: "Назначение раздела " + row.modelData.title
                    font.pixelSize: 13
                }
                Text {
                    Layout.preferredWidth: 130
                    text: root.note(row.role)
                    color: row.role === "home_part" && Backend.get("keep_home") ? Theme.accent : Theme.warn
                    font.family: Theme.font
                    font.pixelSize: Theme.small
                }
            }
        }
        Text {
            anchors.centerIn: parent
            visible: parent.count === 0
            text: "На диске нет разделов. Создай их в редакторе и нажми «Обновить список»."
            color: Theme.muted
            font.family: Theme.font
            font.pixelSize: Theme.body
        }
    }
    ChoiceCard {
        Layout.maximumWidth: 720
        Layout.fillWidth: true
        visible: { root.rev; return Backend.get("home_part") !== 0 }
        multi: true
        text: "Отформатировать /home (иначе подключим его как есть, с файлами)"
        checked: !Backend.get("keep_home")
        onToggled: { Backend.set("keep_home", !checked); root.rev += 1 }
    }
    Repeater {
        model: ["root_part", "boot_part", "home_part"].filter(k => root.errors[k] !== undefined)
        delegate: Text {
            required property string modelData
            text: root.errors[modelData]
            color: Theme.error
            font.family: Theme.font
            font.pixelSize: 13
        }
    }
}
