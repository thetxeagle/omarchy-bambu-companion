# Changelog

## [1.2.1] - 2026-12-05

### Security

- Require the camera stream to present the same certificate verified for the configured printer before sending its LAN access code.

### Documentation

- Add guidance for reporting unsupported camera feeds and sharing useful diagnostics.

### Changed

- Clarify that live chamber viewing depends on the printer model.
- Offer an on-demand local camera attempt on every printer card and report when no compatible feed is detected.

## [1.2.0] - 2026-12-05

### Added

- Detect printer models through local MQTT and display the matching Bambu Studio thumbnail.
- Add a per-printer model override and a fallback for unrecognized models.

### Changed

- Show the camera control on H2S cards, the model with verified playback.

## [1.1.0] - 2026-12-05

### Added

- Live H2S chamber camera with a per-printer Camera button.
- AMS and AMS HT slot colors, materials, active spool, and available environmental readings.

- Bambu Lab mark in the bar and a transparent H2S product render beside each printer's status.

### Changed

- Rename the widget to Bambu Companion and document its read-only use alongside Bambu Cloud.
- Use the official Bambu Studio H2S thumbnail and add sample-data screenshots.

- Give AMS slots colored spool icons with material and slot labels, and make the camera control a full-width row.

- Printer cards use 80% background tint over compositor blur. Text and images remain fully opaque.

### Fixed

- Show live printer cards on bars whose plugin interface does not expose shell services.

## [1.0.0] - 2026-12-05

### Added

- Clickable Omarchy bar summary and per-printer progress, ETA, and warning cards.
- Local TLS MQTT monitoring with reconnects and explicit offline or stale status.
- Daily Hub-style frosted glass with a solid fallback and a per-widget toggle.
- Interactive setup with hidden access-code entry and private local configuration.
