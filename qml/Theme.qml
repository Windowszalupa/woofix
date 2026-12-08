pragma Singleton
import QtQuick

// Woofix «Ночь» palette and type scale (woofix-plan, PLAN.md «Дизайн Woofix»).
QtObject {
    readonly property color bg: "#0E1A13"
    readonly property color window: "#16281C"
    readonly property color panel: "#1E3526"
    readonly property color text: "#E6EEDF"
    readonly property color muted: "#A9BFA9"
    readonly property color accent: "#4ADE80"
    readonly property color accentText: "#052E16"
    readonly property color warn: "#FDE68A"
    readonly property color error: "#F87171"
    readonly property color line: "#2F6041"
    readonly property color picked: "#234431"

    readonly property string font: "Onest"
    readonly property int small: 12
    readonly property int body: 14
    readonly property int lead: 16
    readonly property int title: 28
    readonly property int radius: 8
}
