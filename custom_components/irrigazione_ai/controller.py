"""Motore di irrigazione: programmazione, cicli, sicurezza."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta
from functools import partial
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EVENT_HOMEASSISTANT_STARTED,
    STATE_ON,
    STATE_OPEN,
    STATE_OPENING,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    SUN_EVENT_SUNRISE,
    SUN_EVENT_SUNSET,
)
from homeassistant.core import (
    CoreState,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_sunrise,
    async_track_sunset,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.sun import get_astral_event_date
from homeassistant.util import dt as dt_util

from .ai import (
    AiError,
    AiResult,
    async_forecast,
    async_query,
    async_rain_history,
    build_prompt,
    parse_result,
)
from .calc import (
    calculate_duration,
    clamp_minutes,
    formula_variables,
    zone_irrigates_on,
)
from .const import (
    AI_NONE,
    AI_ON_ERROR_DISABLE,
    AI_ON_ERROR_SKIP,
    BOUNCE_WINDOW,
    CLOSE_RETRIES,
    CLOSE_RETRY_DELAY,
    CONF_AI_INSTRUCTIONS,
    CONF_AI_ON_ERROR,
    CONF_AI_PROMPT,
    CONF_AI_PROVIDER,
    CONF_CLOSE_ON_STARTUP,
    CONF_COEFFICIENT,
    CONF_DRY_THRESHOLD,
    CONF_EXPOSURE,
    CONF_FLOW_RATE,
    CONF_FORMULA,
    CONF_FROST_TEMP,
    CONF_HUMIDITY,
    CONF_LEARN_TARGET,
    CONF_MAX_DURATION,
    CONF_MIN_DURATION,
    CONF_MOISTURE,
    CONF_NOTIFY,
    CONF_PLANTS,
    CONF_PUMP,
    CONF_PUMP_DELAY,
    CONF_RAIN_FORECAST_HOURS,
    CONF_RAIN_SENSOR,
    CONF_RUN_MODE,
    CONF_SAFETY_MINUTES,
    CONF_SOIL_VOLUME,
    CONF_START2_MIN_TEMP,
    CONF_START2_MODE,
    CONF_START2_OFFSET,
    CONF_START2_TIME,
    CONF_START_MODE,
    CONF_START_TIME,
    CONF_SUNSET_OFFSET,
    CONF_TEMPERATURE,
    CONF_VALVE,
    CONF_WEATHER,
    CONF_WIND_MAX,
    CONF_WIND_SENSOR,
    CONF_ZONE_ANCHOR,
    CONF_ZONE_DAYS,
    CONF_ZONE_FLOW_SENSOR,
    CONF_ZONE_LEARNING,
    CONF_ZONE_LITERS_DOSE,
    CONF_ZONE_NAME,
    CONF_ZONE_PASSES,
    CONF_ZONE_SCHEDULE,
    CONF_ZONE_SOAK,
    DEFAULT_AI_ON_ERROR,
    DEFAULT_CLOSE_ON_STARTUP,
    DEFAULT_COEFFICIENT,
    DEFAULT_DRY_THRESHOLD,
    DEFAULT_EXPOSURE,
    DEFAULT_FLOW_RATE,
    DEFAULT_FORMULA,
    DEFAULT_FROST_TEMP,
    DEFAULT_LEARN_TARGET,
    DEFAULT_MAX_DURATION,
    DEFAULT_MIN_DURATION,
    DEFAULT_PUMP_DELAY,
    DEFAULT_RAIN_FORECAST_HOURS,
    DEFAULT_RUN_MODE,
    DEFAULT_SAFETY_MINUTES,
    DEFAULT_SCHEDULE,
    DEFAULT_SOAK_MINUTES,
    DEFAULT_SOIL_VOLUME,
    DEFAULT_START2_TIME,
    DEFAULT_START_MODE,
    DEFAULT_START_TIME,
    DEFAULT_SUNSET_OFFSET,
    DEFAULT_WIND_MAX,
    DEFAULT_ZONE_DAYS,
    DOMAIN,
    DRY_DELAY,
    DRY_HYSTERESIS,
    FLOW_CAL_MIN_SECONDS,
    FLOW_CHECK_DELAY,
    FLOW_HIGH_DELAY,
    FLOW_HIGH_MIN_LITERS,
    FLOW_HIGH_RATIO,
    FLOW_HIGH_RATIO_UNCALIBRATED,
    FLOW_LOW_RATIO,
    FLOW_TAIL,
    FROST_FORECAST_HOURS,
    LEAK_CLEAR,
    LEAK_LITERS,
    LEARN_WINDOW,
    LITERS_CHECK_INTERVAL,
    LITERS_CLOSED_GRACE,
    LITERS_LIVE_SHIFT,
    MAX_PASSES,
    RAIN_STATES,
    RUN_MODE_SEQUENTIAL,
    SCHEDULE_ALTERNATE,
    SCHEDULE_DAYS,
    SCHEDULE_KEYS,
    SCHEDULE_OFF,
    SCHEDULES,
    SOURCE_SCHEDULE,
    SOURCE_SERVICE,
    START2_HOT_HOURS,
    START2_OFF,
    START_MODE_SUNRISE,
    START_MODE_TIME,
    STARTUP_CLOSE_DELAY,
    STATUS_BLOCKED,
    STATUS_IDLE,
    STATUS_RUNNING,
    SUBENTRY_ZONE,
    WEEKDAYS,
    sensor_says_rain,
)
from .flow import FlowMeter
from .formula import FormulaError, render_formula
from .history import KIND_BLOCK, IrrigationHistory
from .learning import LearningStore, apply_factor
from .live import LiveActivity
from .messages import language, liters_text, tr
from .weather_guard import (
    Block,
    async_hourly_forecast,
    max_temperature,
    min_temperature,
    rain_expected,
    wind_from_state,
)

_LOGGER = logging.getLogger(__name__)

OPEN_STATES = {STATE_ON, STATE_OPEN, STATE_OPENING}


async def _sleep(seconds: float) -> None:
    """Attesa (sostituibile nei test)."""
    await asyncio.sleep(seconds)


@dataclass(frozen=True)
class ZoneConfig:
    """Configurazione di una zona (da subentry)."""

    zone_id: str
    name: str
    valve: str
    moisture_sensor: str | None
    flow_rate: float
    min_duration: int
    max_duration: int
    coefficient: float
    soil_volume: float
    exposure: str
    formula: str | None = None
    plants: str | None = None
    schedule: str = DEFAULT_SCHEDULE
    days: tuple[str, ...] = tuple(DEFAULT_ZONE_DAYS)
    anchor: date | None = None
    learning: bool = False
    flow_sensor: str | None = None
    liters_dose: bool = False
    # Più passate: la dose si divide in `passes` aperture, con `soak` minuti di pausa
    passes: int = 1
    soak: int = DEFAULT_SOAK_MINUTES
    # Portata scritta nel form; flow_rate è quella usata (tarata dal sensore se c'è)
    configured_flow: float = 0.0

    def irrigates_on(self, day: date) -> bool:
        """True se la zona va irrigata nel giorno (locale)."""
        return zone_irrigates_on(day, self.schedule, self.days, self.anchor)

    @classmethod
    def from_subentry(cls, subentry_id: str, data: dict[str, Any]) -> ZoneConfig:
        """Crea la configurazione dai dati della subentry."""
        return cls(
            zone_id=subentry_id,
            name=data[CONF_ZONE_NAME],
            valve=data[CONF_VALVE],
            moisture_sensor=data.get(CONF_MOISTURE) or None,
            flow_rate=float(data.get(CONF_FLOW_RATE, DEFAULT_FLOW_RATE)),
            min_duration=int(data.get(CONF_MIN_DURATION, DEFAULT_MIN_DURATION)),
            max_duration=int(data.get(CONF_MAX_DURATION, DEFAULT_MAX_DURATION)),
            coefficient=float(data.get(CONF_COEFFICIENT, DEFAULT_COEFFICIENT)),
            soil_volume=float(data.get(CONF_SOIL_VOLUME, DEFAULT_SOIL_VOLUME)),
            exposure=data.get(CONF_EXPOSURE, DEFAULT_EXPOSURE),
            formula=(data.get(CONF_FORMULA) or "").strip() or None,
            plants=(data.get(CONF_PLANTS) or "").strip() or None,
            schedule=(
                data.get(CONF_ZONE_SCHEDULE)
                if data.get(CONF_ZONE_SCHEDULE) in SCHEDULES
                else DEFAULT_SCHEDULE
            ),
            days=tuple(
                d for d in WEEKDAYS if d in data.get(CONF_ZONE_DAYS, DEFAULT_ZONE_DAYS)
            ),
            anchor=_parse_date(data.get(CONF_ZONE_ANCHOR)),
            learning=bool(data.get(CONF_ZONE_LEARNING, False)),
            flow_sensor=data.get(CONF_ZONE_FLOW_SENSOR) or None,
            liters_dose=bool(data.get(CONF_ZONE_LITERS_DOSE, False)),
            passes=min(MAX_PASSES, max(1, int(data.get(CONF_ZONE_PASSES) or 1))),
            soak=max(1, int(data.get(CONF_ZONE_SOAK) or DEFAULT_SOAK_MINUTES)),
            configured_flow=float(data.get(CONF_FLOW_RATE, DEFAULT_FLOW_RATE)),
        )


def _parse_date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def structure_key(entry: ConfigEntry) -> str:
    """Impronta della configurazione esclusa la programmazione delle zone.

    Se cambia solo la programmazione (giorni, modalità) non serve ricaricare.
    """
    zones = {
        sub_id: {
            "title": sub.title,
            **{k: v for k, v in sub.data.items() if k not in SCHEDULE_KEYS},
        }
        for sub_id, sub in entry.subentries.items()
    }
    return json.dumps(
        {"data": dict(entry.data), "options": dict(entry.options), "zones": zones},
        sort_keys=True,
        default=str,
    )


@dataclass
class ZoneRun:
    """Stato di una zona nel ciclo in corso."""

    minutes: int
    starts_at: datetime
    ends_at: datetime
    active: bool = False
    done: bool = False
    # Dose a litri: la zona si chiude a questi litri (None = a tempo, come sempre)
    liters_target: float | None = None
    # La zona a litri è tornata a tempo (sensore assente durante l'irrigazione)
    fallback: bool = False
    # Più passate: quante fatte, litri delle passate finite, fine dell'ultima
    passes_done: int = 0
    liters_prev: float = 0.0
    last_pass_end: datetime | None = None
    moisture_before: float | None = None


def _float_state(hass: HomeAssistant, entity_id: str | None) -> float | None:
    """Valore numerico di un'entità, None se non disponibile."""
    if not entity_id:
        return None
    state = hass.states.get(entity_id)
    if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
        return None
    try:
        return float(state.state)
    except ValueError:
        return None


class IrrigationController:
    """Gestisce un impianto (una config entry) e le sue zone."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Inizializza il controller."""
        self.hass = hass
        self.entry = entry
        self.learning = LearningStore(hass, entry.entry_id)
        self.zones: dict[str, ZoneConfig] = self._build_zones()
        # Sensori di portata (zone che ne hanno uno)
        self._meters: dict[str, FlowMeter] = {
            zone_id: FlowMeter(hass, zone.flow_sensor)
            for zone_id, zone in self.zones.items()
            if zone.flow_sensor
        }
        # Stato dell'apertura in corso / appena chiusa, per zona con sensore
        self._flow: dict[str, dict[str, Any]] = {}
        # Problema d'acqua per zona: None, "leak", "no_flow", "high_flow"
        self.water_problem: dict[str, str | None] = {}
        self.water_problem_info: dict[str, dict[str, Any]] = {}

        # Impostazioni modificate dalle entità (ripristinate al riavvio)
        self.manual_timer: int = 0
        self.rain_block: bool = True

        # Stato del ciclo
        self.running = False
        # Opzioni o zone cambiate durante un ciclo: si ricarica alla fine
        self.reload_pending = False
        self.structure = structure_key(entry)
        self.run_source: str | None = None
        self.zone_runs: dict[str, ZoneRun] = {}
        self.last_block: str | None = None
        self.last_block_at: datetime | None = None
        self.last_run_end: datetime | None = None

        self.formula_errors: dict[str, str] = {}

        # Analisi AI
        self.ai_enabled: bool = False
        self.ai_result: AiResult | None = None
        self.ai_error: str | None = None
        self.ai_error_at: datetime | None = None
        self.ai_last_used: bool = False
        self._ai_lock = asyncio.Lock()

        self.history = IrrigationHistory(hass, entry.entry_id)
        # Osservazioni dell'umidità dopo l'irrigazione (autoapprendimento)
        self._observations: dict[str, dict[str, Any]] = {}
        # Il ciclo in corso usa formula o AI (non un timer fisso): se ne impara
        self._learn_cycle = False
        self.live = LiveActivity(self)
        self.manual_close_at: dict[str, datetime] = {}

        self._run_task: asyncio.Task | None = None
        self._unsubs: list[Callable[[], None]] = []
        self._safety_timers: dict[str, Callable[[], None]] = {}
        # Ultima chiusura comandata per valvola (per riconoscere i rimbalzi)
        self._closed_at: dict[str, datetime] = {}
        # Pompa o valvola principale: segue le valvole delle zone
        self._pump_lock = asyncio.Lock()
        self._closing: set[str] = set()  # valvole che si stanno chiudendo

        # Allarme terriccio secco: zone secche e timer in attesa
        self.dry: dict[str, bool] = {}
        self._dry_timers: dict[str, Callable[[], None]] = {}

    # ------------------------------------------------------------------
    # Configurazione
    # ------------------------------------------------------------------
    @property
    def config(self) -> dict[str, Any]:
        """Configurazione dell'impianto (data + options)."""
        return {**self.entry.data, **self.entry.options}

    @property
    def signal(self) -> str:
        """Segnale dispatcher per aggiornare le entità."""
        return f"{DOMAIN}_{self.entry.entry_id}_update"

    @property
    def status(self) -> str:
        """Stato sintetico dell'impianto."""
        if self.running:
            return STATUS_RUNNING
        if self.last_block:
            return STATUS_BLOCKED
        return STATUS_IDLE

    def _zone_by_valve(self, entity_id: str) -> ZoneConfig | None:
        for zone in self.zones.values():
            if zone.valve == entity_id:
                return zone
        return None

    # ------------------------------------------------------------------
    # Ciclo di vita
    # ------------------------------------------------------------------
    async def async_setup(self) -> None:
        """Avvia ascoltatori e programmazione (storico già caricato)."""
        now = dt_util.utcnow()
        self.zones = self._build_zones()  # portate tarate, ora che sono caricate
        for zone_id, meter in self._meters.items():
            meter.mark(now)
            self._flow[zone_id] = {"leak_base": meter.cumulative, "closed_at": now}
        for zone in self.zones.values():
            if self._is_open(zone.valve):
                # Valvola già aperta (es. riavvio): si conta da adesso
                self.history.valve_opened(zone.zone_id, now, manual=False)
                self._flow_opened(zone, now)
        if self._meters:
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass,
                    [m.entity_id for m in self._meters.values()],
                    self._handle_meter_change,
                )
            )
        self._unsubs.append(
            async_track_time_interval(self.hass, self._handle_tick, timedelta(seconds=30))
        )
        self._unsubs.append(
            async_track_time_change(
                self.hass, self._handle_midnight, hour=0, minute=0, second=5
            )
        )
        self._unsubs.extend(self._track_starts())
        self._setup_dry_alarm()
        valves = [zone.valve for zone in self.zones.values()]
        if valves:
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass, valves, self._handle_valve_change
                )
            )
        if self.config.get(CONF_CLOSE_ON_STARTUP, DEFAULT_CLOSE_ON_STARTUP):
            if self.hass.state is CoreState.running:
                self._schedule_startup_close()
            else:
                self._unsubs.append(
                    self.hass.bus.async_listen_once(
                        EVENT_HOMEASSISTANT_STARTED,
                        lambda _event: self._schedule_startup_close(),
                    )
                )

    async def async_shutdown(self) -> None:
        """Ferma tutto (scarico dell'integrazione)."""
        self.reload_pending = False  # si sta già scaricando
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for cancel in (*self._safety_timers.values(), *self._dry_timers.values()):
            cancel()
        self._safety_timers.clear()
        self._dry_timers.clear()
        for zone_id in list(self._observations):
            self._end_observation(zone_id)
        if self.running:
            await self.async_stop(notify=False)
        self.live.shutdown()  # dopo lo stop, che programma la chiusura della Live Activity
        self._count_water()
        await self.history.async_save()
        await self.learning.async_save()

    @callback
    def _handle_tick(self, _now: datetime) -> None:
        """Aggiorna i litri delle valvole aperte e controlla i sensori di portata."""
        counted = self._count_water()
        if self._meters:
            self._check_flow(dt_util.utcnow())
        if counted:
            self.history.schedule_save()
            self.async_update_listeners()

    @callback
    def _handle_midnight(self, _now: datetime) -> None:
        """Nuovo giorno (e forse nuovo mese): azzera i contatori parziali."""
        self._count_water()
        self.history.rollover()
        self.history.schedule_save()
        self.async_update_listeners()

    def _count_water(self) -> bool:
        """Conta l'acqua delle valvole aperte fino ad ora."""
        now = dt_util.utcnow()
        counted = False
        for zone in self.zones.values():
            if self.history.is_open(zone.zone_id):
                self._count_zone(zone, now)
                counted = True
        return counted

    def _count_zone(self, zone: ZoneConfig, now: datetime) -> None:
        """Acqua di una valvola aperta fino a `now`: misurata se c'è il sensore, se no stimata."""
        meter = self._meters.get(zone.zone_id)
        flow = self._flow.get(zone.zone_id)
        if meter is None or flow is None or "opened_at" not in flow:
            self.history.accumulate(zone.zone_id, zone.flow_rate, now)
            return
        liters, ok = meter.take(now)
        if ok:
            self.history.add_measured(zone.zone_id, liters, now)
        else:
            # Sensore assente per un tratto: per quel tratto si usa la stima
            liters = self.history.accumulate(zone.zone_id, zone.flow_rate, now)
            flow["measured_ok"] = False
        flow["liters"] = flow.get("liters", 0.0) + liters

    # ------------------------------------------------------------------
    # Sensore di portata: apertura, chiusura, controlli
    # ------------------------------------------------------------------
    @callback
    def _handle_meter_change(self, event: Event[EventStateChangedData]) -> None:
        """Ogni nuova lettura entra subito nel conto (la portata va integrata nel tempo)."""
        for meter in self._meters.values():
            if meter.entity_id == event.data["entity_id"]:
                meter.update()

    def _flow_opened(self, zone: ZoneConfig, when: datetime) -> None:
        meter = self._meters.get(zone.zone_id)
        if meter is None:
            return
        self._flow_tail(zone.zone_id, dt_util.utcnow())  # chiude un eventuale conto precedente
        meter.mark(when)
        self._flow[zone.zone_id] = {
            "opened_at": when,
            "liters": 0.0,
            "measured_ok": meter.available,
            "checked_low": False,
        }
        if self.water_problem.get(zone.zone_id) in ("no_flow", "high_flow", "leak"):
            self._set_problem(zone.zone_id, None)

    def _flow_closed(self, zone: ZoneConfig, when: datetime) -> None:
        flow = self._flow.get(zone.zone_id)
        if zone.zone_id not in self._meters or flow is None or "opened_at" not in flow:
            return
        flow["closed_at"] = when
        flow["tail_until"] = when + timedelta(seconds=FLOW_TAIL)

    def _flow_tail(self, zone_id: str, now: datetime) -> None:
        """Fine del tempo di coda dopo una chiusura: taratura e controllo finale."""
        flow = self._flow.get(zone_id)
        meter = self._meters.get(zone_id)
        zone = self.zones.get(zone_id)
        if flow is None or meter is None or "tail_until" not in flow:
            return
        # Solo l'acqua arrivata entro la fine della coda conta per la zona
        liters, ok = meter.take(min(now, flow["tail_until"]))
        if ok:
            self.history.add_liters(zone_id, liters)
            flow["liters"] += liters
        else:
            flow["measured_ok"] = False
        seconds = (flow["closed_at"] - flow["opened_at"]).total_seconds()
        total = flow["liters"]
        self._flow[zone_id] = {"leak_base": meter.cumulative, "closed_at": flow["closed_at"]}
        if zone is None or not flow["measured_ok"] or seconds < FLOW_CAL_MIN_SECONDS:
            return
        expected = zone.flow_rate * seconds / 60
        if total < expected * FLOW_LOW_RATIO:
            # Niente taratura con un'apertura senz'acqua: è un guasto, non la portata vera
            if self.water_problem.get(zone_id) != "no_flow":
                self._raise_problem(zone, "no_flow", measured=total, expected=expected)
            return
        if self.water_problem.get(zone_id) == "high_flow":
            return
        self.learning.record_flow(zone_id, total / (seconds / 60))
        self.zones[zone_id] = self._with_measured_flow(zone)
        self.async_update_listeners()

    def _check_flow(self, now: datetime) -> None:
        """Controlli periodici: troppa o poca acqua a valvola aperta, perdite a valvola chiusa."""
        for zone_id, meter in self._meters.items():
            zone = self.zones.get(zone_id)
            flow = self._flow.get(zone_id)
            if zone is None or flow is None:
                continue
            if self.history.is_open(zone_id) and "opened_at" in flow and "tail_until" not in flow:
                elapsed = (now - flow["opened_at"]).total_seconds()
                if not meter.available or not flow["measured_ok"]:
                    continue
                expected = zone.flow_rate * elapsed / 60
                measured = flow.get("liters", 0.0)
                calibrated = zone.flow_rate != zone.configured_flow
                ratio = FLOW_HIGH_RATIO if calibrated else FLOW_HIGH_RATIO_UNCALIBRATED
                if (
                    elapsed >= FLOW_HIGH_DELAY
                    and measured >= FLOW_HIGH_MIN_LITERS
                    and measured > expected * ratio
                    and self.water_problem.get(zone_id) != "high_flow"
                ):
                    self._raise_problem(zone, "high_flow", measured=measured, expected=expected)
                    self.hass.async_create_task(self._close_valve(zone.valve))
                elif (
                    not flow["checked_low"]
                    and elapsed >= FLOW_CHECK_DELAY
                    and meter.kind == "rate"
                ):
                    # Solo per i sensori di portata: un contatore può aggiornarsi tardi
                    flow["checked_low"] = True
                    if measured < expected * FLOW_LOW_RATIO:
                        self._raise_problem(zone, "no_flow", measured=measured, expected=expected)
            elif "tail_until" in flow:
                if now >= flow["tail_until"]:
                    self._flow_tail(zone_id, now)
                else:
                    liters, ok = meter.take(now)
                    if ok:
                        self.history.add_liters(zone_id, liters)
                        flow["liters"] += liters
            else:
                meter.update(now)
                leaked = meter.cumulative - flow.get("leak_base", meter.cumulative)
                if leaked >= LEAK_LITERS:
                    if self.water_problem.get(zone_id) != "leak":
                        self._raise_problem(zone, "leak", measured=leaked, expected=0.0)
                    flow["leak_base"] = meter.cumulative
                    flow["leak_at"] = now
                elif (
                    self.water_problem.get(zone_id) == "leak"
                    and (now - flow.get("leak_at", now)).total_seconds() >= LEAK_CLEAR
                ):
                    self._set_problem(zone_id, None)

    def _raise_problem(
        self, zone: ZoneConfig, problem: str, *, measured: float, expected: float
    ) -> None:
        self._set_problem(
            zone.zone_id,
            problem,
            {
                "measured_liters": round(measured, 1),
                "expected_liters": round(expected, 1),
                "since": dt_util.utcnow().isoformat(),
            },
        )
        self.hass.async_create_task(
            self._notify(
                tr(
                    self.hass,
                    f"notify_{problem}",
                    zone=zone.name,
                    measured=liters_text(self.hass, measured),
                    expected=liters_text(self.hass, expected),
                )
            )
        )

    def _set_problem(
        self, zone_id: str, problem: str | None, info: dict[str, Any] | None = None
    ) -> None:
        self.water_problem[zone_id] = problem
        self.water_problem_info[zone_id] = info or {}
        self.async_update_listeners()

    @callback
    def _schedule_startup_close(self) -> None:
        """Dopo l'avvio, chiude le valvole rimaste aperte (es. riavvio a metà ciclo)."""

        async def _close_open_valves(_now: datetime) -> None:
            if self.running:
                return
            for zone in self.zones.values():
                if self._is_open(zone.valve):
                    _LOGGER.warning(
                        "Valvola %s aperta all'avvio senza ciclo attivo: la chiudo",
                        zone.valve,
                    )
                    await self._close_valve(zone.valve)
            if self.pump is not None and self._is_open(self.pump) and not self._zone_open():
                _LOGGER.warning("Pompa %s accesa all'avvio senza zone aperte: la spengo", self.pump)
                await self._pump_stop()

        self._unsubs.append(
            async_call_later(self.hass, STARTUP_CLOSE_DELAY, _close_open_valves)
        )

    @callback
    def async_update_listeners(self) -> None:
        """Notifica le entità."""
        async_dispatcher_send(self.hass, self.signal)

    # ------------------------------------------------------------------
    # Calcoli
    # ------------------------------------------------------------------
    def weather_state(self) -> str | None:
        """Stato attuale dell'entità meteo."""
        entity_id = self.config.get(CONF_WEATHER)
        state = self.hass.states.get(entity_id) if entity_id else None
        return state.state if state else None

    def outdoor_temperature(self) -> float | None:
        """Temperatura esterna: sensore dedicato o attributo dell'entità meteo."""
        value = _float_state(self.hass, self.config.get(CONF_TEMPERATURE))
        if value is not None:
            return value
        entity_id = self.config.get(CONF_WEATHER)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is not None:
            try:
                return float(state.attributes.get("temperature"))
            except (TypeError, ValueError):
                return None
        return None

    def outdoor_humidity(self) -> float | None:
        """Umidità esterna: sensore dedicato o attributo dell'entità meteo."""
        value = _float_state(self.hass, self.config.get(CONF_HUMIDITY))
        if value is not None:
            return value
        entity_id = self.config.get(CONF_WEATHER)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is not None:
            try:
                return float(state.attributes.get("humidity"))
            except (TypeError, ValueError):
                return None
        return None

    # ------------------------------------------------------------------
    # Allarme terriccio secco
    # ------------------------------------------------------------------
    @property
    def dry_threshold(self) -> int:
        """Soglia di umidità del terriccio sotto cui scatta l'allarme (0 = spento)."""
        return int(self.config.get(CONF_DRY_THRESHOLD, DEFAULT_DRY_THRESHOLD))

    def _setup_dry_alarm(self) -> None:
        sensors = {z.moisture_sensor: z.zone_id for z in self.zones.values() if z.moisture_sensor}
        if not sensors or self.dry_threshold <= 0:
            return
        # Stato iniziale senza notificare (es. dopo un riavvio)
        for zone_id in sensors.values():
            moisture = self.zone_moisture(self.zones[zone_id])
            self.dry[zone_id] = moisture is not None and moisture < self.dry_threshold

        @callback
        def _changed(event: Event[EventStateChangedData]) -> None:
            zone_id = sensors.get(event.data["entity_id"])
            if zone_id in self.zones:
                self._check_dry(zone_id)

        self._unsubs.append(
            async_track_state_change_event(self.hass, list(sensors), _changed)
        )

    @callback
    def _check_dry(self, zone_id: str) -> None:
        zone = self.zones[zone_id]
        moisture = self.zone_moisture(zone)
        threshold = self.dry_threshold
        if moisture is None:
            return
        if moisture < threshold:
            if not self.dry.get(zone_id) and zone_id not in self._dry_timers:

                async def _confirm(_now: datetime) -> None:
                    self._dry_timers.pop(zone_id, None)
                    current = self.zone_moisture(zone)
                    if current is None or current >= threshold or self.dry.get(zone_id):
                        return
                    self.dry[zone_id] = True
                    self.async_update_listeners()
                    await self._notify(
                        tr(
                            self.hass,
                            "notify_dry",
                            zone=zone.name,
                            moisture=round(current),
                            threshold=threshold,
                        )
                    )

                self._dry_timers[zone_id] = async_call_later(self.hass, DRY_DELAY, _confirm)
            return
        if cancel := self._dry_timers.pop(zone_id, None):
            cancel()
        if self.dry.get(zone_id) and moisture >= threshold + DRY_HYSTERESIS:
            self.dry[zone_id] = False
            self.async_update_listeners()

    def zone_moisture(self, zone: ZoneConfig) -> float | None:
        """Umidità del terriccio della zona."""
        return _float_state(self.hass, zone.moisture_sensor)

    def system_formula(self) -> str:
        """Formula dell'impianto (predefinita se non impostata)."""
        return (self.config.get(CONF_FORMULA) or "").strip() or DEFAULT_FORMULA

    def zone_formula(self, zone: ZoneConfig) -> tuple[str, str]:
        """Formula usata per la zona e da dove viene (zone/system/default)."""
        if zone.formula:
            return zone.formula, "zone"
        custom = (self.config.get(CONF_FORMULA) or "").strip()
        if custom and custom != DEFAULT_FORMULA:
            return custom, "system"
        return DEFAULT_FORMULA, "default"

    def zone_variables(self, zone: ZoneConfig) -> dict[str, Any]:
        """Variabili a disposizione della formula per la zona."""
        return formula_variables(
            moisture=self.zone_moisture(zone),
            temperature=self.outdoor_temperature(),
            humidity=self.outdoor_humidity(),
            weather=self.weather_state(),
            raining=self.is_raining(),
            coefficient=zone.coefficient,
            flow_rate=zone.flow_rate,
            soil_volume=zone.soil_volume,
            exposure=zone.exposure,
            min_duration=zone.min_duration,
            max_duration=zone.max_duration,
            plants=zone.plants,
        )

    def calculated_minutes(self, zone: ZoneConfig) -> int:
        """Durata calcolata con la formula (personalizzata o predefinita).

        Se la formula personalizzata fallisce si usa quella predefinita e
        l'errore resta in formula_errors (mostrato dal sensore della zona).
        """
        formula, _source = self.zone_formula(zone)
        try:
            value = render_formula(self.hass, formula, self.zone_variables(zone))
        except FormulaError as err:
            message = str(err)
            if self.formula_errors.get(zone.zone_id) != message:
                _LOGGER.warning(
                    "Formula della zona %s non valida (%s): uso quella predefinita",
                    zone.name,
                    message,
                )
            self.formula_errors[zone.zone_id] = message
            return calculate_duration(
                self.zone_moisture(zone),
                self.outdoor_temperature(),
                self.weather_state(),
                coefficient=zone.coefficient,
                min_minutes=zone.min_duration,
                max_minutes=zone.max_duration,
            )
        self.formula_errors.pop(zone.zone_id, None)
        return clamp_minutes(value, zone.min_duration, zone.max_duration)

    def planned_minutes(self, zone: ZoneConfig) -> int:
        """Durata che verrebbe usata ora (timer manuale o formula + autoapprendimento)."""
        if self.manual_timer > 0:
            return self.manual_timer
        return self.learned_minutes(zone, self.calculated_minutes(zone))

    # ------------------------------------------------------------------
    # Autoapprendimento
    # ------------------------------------------------------------------
    @property
    def learn_target(self) -> float:
        """Umidità che la zona dovrebbe raggiungere dopo l'irrigazione."""
        return float(self.config.get(CONF_LEARN_TARGET, DEFAULT_LEARN_TARGET))

    def learning_active(self, zone: ZoneConfig) -> bool:
        """L'autoapprendimento è acceso e la zona ha un sensore di umidità."""
        return zone.learning and zone.moisture_sensor is not None

    def learned_factor(self, zone: ZoneConfig) -> float:
        """Fattore applicato ai minuti della zona (1 se l'apprendimento è spento)."""
        if not self.learning_active(zone):
            return 1.0
        return self.learning.factor(zone.zone_id)

    def learned_minutes(self, zone: ZoneConfig, minutes: int) -> int:
        """Minuti di formula o AI corretti dal fattore appreso."""
        factor = self.learned_factor(zone)
        if factor == 1.0:
            return minutes
        return apply_factor(minutes, factor, zone.min_duration, zone.max_duration)

    @callback
    def async_set_learning(self, zone_id: str, enabled: bool) -> None:
        """Accende o spegne l'autoapprendimento di una zona (dalla card)."""
        sub = self.entry.subentries[zone_id]
        data = dict(sub.data)
        if bool(data.get(CONF_ZONE_LEARNING, False)) == enabled:
            return
        data[CONF_ZONE_LEARNING] = enabled
        if not enabled:
            self._end_observation(zone_id)
        self.hass.config_entries.async_update_subentry(self.entry, sub, data=data)

    @callback
    def async_reset_learning(self, zone_id: str) -> None:
        """Riporta il fattore della zona a 1."""
        self._end_observation(zone_id)
        self.learning.reset(zone_id)
        if zone_id in self.zones:
            self.zones[zone_id] = self._with_measured_flow(self.zones[zone_id])
        self.async_update_listeners()

    @callback
    def _start_observation(self, zone: ZoneConfig, before: float | None) -> None:
        """Dopo l'irrigazione segue l'umidità della zona per qualche ora."""
        self._end_observation(zone.zone_id)
        current = self.zone_moisture(zone)
        obs: dict[str, Any] = {
            "before": before,
            "peak": current,
            "rained": self.is_raining(),
        }

        @callback
        def _changed(_event: Event[EventStateChangedData]) -> None:
            value = self.zone_moisture(zone)
            if value is not None and (obs["peak"] is None or value > obs["peak"]):
                obs["peak"] = value
            if self.is_raining():
                obs["rained"] = True

        async def _evaluate(_now: datetime) -> None:
            obs["timer"] = None
            self._finish_observation(zone.zone_id)

        obs["unsub"] = async_track_state_change_event(
            self.hass, [zone.moisture_sensor], _changed
        )
        obs["timer"] = async_call_later(self.hass, LEARN_WINDOW, _evaluate)
        self._observations[zone.zone_id] = obs

    @callback
    def _finish_observation(self, zone_id: str) -> None:
        obs = self._observations.get(zone_id)
        zone = self.zones.get(zone_id)
        if obs is None:
            return
        if zone is not None and self.is_raining():
            obs["rained"] = True
        self._end_observation(zone_id)
        if zone is None or not self.learning_active(zone):
            return
        if obs["rained"]:
            self.learning.skip(zone_id, "skipped_rain")
        elif obs["peak"] is None:
            self.learning.skip(zone_id, "skipped_no_data")
        else:
            result = self.learning.record(zone_id, obs["before"], obs["peak"], self.learn_target)
            _LOGGER.debug(
                "Autoapprendimento %s: picco %s%% (obiettivo %s%%), fattore %s",
                zone.name,
                obs["peak"],
                self.learn_target,
                result.factor,
            )
        self.async_update_listeners()

    @callback
    def _end_observation(self, zone_id: str) -> None:
        obs = self._observations.pop(zone_id, None)
        if obs is None:
            return
        if obs.get("unsub"):
            obs["unsub"]()
        if obs.get("timer"):
            obs["timer"]()

    def observing(self, zone_id: str) -> bool:
        """True se si sta osservando l'umidità della zona dopo un'irrigazione."""
        return zone_id in self._observations

    def rain_sensor_state(self) -> bool | None:
        """Cosa dice il sensore pioggia (None se non c'è o non risponde)."""
        entity_id = self.config.get(CONF_RAIN_SENSOR)
        state = self.hass.states.get(entity_id) if entity_id else None
        return sensor_says_rain(state.state if state else None)

    def is_raining(self) -> bool:
        """True se piove: decide il sensore pioggia, se non c'è (o non risponde) il meteo."""
        sensor = self.rain_sensor_state()
        if sensor is not None:
            return sensor
        return self.weather_state() in RAIN_STATES

    def rain_description(self) -> str:
        """Da dove arriva l'informazione sulla pioggia (per il registro)."""
        entity_id = self.config.get(CONF_RAIN_SENSOR)
        if entity_id and self.rain_sensor_state() is not None:
            state = self.hass.states.get(entity_id)
            return tr(self.hass, "block_rain_sensor_desc", sensor=state.name, state=state.state)
        return tr(self.hass, "block_rain_desc", weather=self.weather_state())

    # ------------------------------------------------------------------
    # Blocchi meteo: pioggia prevista, gelo, vento
    # ------------------------------------------------------------------
    @property
    def rain_forecast_hours(self) -> int:
        """Ore di previsione guardate dal blocco pioggia (0 = spento)."""
        return int(self.config.get(CONF_RAIN_FORECAST_HOURS, DEFAULT_RAIN_FORECAST_HOURS) or 0)

    @property
    def frost_temperature(self) -> float | None:
        """Sotto questa temperatura non si irriga (None = controllo spento)."""
        value = self.config.get(CONF_FROST_TEMP, DEFAULT_FROST_TEMP)
        return None if value is None else float(value)

    @property
    def wind_max(self) -> float:
        """Vento massimo in km/h (0 = controllo spento)."""
        return float(self.config.get(CONF_WIND_MAX, DEFAULT_WIND_MAX) or 0)

    def wind_speed(self) -> float | None:
        """Vento in km/h: sensore dedicato o, se manca o non risponde, entità meteo."""
        sensor = self.config.get(CONF_WIND_SENSOR)
        if sensor:
            value = wind_from_state(self.hass.states.get(sensor))
            if value is not None:
                return value
        weather = self.config.get(CONF_WEATHER)
        if weather:
            return wind_from_state(self.hass.states.get(weather), "wind_speed")
        return None

    def _num(self, value: float) -> str:
        """Numero leggibile nella lingua di sistema: intero o con un decimale."""
        text = str(int(value)) if float(value).is_integer() else f"{value:.1f}"
        return text.replace(".", ",") if language(self.hass) == "it" else text

    async def async_weather_block(self) -> Block | None:
        """Motivo per non irrigare adesso (oltre alla pioggia in corso), se c'è.

        Ogni controllo si salta se il dato manca.
        """
        rain_hours = self.rain_forecast_hours if self.rain_block else 0
        frost = self.frost_temperature
        wind_max = self.wind_max
        if rain_hours <= 0 and frost is None and wind_max <= 0:
            return None
        now = dt_util.utcnow()
        forecast = None
        if rain_hours > 0 or frost is not None:
            forecast = await async_hourly_forecast(self.hass, self.config.get(CONF_WEATHER))
        if rain_hours > 0 and (rain := rain_expected(forecast, rain_hours, now)):
            return Block("rain_forecast", {"hours": rain_hours, "at": rain["at"]})
        if frost is not None:
            low = min_temperature(
                self.outdoor_temperature(), forecast, FROST_FORECAST_HOURS, now
            )
            if low is not None and low < frost:
                return Block(
                    "frost", {"temperature": self._num(low), "threshold": self._num(frost)}
                )
        if wind_max > 0:
            wind = self.wind_speed()
            if wind is not None and wind > wind_max:
                return Block("wind", {"wind": self._num(wind), "threshold": self._num(wind_max)})
        return None

    def remaining_minutes(self) -> int:
        """Minuti rimanenti al termine del ciclo in corso."""
        if not self.running or not self.zone_runs:
            return 0
        end = max(run.ends_at for run in self.zone_runs.values())
        return max(0, int(round((end - dt_util.utcnow()).total_seconds() / 60)))

    @property
    def start_mode(self) -> str:
        """Riferimento dell'orario: alba, tramonto o orario fisso."""
        return str(self.config.get(CONF_START_MODE, DEFAULT_START_MODE))

    def _start_offset(self) -> timedelta:
        return timedelta(
            minutes=int(self.config.get(CONF_SUNSET_OFFSET, DEFAULT_SUNSET_OFFSET))
        )

    def _start_time(self) -> tuple[int, int]:
        raw = str(self.config.get(CONF_START_TIME) or DEFAULT_START_TIME)
        parsed = dt_util.parse_time(raw) or dt_util.parse_time(DEFAULT_START_TIME)
        return parsed.hour, parsed.minute

    def _start_spec(self, index: int) -> tuple[str, tuple[int, int], timedelta] | None:
        """Riferimento, orario fisso e scostamento della partenza `index` (0 o 1)."""
        if index == 0:
            return self.start_mode, self._start_time(), self._start_offset()
        mode = str(self.config.get(CONF_START2_MODE) or START2_OFF)
        if mode == START2_OFF:
            return None
        raw = str(self.config.get(CONF_START2_TIME) or DEFAULT_START2_TIME)
        parsed = dt_util.parse_time(raw) or dt_util.parse_time(DEFAULT_START2_TIME)
        try:
            offset = int(self.config.get(CONF_START2_OFFSET) or 0)
        except (TypeError, ValueError):
            offset = 0
        return mode, (parsed.hour, parsed.minute), timedelta(minutes=offset)

    @property
    def start_indexes(self) -> list[int]:
        """Partenze attive: la principale e, se accesa, la seconda."""
        return [i for i in (0, 1) if self._start_spec(i) is not None]

    def _track_starts(self) -> list[Callable[[], None]]:
        """Registra i trigger delle partenze programmate."""
        unsubs = []
        for index in self.start_indexes:
            mode, (hour, minute), offset = self._start_spec(index)  # type: ignore[misc]
            action = partial(self._handle_start, index)
            if mode == START_MODE_TIME:
                unsubs.append(
                    async_track_time_change(
                        self.hass, action, hour=hour, minute=minute, second=0
                    )
                )
            else:
                track = async_track_sunrise if mode == START_MODE_SUNRISE else async_track_sunset
                unsubs.append(track(self.hass, action, offset))
        return unsubs

    def start_on(self, day: Any, index: int = 0) -> datetime | None:
        """Orario di avvio (UTC) per un giorno locale, senza controllare la frequenza."""
        spec = self._start_spec(index)
        if spec is None:
            return None
        mode, (hour, minute), offset = spec
        if mode == START_MODE_TIME:
            local = datetime.combine(
                day, time(hour, minute), tzinfo=dt_util.get_default_time_zone()
            )
            return dt_util.as_utc(local)
        event = SUN_EVENT_SUNRISE if mode == START_MODE_SUNRISE else SUN_EVENT_SUNSET
        when = get_astral_event_date(self.hass, event, day)
        if when is None:
            return None
        return when + offset

    def zones_due(self, day: date) -> list[str]:
        """Zone da irrigare nel giorno (locale)."""
        return [zid for zid, zone in self.zones.items() if zone.irrigates_on(day)]

    def next_run(self, zone_id: str | None = None) -> datetime | None:
        """Prossima irrigazione programmata (UTC), dell'impianto o di una zona."""
        today = dt_util.now().date()
        now = dt_util.utcnow()
        for offset in range(15):
            day = today + timedelta(days=offset)
            if zone_id is None:
                if not self.zones_due(day):
                    continue
            elif zone_id not in self.zones or not self.zones[zone_id].irrigates_on(day):
                continue
            times = [self.start_on(day, index) for index in self.start_indexes]
            upcoming = [when for when in times if when is not None and when > now]
            if upcoming:
                return min(upcoming)
        return None

    @callback
    def refresh_zones(self) -> None:
        """Rilegge le zone (cambiata solo la programmazione: niente ricarica)."""
        self.zones = self._build_zones()
        self.async_update_listeners()

    def _build_zones(self) -> dict[str, ZoneConfig]:
        """Zone dalle subentry, con la portata tarata dove c'è un sensore di portata."""
        zones = {}
        for subentry_id, sub in self.entry.subentries.items():
            if sub.subentry_type != SUBENTRY_ZONE:
                continue
            zone = ZoneConfig.from_subentry(subentry_id, dict(sub.data))
            zones[subentry_id] = self._with_measured_flow(zone)
        return zones

    def _with_measured_flow(self, zone: ZoneConfig) -> ZoneConfig:
        data = self.learning.zones.get(zone.zone_id)
        if zone.flow_sensor and data and data.flow_samples > 0 and data.measured_flow:
            return replace(zone, flow_rate=data.measured_flow)
        return replace(zone, flow_rate=zone.configured_flow)

    @callback
    def async_set_schedule(
        self, zone_id: str, mode: str | None = None, days: list[str] | None = None
    ) -> None:
        """Cambia modalità e/o giorni di una zona (dalla card o da un'azione)."""
        sub = self.entry.subentries[zone_id]
        data = dict(sub.data)
        current = data.get(CONF_ZONE_SCHEDULE, DEFAULT_SCHEDULE)
        if days is not None:
            days = [d for d in WEEKDAYS if d in days]
            data[CONF_ZONE_DAYS] = days
            if mode is None:
                mode = SCHEDULE_DAYS if days else SCHEDULE_OFF
        if mode is not None:
            if mode == SCHEDULE_DAYS and not data.get(CONF_ZONE_DAYS):
                data[CONF_ZONE_DAYS] = list(DEFAULT_ZONE_DAYS)
            if mode == SCHEDULE_ALTERNATE and (
                current != SCHEDULE_ALTERNATE or not data.get(CONF_ZONE_ANCHOR)
            ):
                # Si parte da oggi: oggi sì, domani no, ...
                data[CONF_ZONE_ANCHOR] = dt_util.now().date().isoformat()
            data[CONF_ZONE_SCHEDULE] = mode
        if data != dict(sub.data):
            self.hass.config_entries.async_update_subentry(self.entry, sub, data=data)

    # ------------------------------------------------------------------
    # Analisi AI
    # ------------------------------------------------------------------
    @property
    def ai_configured(self) -> bool:
        """True se è stato scelto un provider AI."""
        return (self.config.get(CONF_AI_PROVIDER) or AI_NONE) != AI_NONE

    @property
    def ai_active(self) -> bool:
        """L'analisi AI decide i cicli."""
        return self.ai_configured and self.ai_enabled

    async def async_build_ai_context(self) -> dict[str, Any]:
        """Dati inviati al modello."""
        weather_entity = self.config.get(CONF_WEATHER)
        now = dt_util.now()
        return {
            "now": now.isoformat(timespec="minutes"),
            "location": {
                "latitude": round(self.hass.config.latitude, 1),
                "longitude": round(self.hass.config.longitude, 1),
            },
            "weather_now": {
                "condition": self.weather_state(),
                "temperature_c": self.outdoor_temperature(),
                "humidity_percent": self.outdoor_humidity(),
                "wind_kmh": self.wind_speed(),
            },
            "raining_now": self.is_raining(),
            "rain_last_hours": await async_rain_history(
                self.hass, weather_entity, rain_sensor=self.config.get(CONF_RAIN_SENSOR)
            ),
            "forecast_next_hours": await async_forecast(self.hass, weather_entity),
            "zones": [
                {
                    "index": index,
                    "name": zone.name,
                    "plants": zone.plants,
                    "soil_moisture_percent": self.zone_moisture(zone),
                    "soil_volume_liters": zone.soil_volume,
                    "exposure": zone.exposure,
                    "flow_rate_liters_per_minute": zone.flow_rate,
                    "min_minutes": zone.min_duration,
                    "max_minutes": zone.max_duration,
                    "formula_minutes": self.calculated_minutes(zone),
                    **self._recent_watering(zone.zone_id),
                }
                for index, zone in enumerate(self.zones.values(), start=1)
            ],
        }

    def _recent_watering(self, zone_id: str) -> dict[str, Any]:
        """Acqua data alla zona nelle ultime 24 ore (cicli e aperture manuali)."""
        now = dt_util.utcnow()
        liters = 0.0
        last: datetime | None = None
        for event in self.history.events_between(now - timedelta(hours=24), now):
            data = event.zones.get(zone_id) if event.kind != KIND_BLOCK else None
            if not data or not data.get("liters"):
                continue
            liters += float(data["liters"])
            if last is None or event.end_dt > last:
                last = event.end_dt
        return {
            "watered_last_24h_liters": round(liters, 1),
            "hours_since_last_watering": (
                round((now - last).total_seconds() / 3600, 1) if last else None
            ),
        }

    async def async_analyze(self) -> AiResult:
        """Chiede all'AI se e quanto irrigare. Solleva AiError se fallisce."""
        if not self.ai_configured:
            raise AiError("analisi AI non configurata")
        if not self.zones:
            raise AiError("nessuna zona configurata")
        async with self._ai_lock:
            try:
                context = await self.async_build_ai_context()
                prompt = build_prompt(
                    self.hass,
                    context,
                    self.hass.config.language or "en",
                    self.config.get(CONF_AI_INSTRUCTIONS),
                    self.config.get(CONF_AI_PROMPT),
                )
                data = await async_query(self.hass, self.config, prompt, len(self.zones))
                result = parse_result(
                    data, list(self.zones.values()), self.config[CONF_AI_PROVIDER]
                )
            except AiError as err:
                self.ai_error = str(err)
                self.ai_error_at = dt_util.utcnow()
                self.async_update_listeners()
                _LOGGER.warning("Analisi AI non riuscita: %s", err)
                raise
            self.ai_result = result
            self.ai_error = None
            self.async_update_listeners()
            return result

    # ------------------------------------------------------------------
    # Programmazione
    # ------------------------------------------------------------------
    @callback
    def _handle_start(self, index: int = 0, _now: datetime | None = None) -> None:
        due = self.zones_due(dt_util.now().date())
        if not due:
            return
        self.hass.async_create_task(self._async_scheduled_start(index, due))

    async def _async_scheduled_start(self, index: int, due: list[str]) -> None:
        """Partenza programmata; la seconda, con la soglia, solo se fa caldo."""
        if index == 1 and not await self.async_hot_enough():
            return
        await self.async_start(SOURCE_SCHEDULE, zone_ids=due)

    async def async_hot_enough(self) -> bool:
        """Seconda partenza: la massima prevista supera la soglia? Senza dati, sì."""
        threshold = self.config.get(CONF_START2_MIN_TEMP)
        if threshold in (None, ""):
            return True
        forecast = await async_hourly_forecast(self.hass, self.config.get(CONF_WEATHER))
        high = max_temperature(
            self.outdoor_temperature(), forecast, START2_HOT_HOURS, dt_util.utcnow()
        )
        if high is None or high >= float(threshold):
            return True
        _LOGGER.info(
            "Seconda partenza saltata: massima prevista %.1f °C sotto %.1f °C",
            high,
            float(threshold),
        )
        return False

    # ------------------------------------------------------------------
    # Avvio / arresto
    # ------------------------------------------------------------------
    async def async_start(
        self,
        source: str,
        duration: int | None = None,
        force: bool = False,
        zone_ids: list[str] | None = None,
    ) -> bool:
        """Avvia un ciclo (tutte le zone o solo `zone_ids`). False se non parte."""
        if self.running:
            _LOGGER.debug("Ciclo già in corso, avvio ignorato")
            return False
        if not self.zones:
            _LOGGER.warning("Nessuna zona configurata")
            return False
        if zone_ids is None:
            # Avvio manuale: tutte le zone tranne quelle spente
            zone_ids = [
                zid for zid, zone in self.zones.items() if zone.schedule != SCHEDULE_OFF
            ]
        if not zone_ids:
            _LOGGER.info("Tutte le zone sono spente: nessuna irrigazione")
            return False

        if self.rain_block and not force and self.is_raining():
            self.last_block = "rain"
            self.last_block_at = dt_util.utcnow()
            self.history.add_block(
                tr(self.hass, "block_rain"),
                self.rain_description(),
            )
            self.async_update_listeners()
            await self._notify(tr(self.hass, "notify_rain"))
            return False

        if not force and (block := await self.async_weather_block()) is not None:
            self.last_block = block.reason
            self.last_block_at = dt_util.utcnow()
            self.history.add_block(
                tr(self.hass, f"block_{block.reason}"),
                tr(self.hass, f"block_{block.reason}_desc", **block.values),
            )
            self.async_update_listeners()
            await self._notify(tr(self.hass, f"notify_{block.reason}", **block.values))
            return False

        durations: dict[str, int] = {}
        self.ai_last_used = False
        use_ai = duration is None and self.manual_timer <= 0 and self.ai_active
        if use_ai:
            try:
                result = await self.async_analyze()
            except AiError as err:
                on_error = self.config.get(CONF_AI_ON_ERROR, DEFAULT_AI_ON_ERROR)
                if on_error == AI_ON_ERROR_SKIP:
                    self.last_block = "ai_error"
                    self.last_block_at = dt_util.utcnow()
                    self.history.add_block(tr(self.hass, "block_ai_error"), str(err))
                    self.async_update_listeners()
                    await self._notify(tr(self.hass, "notify_ai_error_skip", error=err))
                    return False
                if on_error == AI_ON_ERROR_DISABLE:
                    self.ai_enabled = False
                    self.async_update_listeners()
                    await self._notify(tr(self.hass, "notify_ai_error_disable", error=err))
                else:
                    await self._notify(tr(self.hass, "notify_ai_error_formula", error=err))
            else:
                if not result.irrigate:
                    self.last_block = "ai"
                    self.last_block_at = dt_util.utcnow()
                    self.history.add_block(tr(self.hass, "block_ai"), result.reason)
                    self.async_update_listeners()
                    await self._notify(tr(self.hass, "notify_ai_skip", reason=result.reason))
                    return False
                durations = {
                    zone_id: self.learned_minutes(self.zones[zone_id], zr.minutes)
                    for zone_id, zr in result.zones.items()
                    if zr.minutes > 0
                    and zone_id in self.zones
                    and (zone_ids is None or zone_id in zone_ids)
                }
                self.ai_last_used = True

        if not self.ai_last_used:
            for zone_id, zone in self.zones.items():
                if zone_ids is not None and zone_id not in zone_ids:
                    continue
                minutes = duration if duration is not None else self.planned_minutes(zone)
                if minutes > 0:
                    durations[zone_id] = int(minutes)
        if not durations:
            return False

        self._learn_cycle = duration is None and self.manual_timer <= 0
        targets = self._liter_targets(durations) if self._learn_cycle else {}
        self._plan(durations, targets)
        titles = {SOURCE_SCHEDULE: "cycle_schedule", SOURCE_SERVICE: "cycle_service"}
        summary = tr(self.hass, titles.get(source, "cycle_manual"))
        note = None
        if self.ai_last_used and self.ai_result is not None:
            summary += " · AI"
            note = (
                tr(self.hass, "note_ai", reason=self.ai_result.reason)
                if self.ai_result.reason
                else None
            )
        elif duration is None and self.manual_timer > 0:
            note = tr(self.hass, "note_timer", minutes=self.manual_timer)
        self.history.cycle_started(
            summary,
            {zid: (self.zones[zid].name, mins) for zid, mins in durations.items()},
            note,
            flows={zid: self.zones[zid].flow_rate for zid in durations},
        )
        self.last_block = None
        self.running = True
        self.run_source = source
        self.async_update_listeners()

        details = ", ".join(
            f"{self.zones[zid].name}: "
            + (
                f"{liters_text(self.hass, run.liters_target)} L (~{mins} min)"
                if (run := self.zone_runs[zid]).liters_target
                else f"{mins} min"
            )
            for zid, mins in durations.items()
        )
        origin = " (AI)" if self.ai_last_used else ""
        await self.live.async_update(silent=False)
        await self._notify(tr(self.hass, "notify_started", origin=origin, details=details))

        self._run_task = self.entry.async_create_background_task(
            self.hass, self._async_run(), name=f"{DOMAIN}_run_{self.entry.entry_id}"
        )
        return True

    def _plan(
        self, durations: dict[str, int], targets: dict[str, float] | None = None
    ) -> None:
        """Calcola orari di inizio/fine di ogni zona."""
        now = dt_util.utcnow()
        sequential = self.config.get(CONF_RUN_MODE, DEFAULT_RUN_MODE) == RUN_MODE_SEQUENTIAL
        self.zone_runs = {
            zone_id: ZoneRun(
                minutes=minutes,
                starts_at=now,
                ends_at=now,
                liters_target=(targets or {}).get(zone_id),
            )
            for zone_id, minutes in durations.items()
        }
        # Orari stimati: in parallelo ogni zona da sola, in sequenza passata dopo passata
        if not sequential:
            for zone_id, run in self.zone_runs.items():
                zone = self.zones[zone_id]
                run.ends_at = now + timedelta(
                    minutes=run.minutes + zone.soak * (zone.passes - 1)
                )
            return
        clock = now
        for zone_id, index in self._sequence():
            zone, run = self.zones[zone_id], self.zone_runs[zone_id]
            if index > 0 and run.last_pass_end is not None:
                clock = max(clock, run.last_pass_end + timedelta(minutes=zone.soak))
            if index == 0:
                run.starts_at = clock
            clock += timedelta(minutes=run.minutes / zone.passes)
            run.last_pass_end = run.ends_at = clock
        for run in self.zone_runs.values():
            run.last_pass_end = None

    def _sequence(self) -> list[tuple[str, int]]:
        """Ordine delle passate in sequenza: prima passata di tutte le zone, poi la seconda..."""
        rounds = max((self.zones[zid].passes for zid in self.zone_runs), default=1)
        return [
            (zone_id, index)
            for index in range(rounds)
            for zone_id in self.zone_runs
            if index < self.zones[zone_id].passes
        ]

    # ------------------------------------------------------------------
    # Dose a litri
    # ------------------------------------------------------------------
    def liters_mode(self, zone: ZoneConfig) -> bool:
        """La zona irriga a litri: opzione accesa e sensore di portata che risponde."""
        meter = self._meters.get(zone.zone_id)
        return bool(zone.liters_dose and meter is not None and meter.available)

    def _liter_targets(self, durations: dict[str, int]) -> dict[str, float]:
        """Litri da erogare per le zone a litri (formula o AI; mai con un timer fisso)."""
        targets: dict[str, float] = {}
        for zone_id, minutes in durations.items():
            zone = self.zones.get(zone_id)
            if zone is None or not self.liters_mode(zone):
                continue
            liters = None
            if self.ai_last_used and self.ai_result is not None:
                ai_zone = self.ai_result.zones.get(zone_id)
                if ai_zone is not None and ai_zone.liters > 0:
                    # L'AI decide già in litri: si usano quelli, con l'eventuale fattore appreso
                    liters = ai_zone.liters * self.learned_factor(zone)
            if liters is None:
                liters = minutes * zone.flow_rate
            # Come a tempo: mai meno della durata minima né più della massima
            liters = min(max(liters, zone.min_duration * zone.flow_rate), zone.max_duration * zone.flow_rate)
            if liters > 0:
                targets[zone_id] = round(liters, 1)
        return targets

    def liters_done(self, zone_id: str) -> float | None:
        """Litri erogati finora dalla zona nell'apertura in corso (solo con il sensore)."""
        flow = self._flow.get(zone_id)
        if flow is None or "opened_at" not in flow:
            return None
        run = self.zone_runs.get(zone_id) if self.running else None
        prev = run.liters_prev if run is not None else 0.0
        return round(prev + flow.get("liters", 0.0), 1)

    async def _wait_liters(
        self,
        zone: ZoneConfig,
        run: ZoneRun,
        target: float,
        minutes: float,
        start: datetime,
        after: timedelta,
    ) -> None:
        """Tiene aperta la zona finché non arrivano i litri, o fino alla durata massima.

        Con più passate valgono litri e minuti della passata; `after` è il tempo
        delle passate che restano. Se il sensore smette di rispondere, la zona
        finisce a tempo (i minuti previsti), come se fosse una zona senza sensore.
        """
        cap = max(zone.max_duration, run.minutes) * 60 / zone.passes
        closed_since: datetime | None = None
        live_end = run.ends_at
        while True:
            await _sleep(LITERS_CHECK_INTERVAL)
            now = dt_util.utcnow()
            elapsed = (now - start).total_seconds()
            if elapsed >= cap:
                return  # sicurezza: durata massima della zona
            if self._is_open(zone.valve):
                closed_since = None
            else:
                closed_since = closed_since or now
                if (now - closed_since).total_seconds() >= LITERS_CLOSED_GRACE:
                    return  # chiusa da fuori (a mano, troppa acqua...)
            if self.history.is_open(zone.zone_id):
                self._count_zone(zone, now)
            flow = self._flow.get(zone.zone_id) or {}
            if not run.fallback and (
                not flow.get("measured_ok", False)
                or not self.liters_mode(zone)
                # Sensore che non vede acqua: meglio i minuti che restare aperti fino al massimo
                or self.water_problem.get(zone.zone_id) == "no_flow"
            ):
                run.fallback = True  # sensore perso: si finisce a tempo
                run.ends_at = start + timedelta(minutes=minutes) + after
                self.async_update_listeners()
                await self.live.async_update(silent=True)
            if run.fallback:
                if elapsed >= minutes * 60:
                    return
                continue
            done = flow.get("liters", 0.0)
            if done >= target:
                return
            if zone.flow_rate > 0:
                remaining = (target - done) / zone.flow_rate * 60
                run.ends_at = now + timedelta(seconds=min(remaining, cap - elapsed)) + after
            self.async_update_listeners()
            if abs((run.ends_at - live_end).total_seconds()) >= LITERS_LIVE_SHIFT:
                live_end = run.ends_at
                await self.live.async_update(silent=True)

    async def _async_run(self) -> None:
        sequential = self.config.get(CONF_RUN_MODE, DEFAULT_RUN_MODE) == RUN_MODE_SEQUENTIAL
        try:
            if sequential:
                await self._async_run_sequence(self._sequence())
            else:
                await asyncio.gather(
                    *(self._async_run_zone(zone_id) for zone_id in list(self.zone_runs))
                )
        except asyncio.CancelledError:
            raise
        except Exception:
            _LOGGER.exception("Errore durante il ciclo di irrigazione")
            await self._close_all()
        self._count_water()
        event = self.history.cycle_finished(interrupted=False)
        self.running = False
        self.last_run_end = dt_util.utcnow()
        self._run_task = None
        self.async_update_listeners()
        await self.live.async_finish(event, interrupted=False)
        await self._notify(tr(self.hass, "notify_finished"))
        self._apply_pending_reload()

    @callback
    def _apply_pending_reload(self) -> None:
        """Applica la configurazione salvata durante il ciclo appena finito."""
        if self.reload_pending:
            self.reload_pending = False
            _LOGGER.info("Ciclo finito: applico la nuova configurazione")
            self.hass.config_entries.async_schedule_reload(self.entry.entry_id)

    async def _async_run_zone(self, zone_id: str) -> None:
        """In parallelo: tutte le passate di una zona, con le pause in mezzo."""
        zone = self.zones[zone_id]
        for index in range(zone.passes):
            if index > 0:
                await _sleep(zone.soak * 60)
            await self._async_pass(zone_id, index)

    async def _async_run_sequence(self, items: list[tuple[str, int]]) -> None:
        """In sequenza: una passata alla volta; una zona aspetta la sua pausa."""
        for position, (zone_id, index) in enumerate(items):
            zone, run = self.zones[zone_id], self.zone_runs[zone_id]
            if index > 0 and run.last_pass_end is not None:
                wait = run.last_pass_end + timedelta(minutes=zone.soak) - dt_util.utcnow()
                if wait.total_seconds() > 0:
                    await _sleep(wait.total_seconds())
            nxt = items[position + 1] if position + 1 < len(items) else None
            await self._async_pass(zone_id, index, nxt)

    def _ready(self, item: tuple[str, int]) -> bool:
        """La passata può partire subito (prima passata, o pausa già finita)?"""
        zone_id, index = item
        run = self.zone_runs[zone_id]
        if index == 0 or run.last_pass_end is None:
            return True
        soak = timedelta(minutes=self.zones[zone_id].soak)
        return dt_util.utcnow() >= run.last_pass_end + soak

    async def _async_pass(
        self, zone_id: str, index: int, nxt: tuple[str, int] | None = None
    ) -> None:
        """Una passata: apre, aspetta minuti o litri della passata, chiude."""
        zone = self.zones[zone_id]
        run = self.zone_runs[zone_id]
        now = dt_util.utcnow()
        pass_minutes = run.minutes / zone.passes
        rest = zone.passes - index - 1
        after = timedelta(minutes=rest * (pass_minutes + zone.soak))
        if index == 0:
            run.starts_at = now
            run.moisture_before = self.zone_moisture(zone)
        run.ends_at = now + timedelta(minutes=pass_minutes) + after
        run.active = True
        self.async_update_listeners()
        await self._open_valve(zone.valve)
        try:
            if run.liters_target:
                await self._wait_liters(
                    zone, run, run.liters_target / zone.passes, pass_minutes, now, after
                )
            else:
                await _sleep(pass_minutes * 60)
        finally:
            run.active = False
            run.passes_done = index + 1
            run.done = run.passes_done >= zone.passes
        flow = self._flow.get(zone_id)
        if flow is not None and "opened_at" in flow:
            run.liters_prev += flow.get("liters", 0.0)
        if (
            nxt is not None
            and self.pump is not None
            and nxt[0] != zone_id
            and self._ready(nxt)
        ):
            # Con la pompa la passata dopo si apre prima che questa si chiuda,
            # così la pompa non si ferma e non riparte a ogni zona
            nxt_run = self.zone_runs[nxt[0]]
            nxt_run.active = True  # del ciclo, non un'apertura manuale
            if nxt[1] == 0:
                nxt_run.starts_at = dt_util.utcnow()
            await self._open_valve(self.zones[nxt[0]].valve)
        if self._is_open(zone.valve):
            await self._close_valve(zone.valve)
        run.last_pass_end = dt_util.utcnow()
        if run.done and self._learn_cycle and self.learning_active(zone):
            self._start_observation(zone, run.moisture_before)
        self.async_update_listeners()
        if any(not r.done for r in self.zone_runs.values()):
            await self.live.async_update(silent=True)

    async def async_stop(self, notify: bool = True) -> None:
        """Interrompe il ciclo in corso e chiude le valvole."""
        was_running = self.running
        task = self._run_task
        self._run_task = None
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        for run in self.zone_runs.values():
            run.active = False
        await self._close_all()
        self.running = False
        if was_running:
            self._count_water()
            event = self.history.cycle_finished(interrupted=True)
            self.last_run_end = dt_util.utcnow()
            await self.live.async_finish(event, interrupted=True)
        self.async_update_listeners()
        if was_running and notify:
            await self._notify(tr(self.hass, "notify_stopped"))
        self._apply_pending_reload()

    # ------------------------------------------------------------------
    # Valvole
    # ------------------------------------------------------------------
    def _is_open(self, entity_id: str) -> bool:
        state = self.hass.states.get(entity_id)
        return state is not None and state.state in OPEN_STATES

    @property
    def pump(self) -> str | None:
        """Pompa o valvola principale, se c'è (mai la valvola di una zona)."""
        pump = self.config.get(CONF_PUMP)
        if not pump or any(zone.valve == pump for zone in self.zones.values()):
            return None
        return str(pump)

    @property
    def pump_delay(self) -> float:
        """Secondi tra la valvola della zona e la pompa."""
        try:
            return max(0.0, float(self.config.get(CONF_PUMP_DELAY, DEFAULT_PUMP_DELAY)))
        except (TypeError, ValueError):
            return float(DEFAULT_PUMP_DELAY)

    def _zone_open(self, exclude: str | None = None) -> bool:
        """C'è una valvola di zona aperta (oltre a `exclude`)?"""
        return any(
            zone.valve != exclude
            and zone.valve not in self._closing
            and self._is_open(zone.valve)
            for zone in self.zones.values()
        )

    async def _pump_follow(self) -> None:
        """Accende la pompa dopo l'apertura di una zona (prima la valvola, poi la pompa)."""
        pump = self.pump
        if pump is None or self._is_open(pump):
            return
        async with self._pump_lock:
            await _sleep(self.pump_delay)
            if self._is_open(pump) or not self._zone_open():
                return  # già accesa, o la zona si è richiusa nel frattempo
            try:
                await self._open_valve(pump)
            except Exception:  # noqa: BLE001 - l'irrigazione va avanti lo stesso
                _LOGGER.warning("Accensione della pompa %s fallita", pump)

    async def _pump_stop(self) -> None:
        """Spegne la pompa, con gli stessi tentativi delle valvole."""
        pump = self.pump
        if pump is not None and self._is_open(pump):
            await self._close_entity(pump)

    async def _pump_stop_if_idle(self) -> None:
        """Nessuna zona aperta (es. chiusa a mano): la pompa si spegne."""
        async with self._pump_lock:
            if not self._zone_open():
                await self._pump_stop()

    async def _open_valve(self, entity_id: str) -> None:
        domain = entity_id.split(".", 1)[0]
        service = "open_valve" if domain == "valve" else "turn_on"
        await self.hass.services.async_call(
            domain, service, {"entity_id": entity_id}, blocking=True
        )

    async def _close_valve(self, entity_id: str) -> None:
        self._closing.add(entity_id)
        try:
            if (pump := self.pump) is not None:
                async with self._pump_lock:
                    if self._is_open(pump) and not self._zone_open(exclude=entity_id):
                        # Ultima zona aperta: prima la pompa, poi la valvola
                        await self._pump_stop()
                        await _sleep(self.pump_delay)
            self._closed_at[entity_id] = dt_util.utcnow()
            await self._close_entity(entity_id)
        finally:
            self._closing.discard(entity_id)

    async def _close_entity(self, entity_id: str) -> None:
        domain = entity_id.split(".", 1)[0]
        service = "close_valve" if domain == "valve" else "turn_off"
        for attempt in range(CLOSE_RETRIES):
            try:
                await self.hass.services.async_call(
                    domain, service, {"entity_id": entity_id}, blocking=True
                )
            except Exception:  # noqa: BLE001 - riproviamo comunque
                _LOGGER.warning("Chiusura di %s fallita (tentativo %s)", entity_id, attempt + 1)
            await _sleep(CLOSE_RETRY_DELAY)
            if not self._is_open(entity_id):
                return
        _LOGGER.error("Impossibile chiudere la valvola %s", entity_id)
        await self._notify(tr(self.hass, "notify_valve_stuck", valve=entity_id))

    async def _close_all(self) -> None:
        to_close = [z.valve for z in self.zones.values() if self._is_open(z.valve)]
        pump = self.pump
        try:
            if pump is not None:
                self._closing.update(to_close)
                async with self._pump_lock:
                    if self._is_open(pump):
                        await self._pump_stop()  # prima la pompa, poi le valvole
                        if to_close:
                            await _sleep(self.pump_delay)
            if to_close:
                await asyncio.gather(*(self._close_valve(v) for v in to_close))
        finally:
            self._closing.difference_update(to_close)

    # ------------------------------------------------------------------
    # Sicurezza per aperture manuali
    # ------------------------------------------------------------------
    @callback
    def _handle_valve_change(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data["entity_id"]
        new_state = event.data["new_state"]
        zone = self._zone_by_valve(entity_id)
        if zone is None or new_state is None:
            return
        is_open = new_state.state in OPEN_STATES
        run = self.zone_runs.get(zone.zone_id) if self.running else None
        by_cycle = run is not None and run.active

        if not is_open:
            if self.history.is_open(zone.zone_id):
                self._count_zone(zone, new_state.last_changed)
                self._flow_closed(zone, new_state.last_changed)
            manual_event = self.history.valve_closed(
                zone.zone_id, zone.name, zone.flow_rate, new_state.last_changed
            )
            if cancel := self._safety_timers.pop(entity_id, None):
                cancel()
            self.manual_close_at.pop(entity_id, None)
            if self.pump is not None and not self._zone_open():
                self.hass.async_create_task(self._pump_stop_if_idle())
            self.async_update_listeners()
            if not self.running and self.live.active:
                if any(self.history.is_open(z) for z in self.zones):
                    self.hass.async_create_task(self.live.async_update(silent=True))
                else:
                    self.hass.async_create_task(
                        self.live.async_finish(manual_event, interrupted=False)
                    )
            return

        closed_at = self._closed_at.get(entity_id)
        if (
            not by_cycle
            and closed_at is not None
            and (dt_util.utcnow() - closed_at).total_seconds() < BOUNCE_WINDOW
        ):
            # Rimbalzo dopo una nostra chiusura: non è un'apertura manuale.
            # Se fra poco risulta ancora aperta, la richiudiamo.
            _LOGGER.debug("%s: 'aperta' subito dopo la chiusura, ignorata", entity_id)

            async def _recheck(_now: datetime) -> None:
                run_now = self.zone_runs.get(zone.zone_id) if self.running else None
                if self._is_open(entity_id) and not (run_now and run_now.active):
                    _LOGGER.warning("%s ancora aperta dopo la chiusura: la richiudo", entity_id)
                    await self._close_valve(entity_id)

            self._unsubs.append(async_call_later(self.hass, BOUNCE_WINDOW, _recheck))
            return

        if self.pump is not None:
            self.hass.async_create_task(self._pump_follow())
        was_counting = self.history.is_open(zone.zone_id)
        self.history.valve_opened(zone.zone_id, new_state.last_changed, manual=not by_cycle)
        if not was_counting:
            self._flow_opened(zone, new_state.last_changed)
        if by_cycle or was_counting:
            return  # aperta dal ciclo, o già nota

        minutes = int(self.config.get(CONF_SAFETY_MINUTES, DEFAULT_SAFETY_MINUTES))
        if minutes > 0 and entity_id not in self._safety_timers:

            async def _safety_close(_now: datetime) -> None:
                self._safety_timers.pop(entity_id, None)
                if self._is_open(entity_id):
                    await self._close_valve(entity_id)
                    await self._notify(
                        tr(self.hass, "notify_safety", zone=zone.name, minutes=minutes)
                    )

            self._safety_timers[entity_id] = async_call_later(
                self.hass, minutes * 60, _safety_close
            )
            self.manual_close_at[entity_id] = dt_util.utcnow() + timedelta(minutes=minutes)
        self.async_update_listeners()
        if not self.running:
            self.hass.async_create_task(self.live.async_update(silent=self.live.active))

    # ------------------------------------------------------------------
    # Notifiche
    # ------------------------------------------------------------------
    async def _notify(self, message: str) -> None:
        services = self.config.get(CONF_NOTIFY) or []
        title = self.entry.title
        for service in services:
            domain, _, name = service.partition(".")
            if not name:
                domain, name = "notify", domain
            target = f"{domain}.{name}"
            try:
                if domain == "notify" and self.hass.states.get(target) is not None:
                    # Entità di notifica (Telegram, ntfy, email, telefono…): send_message
                    await self.hass.services.async_call(
                        "notify",
                        "send_message",
                        {"entity_id": target, "title": title, "message": message},
                        blocking=False,
                    )
                else:
                    # Azione di notifica classica: notify.pushover, notify.mobile_app_…
                    await self.hass.services.async_call(
                        domain, name, {"title": title, "message": message}, blocking=False
                    )
            except Exception:  # noqa: BLE001
                _LOGGER.warning("Notifica tramite %s fallita", service)
