import QtQuick
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons

Item {
  id: view

  required property int printerIndex
  property string frame: ""
  property string message: "Connecting to chamber camera…"

  implicitHeight: width * 9 / 16
  Component.onDestruction: camera.running = false

  Process {
    id: camera
    command: ["python3", "-B", Qt.resolvedUrl("../camera.py").toString().replace(/^file:\/\//, ""),
      String(view.printerIndex)]
    running: true
    stdout: SplitParser {
      onRead: function(line) {
        if (line.length > 0) view.frame = "data:image/jpeg;base64," + line
      }
    }
    stderr: SplitParser {}
    onExited: {
      view.frame = ""
      view.message = "No compatible local camera feed detected. If your printer supports RTSPS, check LAN Only Liveview and TCP 322."
    }
  }

  Rectangle {
    anchors.fill: parent
    radius: Style.space(8)
    color: "#101114"
  }

  Image {
    anchors.fill: parent
    source: view.frame
    fillMode: Image.PreserveAspectFit
    cache: false
    Accessible.name: "Live chamber camera"
  }

  Text {
    anchors.centerIn: parent
    width: parent.width - Style.space(16)
    visible: view.frame === ""
    text: view.message
    wrapMode: Text.Wrap
    horizontalAlignment: Text.AlignHCenter
    color: "#edf0f2"
    font.family: Style.font.family
    font.pixelSize: Style.font.caption
  }
}
