import QtQuick
import Woofix.Backend
import QtQuick.Layouts

PageBase {
    id: page
    property var errors: ({})
    title: "Кто будет пользоваться"
    lead: "Этот пользователь сможет устанавливать программы и менять настройки, вводя свой пароль."

    GridLayout {
        Layout.maximumWidth: 640
        columns: 2
        columnSpacing: 12
        rowSpacing: 12
        WField {
            Layout.fillWidth: true
            Layout.columnSpan: 2
            label: "Как тебя зовут"
            text: Backend.get("fullname")
            error: page.errors.fullname || ""
            onTextChanged: Backend.set("fullname", text)
        }
        WField {
            id: login
            Layout.fillWidth: true
            label: "Имя для входа"
            text: Backend.get("login")
            error: page.errors.login || ""
            onTextChanged: {
                Backend.set("login", text)
                if (!host.edited)
                    host.text = text ? text + "-pc" : ""
            }
        }
        WField {
            id: host
            property bool edited: false
            Layout.fillWidth: true
            label: "Имя компьютера"
            text: Backend.get("hostname")
            error: page.errors.hostname || ""
            input.onTextEdited: edited = true
            onTextChanged: Backend.set("hostname", text)
        }
        WField {
            id: pass1
            Layout.fillWidth: true
            label: "Пароль"
            echoMode: TextInput.Password
            error: page.errors.password || ""
            onTextChanged: Backend.set("password", text)
        }
        WField {
            id: pass2
            Layout.fillWidth: true
            label: "Ещё раз"
            echoMode: TextInput.Password
            error: text !== "" && text !== pass1.text ? "Пароли не совпадают." : ""
        }
    }
    ChoiceCard {
        Layout.topMargin: 8
        Layout.maximumWidth: 640
        Layout.fillWidth: true
        multi: true
        text: "Входить без пароля"
        summary: "Удобно, если компьютером пользуешься только ты и он не выходит из дома."
        checked: Backend.get("autologin")
        onToggled: Backend.set("autologin", checked)
    }
    function blocked() {
        return pass2.text !== pass1.text
    }
    Item { Layout.fillHeight: true }
}
