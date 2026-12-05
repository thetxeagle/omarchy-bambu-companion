import QtQuick
import QtQuick.Layouts
import qs.Commons
import qs.Commons as Commons

ColumnLayout {
  id: unitView

  required property var unit

  readonly property bool showRemaining: unit.trays.some(tray => tray.remaining !== null)
  readonly property color ink: Commons.Color.popups.text
  spacing: Style.space(6)

  Text {
    Layout.fillWidth: true
    text: {
      const unit = unitView.unit
      const parts = [unit.name]
      if (unit.humidity !== null) parts.push(unit.humidity + "% RH")
      if (unit.temperature !== null) parts.push(unit.temperature + " °C")
      if (unit.dryMinutes > 0) parts.push("Drying " + unit.dryMinutes + "m")
      return parts.join(" · ")
    }
    color: Commons.Color.popups.text
    font.family: Style.font.family
    font.pixelSize: Style.font.caption
    wrapMode: Text.Wrap
    textFormat: Text.PlainText
  }

  Rectangle {
    id: tray
    Layout.fillWidth: true
    implicitHeight: bays.implicitHeight + Style.space(12)
    radius: Style.space(9)
    color: Qt.alpha(Commons.Color.popups.background, 0.45)
    border.color: Qt.alpha(unitView.ink, 0.14)

    GridLayout {
      id: bays
      anchors.fill: parent
      anchors.margins: Style.space(6)
      columns: Math.min(unitView.unit.trays.length || 1, Math.max(1, Math.floor(width / Style.space(66))))
      columnSpacing: Style.space(4)
      rowSpacing: Style.space(4)
      uniformCellWidths: true

      Repeater {
        model: unitView.unit.trays
        delegate: Rectangle {
          id: bay
          required property var modelData
          readonly property string material: modelData.occupied ? modelData.material || "Unknown" : "Empty"
          readonly property color filament: modelData.color || Qt.alpha(unitView.ink, 0.36)

          Layout.fillWidth: unitView.unit.trays.length > 1
          Layout.preferredWidth: Style.space(68)
          Layout.fillHeight: true
          implicitHeight: labels.implicitHeight + Style.space(12)
          radius: Style.space(7)
          border.color: modelData.active ? Commons.Color.accent : Qt.alpha(unitView.ink, 0.08)
          color: Qt.alpha(unitView.ink, modelData.active ? 0.12 : 0.045)
          Accessible.role: Accessible.StaticText
          Accessible.name: "Slot " + modelData.slot + ", " + material
            + (modelData.remaining !== null ? ", " + modelData.remaining + "% remaining" : "")
            + (modelData.active ? ", active" : "")

          Column {
            id: labels
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: Style.space(4)
            anchors.rightMargin: Style.space(4)
            anchors.verticalCenter: parent.verticalCenter
            spacing: Style.space(3)

            Item {
              anchors.horizontalCenter: parent.horizontalCenter
              width: Style.space(38)
              height: Style.space(30)

              Rectangle {
                anchors.centerIn: parent
                width: Style.space(27)
                height: width
                radius: width / 2
                visible: !bay.modelData.occupied
                color: "transparent"
                border.color: Qt.alpha(unitView.ink, 0.17)
              }

              Repeater {
                model: bay.modelData.occupied ? 2 : 0
                delegate: Rectangle {
                  required property int index
                  anchors.verticalCenter: parent.verticalCenter
                  x: Style.space(index === 0 ? 10 : 3)
                  width: Style.space(28)
                  height: width
                  radius: width / 2
                  color: index === 0 ? Qt.darker(bay.filament, 1.35) : bay.filament
                  border.color: Qt.alpha(unitView.ink, 0.42)

                  Rectangle {
                    anchors.centerIn: parent
                    width: Style.space(9)
                    height: width
                    radius: width / 2
                    color: Commons.Color.popups.background
                    border.color: Qt.alpha(unitView.ink, 0.35)
                    visible: parent.index === 1
                  }
                }
              }
            }

            Text {
              width: parent.width
              horizontalAlignment: Text.AlignHCenter
              text: bay.material
              textFormat: Text.PlainText
              elide: Text.ElideRight
              color: Qt.alpha(unitView.ink, bay.modelData.occupied ? 1 : 0.72)
              font.family: Style.font.family
              font.pixelSize: Style.font.caption
              font.bold: bay.modelData.occupied
            }

            Text {
              width: parent.width
              horizontalAlignment: Text.AlignHCenter
              text: "Slot " + bay.modelData.slot
              color: bay.modelData.active ? Commons.Color.accent : Qt.alpha(unitView.ink, 0.78)
              font.family: Style.font.family
              font.pixelSize: Style.font.caption
            }

            Text {
              width: parent.width
              visible: unitView.showRemaining
              horizontalAlignment: Text.AlignHCenter
              text: bay.modelData.remaining !== null ? bay.modelData.remaining + "%" : " "
              color: Qt.alpha(unitView.ink, 0.78)
              font.family: Style.font.family
              font.pixelSize: Style.font.caption
            }
          }
        }
      }
    }
  }
}
