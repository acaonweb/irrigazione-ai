# Changelog

What changed in each version of Irrigazione AI. The notes of each GitHub release, which the Home Assistant Marketplace shows when an update is available, are taken from here automatically.

## [Unreleased]

## [0.23.0] - 2026-12-14

### Added
- **AI model dropdown**: after the API key (or the Ollama address), the wizard fetches the models available to you, for free, and shows them in a list: only text models, the recommended one first, then the newest; for Ollama, the models you've downloaded. You can still type a name that isn't in the list, and if the list can't be fetched the field is a text box as before. The AI service step is now two screens: access first, then model and behavior. A wrong key is caught already when fetching the list.

## [0.22.0] - 2026-12-11

### Added
- Card: in each zone's schedule, **today** is marked with a dot under its name and in bold, so you can see at a glance whether it waters today and how far the next active day is. It follows Home Assistant's time zone and moves by itself at midnight.

### Documentation
- New [wiki](https://github.com/acaonweb/irrigazione-ai/wiki), in English and Italian: the complete reference, generated from the READMEs and the wizard texts and published automatically on every change.

## [0.21.1] - 2026-12-07

### Fixed
- Live Activity: each cycle (or valve opened by hand) now uses its own tag. iOS can turn updates sent with the tag of an activity that already ended into new activities, so with one fixed tag a cycle could show duplicate Live Activities. A summary still on screen is removed as soon as a new activity starts.

## [0.21.0] - 2026-12-05

### Added
- *Other notifications* also accepts **notify entities** (Telegram bot, ntfy, email/SMTP, Discord, phones…), sent with `notify.send_message`, besides classic notify actions such as `notify.pushover`.

### Documentation
- README: the most popular notification services, what to enter for each one and links to the official Home Assistant guides to add them.

## [0.20.0] - 2026-12-01

### Added
- **Second start (optional)**, in a collapsed section of the *Scheduling* step: a second cycle on the same day at sunrise, at sunset or at a fixed time, for the zones due that day. Optional *only when it's hot* threshold: it runs only if the highest temperature expected in the next 12 hours reaches it (without temperature data it always runs). *Next watering* shows the nearer of the two.
- **Several passes (cycle & soak)**, per zone, in a collapsed section of the zone form: the dose is split into up to 6 passes with a pause in between (15 minutes by default), so the water soaks in instead of running off. In sequence the passes alternate between zones and one zone's pause is used to water the others. Works with water by liters (each pass delivers its share), the pump, self-learning (after the last pass), the card (*pause · pass 1/3*, expected end including the pauses) and the Live Activity.
- The AI receives, for each zone, the water already given in the last 24 hours and the hours since the last watering, so a second cycle on the same day isn't a full dose again.

## [0.19.0] - 2026-12-01

### Added
- **Pump or main valve** (optional section of the *Scheduling* step, collapsed): it turns on a few seconds after a zone opens and off a few seconds before the last zone closes, so a pump never pushes against closed valves. It follows every opening (cycles, card, valves opened by hand), stays on across zones in sequence (the next zone opens just before the previous one closes) and is turned off first on stop, errors and, with *Close valves on startup*, after a restart. Without a pump nothing changes.

### Documentation
- README: how to add the *Water total* sensors to the Energy dashboard; turning off the *Rain* button as a way to water despite the rain; link to the website irrigazioneai.acaonweb.it.

## [0.18.0] - 2026-11-29

### Added
- **Water by liters** (*Water by liters* option per zone, needs a flow sensor): the valve closes when the liters decided by the AI (used as they are) or by the formula (minutes × calibrated flow rate) have flowed. The maximum duration stays as a safety limit; if the sensor stops answering or sees no water, the zone finishes by time. The manual timer and a given duration stay time-based.
- Cards and Live Activity show the liters dose, the progress while watering and the estimated end time.

## [0.17.0] - 2026-11-29

### Added
- **Optional flow sensor per zone**: a flow rate sensor (L/min, L/h, m³/h, gal/min…) or a water meter (L, m³, gal, ft³…), recognized from its unit and converted to liters. With it the liters are measured instead of estimated; without it, or when it doesn't answer, they are counted as before (minutes × flow rate).
- The zone's flow rate calibrates itself from the measurements and is used for the AI liters, the formula and the estimates.
- Water alerts with a notification and a new *Water problem* binary sensor: leak with the valve closed, little or no water with the valve open, and much more water than usual, which closes the valve right away.
- Cards: a zone with a water problem turns red and shows what's wrong.

### Documentation
- The integration is in the official Marketplace catalog: install it by searching for "Irrigazione AI", no custom repository needed.
- New guide section on watering anyway despite a weather block (`force: true`, a single zone from the card, changing the thresholds).
- New guide sections on the manual timer buttons (15, 30, 60) and on the flow sensor.
- Buy me a coffee link also at the top of the page.

## [0.16.3] - 2026-11-27

### Security
- Cards: every value written into the dashboard (zone and sensor names, card titles, AI reasons and errors, calendar events, entity IDs) is now escaped, so text coming from the AI or a provider can never turn into markup. Requested in the review for the official Marketplace catalog.

## [0.16.2] - 2026-11-26

### Changed
- Cards: "today", "tomorrow" and "yesterday" instead of the weekday, for example "next today 16:47".

## [0.16.1] - 2026-11-26

### Changed
- Charts, moisture and log cards appear immediately, load their data in parallel and keep the last data in memory, so switching views no longer shows empty cards.

## [0.16.0] - 2026-11-25

### Added
- **Self-learning per zone**: after each watering the zone watches how far its soil moisture rises over 3 hours and corrects its next dose (factor between ×0.5 and ×2, up to 15% per cycle). Off by default, turned on zone by zone in the zone form or from the card. New *Learned factor* sensor and `irrigazione_ai.reset_learning` action.
- **Weather blocks**: a cycle is skipped when rain is expected within the next hours (2 by default), on frost (below 3 °C now or in the next 3 hours) or strong wind (above 30 km/h). Each check is skipped when its data is missing. Optional wind sensor.
- `force: true` on `irrigazione_ai.start` ignores all weather blocks.

### Changed
- After updating, the rain expected, frost and wind checks start with their default thresholds: change or turn them off in the options.

## [0.15.0] - 2026-11-25

### Changed
- The charts card no longer contains the log: the log is only in `irrigazione-ai-log-card`. The `show_log` option is gone.

## [0.14.1] - 2026-11-25

### Documentation
- The README is now in English, with the Italian version in `README.it.md`.

## [0.14.0] - 2026-11-25

### Added
- New `irrigazione-ai-log-card` with the compact irrigation log: one row per event, tap to expand, "Show all".

### Fixed
- A Zigbee valve bouncing open right after a stop is no longer logged as a manual opening; it is closed again.
- Interrupted cycles show the real minutes instead of the planned ones.

## [0.13.0] - 2026-11-24

### Added
- Time format (24 hours or AM/PM) and date format (day/month, month/day, year-month-day) for cards and the Live Activity.

## [0.12.0] - 2026-11-24

### Added
- Your own rain sensor (binary, numeric or text) instead of the weather entity, for the rain block, the AI and the formula (`raining` variable).

## [0.11.1] - 2026-11-24

### Added
- New `irrigazione-ai-moisture-card`: soil moisture chart for sensors of your choice, also outside the zones.

## [0.11.0] - 2026-11-24

### Added
- Dry soil alarm per zone: a notification when moisture stays below the threshold (25% by default) for 5 minutes, and a *Dry soil* binary sensor.

## [0.10.3] - 2026-11-24

### Changed
- Notifications, Live Activities and calendar events follow the Home Assistant system language (English and Italian).

## [0.10.2] - 2026-11-24

### Fixed
- Setup failing on Home Assistant 2026.11 while migrating the old frequency to per-zone days.

## [0.10.1] - 2026-11-24

### Added
- *Plants* field per zone, used by the AI to dose water and available in the formula as `plants`.

## [0.10.0] - 2026-11-24

### Added
- Per-zone schedule: off, every other day, chosen weekdays or every day, also from the card. Replaces the old system-wide frequency, which is migrated automatically.

## [0.9.5] - 2026-11-24

### Changed
- Options and zones saved during a cycle are applied when the cycle ends, so watering is never interrupted.

## [0.9.4] - 2026-11-23

### Changed
- Cards: with an odd number of zones the last one takes the full width.

## [0.9.3] - 2026-11-23

### Changed
- AI setup: the provider's error is shown in the wizard and the API key is trimmed of spaces.

## [0.9.2] - 2026-11-23

### Changed
- Cards: every zone shows the same information (moisture or "no sensor", planned duration).

## [0.9.1] - 2026-11-23

### Added
- AI setup: links to the API key pages of each provider.

## [0.9.0] - 2026-11-23

### Added
- Start time based on sunset, sunrise (with an offset) or a fixed time.

## [0.8.0] and earlier - 2026-11-22

### Added
- Setup wizard with multiple zones, scheduling, rain block, parallel or sequential zones and safety close.
- Custom Jinja formula with a per-zone preview.
- AI analysis with Home Assistant AI Task, OpenAI, Anthropic, Gemini or Ollama: liters per zone, editable prompt, three behaviors when the AI doesn't answer.
- Irrigation log calendar and water sensors per zone (today, this month, total), usable in the Energy dashboard.
- Live Activities on iPhone and Live Updates on Android 16+.
- Control and charts cards in the style of the dashboard, logo and icon.
