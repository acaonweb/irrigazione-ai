"""Wizard di configurazione per Irrigazione AI."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from .ai import (
    DEFAULT_AI_PROMPT,
    AiAuthError,
    AiConnectionError,
    AiError,
    async_list_models,
    async_validate,
    build_prompt,
)
from .calc import clamp_minutes, formula_variables
from .const import (
    AI_API_PROVIDERS,
    AI_KEY_URLS,
    AI_NONE,
    AI_OLLAMA,
    AI_ON_ERROR_OPTIONS,
    AI_PROVIDERS,
    AI_TASK,
    CONF_AI_API_KEY,
    CONF_AI_BASE_URL,
    CONF_AI_INSTRUCTIONS,
    CONF_AI_MODEL,
    CONF_AI_ON_ERROR,
    CONF_AI_PROMPT,
    CONF_AI_PROVIDER,
    CONF_AI_TASK_ENTITY,
    CONF_CLOSE_ON_STARTUP,
    CONF_COEFFICIENT,
    CONF_DATE_FORMAT,
    CONF_DRY_THRESHOLD,
    CONF_EXPOSURE,
    CONF_FLOW_RATE,
    CONF_FORMULA,
    CONF_FROST_TEMP,
    CONF_HUMIDITY,
    CONF_LEARN_TARGET,
    CONF_LIVE_DEVICES,
    CONF_LIVE_URL,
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
    CONF_TIME_FORMAT,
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
    DATE_FORMATS,
    DEFAULT_AI_MODELS,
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
    DEFAULT_NAME,
    DEFAULT_OLLAMA_URL,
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
    EXPOSURES,
    MAX_PASSES,
    RAIN_STATES,
    RUN_MODE_PARALLEL,
    RUN_MODE_SEQUENTIAL,
    SCHEDULE_ALTERNATE,
    SCHEDULE_DAYS,
    SCHEDULE_OFF,
    SCHEDULES,
    START2_MODES,
    START2_OFF,
    START_MODES,
    SUBENTRY_ZONE,
    TIME_FORMATS,
    WEEKDAYS,
    sensor_says_rain,
)
from .controller import ZoneConfig, _float_state
from .flow import sensor_kind
from .formula import FormulaError, render_formula

# ----------------------------------------------------------------------
# Schemi
# ----------------------------------------------------------------------


def _system_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Sensori dell'impianto."""
    return vol.Schema(
        {
            vol.Optional(
                CONF_WEATHER, description={"suggested_value": defaults.get(CONF_WEATHER)}
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="weather")),
            vol.Optional(
                CONF_TEMPERATURE,
                description={"suggested_value": defaults.get(CONF_TEMPERATURE)},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="temperature")
            ),
            vol.Optional(
                CONF_HUMIDITY,
                description={"suggested_value": defaults.get(CONF_HUMIDITY)},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="humidity")
            ),
            vol.Optional(
                CONF_RAIN_SENSOR,
                description={"suggested_value": defaults.get(CONF_RAIN_SENSOR)},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["binary_sensor", "sensor"])
            ),
            vol.Optional(
                CONF_WIND_SENSOR,
                description={"suggested_value": defaults.get(CONF_WIND_SENSOR)},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="wind_speed")
            ),
        }
    )


def _mobile_devices(hass: HomeAssistant | None) -> list[str]:
    """Azioni notify delle app companion (iPhone, iPad, Android)."""
    if hass is None:
        return []
    services = hass.services.async_services().get("notify", {})
    return sorted(f"notify.{name}" for name in services if name.startswith("mobile_app_"))


def _schedule_schema(defaults: dict[str, Any], hass: HomeAssistant | None = None) -> vol.Schema:
    """Programmazione, sicurezza e notifiche."""
    devices = sorted(set(_mobile_devices(hass)) | set(defaults.get(CONF_LIVE_DEVICES, [])))
    return vol.Schema(
        {
            vol.Required(
                CONF_START_MODE,
                default=defaults.get(CONF_START_MODE, DEFAULT_START_MODE),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=START_MODES,
                    translation_key="start_mode",
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Required(
                CONF_START_TIME,
                default=defaults.get(CONF_START_TIME, DEFAULT_START_TIME),
            ): selector.TimeSelector(),
            vol.Required(
                CONF_SUNSET_OFFSET,
                default=defaults.get(CONF_SUNSET_OFFSET, DEFAULT_SUNSET_OFFSET),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=-180, max=240, step=1, unit_of_measurement="min",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_RUN_MODE, default=defaults.get(CONF_RUN_MODE, DEFAULT_RUN_MODE)
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[RUN_MODE_PARALLEL, RUN_MODE_SEQUENTIAL],
                    translation_key="run_mode",
                )
            ),
            vol.Required(
                CONF_SAFETY_MINUTES,
                default=defaults.get(CONF_SAFETY_MINUTES, DEFAULT_SAFETY_MINUTES),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=240, step=1, unit_of_measurement="min",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_CLOSE_ON_STARTUP,
                default=defaults.get(CONF_CLOSE_ON_STARTUP, DEFAULT_CLOSE_ON_STARTUP),
            ): selector.BooleanSelector(),
            # Seconda partenza: sezione chiusa finché è spenta
            vol.Optional(START2_SECTION): section(
                vol.Schema(
                    {
                        vol.Required(
                            CONF_START2_MODE,
                            default=defaults.get(CONF_START2_MODE, START2_OFF),
                        ): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=START2_MODES,
                                translation_key="start2_mode",
                                mode=selector.SelectSelectorMode.LIST,
                            )
                        ),
                        vol.Required(
                            CONF_START2_TIME,
                            default=defaults.get(CONF_START2_TIME, DEFAULT_START2_TIME),
                        ): selector.TimeSelector(),
                        vol.Required(
                            CONF_START2_OFFSET,
                            default=defaults.get(CONF_START2_OFFSET, 0),
                        ): selector.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=-180, max=240, step=1, unit_of_measurement="min",
                                mode=selector.NumberSelectorMode.BOX,
                            )
                        ),
                        vol.Optional(
                            CONF_START2_MIN_TEMP,
                            description={
                                "suggested_value": defaults.get(CONF_START2_MIN_TEMP)
                            },
                        ): selector.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=-10, max=50, step=0.5, unit_of_measurement="°C",
                                mode=selector.NumberSelectorMode.BOX,
                            )
                        ),
                    }
                ),
                {"collapsed": defaults.get(CONF_START2_MODE, START2_OFF) == START2_OFF},
            ),
            # Pompa: sezione chiusa, chi non ce l'ha vede solo il titolo
            vol.Optional(PUMP_SECTION): section(
                vol.Schema(
                    {
                        vol.Optional(
                            CONF_PUMP,
                            description={"suggested_value": defaults.get(CONF_PUMP)},
                        ): selector.EntitySelector(
                            selector.EntitySelectorConfig(domain=["switch", "valve"])
                        ),
                        vol.Required(
                            CONF_PUMP_DELAY,
                            default=defaults.get(CONF_PUMP_DELAY, DEFAULT_PUMP_DELAY),
                        ): selector.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=0, max=60, step=1, unit_of_measurement="s",
                                mode=selector.NumberSelectorMode.BOX,
                            )
                        ),
                    }
                ),
                {"collapsed": not defaults.get(CONF_PUMP)},
            ),
            vol.Optional(
                CONF_LIVE_DEVICES, default=defaults.get(CONF_LIVE_DEVICES, [])
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=devices, multiple=True, custom_value=True
                )
            ),
            vol.Optional(
                CONF_LIVE_URL,
                description={"suggested_value": defaults.get(CONF_LIVE_URL)},
            ): selector.TextSelector(),
            vol.Required(
                CONF_TIME_FORMAT, default=defaults.get(CONF_TIME_FORMAT, "auto")
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=TIME_FORMATS, translation_key="time_format"
                )
            ),
            vol.Required(
                CONF_DATE_FORMAT, default=defaults.get(CONF_DATE_FORMAT, "auto")
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=DATE_FORMATS, translation_key="date_format"
                )
            ),
            vol.Optional(
                CONF_NOTIFY, default=defaults.get(CONF_NOTIFY, [])
            ): selector.TextSelector(selector.TextSelectorConfig(multiple=True)),
            vol.Required(
                CONF_DRY_THRESHOLD,
                default=defaults.get(CONF_DRY_THRESHOLD, DEFAULT_DRY_THRESHOLD),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=90, step=1, unit_of_measurement="%",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_RAIN_FORECAST_HOURS,
                default=defaults.get(CONF_RAIN_FORECAST_HOURS, DEFAULT_RAIN_FORECAST_HOURS),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=12, step=1, unit_of_measurement="h",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Optional(
                CONF_FROST_TEMP,
                description={
                    "suggested_value": defaults.get(CONF_FROST_TEMP, DEFAULT_FROST_TEMP)
                },
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=-20, max=15, step=0.5, unit_of_measurement="°C",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_WIND_MAX, default=defaults.get(CONF_WIND_MAX, DEFAULT_WIND_MAX)
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=150, step=1, unit_of_measurement="km/h",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_LEARN_TARGET,
                default=defaults.get(CONF_LEARN_TARGET, DEFAULT_LEARN_TARGET),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=20, max=90, step=1, unit_of_measurement="%",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
        }
    )


def _zone_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Dati di una zona."""
    return vol.Schema(
        {
            vol.Required(
                CONF_ZONE_NAME, default=defaults.get(CONF_ZONE_NAME, vol.UNDEFINED)
            ): selector.TextSelector(),
            vol.Required(
                CONF_VALVE, default=defaults.get(CONF_VALVE, vol.UNDEFINED)
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["switch", "valve"])
            ),
            vol.Optional(
                CONF_MOISTURE,
                description={"suggested_value": defaults.get(CONF_MOISTURE)},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="moisture")
            ),
            vol.Required(
                CONF_FLOW_RATE, default=defaults.get(CONF_FLOW_RATE, DEFAULT_FLOW_RATE)
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0.001, max=1000, step=0.001, unit_of_measurement="L/min",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_MIN_DURATION,
                default=defaults.get(CONF_MIN_DURATION, DEFAULT_MIN_DURATION),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1, max=240, step=1, unit_of_measurement="min",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_MAX_DURATION,
                default=defaults.get(CONF_MAX_DURATION, DEFAULT_MAX_DURATION),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1, max=240, step=1, unit_of_measurement="min",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_COEFFICIENT,
                default=defaults.get(CONF_COEFFICIENT, DEFAULT_COEFFICIENT),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0.1, max=3, step=0.05, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Required(
                CONF_SOIL_VOLUME,
                default=defaults.get(CONF_SOIL_VOLUME, DEFAULT_SOIL_VOLUME),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1, max=100000, step=1, unit_of_measurement="L",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_EXPOSURE, default=defaults.get(CONF_EXPOSURE, DEFAULT_EXPOSURE)
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(options=EXPOSURES, translation_key="exposure")
            ),
            vol.Optional(
                CONF_PLANTS,
                description={"suggested_value": defaults.get(CONF_PLANTS)},
            ): selector.TextSelector(),
            vol.Required(
                CONF_ZONE_SCHEDULE,
                default=defaults.get(CONF_ZONE_SCHEDULE, DEFAULT_SCHEDULE),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=SCHEDULES,
                    translation_key="schedule",
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Optional(
                CONF_ZONE_DAYS, default=list(defaults.get(CONF_ZONE_DAYS, DEFAULT_ZONE_DAYS))
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=WEEKDAYS, multiple=True, translation_key="weekday"
                )
            ),
            vol.Required(
                CONF_ZONE_LEARNING, default=bool(defaults.get(CONF_ZONE_LEARNING, False))
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_ZONE_FLOW_SENSOR,
                description={"suggested_value": defaults.get(CONF_ZONE_FLOW_SENSOR)},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
            vol.Required(
                CONF_ZONE_LITERS_DOSE,
                default=bool(defaults.get(CONF_ZONE_LITERS_DOSE, False)),
            ): selector.BooleanSelector(),
            # Più passate: sezione chiusa finché la zona fa una passata sola
            vol.Optional(PASSES_SECTION): section(
                vol.Schema(
                    {
                        vol.Required(
                            CONF_ZONE_PASSES, default=int(defaults.get(CONF_ZONE_PASSES) or 1)
                        ): selector.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=1, max=MAX_PASSES, step=1,
                                mode=selector.NumberSelectorMode.BOX,
                            )
                        ),
                        vol.Required(
                            CONF_ZONE_SOAK,
                            default=int(defaults.get(CONF_ZONE_SOAK) or DEFAULT_SOAK_MINUTES),
                        ): selector.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=1, max=180, step=1, unit_of_measurement="min",
                                mode=selector.NumberSelectorMode.BOX,
                            )
                        ),
                    }
                ),
                {"collapsed": int(defaults.get(CONF_ZONE_PASSES) or 1) <= 1},
            ),
            vol.Optional(
                CONF_FORMULA,
                description={"suggested_value": defaults.get(CONF_FORMULA)},
            ): selector.TemplateSelector(),
        }
    )


def _formula_schema(current: str | None) -> vol.Schema:
    """Editor della formula dell'impianto."""
    return vol.Schema(
        {
            vol.Required(
                CONF_FORMULA, default=current or DEFAULT_FORMULA
            ): selector.TemplateSelector(),
        }
    )


def _inputs(hass: HomeAssistant, system: dict[str, Any]) -> tuple[float | None, float | None, str | None]:
    """Temperatura, umidità e meteo attuali (come li legge il motore)."""
    weather_id = system.get(CONF_WEATHER)
    weather = hass.states.get(weather_id) if weather_id else None
    temperature = _float_state(hass, system.get(CONF_TEMPERATURE))
    humidity = _float_state(hass, system.get(CONF_HUMIDITY))
    if weather is not None:
        if temperature is None:
            try:
                temperature = float(weather.attributes.get("temperature"))
            except (TypeError, ValueError):
                temperature = None
        if humidity is None:
            try:
                humidity = float(weather.attributes.get("humidity"))
            except (TypeError, ValueError):
                humidity = None
    return temperature, humidity, weather.state if weather else None


def _zone_variables(hass: HomeAssistant, system: dict[str, Any], zone: ZoneConfig) -> dict[str, Any]:
    temperature, humidity, weather = _inputs(hass, system)
    rain_entity = system.get(CONF_RAIN_SENSOR)
    rain_state = hass.states.get(rain_entity) if rain_entity else None
    raining = sensor_says_rain(rain_state.state if rain_state else None)
    if raining is None:
        raining = weather in RAIN_STATES
    return formula_variables(
        moisture=_float_state(hass, zone.moisture_sensor),
        temperature=temperature,
        humidity=humidity,
        weather=weather,
        raining=raining,
        coefficient=zone.coefficient,
        flow_rate=zone.flow_rate,
        soil_volume=zone.soil_volume,
        exposure=zone.exposure,
        min_duration=zone.min_duration,
        max_duration=zone.max_duration,
        plants=zone.plants,
    )


def _check_formula(
    hass: HomeAssistant,
    formula: str,
    system: dict[str, Any],
    zones: list[dict[str, Any]],
    *,
    only_without_own: bool = False,
) -> list[tuple[str, int, float]]:
    """Calcola la formula per ogni zona. Solleva FormulaError se fallisce.

    Ritorna (nome zona, minuti limitati, valore grezzo).
    """
    results: list[tuple[str, int, float]] = []
    for data in zones:
        zone = ZoneConfig.from_subentry("preview", data)
        if only_without_own and zone.formula:
            continue
        value = render_formula(hass, formula, _zone_variables(hass, system, zone))
        results.append(
            (zone.name, clamp_minutes(value, zone.min_duration, zone.max_duration), value)
        )
    return results


def _preview_text(results: list[tuple[str, int, float]]) -> str:
    """Anteprima in markdown."""
    if not results:
        return "-"
    lines = []
    for name, minutes, raw in results:
        extra = "" if round(raw) == minutes else f" (formula: {raw:.1f})"
        lines.append(f"- **{name}**: {minutes} min{extra}")
    return "\n".join(lines)


def _clean_zone(
    user_input: dict[str, Any], previous: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Normalizza i numeri (il selettore restituisce float) e la programmazione."""
    data = dict(user_input)
    data.update(data.pop(PASSES_SECTION, None) or {})
    data[CONF_ZONE_PASSES] = min(MAX_PASSES, max(1, int(data.get(CONF_ZONE_PASSES) or 1)))
    data[CONF_ZONE_SOAK] = max(1, int(data.get(CONF_ZONE_SOAK) or DEFAULT_SOAK_MINUTES))
    previous = previous or {}
    data[CONF_ZONE_DAYS] = [d for d in WEEKDAYS if d in data.get(CONF_ZONE_DAYS, [])]
    plants = (data.get(CONF_PLANTS) or "").strip()
    if plants:
        data[CONF_PLANTS] = plants
    else:
        data.pop(CONF_PLANTS, None)
    schedule = data.get(CONF_ZONE_SCHEDULE, DEFAULT_SCHEDULE)
    if schedule == SCHEDULE_DAYS and not data[CONF_ZONE_DAYS]:
        data[CONF_ZONE_SCHEDULE] = SCHEDULE_OFF
    if schedule == SCHEDULE_ALTERNATE:
        keep = previous.get(CONF_ZONE_SCHEDULE) == SCHEDULE_ALTERNATE and previous.get(
            CONF_ZONE_ANCHOR
        )
        data[CONF_ZONE_ANCHOR] = (
            previous[CONF_ZONE_ANCHOR] if keep else dt_util.now().date().isoformat()
        )
    else:
        data.pop(CONF_ZONE_ANCHOR, None)
    data[CONF_ZONE_NAME] = data[CONF_ZONE_NAME].strip()
    for key in (CONF_MIN_DURATION, CONF_MAX_DURATION):
        data[key] = int(data[key])
    data[CONF_SOIL_VOLUME] = float(data[CONF_SOIL_VOLUME])
    data[CONF_ZONE_LEARNING] = bool(data.get(CONF_ZONE_LEARNING, False))
    if not data.get(CONF_ZONE_FLOW_SENSOR):
        data.pop(CONF_ZONE_FLOW_SENSOR, None)
    data[CONF_ZONE_LITERS_DOSE] = bool(data.get(CONF_ZONE_LITERS_DOSE, False))
    formula = (data.get(CONF_FORMULA) or "").strip()
    if formula:
        data[CONF_FORMULA] = formula
    else:
        data.pop(CONF_FORMULA, None)
    return data


def _validate_zone(
    user_input: dict[str, Any],
    used_valves: set[str],
    hass: HomeAssistant | None = None,
    system: dict[str, Any] | None = None,
    placeholders: dict[str, str] | None = None,
) -> dict[str, str]:
    errors: dict[str, str] = {}
    formula = (user_input.get(CONF_FORMULA) or "").strip()
    if formula and hass is not None:
        try:
            _check_formula(hass, formula, system or {}, [_clean_zone(user_input)])
        except FormulaError as err:
            errors[CONF_FORMULA] = "formula_invalid"
            if placeholders is not None:
                placeholders["error"] = str(err)
    if not user_input[CONF_ZONE_NAME].strip():
        errors[CONF_ZONE_NAME] = "name_required"
    if user_input[CONF_VALVE] in used_valves:
        errors[CONF_VALVE] = "valve_in_use"
    if int(user_input[CONF_MIN_DURATION]) > int(user_input[CONF_MAX_DURATION]):
        errors[CONF_MAX_DURATION] = "min_greater_than_max"
    flow_sensor = user_input.get(CONF_ZONE_FLOW_SENSOR)
    if flow_sensor and hass is not None:
        state = hass.states.get(flow_sensor)
        # Un sensore non disponibile adesso si accetta: l'unità si legge quando torna
        if (
            state is not None
            and state.state not in ("unavailable", "unknown")
            and sensor_kind(state) is None
        ):
            errors[CONF_ZONE_FLOW_SENSOR] = "flow_sensor_unit"
    if user_input.get(CONF_ZONE_LITERS_DOSE) and not flow_sensor:
        errors[CONF_ZONE_LITERS_DOSE] = "liters_dose_needs_sensor"
    return errors


PUMP_SECTION = "pump_settings"
PASSES_SECTION = "passes_settings"
START2_SECTION = "second_start"


def _flat_pump(user_input: dict[str, Any]) -> dict[str, Any]:
    """Porta i campi delle sezioni (pompa, seconda partenza) al livello delle altre opzioni."""
    data = dict(user_input)
    for key in (START2_SECTION, PUMP_SECTION):
        data.update(data.pop(key, None) or {})
    return data


def _pump_errors(user_input: dict[str, Any], valves: set[str]) -> dict[str, str]:
    """La pompa non può essere la valvola di una zona."""
    pump = _flat_pump(user_input).get(CONF_PUMP)
    if pump and pump in valves:
        return {"base": "pump_is_zone_valve"}
    return {}


def _clean_schedule(user_input: dict[str, Any]) -> dict[str, Any]:
    data = _flat_pump(user_input)
    data[CONF_SUNSET_OFFSET] = int(data.get(CONF_SUNSET_OFFSET, DEFAULT_SUNSET_OFFSET))
    data.setdefault(CONF_START_MODE, DEFAULT_START_MODE)
    start_time = str(data.get(CONF_START_TIME) or DEFAULT_START_TIME)
    if start_time.count(":") == 1:
        start_time += ":00"
    data[CONF_START_TIME] = start_time
    data[CONF_SAFETY_MINUTES] = int(data[CONF_SAFETY_MINUTES])
    data[CONF_START2_MODE] = data.get(CONF_START2_MODE) or START2_OFF
    start2 = str(data.get(CONF_START2_TIME) or DEFAULT_START2_TIME)
    if start2.count(":") == 1:
        start2 += ":00"
    data[CONF_START2_TIME] = start2
    data[CONF_START2_OFFSET] = int(data.get(CONF_START2_OFFSET) or 0)
    # Campo vuoto = la seconda partenza vale sempre (si salva None)
    hot = data.get(CONF_START2_MIN_TEMP)
    data[CONF_START2_MIN_TEMP] = None if hot in (None, "") else float(hot)
    data[CONF_PUMP_DELAY] = int(data.get(CONF_PUMP_DELAY, DEFAULT_PUMP_DELAY))
    if not data.get(CONF_PUMP):
        data.pop(CONF_PUMP, None)  # campo svuotato = niente pompa
    data[CONF_NOTIFY] = [s.strip() for s in data.get(CONF_NOTIFY, []) if s.strip()]
    data[CONF_DRY_THRESHOLD] = int(data.get(CONF_DRY_THRESHOLD, DEFAULT_DRY_THRESHOLD))
    data[CONF_RAIN_FORECAST_HOURS] = int(
        data.get(CONF_RAIN_FORECAST_HOURS, DEFAULT_RAIN_FORECAST_HOURS)
    )
    data[CONF_WIND_MAX] = int(data.get(CONF_WIND_MAX, DEFAULT_WIND_MAX))
    data[CONF_LEARN_TARGET] = int(data.get(CONF_LEARN_TARGET, DEFAULT_LEARN_TARGET))
    # Campo vuoto = controllo del gelo spento (si salva None, non il default)
    frost = data.get(CONF_FROST_TEMP)
    data[CONF_FROST_TEMP] = None if frost in (None, "") else float(frost)
    data[CONF_LIVE_DEVICES] = [
        d if d.startswith("notify.") else f"notify.{d}"
        for d in (x.strip() for x in data.get(CONF_LIVE_DEVICES, []))
        if d
    ]
    url = (data.get(CONF_LIVE_URL) or "").strip()
    if url:
        data[CONF_LIVE_URL] = url
    else:
        data.pop(CONF_LIVE_URL, None)
    return data


AI_KEYS = (
    CONF_AI_PROMPT,
    CONF_AI_PROVIDER,
    CONF_AI_TASK_ENTITY,
    CONF_AI_API_KEY,
    CONF_AI_MODEL,
    CONF_AI_BASE_URL,
    CONF_AI_ON_ERROR,
    CONF_AI_INSTRUCTIONS,
)


def _ai_provider_schema(current: str | None) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_AI_PROVIDER, default=current or AI_NONE): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=AI_PROVIDERS,
                    translation_key="ai_provider",
                    mode=selector.SelectSelectorMode.LIST,
                )
            )
        }
    )


def _ai_access_schema(provider: str, defaults: dict[str, Any]) -> vol.Schema:
    """Primo passo del servizio AI: chiave API o indirizzo di Ollama."""
    fields: dict[Any, Any] = {}
    if provider in AI_API_PROVIDERS:
        fields[
            vol.Required(CONF_AI_API_KEY, default=defaults.get(CONF_AI_API_KEY, vol.UNDEFINED))
        ] = selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
        )
    if provider == AI_OLLAMA:
        fields[
            vol.Required(
                CONF_AI_BASE_URL, default=defaults.get(CONF_AI_BASE_URL, DEFAULT_OLLAMA_URL)
            )
        ] = selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.URL))
    return vol.Schema(fields)


def _ai_behaviour_fields(defaults: dict[str, Any]) -> dict[Any, Any]:
    """Campi comuni a tutti i servizi: errore, note, prompt."""
    return {
        vol.Required(
            CONF_AI_ON_ERROR, default=defaults.get(CONF_AI_ON_ERROR, DEFAULT_AI_ON_ERROR)
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=AI_ON_ERROR_OPTIONS, translation_key="ai_on_error"
            )
        ),
        vol.Optional(
            CONF_AI_INSTRUCTIONS,
            description={"suggested_value": defaults.get(CONF_AI_INSTRUCTIONS)},
        ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
        vol.Optional(
            CONF_AI_PROMPT, default=defaults.get(CONF_AI_PROMPT) or DEFAULT_AI_PROMPT
        ): selector.TemplateSelector(),
    }


def _ai_task_schema(defaults: dict[str, Any]) -> vol.Schema:
    """AI Task: l'entità sceglie già il modello, tutto in un passo."""
    fields: dict[Any, Any] = {
        vol.Required(
            CONF_AI_TASK_ENTITY, default=defaults.get(CONF_AI_TASK_ENTITY, vol.UNDEFINED)
        ): selector.EntitySelector(selector.EntitySelectorConfig(domain="ai_task"))
    }
    fields.update(_ai_behaviour_fields(defaults))
    return vol.Schema(fields)


def _ai_model_schema(
    provider: str, defaults: dict[str, Any], models: list[tuple[str, str]]
) -> vol.Schema:
    """Secondo passo: il modello (tendina da scegliere o scrivere) e il resto."""
    model = defaults.get(CONF_AI_MODEL)
    if not model or defaults.get(CONF_AI_PROVIDER) != provider:
        model = DEFAULT_AI_MODELS.get(provider, "")
    if models:
        options = [selector.SelectOptionDict(value=v, label=label) for v, label in models]
        if model and model not in {v for v, _l in models}:
            options.insert(0, selector.SelectOptionDict(value=model, label=model))
        model_selector: Any = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=options, custom_value=True, mode=selector.SelectSelectorMode.DROPDOWN
            )
        )
    else:
        # Elenco non disponibile: si scrive a mano, come prima
        model_selector = selector.TextSelector()
    fields: dict[Any, Any] = {vol.Required(CONF_AI_MODEL, default=model): model_selector}
    fields.update(_ai_behaviour_fields(defaults))
    return vol.Schema(fields)


SAMPLE_CONTEXT: dict[str, Any] = {
    "now": "2026-07-15T20:30+02:00",
    "weather_now": {"condition": "sunny", "temperature_c": 28, "humidity_percent": 45},
    "rain_last_hours": {"hours": 12, "rain_hours": 0, "rain_percent": 0, "rained": False},
    "forecast_next_hours": [],
    "zones": [
        {
            "index": 1,
            "name": "Zona",
            "plants": "rosmarino e lavanda",
            "soil_moisture_percent": 35,
            "soil_volume_liters": 100,
            "exposure": "south",
            "flow_rate_liters_per_minute": 0.726,
            "min_minutes": 15,
            "max_minutes": 120,
            "formula_minutes": 40,
        }
    ],
}


def _clean_prompt(data: dict[str, Any]) -> dict[str, Any]:
    """Il prompt uguale al predefinito non si salva (così riceve i miglioramenti)."""
    prompt = (data.get(CONF_AI_PROMPT) or "").strip()
    if not prompt or prompt == DEFAULT_AI_PROMPT.strip():
        data.pop(CONF_AI_PROMPT, None)
    else:
        data[CONF_AI_PROMPT] = prompt
    return data


class _AiStepsMixin:
    """Passi AI condivisi da wizard e opzioni.

    Chi la usa definisce `_ai` (dict di lavoro), `_ai_defaults()` e
    `async_step_finish()`.
    """

    _ai: dict[str, Any]

    def _ai_defaults(self) -> dict[str, Any]:
        return {}

    async def async_step_ai(self, user_input: dict[str, Any] | None = None):
        """Scelta del provider AI."""
        if user_input is not None:
            provider = user_input[CONF_AI_PROVIDER]
            self._ai = {CONF_AI_PROVIDER: provider}
            if provider == AI_NONE:
                return await self.async_step_finish()
            return await self.async_step_ai_details()
        current = self._ai.get(CONF_AI_PROVIDER) or self._ai_defaults().get(CONF_AI_PROVIDER)
        return self.async_show_form(
            step_id="ai",
            data_schema=_ai_provider_schema(current),
            description_placeholders={f"{k}_url": v for k, v in AI_KEY_URLS.items()},
        )

    def _ai_placeholders(self, provider: str) -> dict[str, str]:
        placeholders = {"error": "", "provider": provider, "key_url": AI_KEY_URLS.get(provider, "")}
        placeholders["key_label"] = placeholders["key_url"].split("://")[-1].removeprefix("www.")
        return placeholders

    async def async_step_ai_details(self, user_input: dict[str, Any] | None = None):
        """Accesso al servizio: chiave API o indirizzo (per AI Task, tutto qui)."""
        provider = self._ai[CONF_AI_PROVIDER]
        if provider == AI_TASK:
            return await self._async_ai_settings("ai_details", user_input)
        errors: dict[str, str] = {}
        placeholders = self._ai_placeholders(provider)
        if user_input is not None:
            access = {CONF_AI_PROVIDER: provider}
            for key in (CONF_AI_API_KEY, CONF_AI_BASE_URL):
                if isinstance(user_input.get(key), str):
                    access[key] = user_input[key].strip()
            try:
                self._models = await async_list_models(self.hass, access)
            except AiAuthError as err:
                errors["base"] = "invalid_auth"
                placeholders["error"] = str(err)
            except AiConnectionError as err:
                errors["base"] = "cannot_connect"
                placeholders["error"] = str(err)
            except AiError:
                # Elenco illeggibile: il modello si scriverà a mano
                self._models = []
            if not errors:
                self._ai = access
                return await self.async_step_ai_model()
        defaults = {**self._ai_defaults(), **(user_input or {})}
        return self.async_show_form(
            step_id="ai_details",
            data_schema=_ai_access_schema(provider, defaults),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_ai_model(self, user_input: dict[str, Any] | None = None):
        """Modello dalla tendina e comportamento, verificati con una richiesta di prova."""
        return await self._async_ai_settings("ai_model", user_input)

    async def _async_ai_settings(self, step_id: str, user_input: dict[str, Any] | None):
        provider = self._ai[CONF_AI_PROVIDER]
        errors: dict[str, str] = {}
        placeholders = self._ai_placeholders(provider)
        if user_input is not None:
            candidate = _clean_prompt({**self._ai, **user_input})
            if isinstance(candidate.get(CONF_AI_MODEL), str):
                candidate[CONF_AI_MODEL] = candidate[CONF_AI_MODEL].strip()
            try:
                build_prompt(
                    self.hass,
                    SAMPLE_CONTEXT,
                    self.hass.config.language or "en",
                    candidate.get(CONF_AI_INSTRUCTIONS),
                    candidate.get(CONF_AI_PROMPT),
                )
            except AiError as err:
                errors[CONF_AI_PROMPT] = "prompt_invalid"
                placeholders["error"] = str(err)
        if user_input is not None and not errors:
            try:
                await async_validate(self.hass, candidate)
            except AiAuthError as err:
                errors["base"] = "invalid_auth"
                placeholders["error"] = str(err)
            except AiConnectionError as err:
                errors["base"] = "cannot_connect"
                placeholders["error"] = str(err)
            except AiError as err:
                errors["base"] = "ai_failed"
                placeholders["error"] = str(err)
            else:
                self._ai = candidate
                return await self.async_step_finish()
        defaults = {**self._ai_defaults(), **(user_input or {})}
        schema = (
            _ai_task_schema(defaults)
            if provider == AI_TASK
            else _ai_model_schema(provider, defaults, getattr(self, "_models", []))
        )
        return self.async_show_form(
            step_id=step_id, data_schema=schema, errors=errors, description_placeholders=placeholders
        )


# ----------------------------------------------------------------------
# Flusso principale
# ----------------------------------------------------------------------


class IrrigazioneConfigFlow(_AiStepsMixin, ConfigFlow, domain=DOMAIN):
    """Wizard: impianto -> zone -> programmazione -> formula."""

    VERSION = 1

    def __init__(self) -> None:
        """Inizializza il wizard."""
        self._name: str = DEFAULT_NAME
        self._system: dict[str, Any] = {}
        self._zones: list[dict[str, Any]] = []
        self._schedule: dict[str, Any] = {}
        self._formula: str = DEFAULT_FORMULA
        self._preview: str = ""
        self._ai: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Opzioni modificabili dopo la creazione."""
        return IrrigazioneOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Le zone sono subentry."""
        return {SUBENTRY_ZONE: ZoneSubentryFlow}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Passo 1: impianto."""
        if user_input is not None:
            name = user_input.pop(CONF_NAME).strip() or DEFAULT_NAME
            self._async_abort_entries_match({CONF_NAME: name})
            self._name = name
            self._system = user_input
            return await self.async_step_zone()

        schema = vol.Schema(
            {vol.Required(CONF_NAME, default=DEFAULT_NAME): selector.TextSelector()}
        ).extend(_system_schema({}).schema)
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_zone(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Passo 2: una zona."""
        errors: dict[str, str] = {}
        placeholders = {"count": str(len(self._zones) + 1), "error": ""}
        if user_input is not None:
            used = {z[CONF_VALVE] for z in self._zones}
            errors = _validate_zone(user_input, used, self.hass, self._system, placeholders)
            if not errors:
                self._zones.append(_clean_zone(user_input))
                return await self.async_step_zone_menu()
        return self.async_show_form(
            step_id="zone",
            data_schema=self.add_suggested_values_to_schema(
                _zone_schema({}), user_input or {}
            ),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_zone_menu(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Altra zona o programmazione?"""
        return self.async_show_menu(
            step_id="zone_menu",
            menu_options=["zone", "schedule"],
            description_placeholders={
                "zones": ", ".join(z[CONF_ZONE_NAME] for z in self._zones)
            },
        )

    async def async_step_schedule(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Passo 3: programmazione."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _pump_errors(user_input, {z[CONF_VALVE] for z in self._zones})
            if not errors:
                self._schedule = _clean_schedule(user_input)
                return await self.async_step_formula()
        return self.async_show_form(
            step_id="schedule",
            data_schema=self.add_suggested_values_to_schema(
                _schedule_schema({}, self.hass), user_input or {}
            ),
            errors=errors,
        )

    async def async_step_formula(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Passo 4: formula della durata."""
        errors: dict[str, str] = {}
        placeholders = {"error": ""}
        if user_input is not None:
            formula = user_input[CONF_FORMULA].strip() or DEFAULT_FORMULA
            try:
                results = _check_formula(
                    self.hass, formula, self._system, self._zones, only_without_own=True
                )
            except FormulaError as err:
                errors[CONF_FORMULA] = "formula_invalid"
                placeholders["error"] = str(err)
            else:
                self._formula = formula
                self._preview = _preview_text(results)
                return await self.async_step_formula_preview()
        return self.async_show_form(
            step_id="formula",
            data_schema=_formula_schema(
                user_input[CONF_FORMULA] if user_input else self._formula
            ),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_formula_preview(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Anteprima: conferma o torna all'editor."""
        return self.async_show_menu(
            step_id="formula_preview",
            menu_options=["ai", "formula"],
            description_placeholders={"preview": self._preview},
        )

    async def async_step_finish(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Crea l'impianto con le zone."""
        options = {
            **self._system,
            **self._schedule,
            CONF_FORMULA: self._formula,
            **self._ai,
        }
        return self.async_create_entry(
            title=self._name,
            data={CONF_NAME: self._name},
            options=options,
            subentries=[
                {
                    "subentry_type": SUBENTRY_ZONE,
                    "data": zone,
                    "title": zone[CONF_ZONE_NAME],
                    "unique_id": zone[CONF_VALVE],
                }
                for zone in self._zones
            ],
        )


# ----------------------------------------------------------------------
# Opzioni (impianto + programmazione + formula)
# ----------------------------------------------------------------------


class IrrigazioneOptionsFlow(_AiStepsMixin, OptionsFlow):
    """Modifica sensori, programmazione e formula."""

    def __init__(self) -> None:
        """Inizializza."""
        self._options: dict[str, Any] = {}
        self._preview: str = ""
        self._ai: dict[str, Any] = {}

    def _ai_defaults(self) -> dict[str, Any]:
        return {k: v for k, v in self.config_entry.options.items() if k in AI_KEYS}

    def _zones(self) -> list[dict[str, Any]]:
        return [
            dict(sub.data)
            for sub in self.config_entry.subentries.values()
            if sub.subentry_type == SUBENTRY_ZONE
        ]

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Sensori e programmazione."""
        errors: dict[str, str] = {}
        if user_input is not None:
            valves = {z.get(CONF_VALVE) for z in self._zones()}
            errors = _pump_errors(user_input, valves)
            if not errors:
                self._options = _clean_schedule(user_input)
                return await self.async_step_formula()
        current = {**self.config_entry.options, **_flat_pump(user_input or {})}
        schema = _system_schema(current).extend(_schedule_schema(current, self.hass).schema)
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)

    async def async_step_formula(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Editor della formula."""
        errors: dict[str, str] = {}
        placeholders = {"error": ""}
        if user_input is not None:
            formula = user_input[CONF_FORMULA].strip() or DEFAULT_FORMULA
            try:
                results = _check_formula(
                    self.hass, formula, self._options, self._zones(), only_without_own=True
                )
            except FormulaError as err:
                errors[CONF_FORMULA] = "formula_invalid"
                placeholders["error"] = str(err)
            else:
                self._options[CONF_FORMULA] = formula
                self._preview = _preview_text(results)
                return await self.async_step_formula_preview()
        current = (
            user_input[CONF_FORMULA]
            if user_input
            else self._options.get(CONF_FORMULA)
            or self.config_entry.options.get(CONF_FORMULA)
        )
        return self.async_show_form(
            step_id="formula",
            data_schema=_formula_schema(current),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_formula_preview(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Anteprima: salva o torna all'editor."""
        return self.async_show_menu(
            step_id="formula_preview",
            menu_options=["ai", "formula"],
            description_placeholders={"preview": self._preview},
        )

    async def async_step_finish(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Salva."""
        options = {k: v for k, v in self._options.items() if k not in AI_KEYS}
        return self.async_create_entry(data={**options, **self._ai})


# ----------------------------------------------------------------------
# Zone (subentry)
# ----------------------------------------------------------------------


class ZoneSubentryFlow(ConfigSubentryFlow):
    """Aggiunge o modifica una zona."""

    def _used_valves(self, exclude: str | None = None) -> set[str]:
        entry = self._get_entry()
        return {
            sub.data[CONF_VALVE]
            for sub_id, sub in entry.subentries.items()
            if sub.subentry_type == SUBENTRY_ZONE and sub_id != exclude
        }

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Nuova zona."""
        errors: dict[str, str] = {}
        placeholders = {"error": ""}
        if user_input is not None:
            errors = _validate_zone(
                user_input,
                self._used_valves(),
                self.hass,
                dict(self._get_entry().options),
                placeholders,
            )
            if not errors:
                data = _clean_zone(user_input)
                return self.async_create_entry(
                    title=data[CONF_ZONE_NAME], data=data, unique_id=data[CONF_VALVE]
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                _zone_schema({}), user_input or {}
            ),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Modifica una zona esistente."""
        subentry = self._get_reconfigure_subentry()
        errors: dict[str, str] = {}
        placeholders = {"error": ""}
        if user_input is not None:
            errors = _validate_zone(
                user_input,
                self._used_valves(subentry.subentry_id),
                self.hass,
                dict(self._get_entry().options),
                placeholders,
            )
            if not errors:
                data = _clean_zone(user_input, dict(subentry.data))
                return self.async_update_and_abort(
                    self._get_entry(),
                    subentry,
                    title=data[CONF_ZONE_NAME],
                    data=data,
                    unique_id=data[CONF_VALVE],
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_zone_schema(user_input or dict(subentry.data)),
            errors=errors,
            description_placeholders=placeholders,
        )
