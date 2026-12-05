import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import qs.Commons
import qs.Commons as Commons
import "components" as Components

Rectangle {
  id: card
  required property var printer
  required property bool frosted
  required property int printerIndex
  required property bool cameraOpen
  signal cameraRequested()
  readonly property color ink: Commons.Color.popups.text
  readonly property color dimInk: Qt.alpha(ink, 0.83)
  readonly property bool live: printer.connection === "online" && !printer.stale
  readonly property bool job: ["Printing", "Preparing", "Paused", "Slicing"].includes(printer.state)
  readonly property bool showProgress: live && (job || printer.state === "Finished") && Number.isFinite(printer.progress)
  readonly property bool warning: live && (!!printer.error || printer.hms > 0 || printer.state === "Failed")
  readonly property color accent: Commons.Color.accent
  readonly property color warnInk: Commons.Color.urgent

  function stateText() {
    if (printer.connection === "offline") return "Offline"
    if (printer.stale) return "Status stale"
    if (printer.connection === "waiting") return "Waiting for status"
    if (!live) return "Connecting"
    return printer.state || "Online"
  }

  function etaText() {
    if (!live || !job || !Number.isFinite(printer.minutes)) return "ETA unavailable"
    if (printer.state === "Paused") return "ETA on hold"
    const hours = Math.floor(printer.minutes / 60)
    const mins = printer.minutes % 60
    return "ETA " + (hours ? hours + "h " : "") + mins + "m"
  }

  function warningText() {
    if (!live) return printer.issue || "Waiting for fresh printer data."
    const warnings = []
    if (printer.error) warnings.push("Print error " + printer.error)
    else if (printer.state === "Failed") warnings.push("Print failed")
    if (printer.hms > 0) warnings.push(printer.hms + (printer.hms === 1 ? " HMS warning" : " HMS warnings"))
    if (warnings.length) return warnings.join(" · ")
    if (printer.error === undefined || printer.hms === undefined) return "Warning status pending"
    return "No warnings"
  }

  implicitHeight: content.implicitHeight + Style.space(24)
  radius: Math.min(Style.cornerRadius, Style.space(14))
  color: Qt.alpha(Qt.tint(Commons.Color.popups.background, Qt.alpha(ink, 0.07)), frosted ? 0.8 : 1)
  border.color: Qt.alpha(ink, 0.17)

  ColumnLayout {
    id: content
    anchors.fill: parent
    anchors.margins: Style.space(12)
    spacing: Style.space(9)

    RowLayout {
      Layout.fillWidth: true
      spacing: Style.space(12)

      Image {
        Layout.preferredWidth: Style.space(64)
        Layout.preferredHeight: Style.space(72)
        source: Qt.resolvedUrl(card.printer.model ? "printers/" + card.printer.model + ".png" : "bambu-mark.svg")
        fillMode: Image.PreserveAspectFit
        Accessible.name: card.printer.modelName || "Bambu Lab printer"
      }

      ColumnLayout {
        Layout.fillWidth: true
        spacing: Style.space(8)

        RowLayout {
          Layout.fillWidth: true
          spacing: Style.space(8)
          Text {
            Layout.fillWidth: true
            text: card.printer.name
            textFormat: Text.PlainText
            elide: Text.ElideRight
            color: card.ink
            font.family: Style.font.family
            font.pixelSize: Style.font.body
            font.bold: true
          }
          Text {
            text: card.stateText()
            color: card.warning ? card.warnInk : card.dimInk
            font.family: Style.font.family
            font.pixelSize: Style.font.caption
          }
        }

        RowLayout {
          Layout.fillWidth: true
          Text {
            Layout.fillWidth: true
            text: card.showProgress ? card.printer.progress + "%" : "Progress —"
            color: card.ink
            font.family: Style.font.family
            font.pixelSize: Style.font.body
            font.bold: card.showProgress
          }
          Text {
            text: card.etaText()
            color: card.dimInk
            font.family: Style.font.family
            font.pixelSize: Style.font.caption
          }
        }

        Rectangle {
          visible: card.showProgress
          Layout.fillWidth: true
          implicitHeight: Style.space(5)
          radius: height / 2
          color: Qt.alpha(card.ink, 0.16)
          Rectangle {
            width: parent.width * (card.showProgress ? card.printer.progress / 100 : 0)
            height: parent.height
            radius: height / 2
            color: card.warning ? card.warnInk : card.accent
          }
        }

        Text {
          Layout.fillWidth: true
          text: card.warningText()
          textFormat: Text.PlainText
          wrapMode: Text.Wrap
          color: card.warning ? card.warnInk : card.dimInk
          font.family: Style.font.family
          font.pixelSize: Style.font.caption
        }
      }
    }

    Repeater {
      model: card.live ? card.printer.ams || [] : []
      delegate: Components.AmsUnit {
        required property var modelData
        Layout.fillWidth: true
        unit: modelData
      }
    }

    Controls.Button {
      id: cameraButton
      visible: card.printer.cameraAvailable === true
      Layout.fillWidth: true
      implicitHeight: Style.space(40)
      leftPadding: Style.space(12)
      rightPadding: Style.space(12)
      text: card.cameraOpen ? "Close camera" : "Live camera"
      hoverEnabled: true
      Accessible.name: text + " · " + card.printer.name
      onClicked: card.cameraRequested()

      background: Rectangle {
        radius: Style.space(8)
        color: Qt.alpha(card.cameraOpen ? card.accent : card.ink,
          cameraButton.down ? 0.18 : cameraButton.hovered || card.cameraOpen ? 0.11 : 0.05)
        border.color: cameraButton.visualFocus || card.cameraOpen
          ? card.accent : Qt.alpha(card.ink, 0.17)
      }

      contentItem: RowLayout {
        spacing: Style.space(9)

        Item {
          Layout.preferredWidth: Style.space(19)
          Layout.preferredHeight: Style.space(16)

          Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: Style.space(12)
            height: Style.space(10)
            radius: Style.space(2)
            color: "transparent"
            border.color: card.ink
          }

          Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            x: Style.space(13)
            width: Style.space(5)
            height: width
            rotation: 45
            color: card.ink
          }
        }

        Text {
          Layout.fillWidth: true
          text: cameraButton.text
          color: card.ink
          font.family: Style.font.family
          font.pixelSize: Style.font.caption
          font.bold: true
        }

        Rectangle {
          Layout.preferredWidth: Style.space(6)
          Layout.preferredHeight: Style.space(6)
          rotation: card.cameraOpen ? 225 : 45
          color: "transparent"
          Rectangle {
            anchors.bottom: parent.bottom
            width: parent.width
            height: 1
            color: card.dimInk
          }
          Rectangle {
            anchors.right: parent.right
            width: 1
            height: parent.height
            color: card.dimInk
          }
        }
      }
    }

    Loader {
      Layout.fillWidth: true
      Layout.preferredHeight: active ? width * 9 / 16 : 0
      visible: active
      active: card.cameraOpen
      sourceComponent: Components.ChamberView { printerIndex: card.printerIndex }
    }
  }
}
