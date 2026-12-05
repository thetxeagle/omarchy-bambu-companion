import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui
import "runtime" as Runtime

Panel {
  id: root
  moduleName: "thetxeagle.bambu-monitor"
  ipcTarget: "bambu-monitor"

  readonly property var monitor: Runtime.MonitorRuntime
  Component.onCompleted: Runtime.MonitorRuntime.start()
  readonly property var printers: monitor ? monitor.printers : []
  readonly property var livePrinters: printers.filter(p => p.connection === "online" && !p.stale)
  readonly property var activePrinters: livePrinters.filter(p => ["Printing", "Paused", "Preparing", "Slicing"].includes(p.state))
  readonly property int warnings: livePrinters.filter(p => p.error || p.hms > 0 || p.state === "Failed").length
  readonly property int unavailable: printers.length - livePrinters.length
  readonly property string summary: warnings ? warnings + (warnings === 1 ? " warning" : " warnings")
    : unavailable ? unavailable + " unavailable"
    : activePrinters.length === 1 && Number.isFinite(activePrinters[0].progress) ? activePrinters[0].progress + "%"
    : activePrinters.length ? activePrinters.length + " active" : printers.length ? "Idle" : ""
  readonly property bool wantsFrost: setting("frostedGlass", true) !== false
  property bool compositorBlur: false
  property bool blurFailed: false

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight
  property int cameraIndex: -1

  onOpenedChanged: {
    if (opened && wantsFrost) blurCheck.running = true
    if (!opened) cameraIndex = -1
  }

  Process {
    id: blurCheck
    command: ["hyprctl", "-j", "getoption", "decoration:blur:enabled"]
    stdout: StdioCollector {
      onStreamFinished: {
        try { root.compositorBlur = JSON.parse(text).bool === true }
        catch (error) { root.compositorBlur = false }
      }
    }
  }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    labelVisible: false
    hasVisualContent: true
    fixedWidth: vertical ? -1 : markRow.implicitWidth + Style.space(16)
    fixedHeight: vertical ? Style.bar.iconSlot : -1
    active: root.warnings > 0 || root.unavailable > 0
    tooltipText: "Bambu Companion" + (root.summary ? " · " + root.summary : "")
    onPressed: function(mouseButton) { if (mouseButton === Qt.LeftButton) root.toggle() }

    Row {
      id: markRow
      anchors.centerIn: parent
      spacing: Style.space(6)

      Image {
        anchors.verticalCenter: parent.verticalCenter
        width: Style.space(15)
        height: width
        source: Qt.resolvedUrl("bambu-mark.svg")
        fillMode: Image.PreserveAspectFit
        Accessible.ignored: true
      }
      Text {
        anchors.verticalCenter: parent.verticalCenter
        visible: !button.vertical && text !== ""
        text: root.summary
        color: button.active ? button.activeColor : button.foreground
        font.family: button.fontFamily
        font.pixelSize: button.fontSize
      }
    }
  }

  KeyboardPanel {
    id: popup
    anchorItem: button
    owner: root
    bar: root.bar
    open: root.opened
    focusTarget: keys
    contentWidth: fittedContentWidth(Style.space(370))
    contentHeight: fittedContentHeight(body.implicitHeight, Style.space(590))

    PanelKeyCatcher {
      id: keys
      anchors.fill: parent
      onCloseRequested: root.close()
      onTabRequested: direction => root.switchPanel(direction)
      readonly property var popupCard: parent ? parent.parent : null
      readonly property bool frosted: frost.status === Loader.Ready

      Loader {
        id: frost
        active: popup.open && root.wantsFrost && root.compositorBlur && !root.blurFailed && keys.popupCard !== null
        Component.onCompleted: setSource("Frost.qml", { panelWindow: popup, card: keys.popupCard })
        onStatusChanged: if (status === Loader.Error) root.blurFailed = true
      }
      Binding {
        target: keys.popupCard
        property: "color"
        value: Qt.alpha(Commons.Color.popups.background, 0.5)
        when: keys.popupCard !== null && keys.frosted
      }

      Flickable {
        id: scroll
        anchors.fill: parent
        contentWidth: width
        contentHeight: body.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        interactive: contentHeight > height

        Column {
          id: body
          width: scroll.width
          spacing: Style.space(10)

          Text {
            width: parent.width
            text: "Bambu Companion"
            color: Commons.Color.popups.text
            font.family: Style.font.family
            font.pixelSize: Style.font.title
            font.bold: true
          }
          Text {
            width: parent.width
            visible: root.printers.length === 0
            text: root.monitor ? root.monitor.issue : "Starting printer monitor…"
            color: Commons.Color.popups.text
            font.family: Style.font.family
            font.pixelSize: Style.font.body
            wrapMode: Text.Wrap
          }
          Repeater {
            model: root.printers.length
            delegate: PrinterCard {
              required property int index
              width: body.width
              height: implicitHeight
              printer: root.printers[index] || ({})
              frosted: keys.frosted
              printerIndex: index
              cameraOpen: popup.open && root.cameraIndex === index
              onCameraRequested: root.cameraIndex = cameraOpen ? -1 : index
            }
          }
        }
      }
    }
  }
}
