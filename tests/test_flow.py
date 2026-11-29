"""Sensore di portata per zona: litri misurati, taratura, allarmi."""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant, State
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.irrigazione_ai.const import CONF_NOTIFY, CONF_ZONE_FLOW_SENSOR
from custom_components.irrigazione_ai.flow import (
    KIND_RATE,
    KIND_TOTAL,
    reading,
    sensor_kind,
)

from .conftest import VALVE_1, install_fake_valves, make_entry

FLOW = "sensor.portata_zona_1"


@pytest.mark.parametrize(
    ("unit", "value", "kind", "expected"),
    [
        ("L/min", "2", KIND_RATE, 2.0),
        ("L/h", "120", KIND_RATE, 2.0),
        ("m³/h", "0.12", KIND_RATE, 2.0),
        ("gal/min", "1", KIND_RATE, 3.785),
        ("L", "1523.4", KIND_TOTAL, 1523.4),
        ("m³", "1.5", KIND_TOTAL, 1500.0),
        ("gal", "10", KIND_TOTAL, 37.854),
        ("ft³", "1", KIND_TOTAL, 28.317),
    ],
)
def test_reading_units(unit, value, kind, expected) -> None:
    """Tipo riconosciuto dall'unità e valori convertiti in L/min o litri."""
    state = State(FLOW, value, {"unit_of_measurement": unit})
    got = reading(state)
    assert got is not None
    assert got[0] == kind
    assert got[1] == pytest.approx(expected, rel=1e-3)


def test_unknown_sensor() -> None:
    """Un sensore che non misura acqua non è valido."""
    assert sensor_kind(State(FLOW, "21", {"unit_of_measurement": "°C"})) is None
    assert reading(State(FLOW, "unavailable", {"unit_of_measurement": "L/min"})) is None


async def _setup(hass: HomeAssistant, calls: list, notify: list | None = None):
    entry = make_entry(**({CONF_NOTIFY: ["notify.test"]} if notify is not None else {}))
    entry.add_to_hass(hass)
    sub_id = next(iter(entry.subentries))
    sub = entry.subentries[sub_id]
    hass.config_entries.async_update_subentry(
        entry, sub, data={**sub.data, CONF_ZONE_FLOW_SENSOR: FLOW}
    )
    if notify is not None:
        hass.services.async_register("notify", "test", lambda call: notify.append(call))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    install_fake_valves(hass, calls)
    return entry, sub_id


async def _advance(hass: HomeAssistant, freezer, seconds: int, step: int = 30) -> None:
    for _ in range(seconds // step):
        freezer.tick(timedelta(seconds=step))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()


def _rate(hass: HomeAssistant, value: float, unit: str = "L/min") -> None:
    hass.states.async_set(FLOW, str(value), {"unit_of_measurement": unit})


async def test_rate_sensor_measures_and_calibrates(hass: HomeAssistant, valves, freezer) -> None:
    """2 L/min misurati per 5 minuti: 10 L veri e portata tarata a 2."""
    _rate(hass, 0)
    entry, zone_id = await _setup(hass, valves)
    controller = entry.runtime_data
    hass.states.async_set(VALVE_1, "on")
    _rate(hass, 2.0)
    await hass.async_block_till_done()
    await _advance(hass, freezer, 300)
    hass.states.async_set(VALVE_1, "off")
    _rate(hass, 0)
    await hass.async_block_till_done()
    await _advance(hass, freezer, 150)
    assert controller.history.zone(zone_id).total == pytest.approx(10.0, abs=0.2)
    assert controller.learning.zones[zone_id].measured_flow == pytest.approx(2.0, abs=0.05)
    # La portata usata ora è quella misurata, non quella scritta (0,726)
    assert controller.zones[zone_id].flow_rate == pytest.approx(2.0, abs=0.05)
    assert controller.zones[zone_id].configured_flow == 0.726
    assert controller.water_problem.get(zone_id) is None


async def test_meter_with_late_update(hass: HomeAssistant, valves, freezer) -> None:
    """Contatore in m³ che si aggiorna in ritardo: i litri arrivati dopo la chiusura contano."""
    hass.states.async_set(FLOW, "1.000", {"unit_of_measurement": "m³"})
    entry, zone_id = await _setup(hass, valves)
    controller = entry.runtime_data
    hass.states.async_set(VALVE_1, "on")
    await hass.async_block_till_done()
    await _advance(hass, freezer, 240)
    hass.states.async_set(FLOW, "1.002", {"unit_of_measurement": "m³"})
    await _advance(hass, freezer, 60)
    hass.states.async_set(VALVE_1, "off")
    await hass.async_block_till_done()
    await _advance(hass, freezer, 60)
    hass.states.async_set(FLOW, "1.0035", {"unit_of_measurement": "m³"})  # arriva dopo
    await _advance(hass, freezer, 90)
    assert controller.history.zone(zone_id).total == pytest.approx(3.5, abs=0.05)
    assert controller.learning.zones[zone_id].measured_flow == pytest.approx(0.7, abs=0.05)


async def test_sensor_unavailable_falls_back(hass: HomeAssistant, valves, freezer) -> None:
    """Sensore che non risponde: si torna a minuti × portata."""
    hass.states.async_set(FLOW, "unavailable")
    entry, zone_id = await _setup(hass, valves)
    controller = entry.runtime_data
    hass.states.async_set(VALVE_1, "on")
    await hass.async_block_till_done()
    await _advance(hass, freezer, 600)
    hass.states.async_set(VALVE_1, "off")
    await hass.async_block_till_done()
    await _advance(hass, freezer, 150)
    assert controller.history.zone(zone_id).total == pytest.approx(7.26, abs=0.1)
    assert zone_id not in controller.learning.zones or controller.learning.zones[zone_id].flow_samples == 0


async def test_no_flow_alarm(hass: HomeAssistant, valves, freezer) -> None:
    """Valvola aperta ma niente acqua: avviso dopo 3 minuti."""
    _rate(hass, 0)
    notified: list = []
    entry, zone_id = await _setup(hass, valves, notified)
    controller = entry.runtime_data
    hass.states.async_set(VALVE_1, "on")
    await hass.async_block_till_done()
    await _advance(hass, freezer, 210)
    assert controller.water_problem[zone_id] == "no_flow"
    assert any("little or no water" in c.data["message"] for c in notified)
    assert hass.states.get(VALVE_1).state == "on"  # niente acqua: non serve chiudere


async def test_high_flow_closes_valve(hass: HomeAssistant, valves, freezer) -> None:
    """Molta più acqua dell'atteso: la zona si chiude e arriva l'avviso."""
    _rate(hass, 0)
    notified: list = []
    entry, zone_id = await _setup(hass, valves, notified)
    controller = entry.runtime_data
    hass.states.async_set(VALVE_1, "on")
    _rate(hass, 20)
    await hass.async_block_till_done()
    await _advance(hass, freezer, 90)
    assert controller.water_problem[zone_id] == "high_flow"
    assert hass.states.get(VALVE_1).state == "off"
    assert any("broken" in c.data["message"] for c in notified)
    _rate(hass, 0)
    await _advance(hass, freezer, 150)
    # Un guasto non diventa la nuova portata
    assert zone_id not in controller.learning.zones or controller.learning.zones[zone_id].flow_samples == 0


async def test_leak_with_valve_closed(hass: HomeAssistant, valves, freezer) -> None:
    """Acqua a valvola chiusa: allarme perdita; si spegne dopo un'ora asciutta."""
    hass.states.async_set(FLOW, "500", {"unit_of_measurement": "L"})
    notified: list = []
    entry, zone_id = await _setup(hass, valves, notified)
    controller = entry.runtime_data
    await _advance(hass, freezer, 60)
    hass.states.async_set(FLOW, "501.5", {"unit_of_measurement": "L"})
    await _advance(hass, freezer, 60)
    assert controller.water_problem[zone_id] == "leak"
    assert any("valve closed" in c.data["message"] for c in notified)
    problem = hass.states.get("binary_sensor.secondo_piano_water_problem")
    assert problem is not None and problem.state == "on"
    assert problem.attributes["problem"] == "leak"
    # La perdita non finisce nei consumi della zona
    assert controller.history.zone(zone_id).total == 0
    await _advance(hass, freezer, 3660, step=60)
    assert controller.water_problem[zone_id] is None


async def test_zone_without_sensor_unchanged(hass: HomeAssistant, valves, freezer) -> None:
    """La seconda zona (senza sensore) conta come sempre: minuti × portata."""
    _rate(hass, 0)
    entry, _zone_id = await _setup(hass, valves)
    controller = entry.runtime_data
    other = [zid for zid in controller.zones if zid != _zone_id][0]
    valve = controller.zones[other].valve
    hass.states.async_set(valve, "on")
    await hass.async_block_till_done()
    await _advance(hass, freezer, 600)
    hass.states.async_set(valve, "off")
    await hass.async_block_till_done()
    assert controller.history.zone(other).total == pytest.approx(7.26, abs=0.1)
    assert hass.states.get("binary_sensor.sottotetto_water_problem") is None


async def test_validation_rejects_non_water_sensor(hass: HomeAssistant) -> None:
    """Nel form: un sensore che non misura acqua dà errore; uno non disponibile si accetta."""
    from custom_components.irrigazione_ai.config_flow import _validate_zone  # noqa: PLC0415

    base = {"name": "Zona", "valve": "switch.v", "min_duration": 5, "max_duration": 30}
    hass.states.async_set("sensor.temp", "21", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.flow", "1", {"unit_of_measurement": "L/min"})
    hass.states.async_set("sensor.off", "unavailable")
    errors = _validate_zone({**base, CONF_ZONE_FLOW_SENSOR: "sensor.temp"}, set(), hass)
    assert errors == {CONF_ZONE_FLOW_SENSOR: "flow_sensor_unit"}
    assert _validate_zone({**base, CONF_ZONE_FLOW_SENSOR: "sensor.flow"}, set(), hass) == {}
    assert _validate_zone({**base, CONF_ZONE_FLOW_SENSOR: "sensor.off"}, set(), hass) == {}
