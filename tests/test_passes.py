"""Più passate (cycle & soak): la dose si divide, con una pausa in mezzo."""

from __future__ import annotations

import asyncio
from datetime import datetime
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from custom_components.irrigazione_ai.const import (
    CONF_ZONE_FLOW_SENSOR,
    CONF_ZONE_LITERS_DOSE,
    CONF_ZONE_PASSES,
    CONF_ZONE_SOAK,
    DOMAIN,
)
from custom_components.irrigazione_ai.history import KIND_MANUAL

from .conftest import VALVE_1, VALVE_2, install_fake_valves, make_entry
from .test_liters_dose import FLOW, _follow_valve, _rate, clock  # noqa: F401


async def _setup(hass: HomeAssistant, calls: list, zone1: dict, zone2: dict | None = None, **kw):
    entry = make_entry(**kw)
    entry.add_to_hass(hass)
    subs = list(entry.subentries.values())
    for sub, extra in zip(subs, (zone1, zone2 or {}), strict=True):
        hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, **extra})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    install_fake_valves(hass, calls)
    return entry


def _track(hass: HomeAssistant) -> list[tuple[str, str, datetime]]:
    """Ogni cambio di stato delle valvole, con l'ora."""
    seen: list[tuple[str, str, datetime]] = []

    def _changed(event) -> None:
        new = event.data["new_state"]
        seen.append((event.data["entity_id"], new.state, dt_util.utcnow()))

    async_track_state_change_event(hass, [VALVE_1, VALVE_2], _changed)
    return seen


def _minutes(seen, entity_id: str, start: datetime) -> list[tuple[str, float]]:
    return [
        (state, round((when - start).total_seconds() / 60))
        for eid, state, when in seen
        if eid == entity_id
    ]


async def _cycle(hass: HomeAssistant, **data) -> None:
    await hass.services.async_call(DOMAIN, "start", data, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_parallel_passes(hass: HomeAssistant, valves) -> None:
    """In parallelo: 10 minuti in 2 passate da 5, con 10 minuti di pausa in mezzo."""
    entry = await _setup(hass, valves, {CONF_ZONE_PASSES: 2, CONF_ZONE_SOAK: 10})
    seen = _track(hass)
    waits: list[float] = []

    async def _sleep(seconds: float) -> None:
        waits.append(seconds)
        await asyncio.sleep(0)

    with patch("custom_components.irrigazione_ai.controller._sleep", _sleep):
        await _cycle(hass, duration=10)
    assert [s for e, s, _ in seen if e == VALVE_1] == ["on", "off", "on", "off"]
    assert [s for e, s, _ in seen if e == VALVE_2] == ["on", "off"]
    # Passata da 5 minuti, pausa da 10, passata da 5; l'altra zona 10 minuti di fila
    assert waits.count(300) == 2
    assert waits.count(600) == 2
    controller = entry.runtime_data
    assert not controller.running
    assert not any(e.kind == KIND_MANUAL for e in controller.history.events)


async def test_sequential_interleaves(hass: HomeAssistant, valves, clock) -> None:  # noqa: F811
    """In sequenza la pausa di una zona serve a irrigare l'altra."""
    await _setup(
        hass, valves, {CONF_ZONE_PASSES: 2, CONF_ZONE_SOAK: 10}, run_mode="sequential"
    )
    seen = _track(hass)
    start = dt_util.utcnow()
    await _cycle(hass, duration=10)
    assert _minutes(seen, VALVE_1, start) == [("on", 0), ("off", 5), ("on", 15), ("off", 20)]
    assert _minutes(seen, VALVE_2, start) == [("on", 5), ("off", 15)]


async def test_sequential_waits_for_soak(hass: HomeAssistant, valves, clock) -> None:  # noqa: F811
    """Se le altre zone finiscono prima della pausa, si aspetta la fine della pausa."""
    await _setup(
        hass, valves, {CONF_ZONE_PASSES: 2, CONF_ZONE_SOAK: 30}, run_mode="sequential"
    )
    seen = _track(hass)
    start = dt_util.utcnow()
    await _cycle(hass, duration=10)
    assert _minutes(seen, VALVE_1, start) == [("on", 0), ("off", 5), ("on", 35), ("off", 40)]


async def test_planned_end_includes_pauses(hass: HomeAssistant, valves) -> None:
    """La fine prevista conta anche le pause."""
    entry = await _setup(hass, valves, {CONF_ZONE_PASSES: 3, CONF_ZONE_SOAK: 10})
    controller = entry.runtime_data
    zone_id = next(iter(controller.zones))
    controller._plan({zone_id: 30})
    run = controller.zone_runs[zone_id]
    assert (run.ends_at - run.starts_at).total_seconds() / 60 == pytest.approx(50)


async def test_liters_split_across_passes(hass: HomeAssistant, valves, clock) -> None:  # noqa: F811
    """Dose a litri: ogni passata eroga la sua parte, il totale è la dose."""
    _rate(hass, 2.0)
    entry = make_entry(run_mode="sequential")
    entry.add_to_hass(hass)
    sub = next(iter(entry.subentries.values()))
    hass.config_entries.async_update_subentry(
        entry,
        sub,
        data={
            **sub.data,
            CONF_ZONE_LITERS_DOSE: True,
            CONF_ZONE_FLOW_SENSOR: FLOW,
            CONF_ZONE_PASSES: 2,
            CONF_ZONE_SOAK: 10,
        },
    )
    _follow_valve(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    install_fake_valves(hass, valves)
    controller = entry.runtime_data
    zone_id = sub.subentry_id
    minutes = controller.planned_minutes(controller.zones[zone_id])
    target = controller._liter_targets({zone_id: minutes})[zone_id]
    seen = _track(hass)
    await _cycle(hass)
    opens = [s for e, s, _ in seen if e == VALVE_1 and s == "on"]
    assert len(opens) == 2
    assert controller.history.zone(zone_id).total == pytest.approx(target, abs=0.6)


def test_zone_form_section_is_flattened() -> None:
    """La sezione del form si salva nella zona; passate e pausa ripulite."""
    from custom_components.irrigazione_ai.config_flow import PASSES_SECTION, _clean_zone

    from .conftest import zone_data

    base = zone_data("Orto", VALVE_1)
    data = _clean_zone({**base, PASSES_SECTION: {CONF_ZONE_PASSES: 3.0, CONF_ZONE_SOAK: 20.0}})
    assert data[CONF_ZONE_PASSES] == 3
    assert data[CONF_ZONE_SOAK] == 20
    assert PASSES_SECTION not in data
    assert _clean_zone(base)[CONF_ZONE_PASSES] == 1


@pytest.mark.parametrize(("soak", "pump_starts"), [(5, 1), (30, 2)])
async def test_passes_with_pump(
    hass: HomeAssistant, valves, clock, soak: int, pump_starts: int  # noqa: F811
) -> None:
    """Con la pompa: resta accesa se la passata dopo è pronta, si ferma durante una pausa vuota."""
    from custom_components.irrigazione_ai.const import CONF_PUMP

    pump = "switch.valvola_pompa"
    hass.states.async_set(pump, "off")
    await _setup(
        hass, valves, {CONF_ZONE_PASSES: 2, CONF_ZONE_SOAK: soak},
        run_mode="sequential", **{CONF_PUMP: pump},
    )
    await _cycle(hass, duration=10)
    on = [c for c in valves if c.service == "turn_on" and c.data["entity_id"] == pump]
    assert len(on) == pump_starts
    assert hass.states.get(pump).state == "off"
    assert hass.states.get(VALVE_1).state == "off"
