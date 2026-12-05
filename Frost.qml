import QtQuick
import Quickshell
import Quickshell.Wayland

// Same rounded compositor blur region as the Daily Hub notification drawer.
Item {
  id: root
  required property var panelWindow
  required property Item card

  Region {
    id: backgroundRegion
    item: root.card
    radius: root.card.radius
  }

  Binding {
    target: root.panelWindow.BackgroundEffect
    property: "blurRegion"
    value: backgroundRegion
  }
}
