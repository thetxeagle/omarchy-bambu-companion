# Bambu Companion

Read-only monitoring for cloud-connected Bambu Lab printers from the Omarchy bar. See print progress, ETA, warnings, and AMS spools for multiple printers in one panel. Open a live chamber view on supported models.

![Bambu Companion showing two printers and their AMS trays with sample readings](preview.png)

## Install

Requires Omarchy 4.6, Python 3, and local network access to your printers. Tested with two Bambu Lab H2S printers with Bambu Cloud enabled and **LAN Only** off.

1. Install the widget.

   ```sh
   omarchy plugin add https://github.com/thetxeagle/omarchy-bambu-companion --enable
   ```

2. Get each printer's IP address, serial number, and LAN access code from the printer or Bambu Studio. Leave **LAN Only** off.

3. Enter the printer details in your local terminal. Access codes are entered without echo.

   ```sh
   python3 "${XDG_CONFIG_HOME:-$HOME/.config}/omarchy/plugins/thetxeagle.bambu-monitor/monitor.py" setup
   ```

4. Click the Bambu icon in the bar. If it is missing, add the widget to the right section.

   ```sh
   omarchy bar put thetxeagle.bambu-monitor --section right
   ```

## Printer model

Bambu Companion requests the printer's product name over local MQTT and displays its matching Bambu Studio thumbnail. If the firmware leaves out the model, the widget uses known unambiguous serial prefixes and shows the Bambu mark for an unknown model. Model images are available for the A, P, X, H2, and H3 families. Live telemetry and camera playback were tested on the H2S. The Camera button attempts local RTSPS on any configured printer. P1 and A1 cameras use a different transport.

To override a model, use the printer’s position in the widget (1 for the first printer):

```sh
helper="${XDG_CONFIG_HOME:-$HOME/.config}/omarchy/plugins/thetxeagle.bambu-monitor/monitor.py"
python3 "$helper" models
python3 "$helper" model 1 "P1S"
python3 "$helper" model 1 auto
```

## Monitor your printers

- **Prints** show state, percentage, ETA, and warning codes. The widget subscribes to each printer over local MQTT/TLS on TCP 8883.
- **AMS trays** show the filament color and material for each slot. Active slot, remaining filament, humidity, temperature, and drying time appear when the printer reports them.
- **Live camera** uses local RTSPS on TCP 322. On each H2S, enable **LAN Only Liveview** and leave **LAN Only** off. Open **Live camera** on a printer card. Playback stops when the panel closes. If the stream cannot be opened, the card reports that no compatible local feed was detected.
- **Printer control** stays in Bambu Studio or Bambu Handy. The widget requests status and opens camera streams. It sends no print, motion, heater, or filament commands and uses no Bambu Cloud account credentials.

For optional camera playback, install `python-gobject`, `gst-plugins-base`, `gst-plugins-good`, and `gst-libav` using your system package manager. If you use an IoT network, allow the Omarchy desktop to reach your printers on TCP 8883 and, for cameras, TCP 322.

The widget verifies printer TLS certificates against the configured serial. Printer details live in a user-owned mode-600 file under `${XDG_CONFIG_HOME:-$HOME/.config}/omarchy-bambu-monitor/printers.json`. Camera frames stay in memory. Re-run setup to replace saved details. The widget settings include a toggle for frosted glass.

[View the bar indicator](screenshots/bar.png) · [View the AMS and warning details](screenshots/printer-detail.png)

### Help us support more cameras

If your printer has a camera and the widget cannot open it, feel free to investigate and [open a GitHub issue](https://github.com/thetxeagle/omarchy-bambu-companion/issues/new). Include your printer model, firmware and plugin versions, whether LAN Liveview is enabled, and any error or local playback test results you can share. That gives us a starting point for adding support. Remove access codes, serial numbers, and private addresses from anything you post.

## Remove

```sh
omarchy plugin remove thetxeagle.bambu-monitor
```

To erase the saved printer addresses, serials, and access codes, remove the `printers.json` file at the path above.

## Development and credits

```sh
omarchy plugin validate .
python3 -B -m unittest discover -s tests
```

[MIT license](LICENSE). The Bambu printer CA bundle comes from [ha-bambulab](https://github.com/greghesp/ha-bambulab/blob/main/custom_components/bambu_lab/pybambu/certs/bambu.cert). The bar uses the Bambu Lab mark from [Simple Icons](https://github.com/simple-icons/simple-icons/blob/develop/icons/bambulab.svg). The mark identifies compatible hardware. Bambu Companion is an independent project.

Bambu Lab owns the printer thumbnails from [Bambu Studio](https://github.com/bambulab/BambuStudio/blob/2f1d921d8d76bc0235eca139801a106fca3c3cf6/resources/images/printer_thumbnail_o1s_png.png). The unmodified thumbnails are distributed with [Bambu Studio’s AGPL-3.0 license](LICENSE-BambuStudio.txt). The project code uses MIT.
