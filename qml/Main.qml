import QtQuick
import Woofix.Backend
import QtQuick.Controls.Basic
import QtQuick.Layouts

ApplicationWindow {
    id: win
    width: 1040
    height: 680
    minimumWidth: 900
    minimumHeight: 600
    visible: true
    title: "Установка Woofix"
    color: Theme.bg

    readonly property var steps: ["Привет", "Условия", "Клавиатура и время", "Рабочий стол", "Программы",
                                  "Диск", "Пользователь", "Итог"]
    // Which validate() fields each page owns; Next stays off while one fails.
    readonly property var owns: [[], ["accepted_terms"], ["timezone"], ["desktop"], ["sets"],
                                 ["disk", "disk_mode", "disk_password", "root_part", "boot_part", "home_part"],
                                 ["fullname", "login", "password", "hostname"], []]
    property int current: 0
    property bool installing: false
    property var errors: Backend.errors()
    property bool shown: false

    Connections {
        target: Backend
        function onChanged() { win.errors = Backend.errors() }
        function onProgress(value, title) { progressPage.value = value; progressPage.step = title }
        function onFinished(ok, message) {
            progressPage.done = ok
            progressPage.error = message
        }
    }

    function pageErrors(i) {
        return owns[i].filter(k => errors[k] !== undefined)
    }
    function canLeave(i) {
        if (i === 0)
            return Backend.canInstall
        const page = pages.children[i]
        if (page.blocked && page.blocked())
            return false
        return pageErrors(i).length === 0
    }
    function next() {
        const page = pages.children[current]
        if (page.advance && page.advance())
            return
        if (!canLeave(current)) {
            shown = true
            return
        }
        shown = false
        if (current === steps.length - 1) {
            installing = true
            current = steps.length
            Backend.install()
            return
        }
        current += 1
        if (current === steps.length - 1)
            summaryPage.refresh()
    }

    // `--page <n>` opens page n; tools/shot.py uses it with --demo.
    Component.onCompleted: {
        const page = Qt.application.arguments.indexOf("--page")
        if (page >= 0)
            current = parseInt(Qt.application.arguments[page + 1])
        if (current === steps.length - 1)
            summaryPage.refresh()
        if (current === steps.length)
            Backend.install()
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: 20
        radius: 12
        color: Theme.window
        clip: true

        RowLayout {
            anchors.fill: parent
            spacing: 0

            Rectangle {
                Layout.fillHeight: true
                Layout.preferredWidth: 232
                color: Theme.panel
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    anchors.topMargin: 24
                    spacing: 4
                    Image {
                        source: Qt.resolvedUrl("logo.png")
                        Layout.preferredWidth: 112
                        Layout.preferredHeight: 112
                        Layout.leftMargin: 8
                        Layout.bottomMargin: 20
                        fillMode: Image.PreserveAspectFit
                        smooth: true
                        Accessible.ignored: true
                    }
                    Repeater {
                        model: win.steps
                        delegate: Rectangle {
                            required property int index
                            required property string modelData
                            readonly property bool now: index === win.current
                            readonly property bool done: index < win.current
                            Layout.fillWidth: true
                            implicitHeight: 38
                            radius: Theme.radius
                            color: now ? Theme.window : "transparent"
                            Accessible.role: Accessible.ListItem
                            Accessible.name: (index + 1) + ". " + modelData + (now ? ", сейчас" : "")
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 8
                                spacing: 10
                                Rectangle {
                                    width: 22; height: 22; radius: 11
                                    color: now ? Theme.accent : (done ? Theme.line : "transparent")
                                    border.color: now ? Theme.accent : Theme.line
                                    Text {
                                        anchors.centerIn: parent
                                        text: index + 1
                                        color: now ? Theme.accentText : Theme.text
                                        font.family: Theme.font
                                        font.pixelSize: 12
                                    }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: modelData
                                    color: now || done ? Theme.text : Theme.muted
                                    font.family: Theme.font
                                    font.pixelSize: Theme.body
                                    font.weight: now ? Font.DemiBold : Font.Normal
                                }
                            }
                        }
                    }
                    Item { Layout.fillHeight: true }
                    Text {
                        Layout.fillWidth: true
                        Layout.margins: 8
                        text: win.installing ? "Не выключай компьютер." : "Ничего не меняется на диске до шага «Итог»."
                        color: Theme.muted
                        font.family: Theme.font
                        font.pixelSize: Theme.small
                        wrapMode: Text.WordWrap
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 36
                Layout.topMargin: 32
                Layout.bottomMargin: 24
                spacing: 16

                StackLayout {
                    id: pages
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    currentIndex: win.current
                    HelloPage {}
                    TermsPage {}
                    KeyboardPage {}
                    DesktopPage {}
                    ProgramsPage {}
                    DiskPage { objectName: "diskPage"; errors: win.shown ? win.errors : ({}) }
                    UserPage { errors: win.shown ? win.errors : ({}) }
                    SummaryPage { id: summaryPage }
                    ProgressPage { id: progressPage }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    Text {
                        Layout.fillWidth: true
                        visible: win.shown && win.current < win.steps.length
                        text: "Поправь отмеченные поля."
                        color: Theme.error
                        font.family: Theme.font
                        font.pixelSize: Theme.body
                    }
                    Item { Layout.fillWidth: true; visible: !(win.shown && win.current < win.steps.length) }
                    WButton {
                        text: win.current === 0 ? "Выйти" : "Назад"
                        visible: !win.installing
                        onClicked: {
                            const page = pages.children[win.current]
                            if (win.current === 0)
                                Qt.quit()
                            else if (!(page.retreat && page.retreat()))
                                win.current -= 1
                        }
                    }
                    WButton {
                        primary: true
                        visible: !win.installing
                        text: win.current === win.steps.length - 1 ? "Установить" : "Далее"
                        enabled: win.current === 0 ? Backend.canInstall
                               : win.current !== 1 || win.errors.accepted_terms === undefined
                        onClicked: win.next()
                    }
                    WButton {
                        primary: true
                        visible: progressPage.done
                        text: "Перезагрузить"
                        onClicked: Backend.reboot()
                    }
                    WButton {
                        visible: progressPage.error !== ""
                        text: "Закрыть"
                        onClicked: Qt.quit()
                    }
                }
            }
        }
    }
}
