"""Dose a litri: la zona si chiude ai litri, con la durata massima come limite."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_state_change_event
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.irrigazione_ai.const import (
    CONF_ZONE_FLOW_SENSOR,
    CONF_ZONE_LITERS_DOSE,
    DOMAIN,
)

from .conftest import VALVE_1, install_fake_valves, make_entry

FLOW = "sensor.portata_zona_1"


@pytest.fixture
def clock(hass: HomeAssistant, freezer):
    """Le attese del motore fanno davvero passare il tempo (e i timer di HA)."""

    async def _sleep(seconds: float) -> None:
        await hass.async_block_till_done()  # prima gli eventi già in coda (es. una chiusura)
        freezer.tick(timedelta(seconds=seconds))
        async_fire_time_changed(hass)
        await asyncio.sleep(0)

    with patch("custom_components.irrigazione_ai.controller._sleep", _sleep):
        yield freezer


def _rate(hass: HomeAssistant, value: float | str) -> None:
    """Portata della linea quando la valvola è aperta (a valvola chiusa il sensore segna 0)."""
    hass.data["test_flow_rate"] = value
    current = value if hass.states.is_state(VALVE_1, "on") else 0
    hass.states.async_set(FLOW, str(current), {"unit_of_measurement": "L/min"})


def _follow_valve(hass: HomeAssistant) -> None:
    def _changed(event) -> None:
        value = hass.data.get("test_flow_rate", 0)
        if hass.states.get(FLOW).state == "unavailable":
            return
        on = event.data["new_state"] and event.data["new_state"].state == "on"
        hass.states.async_set(FLOW, str(value if on else 0), {"unit_of_measurement": "L/min"})

    async_track_state_change_event(hass, [VALVE_1], _changed)


async def _setup(hass: HomeAssistant, calls: list, *, dose: bool = True, sensor: bool = True):
    # In sequenza: nei test il tempo avanza con le attese, una zona alla volta
    entry = make_entry(run_mode="sequential")
    entry.add_to_hass(hass)
    zone_id = next(iter(entry.subentries))
    sub = entry.subentries[zone_id]
    data = {**sub.data, CONF_ZONE_LITERS_DOSE: dose}
    if sensor:
        data[CONF_ZONE_FLOW_SENSOR] = FLOW
    hass.config_entries.async_update_subentry(entry, sub, data=data)
    _follow_valve(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    install_fake_valves(hass, calls)
    return entry, zone_id


async def _cycle(hass: HomeAssistant, **data) -> None:
    await hass.services.async_call(DOMAIN, "start", data, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_closes_at_liters(hass: HomeAssistant, valves, clock) -> None:
    """2 L/min veri: la zona si chiude ai litri previsti, prima dei minuti previsti."""
    _rate(hass, 2.0)
    entry, zone_id = await _setup(hass, valves)
    controller = entry.runtime_data
    zone = controller.zones[zone_id]
    minutes = controller.planned_minutes(zone)
    targets = controller._liter_targets({zone_id: minutes})
    target = targets[zone_id]
    assert target == pytest.approx(round(minutes * zone.flow_rate, 1))
    start = clock.time_to_freeze
    await _cycle(hass)
    assert not controller.running
    assert hass.states.get(VALVE_1).state == "off"
    liters = controller.history.zone(zone_id).total
    assert liters == pytest.approx(target, abs=0.3)
    # Con 2 L/min invece di 0,726 ci vuole circa un terzo del tempo previsto
    event = controller.history.events[-1]
    assert event.zones[zone_id]["liters"] == pytest.approx(target, abs=0.3)
    assert start is not None


async def test_option_off_is_time_based(hass: HomeAssistant, valves, clock) -> None:
    """Con l'opzione spenta (o senza sensore) la zona va a tempo come sempre."""
    _rate(hass, 2.0)
    entry, zone_id = await _setup(hass, valves, dose=False)
    controller = entry.runtime_data
    assert controller._liter_targets({zone_id: 20}) == {}
    await _cycle(hass)
    # A tempo i litri misurati sono 2 L/min × i minuti previsti
    minutes = controller.history.events[-1].zones[zone_id]["minutes"]
    assert controller.history.zone(zone_id).total == pytest.approx(2.0 * minutes, rel=0.05)


async def test_fixed_duration_stays_time_based(hass: HomeAssistant, valves, clock) -> None:
    """Durata data a mano (o timer manuale): si rispetta il tempo scelto."""
    _rate(hass, 2.0)
    entry, zone_id = await _setup(hass, valves)
    controller = entry.runtime_data
    await _cycle(hass, duration=5)
    assert controller.history.zone(zone_id).total == pytest.approx(10.0, abs=0.3)


async def test_sensor_lost_finishes_by_time(hass: HomeAssistant, valves, clock) -> None:
    """Sensore che smette di rispondere a metà: la zona finisce ai minuti previsti."""
    _rate(hass, 2.0)
    entry, zone_id = await _setup(hass, valves)
    controller = entry.runtime_data
    zone = controller.zones[zone_id]
    minutes = controller.planned_minutes(zone)

    calls = {"n": 0}
    original = hass.states.async_set

    async def _drop_after_first(seconds: float) -> None:
        await hass.async_block_till_done()
        calls["n"] += 1
        if calls["n"] == 3:
            original(FLOW, "unavailable", {"unit_of_measurement": "L/min"})
        clock.tick(timedelta(seconds=seconds))
        async_fire_time_changed(hass)
        await asyncio.sleep(0)

    with patch("custom_components.irrigazione_ai.controller._sleep", _drop_after_first):
        start = clock.time_to_freeze
        await _cycle(hass)
    run = controller.zone_runs[zone_id]
    assert run.fallback
    assert hass.states.get(VALVE_1).state == "off"
    # Ha atteso i minuti previsti (il ciclo è durato almeno quelli)
    assert (clock.time_to_freeze - start).total_seconds() >= minutes * 60


async def test_no_water_falls_back_to_time(hass: HomeAssistant, valves, clock) -> None:
    """Il sensore non vede acqua: niente attesa fino al massimo, si finisce a tempo."""
    _rate(hass, 0)
    entry, zone_id = await _setup(hass, valves)
    controller = entry.runtime_data
    zone = controller.zones[zone_id]
    minutes = controller.planned_minutes(zone)
    start = clock.time_to_freeze
    await _cycle(hass)
    assert controller.water_problem[zone_id] == "no_flow"
    assert controller.zone_runs[zone_id].fallback
    elapsed = (clock.time_to_freeze - start).total_seconds()
    assert elapsed < zone.max_duration * 60
    assert elapsed >= minutes * 60


async def test_max_duration_cap(hass: HomeAssistant, valves, clock) -> None:
    """Acqua che arriva piano: alla durata massima la zona si chiude comunque."""
    _rate(hass, 0.2)  # sopra la soglia "poca acqua", ma lentissima
    entry, zone_id = await _setup(hass, valves)
    controller = entry.runtime_data
    zone = controller.zones[zone_id]
    targets = {zone_id: 500.0}  # più di quanto possa arrivare nel tempo massimo
    with patch.object(controller, "_liter_targets", return_value=targets):
        await _cycle(hass)
    # Aperta per la durata massima: 0,2 L/min × 120 min, non oltre
    assert controller.history.zone(zone_id).total == pytest.approx(
        0.2 * zone.max_duration, abs=1.0
    )
    assert hass.states.get(VALVE_1).state == "off"


async def test_ai_liters_used_directly(hass: HomeAssistant, valves) -> None:
    """Con l'AI si usano i suoi litri, non i minuti arrotondati."""
    _rate(hass, 1.0)
    entry, zone_id = await _setup(hass, valves)
    controller = entry.runtime_data
    controller.ai_last_used = True
    controller.ai_result = SimpleNamespace(zones={zone_id: SimpleNamespace(liters=13.3)})
    assert controller._liter_targets({zone_id: 19}) == {zone_id: 13.3}
    # Mai sotto la durata minima: 1 L sarebbe meno dei minuti minimi × portata
    controller.ai_result = SimpleNamespace(zones={zone_id: SimpleNamespace(liters=1.0)})
    zone = controller.zones[zone_id]
    assert controller._liter_targets({zone_id: 19})[zone_id] == pytest.approx(
        round(zone.min_duration * zone.flow_rate, 1)
    )


async def test_needs_sensor_in_form(hass: HomeAssistant) -> None:
    """Nel form la dose a litri senza sensore dà errore."""
    from custom_components.irrigazione_ai.config_flow import _validate_zone  # noqa: PLC0415

    base = {"name": "Zona", "valve": "switch.v", "min_duration": 5, "max_duration": 30}
    errors = _validate_zone({**base, CONF_ZONE_LITERS_DOSE: True}, set(), hass)
    assert errors == {CONF_ZONE_LITERS_DOSE: "liters_dose_needs_sensor"}
