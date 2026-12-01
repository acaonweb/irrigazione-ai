"""Pompa o valvola principale: segue le zone, in un ordine sicuro."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from custom_components.irrigazione_ai.const import CONF_PUMP, CONF_PUMP_DELAY, DOMAIN
from custom_components.irrigazione_ai.history import KIND_MANUAL

from .conftest import VALVE_1, VALVE_2, install_fake_valves, make_entry

PUMP = "switch.valvola_pompa"


async def _setup(hass: HomeAssistant, calls: list, pump: str | None = PUMP, **kwargs):
    hass.states.async_set(PUMP, "off")
    extra = {CONF_PUMP: pump, CONF_PUMP_DELAY: 5} if pump else {}
    entry = make_entry(**kwargs, **extra)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    install_fake_valves(hass, calls)
    return entry


def _steps(calls: list) -> list[tuple[str, str]]:
    """Sequenza (servizio, entità) delle chiamate alle valvole e alla pompa."""
    out = []
    for call in calls:
        ids = call.data["entity_id"]
        for entity_id in [ids] if isinstance(ids, str) else ids:
            out.append((call.service, entity_id))
    return out


async def _cycle(hass: HomeAssistant, **data) -> None:
    await hass.services.async_call(DOMAIN, "start", data, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_no_pump_nothing_changes(hass: HomeAssistant, valves) -> None:
    """Senza pompa il ciclo tocca solo le valvole delle zone."""
    entry = await _setup(hass, valves, pump=None)
    assert entry.runtime_data.pump is None
    await _cycle(hass, duration=1)
    assert {entity for _, entity in _steps(valves)} == {VALVE_1, VALVE_2}
    assert hass.states.get(PUMP).state == "off"


async def test_parallel_cycle_order(hass: HomeAssistant, valves) -> None:
    """Prima la valvola poi la pompa; alla fine prima la pompa poi le valvole."""
    await _setup(hass, valves)
    await _cycle(hass, duration=1)
    steps = _steps(valves)
    pump_on = steps.index(("turn_on", PUMP))
    pump_off = steps.index(("turn_off", PUMP))
    first_open = min(steps.index(("turn_on", VALVE_1)), steps.index(("turn_on", VALVE_2)))
    last_close = max(steps.index(("turn_off", VALVE_1)), steps.index(("turn_off", VALVE_2)))
    assert first_open < pump_on < pump_off < last_close
    assert steps.count(("turn_on", PUMP)) == 1
    assert hass.states.get(PUMP).state == "off"
    assert hass.states.get(VALVE_1).state == "off"
    assert hass.states.get(VALVE_2).state == "off"


async def test_sequential_handover(hass: HomeAssistant, valves) -> None:
    """In sequenza la zona dopo si apre prima che la precedente si chiuda: la pompa non si ferma."""
    entry = await _setup(hass, valves, run_mode="sequential")
    await _cycle(hass, duration=1)
    steps = _steps(valves)
    assert steps.count(("turn_on", PUMP)) == 1
    assert steps.count(("turn_off", PUMP)) == 1
    assert steps.index(("turn_on", VALVE_2)) < steps.index(("turn_off", VALVE_1))
    assert steps.index(("turn_off", PUMP)) < steps.index(("turn_off", VALVE_2))
    assert hass.states.get(PUMP).state == "off"
    # Il passaggio di testimone non conta come apertura manuale
    controller = entry.runtime_data
    assert not any(event.kind == KIND_MANUAL for event in controller.history.events)
    assert not controller._safety_timers


async def test_manual_open_follows(hass: HomeAssistant, valves) -> None:
    """Una valvola aperta a mano accende la pompa; chiusa, la pompa si spegne."""
    await _setup(hass, valves)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": VALVE_1}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(PUMP).state == "on"
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": VALVE_1}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(PUMP).state == "off"


async def test_stop_turns_pump_off_first(
    hass: HomeAssistant, valves, slow_zone_sleep
) -> None:
    """Fermando il ciclo si spegne prima la pompa, poi si chiudono le valvole."""
    entry = await _setup(hass, valves)
    await hass.services.async_call(DOMAIN, "start", {}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(PUMP).state == "on"
    valves.clear()
    await entry.runtime_data.async_stop()
    await hass.async_block_till_done()
    steps = _steps(valves)
    assert steps[0] == ("turn_off", PUMP)
    assert hass.states.get(VALVE_1).state == "off"
    assert hass.states.get(VALVE_2).state == "off"


async def test_pump_cannot_be_a_zone_valve(hass: HomeAssistant, valves) -> None:
    """Una pompa uguale alla valvola di una zona si ignora."""
    entry = await _setup(hass, valves, pump=VALVE_1)
    assert entry.runtime_data.pump is None


def test_wizard_section_is_flattened() -> None:
    """La sezione del wizard si salva come opzioni normali; vuota = niente pompa."""
    from custom_components.irrigazione_ai.config_flow import (
        PUMP_SECTION,
        _clean_schedule,
        _pump_errors,
    )

    base = {"safety_minutes": 60}
    data = _clean_schedule({**base, PUMP_SECTION: {CONF_PUMP: PUMP, CONF_PUMP_DELAY: 8.0}})
    assert data[CONF_PUMP] == PUMP
    assert data[CONF_PUMP_DELAY] == 8
    assert PUMP_SECTION not in data
    data = _clean_schedule({**base, PUMP_SECTION: {CONF_PUMP_DELAY: 5}})
    assert CONF_PUMP not in data
    assert _pump_errors({PUMP_SECTION: {CONF_PUMP: VALVE_1}}, {VALVE_1}) == {
        "base": "pump_is_zone_valve"
    }
    assert _pump_errors({PUMP_SECTION: {CONF_PUMP: PUMP}}, {VALVE_1}) == {}
