import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Ui

BarWidget {
    id: root
    moduleName: "vaio.codex-limit"
    implicitWidth: button.implicitWidth
    implicitHeight: button.implicitHeight
    property var quota: ({})
    property double now: Date.now()
    readonly property int remaining: Math.max(0, Math.ceil(((quota.reset || 0)*1000-now)/1000))
    readonly property string duration: remaining < 3600 ? "<1H" : Math.floor(remaining/3600) + "H"
    Translations { id: strings; directory: Qt.resolvedUrl("i18n") }
    Process {
        id: reader
        command: ["python3", Quickshell.env("HOME") + "/.config/omarchy/plugins/vaio.codex-limit/quota.py"]
        running: true
        stdout: StdioCollector {
            onStreamFinished: root.quota = JSON.parse(text || "{}")
        }
    }
    Timer {
        interval: 30000
        running: true
        repeat: true
        onTriggered: {
            root.now = Date.now()
            reader.running = true
        }
    }
    WidgetButton {
        id: button
        anchors.fill: parent
        bar: root.bar
        text: root.remaining ? "GPT " + root.quota.left + "% " + root.duration : "GPT —"
        tooltipText: root.remaining ? strings.t("tip").arg(root.quota.left).arg(root.quota.minutes/60).arg(Qt.locale(I18n.formatLocale).toString(new Date(root.quota.reset*1000),"MM/dd HH:mm")) : strings.t("wait")
        onPressed: reader.running = true
    }
}
