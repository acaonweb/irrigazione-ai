"""Seconda partenza facoltativa: un altro ciclo nello stesso giorno."""

from __future__ import annotations

from datetime import datetime, time, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import SUN_EVENT_SUNRISE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.sun import get_astral_event_date
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.irrigazione_ai.const import (
    CONF_START2_MIN_TEMP,
    CONF_START2_MODE,
    CONF_START2_OFFSET,
    CONF_START2_TIME,
)

from .conftest import VALVE_1, WEATHER, install_fake_valves, make_entry


async def _setup(hass: HomeAssistant, calls: list, **options):
    await hass.config.async_set_time_zone("Europe/Rome")
    hass.config.latitude, hass.config.longitude = 41.9, 12.5
    entry = make_entry(**options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    install_fake_valves(hass, calls)
    for zone in ("select.secondo_piano_schedule", "select.sottotetto_schedule"):
        await hass.services.async_call(
            "select", "select_option", {"entity_id": zone, "option": "daily"},
            blocking=True,
        )
    return entry.runtime_data


def _starts(calls: list) -> int:
    """Quante volte si è aperta la valvola della prima zona."""
    return len([c for c in calls if c.service == "turn_on" and c.data["entity_id"] == VALVE_1])


async def _at(hass: HomeAssistant, freezer: FrozenDateTimeFactory, when: str) -> None:
    freezer.move_to(when)
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_off_by_default(hass: HomeAssistant, valves) -> None:
    """Senza seconda partenza resta solo quella principale."""
    controller = await _setup(hass, valves, start_mode="time", start_time="21:00:00")
    assert controller.start_indexes == [0]
    assert controller.start_on(dt_util.now().date(), 1) is None


async def test_two_fixed_starts(
    hass: HomeAssistant, valves, freezer: FrozenDateTimeFactory
) -> None:
    """07:30 e 21:00: la prossima è la più vicina e partono tutte e due."""
    freezer.move_to("2026-07-10 04:00:00+00:00")  # 06:00 a Roma
    controller = await _setup(
        hass, valves, start_mode="time", start_time="21:00:00",
        **{CONF_START2_MODE: "time", CONF_START2_TIME: "07:30:00"},
    )
    assert controller.start_indexes == [0, 1]
    nxt = dt_util.as_local(controller.next_run())
    assert (nxt.date(), nxt.time()) == (datetime(2026, 7, 10).date(), time(7, 30))

    await _at(hass, freezer, "2026-07-10 05:30:00+00:00")  # 07:30
    assert _starts(valves) == 1
    nxt = dt_util.as_local(controller.next_run())
    assert nxt.time() == time(21, 0)

    await _at(hass, freezer, "2026-07-10 19:00:00+00:00")  # 21:00
    assert _starts(valves) == 2


async def test_sunrise_second_start(hass: HomeAssistant, valves) -> None:
    """Seconda partenza all'alba con scostamento."""
    controller = await _setup(
        hass, valves, **{CONF_START2_MODE: "sunrise", CONF_START2_OFFSET: -15}
    )
    day = dt_util.now().date() + timedelta(days=1)
    sunrise = get_astral_event_date(hass, SUN_EVENT_SUNRISE, day)
    assert controller.start_on(day, 1) == sunrise - timedelta(minutes=15)


async def test_only_when_hot(
    hass: HomeAssistant, valves, freezer: FrozenDateTimeFactory
) -> None:
    """Con la soglia, la seconda partenza si salta se non fa caldo."""
    freezer.move_to("2026-07-10 04:00:00+00:00")
    controller = await _setup(
        hass, valves, start_mode="time", start_time="21:00:00",
        **{CONF_START2_MODE: "time", CONF_START2_TIME: "07:30:00", CONF_START2_MIN_TEMP: 28},
    )
    hass.states.async_set(WEATHER, "sunny", {"temperature": 20, "humidity": 60})
    assert await controller.async_hot_enough() is False
    await _at(hass, freezer, "2026-07-10 05:30:00+00:00")
    assert _starts(valves) == 0

    hass.states.async_set(WEATHER, "sunny", {"temperature": 31, "humidity": 40})
    assert await controller.async_hot_enough() is True
    await _at(hass, freezer, "2026-07-11 05:30:00+00:00")
    assert _starts(valves) == 1

    # La partenza principale non guarda la soglia
    hass.states.async_set(WEATHER, "sunny", {"temperature": 15, "humidity": 60})
    await _at(hass, freezer, "2026-07-11 19:00:00+00:00")
    assert _starts(valves) == 2


async def test_no_temperature_data_runs(hass: HomeAssistant, valves) -> None:
    """Senza dati di temperatura la seconda partenza si fa (come i blocchi meteo)."""
    controller = await _setup(
        hass, valves, **{CONF_START2_MODE: "sunrise", CONF_START2_MIN_TEMP: 28}
    )
    hass.states.async_set(WEATHER, "sunny", {})
    assert await controller.async_hot_enough() is True


def test_wizard_section_is_flattened() -> None:
    """La sezione si salva come opzioni normali, con i valori ripuliti."""
    from custom_components.irrigazione_ai.config_flow import (
        START2_SECTION,
        _clean_schedule,
    )

    data = _clean_schedule(
        {
            "safety_minutes": 60,
            START2_SECTION: {
                CONF_START2_MODE: "time",
                CONF_START2_TIME: "06:45",
                CONF_START2_OFFSET: 0,
                CONF_START2_MIN_TEMP: "",
            },
        }
    )
    assert data[CONF_START2_MODE] == "time"
    assert data[CONF_START2_TIME] == "06:45:00"
    assert data[CONF_START2_MIN_TEMP] is None
    assert START2_SECTION not in data
    assert _clean_schedule({"safety_minutes": 60})[CONF_START2_MODE] == "off"


async def test_ai_knows_recent_watering(hass: HomeAssistant, valves) -> None:
    """L'AI riceve l'acqua già data a ogni zona nelle ultime 24 ore."""
    controller = await _setup(hass, valves)
    zone_id = next(iter(controller.zones))
    assert controller._recent_watering(zone_id) == {
        "watered_last_24h_liters": 0.0,
        "hours_since_last_watering": None,
    }
    from custom_components.irrigazione_ai.history import KIND_CYCLE, HistoryEvent

    end = dt_util.utcnow() - timedelta(hours=3)
    controller.history.events.append(
        HistoryEvent(
            uid="x", kind=KIND_CYCLE, start=(end - timedelta(minutes=20)).isoformat(),
            end=end.isoformat(), summary="", zones={zone_id: {"minutes": 20, "liters": 12.5}},
        )
    )
    assert controller._recent_watering(zone_id) == {
        "watered_last_24h_liters": 12.5,
        "hours_since_last_watering": 3.0,
    }
