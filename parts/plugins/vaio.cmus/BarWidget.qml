import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui

BarWidget {
  id: root
  moduleName: "vaio.cmus"
  readonly property bool available: ["playing", "paused", "stopped"].includes(status)
  visible: available
  implicitWidth: available ? controls.implicitWidth + spaceButton.width : 0
  implicitHeight: available ? controls.implicitHeight : 0
  onAvailableChanged: if (!available) close()
  Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

  property string track: ""
  Process {
    id: query
    command: [Quickshell.env("HOME") + "/.config/omarchy/plugins/vaio.cmus/title"]
    running: true
    stdout: StdioCollector {
      onStreamFinished: {
        const result = text.trim()
        root.status = result.split(" ")[0]
        if (!syncSpace.running) {
          syncSpace.command = [root.helper, root.status || "offline"]
          syncSpace.running = true
        }
        root.track = result.slice(root.status.length).trim()
      }
    }
  }
  Timer {
    interval: 3000
    running: true
    repeat: true
    onTriggered: if (!query.running) query.running = true
  }

  readonly property string helper: Quickshell.env("HOME") + "/.config/omarchy/plugins/vaio.cmus/workspace"
  Process { id: syncSpace }
  Process { id: focusSpace; command: [root.helper, "focus"] }
  WidgetButton {
    id: spaceButton
    bar: root.bar
    visible: root.status === "playing"
    width: visible ? implicitWidth : 0
    height: parent.height
    text: "cmus"
    onPressed: function(button) {
      if (button === Qt.LeftButton && !focusSpace.running) focusSpace.running = true
      if (button === Qt.RightButton) root.menuOpen = !root.menuOpen
    }
  }
  property string status: ""
  property bool menuOpen: false
  function close() { menuOpen = false }

  WidgetButton {
    id: controls
    bar: root.bar
    anchors.left: spaceButton.right
    height: parent.height
    hasVisualContent: root.available
    interactive: root.available
    fixedWidth: viewport.width + Style.space(8)
    fixedHeight: root.barSize
    tooltipText: root.menuOpen ? "" : "cmus · " + strings.t("hint")
    onPressed: function(button) {
      if (button === Qt.RightButton) {
        root.bar.hideTooltip(controls)
        root.menuOpen = !root.menuOpen
      }
    }
    Item {
      id: viewport
      anchors.horizontalCenter: parent.horizontalCenter
      width: Math.min(label.implicitWidth, Style.space(145))
      height: label.implicitHeight
      anchors.verticalCenter: parent.verticalCenter
      clip: true
      readonly property real overflow: Math.max(0, label.implicitWidth - width)
      Text {
        id: label
        text: root.available ? (root.track || "cmus") : ""
        textFormat: Text.PlainText
        font.family: root.bar ? root.bar.fontFamily : Style.font.family
        font.pixelSize: Style.font.body
        color: (root.bar && root.bar.barForeground) || Commons.Color.foreground
        onTextChanged: Qt.callLater(viewport.resetScroll)
      }
      function resetScroll() {
        scroll.stop()
        label.x = 0
        if (overflow > 0) scroll.start()
      }
      onOverflowChanged: Qt.callLater(viewport.resetScroll)
      SequentialAnimation {
        id: scroll
        loops: Animation.Infinite
        PauseAnimation { duration: 1800 }
        NumberAnimation {
          target: label
          property: "x"
          from: 0
          to: -viewport.overflow
          duration: Math.max(800, viewport.overflow * 32)
        }
        PauseAnimation { duration: 1600 }
        PropertyAction { target: label; property: "x"; value: 0 }
      }
    }
  }

  PopupCard {
    id: menu
    anchorItem: controls
    bar: root.bar
    owner: root
    open: root.menuOpen
    padding: Style.space(5)
    contentWidth: menu.fittedContentWidth(Style.space(155))
    contentHeight: menu.fittedContentHeight(rows.implicitHeight)
    Column {
      id: rows
      width: parent.width
      Repeater {
        model: ["forward", "back", root.status === "playing" ? "pause" :
               root.status === "paused" ? "resume" : "play"]
        PopupMenuRow {
          required property string modelData
          text: strings.t(modelData)
          onTriggered: {
            root.close()
            root.bar.run("$HOME/.config/omarchy/plugins/vaio.cmus/control " + modelData)
            refresh.restart()
          }
        }
      }
    }
  }
  Timer {
    id: refresh
    interval: 500
    onTriggered: if (!query.running) query.running = true
  }
}
