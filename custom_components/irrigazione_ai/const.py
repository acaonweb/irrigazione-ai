"""Costanti per Irrigazione AI."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "irrigazione_ai"

# Tipo di subentry per le zone
SUBENTRY_ZONE: Final = "zone"

# --- Configurazione impianto (data/options) ---
CONF_WEATHER: Final = "weather_entity"
CONF_TEMPERATURE: Final = "temperature_sensor"
CONF_HUMIDITY: Final = "humidity_sensor"
CONF_START_MODE: Final = "start_mode"
CONF_START_TIME: Final = "start_time"
# Il nome della chiave resta "sunset_offset" per compatibilità: ora vale per alba e tramonto
CONF_SUNSET_OFFSET: Final = "sunset_offset"

START_MODE_SUNRISE: Final = "sunrise"
START_MODE_SUNSET: Final = "sunset"
START_MODE_TIME: Final = "time"
START_MODES: Final = [START_MODE_SUNSET, START_MODE_SUNRISE, START_MODE_TIME]
# Seconda partenza facoltativa (spenta di default)
CONF_START2_MODE: Final = "start2_mode"
CONF_START2_TIME: Final = "start2_time"
CONF_START2_OFFSET: Final = "start2_offset"
CONF_START2_MIN_TEMP: Final = "start2_min_temp"
START2_OFF: Final = "off"
START2_MODES: Final = [START2_OFF, START_MODE_SUNRISE, START_MODE_SUNSET, START_MODE_TIME]
DEFAULT_START2_TIME: Final = "07:00:00"
# "Solo se fa caldo": massima prevista nelle prossime ore
START2_HOT_HOURS: Final = 12
CONF_RUN_MODE: Final = "run_mode"
CONF_SAFETY_MINUTES: Final = "safety_minutes"
CONF_CLOSE_ON_STARTUP: Final = "close_on_startup"
CONF_PUMP: Final = "pump"
CONF_PUMP_DELAY: Final = "pump_delay"
CONF_WEEKLY_DAY: Final = "weekly_day"
CONF_TWICE_WEEKLY_DAYS: Final = "twice_weekly_days"
CONF_NOTIFY: Final = "notify_services"
CONF_RAIN_SENSOR: Final = "rain_sensor"
CONF_TIME_FORMAT: Final = "time_format"
CONF_DATE_FORMAT: Final = "date_format"
TIME_FORMATS: Final = ["auto", "24", "12"]
DATE_FORMATS: Final = ["auto", "dmy", "mdy", "ymd"]
CONF_DRY_THRESHOLD: Final = "dry_threshold"
DEFAULT_DRY_THRESHOLD: Final = 25
DRY_DELAY: Final = 300  # secondi sotto soglia prima dell'allarme
DRY_HYSTERESIS: Final = 3  # punti % sopra soglia per tornare "non secco"

# Blocchi meteo (oltre alla pioggia in corso). Ogni controllo si salta se il
# dato non c'è: l'irrigazione non si blocca mai per un dato mancante.
CONF_RAIN_FORECAST_HOURS: Final = "rain_forecast_hours"
DEFAULT_RAIN_FORECAST_HOURS: Final = 2  # 0 = spento
CONF_FROST_TEMP: Final = "frost_temperature"
DEFAULT_FROST_TEMP: Final = 3.0  # None = spento
CONF_WIND_MAX: Final = "wind_max"
DEFAULT_WIND_MAX: Final = 30  # km/h, 0 = spento
CONF_WIND_SENSOR: Final = "wind_sensor"
FROST_FORECAST_HOURS: Final = 3  # ore di previsione guardate per il gelo
RAIN_FORECAST_MM: Final = 0.5  # mm in un'ora per considerarla piovosa
RAIN_FORECAST_PROBABILITY: Final = 70  # % oltre cui un'ora è piovosa

# Autoapprendimento (per zona)
CONF_LEARN_TARGET: Final = "learn_target"
DEFAULT_LEARN_TARGET: Final = 60  # umidità % attesa dopo l'irrigazione
LEARN_TOLERANCE: Final = 5  # punti % entro cui il fattore non cambia
LEARN_WINDOW: Final = 3 * 3600  # secondi di osservazione dopo l'irrigazione
LEARN_MAX_STEP: Final = 0.15  # variazione massima del fattore per ciclo
LEARN_MIN_FACTOR: Final = 0.5
LEARN_MAX_FACTOR: Final = 2.0
SERVICE_RESET_LEARNING: Final = "reset_learning"

# Sensore di portata per zona (facoltativo)
FLOW_TAIL: Final = 120  # s dopo la chiusura in cui l'acqua conta ancora per la zona
FLOW_CHECK_DELAY: Final = 180  # s dopo l'apertura per il controllo "poca acqua"
FLOW_LOW_RATIO: Final = 0.2  # sotto il 20% dell'atteso: poca o niente acqua
FLOW_HIGH_RATIO: Final = 2.5  # oltre 2,5 volte l'atteso: troppa acqua, si chiude
# Prima della taratura la portata scritta nel form può essere molto lontana dal vero
FLOW_HIGH_RATIO_UNCALIBRATED: Final = 5.0
FLOW_HIGH_DELAY: Final = 60  # s dopo l'apertura per il controllo "troppa acqua"
FLOW_HIGH_MIN_LITERS: Final = 1.0  # sotto questo volume non si parla di eccesso
LEAK_LITERS: Final = 1.0  # litri a valvola chiusa per segnalare una perdita
LEAK_CLEAR: Final = 3600  # s senza acqua perché l'allarme perdita si spenga
FLOW_CAL_MIN_SECONDS: Final = 120  # aperture più brevi non tarano la portata
FLOW_CAL_ALPHA: Final = 0.3  # peso dell'ultima misura nella portata tarata
CONF_FORMULA: Final = "formula"

RUN_MODE_PARALLEL: Final = "parallel"
RUN_MODE_SEQUENTIAL: Final = "sequential"

# --- Configurazione zona (subentry data) ---
CONF_ZONE_NAME: Final = "name"
CONF_VALVE: Final = "valve"
CONF_MOISTURE: Final = "moisture_sensor"
CONF_FLOW_RATE: Final = "flow_rate"
CONF_MIN_DURATION: Final = "min_duration"
CONF_MAX_DURATION: Final = "max_duration"
CONF_COEFFICIENT: Final = "coefficient"
CONF_SOIL_VOLUME: Final = "soil_volume"
CONF_EXPOSURE: Final = "exposure"

EXPOSURES: Final = ["north", "south", "east", "west"]

# Pagine dove ottenere le credenziali di ogni servizio AI
AI_KEY_URLS: Final = {
    "openai": "https://platform.openai.com/api-keys",
    "anthropic": "https://platform.claude.com/settings/keys",
    "gemini": "https://aistudio.google.com/apikey",
    "ollama": "https://ollama.com/download",
    "ai_task": "https://www.home-assistant.io/integrations/ai_task/",
}

# --- Default ---
DEFAULT_NAME: Final = "Irrigazione"
DEFAULT_SUNSET_OFFSET: Final = 5
DEFAULT_START_MODE: Final = START_MODE_SUNSET
DEFAULT_START_TIME: Final = "21:00:00"
DEFAULT_RUN_MODE: Final = RUN_MODE_PARALLEL
DEFAULT_SAFETY_MINUTES: Final = 60
DEFAULT_CLOSE_ON_STARTUP: Final = True
DEFAULT_WEEKLY_DAY: Final = "sun"
DEFAULT_TWICE_WEEKLY_DAYS: Final = ["thu", "sun"]
DEFAULT_FLOW_RATE: Final = 0.726
DEFAULT_MIN_DURATION: Final = 15
DEFAULT_MAX_DURATION: Final = 120
DEFAULT_COEFFICIENT: Final = 1.0
DEFAULT_SOIL_VOLUME: Final = 100
DEFAULT_EXPOSURE: Final = "north"

# Formula predefinita (Jinja). Variabili: moisture, temperature, humidity,
# weather, weather_factor, coefficient, flow_rate, soil_volume, exposure,
# min_duration, max_duration. Il risultato viene sempre limitato tra
# min_duration e max_duration.
DEFAULT_FORMULA: Final = (
    "{{ (20 + 20 * (100 - moisture) / moisture + 20 * temperature / 25)"
    " * 0.9 * weather_factor * coefficient }}"
)

WEEKDAYS: Final = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

# --- Frequenza (select) ---
FREQ_OFF: Final = "off"
FREQ_WEEKLY: Final = "weekly"
FREQ_TWICE_WEEKLY: Final = "twice_weekly"
FREQ_DAILY: Final = "daily"
FREQUENCIES: Final = [FREQ_OFF, FREQ_WEEKLY, FREQ_TWICE_WEEKLY, FREQ_DAILY]
DEFAULT_FREQUENCY: Final = FREQ_TWICE_WEEKLY

# Programmazione per zona
CONF_ZONE_SCHEDULE: Final = "schedule"
CONF_PLANTS: Final = "plants"
CONF_ZONE_LEARNING: Final = "learning"
CONF_ZONE_FLOW_SENSOR: Final = "flow_sensor"
CONF_ZONE_LITERS_DOSE: Final = "liters_dose"
# Più passate (cycle & soak): la dose si divide, con una pausa fra una passata e l'altra
CONF_ZONE_PASSES: Final = "passes"
CONF_ZONE_SOAK: Final = "soak_minutes"
DEFAULT_SOAK_MINUTES: Final = 15
MAX_PASSES: Final = 6
LITERS_CHECK_INTERVAL: Final = 5  # s fra un controllo e l'altro dei litri erogati
LITERS_LIVE_SHIFT: Final = 120  # s di spostamento dell'ora di fine stimata per aggiornare la Live Activity
LITERS_CLOSED_GRACE: Final = 15  # s con la valvola chiusa da fuori prima di smettere di aspettare
CONF_ZONE_DAYS: Final = "days"
CONF_ZONE_ANCHOR: Final = "alternate_anchor"
SCHEDULE_OFF: Final = "off"
SCHEDULE_ALTERNATE: Final = "alternate"
SCHEDULE_DAYS: Final = "days"
SCHEDULE_DAILY: Final = "daily"
SCHEDULES: Final = [SCHEDULE_OFF, SCHEDULE_ALTERNATE, SCHEDULE_DAYS, SCHEDULE_DAILY]
DEFAULT_SCHEDULE: Final = SCHEDULE_DAYS
DEFAULT_ZONE_DAYS: Final = ["thu", "sun"]
SERVICE_SET_SCHEDULE: Final = "set_schedule"
ATTR_MODE: Final = "mode"
ATTR_DAYS: Final = "days"
# Dati della zona che si cambiano dalla card senza ricaricare l'integrazione
SCHEDULE_KEYS: Final = (
    CONF_ZONE_SCHEDULE,
    CONF_ZONE_DAYS,
    CONF_ZONE_ANCHOR,
    CONF_ZONE_LEARNING,
)

# --- Timer manuale (select) ---
MANUAL_TIMER_OPTIONS: Final = ["off", "15", "30", "60"]

# --- Origine di un ciclo ---
SOURCE_SCHEDULE: Final = "schedule"
SOURCE_MANUAL: Final = "manual"
SOURCE_SERVICE: Final = "service"

# --- Stato impianto ---
STATUS_IDLE: Final = "idle"
STATUS_RUNNING: Final = "running"
STATUS_BLOCKED: Final = "blocked"
STATUSES: Final = [STATUS_IDLE, STATUS_RUNNING, STATUS_BLOCKED]

# Stati meteo considerati "pioggia" per il blocco
RAIN_STATES: Final = frozenset(
    {"rainy", "pouring", "lightning-rainy", "snowy-rainy", "lightning", "hail"}
)

# Servizi
SERVICE_START: Final = "start"
SERVICE_STOP: Final = "stop"
ATTR_CONFIG_ENTRY_ID: Final = "config_entry_id"
ATTR_DURATION: Final = "duration"
ATTR_FORCE: Final = "force"

# Tentativi di chiusura valvola
CLOSE_RETRIES: Final = 3
CLOSE_RETRY_DELAY: Final = 2.0
# Dopo una chiusura comandata dall'integrazione, un "aperta" entro questi secondi
# è un rimbalzo del dispositivo (messaggio in ritardo), non un'apertura manuale
BOUNCE_WINDOW: Final = 10
# Attesa dopo l'avvio di HA prima di chiudere valvole rimaste aperte
STARTUP_CLOSE_DELAY: Final = 30.0
# Pompa o valvola principale: secondi tra valvola della zona e pompa
DEFAULT_PUMP_DELAY: Final = 5

# --- Analisi AI ---
CONF_AI_PROVIDER: Final = "ai_provider"
CONF_AI_TASK_ENTITY: Final = "ai_task_entity"
CONF_AI_API_KEY: Final = "ai_api_key"
CONF_AI_MODEL: Final = "ai_model"
CONF_AI_BASE_URL: Final = "ai_base_url"
CONF_AI_ON_ERROR: Final = "ai_on_error"
CONF_AI_INSTRUCTIONS: Final = "ai_instructions"
CONF_AI_PROMPT: Final = "ai_prompt"

AI_NONE: Final = "none"
AI_TASK: Final = "ai_task"
AI_OPENAI: Final = "openai"
AI_ANTHROPIC: Final = "anthropic"
AI_GEMINI: Final = "gemini"
AI_OLLAMA: Final = "ollama"
AI_PROVIDERS: Final = [AI_NONE, AI_TASK, AI_OPENAI, AI_ANTHROPIC, AI_GEMINI, AI_OLLAMA]
AI_API_PROVIDERS: Final = [AI_OPENAI, AI_ANTHROPIC, AI_GEMINI]

DEFAULT_AI_MODELS: Final = {
    AI_OPENAI: "gpt-4.1-mini",
    AI_ANTHROPIC: "claude-haiku-5-5",
    AI_GEMINI: "gemini-2.5-flash",
    AI_OLLAMA: "llama3.1",
}
DEFAULT_OLLAMA_URL: Final = "http://localhost:11434"

AI_ON_ERROR_SKIP: Final = "skip"
AI_ON_ERROR_FORMULA: Final = "formula"
AI_ON_ERROR_DISABLE: Final = "formula_disable"
AI_ON_ERROR_OPTIONS: Final = [AI_ON_ERROR_FORMULA, AI_ON_ERROR_DISABLE, AI_ON_ERROR_SKIP]
DEFAULT_AI_ON_ERROR: Final = AI_ON_ERROR_FORMULA

AI_TIMEOUT: Final = 90
AI_RAIN_HOURS: Final = 12
AI_FORECAST_HOURS: Final = 12

# Esito dell'analisi
AI_RESULT_IRRIGATE: Final = "irrigate"
AI_RESULT_SKIP: Final = "skip"
AI_RESULT_ERROR: Final = "error"
AI_RESULTS: Final = [AI_RESULT_IRRIGATE, AI_RESULT_SKIP, AI_RESULT_ERROR]

SERVICE_ANALYZE: Final = "analyze"
SOURCE_AI: Final = "ai"

# --- Notifiche / Live Activity ---
CONF_LIVE_DEVICES: Final = "live_devices"
CONF_LIVE_URL: Final = "live_url"
LIVE_CLEAR_DELAY: Final = 300
ZONE_NUMBERS: Final = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]

# Stati testuali di un sensore pioggia che significano "piove"
RAIN_SENSOR_WORDS: Final = frozenset(
    {"on", "true", "rain", "raining", "rainy", "wet", "pouring", "pioggia", "piove", "bagnato"}
)


def sensor_says_rain(state: str | None) -> bool | None:
    """Interpreta lo stato di un sensore pioggia: True, False o None se sconosciuto.

    binary_sensor: on = piove. Sensori numerici (mm/h, mm, intensità): > 0 = piove.
    Testo: parole come rain, raining, wet, pioggia.
    """
    if state is None or state in ("unknown", "unavailable", ""):
        return None
    try:
        return float(state) > 0
    except ValueError:
        return state.strip().lower() in RAIN_SENSOR_WORDS
