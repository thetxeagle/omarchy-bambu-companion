pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Item {
  id: root

  property var printers: []
  property string issue: "Starting printer monitor…"
  readonly property string helper: Qt.resolvedUrl("../monitor.py").toString().replace(/^file:\/\//, "")

  function start() {
    if (!monitor.running && !retry.running) monitor.running = true
  }

  Process {
    id: monitor
    command: ["python3", "-B", root.helper]
    stdout: SplitParser {
      onRead: function(line) {
        try {
          const status = JSON.parse(line)
          root.printers = status.printers
          root.issue = status.issue
        } catch (error) {
          root.printers = []
          root.issue = "Printer monitor returned unreadable status."
        }
      }
    }
    onExited: function(code, status) {
      root.printers = []
      if (code !== 0) root.issue = "Printer monitor unavailable. Check Python 3 and the plugin files."
      else if (!root.issue) root.issue = "Reconnecting to printers…"
      retry.restart()
    }
  }

  Timer {
    id: retry
    interval: 3000
    onTriggered: monitor.running = true
  }
}
