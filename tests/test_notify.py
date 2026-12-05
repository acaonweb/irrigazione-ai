"""Notifiche: azioni classiche (notify.xxx) ed entità di notifica (send_message)."""

from __future__ import annotations

from homeassistant.core import HomeAssistant, ServiceCall

from .conftest import make_entry


async def test_actions_and_entities(hass: HomeAssistant) -> None:
    """Un'azione si chiama per nome, un'entità con notify.send_message."""
    got: list[ServiceCall] = []

    async def _record(call: ServiceCall) -> None:
        got.append(call)

    hass.services.async_register("notify", "pushover", _record)
    hass.services.async_register("notify", "send_message", _record)
    hass.states.async_set("notify.telegram_bot_chat", "unknown")
    entry = make_entry(notify_services=["notify.pushover", "notify.telegram_bot_chat"])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    await entry.runtime_data._notify("Ciao")
    await hass.async_block_till_done()
    by_service = {c.service: c.data for c in got}
    assert by_service["pushover"]["message"] == "Ciao"
    assert by_service["send_message"]["entity_id"] == "notify.telegram_bot_chat"
    assert by_service["send_message"]["message"] == "Ciao"
    assert "title" in by_service["send_message"]
