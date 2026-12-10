## Updating

When a new version comes out, Home Assistant shows it among the updates (*Settings → Updates*) and in the Marketplace, usually a few hours after the release on GitHub. Each release has its notes, taken from the [changelog](https://github.com/acaonweb/irrigazione-ai/blob/main/CHANGELOG.md).

1. Leave **Create backup** ticked: it's your safety net.
2. Install the update and restart Home Assistant.
3. If the cards look old, reload the page in the browser or close and reopen the app.

Your settings, zones, log and learned factors stay as they are.

## Going back to an earlier version

1. Open **Irrigazione AI** in the Marketplace.
2. Three-dot menu → **Redownload**, pick the version (for example `v0.20.0`) and confirm.
3. Restart Home Assistant.

Settings made with a newer version (for example the pump) are simply ignored by an older one and come back when you update again. If something really went wrong, restore the backup made before the update. Every version stays available on GitHub, under [Releases](https://github.com/acaonweb/irrigazione-ai/releases).

## Removing the integration

*Settings → Devices & services → Irrigazione AI → three-dot menu → Delete*, then remove it from the Marketplace. Valves, sensors and your other automations are not touched; remove the cards from your dashboards by hand. If you were using it instead of older automations, turn those back on.
