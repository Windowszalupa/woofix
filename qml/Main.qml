import QtQuick
import Woofix.Update
import QtQuick.Controls.Basic
import QtQuick.Layouts

ApplicationWindow {
    id: win
    width: 620
    height: 520
    minimumWidth: 520
    minimumHeight: 440
    visible: true
    title: "Обновление Woofix"
    color: Theme.window

    readonly property string state: Backend.state
    readonly property var heading: ({
        "checking": "Проверяю обновления",
        "list": "Есть обновления",
        "none": "Обновлений нет",
        "updating": "Обновляю Woofix",
        "done": "Woofix обновлён",
        "error": "Не получилось"
    })

    function lead() {
        switch (state) {
        case "list": return "Пакетов: " + Backend.packages.length + ", скачать " + Backend.download + ". Работать можно."
        case "none": return "Система свежая."
        case "updating": return "Не выключай компьютер."
        case "done": return Backend.kernel ? "Новое ядро заработает после перезагрузки." : "Можно работать дальше."
        case "error": return Backend.error
        }
        return "Скачиваю список пакетов..."
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 30
        anchors.topMargin: 28
        anchors.bottomMargin: 22
        spacing: 0

        Text {
            text: win.heading[win.state]
            color: Theme.text
            font.family: Theme.font
            font.pixelSize: Theme.title
            font.weight: Font.DemiBold
            Accessible.role: Accessible.Heading
        }
        Text {
            Layout.fillWidth: true
            Layout.topMargin: 6
            Layout.bottomMargin: 18
            wrapMode: Text.WordWrap
            color: win.state === "error" ? Theme.error : Theme.muted
            font.family: Theme.font
            font.pixelSize: Theme.body
            text: win.lead()
        }

        // The list of updates
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: win.state === "list"
            radius: Theme.radius
            color: Theme.panel
            ListView {
                anchors.fill: parent
                anchors.margins: 6
                clip: true
                model: Backend.packages
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {}
                delegate: RowLayout {
                    required property var modelData
                    width: ListView.view.width - 12
                    height: 32
                    Text {
                        Layout.leftMargin: 10
                        text: modelData.name + " " + modelData.version
                        textFormat: Text.PlainText
                        color: Theme.text
                        font.family: Theme.font
                        font.pixelSize: Theme.small
                    }
                    Item { Layout.fillWidth: true }
                    Text {
                        text: modelData.first ? "обновится первым" : modelData.kernel ? "нужна перезагрузка" : ""
                        color: Theme.muted
                        font.family: Theme.font
                        font.pixelSize: Theme.small
                    }
                }
            }
        }
        Text {
            Layout.fillWidth: true
            Layout.topMargin: 12
            visible: win.state === "list"
            wrapMode: Text.WordWrap
            textFormat: Text.StyledText
            text: "<font color='" + Theme.accent + "'><b>Снимок системы</b></font> сделаем перед обновлением. Если что-то сломается, систему можно будет вернуть к нему."
            color: Theme.muted
            font.family: Theme.font
            font.pixelSize: Theme.small
        }
        Text {
            visible: win.state === "list" && Backend.error !== ""
            Layout.topMargin: 8
            text: Backend.error
            color: Theme.error
            font.family: Theme.font
            font.pixelSize: Theme.small
        }

        // Progress
        // xbps reports no overall progress, so the bar only shows that work is going on.
        Rectangle {
            id: track
            Layout.fillWidth: true
            implicitHeight: 8
            visible: win.state === "updating"
            radius: 4
            color: Theme.panel
            clip: true
            Accessible.role: Accessible.ProgressBar
            Accessible.name: "Идёт обновление"
            Rectangle {
                width: track.width / 3
                height: track.height
                radius: 4
                color: Theme.accent
                NumberAnimation on x {
                    from: -track.width / 3
                    to: track.width
                    duration: 1600
                    loops: Animation.Infinite
                    running: win.state === "updating"
                }
            }
        }
        ColumnLayout {
            Layout.topMargin: 18
            visible: win.state === "updating" || win.state === "done" || (win.state === "error" && Backend.steps.some(s => s.state !== "wait"))
            spacing: 8
            Repeater {
                model: Backend.steps
                delegate: RowLayout {
                    required property var modelData
                    spacing: 10
                    Rectangle {
                        width: 8; height: 8; radius: 4
                        color: modelData.state === "wait" ? Theme.line : Theme.accent
                        opacity: modelData.state === "now" ? 0.6 : 1
                    }
                    Text {
                        text: modelData.title
                        color: modelData.state === "wait" ? Theme.muted : Theme.text
                        font.family: Theme.font
                        font.pixelSize: Theme.body
                        font.weight: modelData.state === "now" ? Font.DemiBold : Font.Normal
                    }
                }
            }
        }
        Item { Layout.fillHeight: true; visible: win.state !== "list" }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 16
            spacing: 12
            Item { Layout.fillWidth: true }
            WButton {
                text: win.state === "list" ? "Позже" : "Закрыть"
                visible: win.state !== "updating"
                onClicked: Qt.quit()
            }
            WButton {
                primary: true
                visible: win.state === "list"
                text: "Обновить"
                onClicked: Backend.update()
            }
            WButton {
                primary: true
                visible: win.state === "error" && !Backend.steps.some(s => s.state !== "wait")
                text: "Проверить снова"
                onClicked: Backend.check()
            }
        }
    }
}
