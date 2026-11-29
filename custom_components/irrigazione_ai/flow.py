"""Sensori di portata facoltativi, uno per zona.

Due tipi, riconosciuti da soli dall'unità di misura:
- portata istantanea (L/min, L/h, m³/h, gal/min...): i litri si ottengono
  integrando la portata nel tempo;
- contatore (L, m³, gal, ft³...) che sale sempre: i litri sono la differenza
  fra due letture.

Internamente tutto è in litri e L/min. Se il sensore manca o non risponde,
chi lo usa torna alla stima minuti × portata della zona.
"""

from __future__ import annotations

from datetime import datetime

from homeassistant.core import HomeAssistant, State
from homeassistant.util import dt as dt_util

KIND_RATE = "rate"
KIND_TOTAL = "total"

# Unità di portata -> fattore verso L/min
_RATE_UNITS: dict[str, float] = {
    "l/min": 1.0,
    "lpm": 1.0,
    "l/h": 1 / 60,
    "lph": 1 / 60,
    "l/s": 60.0,
    "ml/s": 0.06,
    "ml/min": 0.001,
    "m³/h": 1000 / 60,
    "m3/h": 1000 / 60,
    "m³/min": 1000.0,
    "m3/min": 1000.0,
    "m³/s": 60000.0,
    "m3/s": 60000.0,
    "gal/min": 3.785411784,
    "gpm": 3.785411784,
    "gal/h": 3.785411784 / 60,
    "gph": 3.785411784 / 60,
    "gal/d": 3.785411784 / 1440,
    "ft³/min": 28.316846592,
    "ft3/min": 28.316846592,
    "cfm": 28.316846592,
}

# Unità di volume -> fattore verso litri
_VOLUME_UNITS: dict[str, float] = {
    "l": 1.0,
    "ml": 0.001,
    "m³": 1000.0,
    "m3": 1000.0,
    "gal": 3.785411784,
    "ft³": 28.316846592,
    "ft3": 28.316846592,
    "ccf": 2831.6846592,
    "mcf": 28316.846592,
    "fl. oz.": 0.0295735296,
}

RATE_DEVICE_CLASSES = ("volume_flow_rate",)
TOTAL_DEVICE_CLASSES = ("water", "volume")


def _unit(state: State) -> str:
    return str(state.attributes.get("unit_of_measurement") or "").strip().lower()


def sensor_kind(state: State | None) -> str | None:
    """Tipo del sensore dall'unità (o dalla classe), None se non si capisce."""
    if state is None:
        return None
    unit = _unit(state)
    if unit in _RATE_UNITS:
        return KIND_RATE
    if unit in _VOLUME_UNITS:
        return KIND_TOTAL
    device_class = state.attributes.get("device_class")
    if device_class in RATE_DEVICE_CLASSES:
        return KIND_RATE
    if device_class in TOTAL_DEVICE_CLASSES:
        return KIND_TOTAL
    return None


def to_liters_per_minute(value: float, unit: str) -> float | None:
    """Portata in L/min (None se l'unità non è nota)."""
    factor = _RATE_UNITS.get(unit.strip().lower())
    return None if factor is None else value * factor


def to_liters(value: float, unit: str) -> float | None:
    """Volume in litri (None se l'unità non è nota)."""
    factor = _VOLUME_UNITS.get(unit.strip().lower())
    return None if factor is None else value * factor


def reading(state: State | None) -> tuple[str, float] | None:
    """(tipo, valore in L/min o litri) dallo stato, None se non è una lettura valida."""
    kind = sensor_kind(state)
    if kind is None or state is None:
        return None
    try:
        value = float(state.state)
    except (TypeError, ValueError):
        return None
    unit = _unit(state)
    if kind == KIND_RATE:
        converted = to_liters_per_minute(value, unit or "l/min")
        return None if converted is None else (kind, max(0.0, converted))
    converted = to_liters(value, unit or "l")
    return None if converted is None else (kind, converted)


class FlowMeter:
    """Litri misurati da un sensore, come contatore che sale sempre.

    `cumulative` sale con l'acqua passata da quando il contatore esiste (in
    memoria): per i sensori di portata si integra la portata nel tempo, per i
    contatori si sommano le differenze fra letture (un azzeramento del
    contatore non conta come acqua).
    """

    def __init__(self, hass: HomeAssistant, entity_id: str) -> None:
        """Inizializza."""
        self.hass = hass
        self.entity_id = entity_id
        self.kind: str | None = None
        self.cumulative = 0.0
        self.available = False
        self._rate: float | None = None  # ultima portata nota (L/min)
        self._reading: float | None = None  # ultima lettura del contatore (L)
        self._last: datetime | None = None
        # Il sensore non ha risposto almeno una volta dall'ultimo take()
        self._gap = True
        self._taken = 0.0

    def update(self, now: datetime | None = None) -> None:
        """Legge lo stato attuale e aggiorna il contatore interno."""
        now = now or dt_util.utcnow()
        value = reading(self.hass.states.get(self.entity_id))
        if self._last is not None and self._rate is not None:
            seconds = max(0.0, (now - self._last).total_seconds())
            self.cumulative += self._rate * seconds / 60
        if value is None:
            self.available = False
            self._gap = True
            self._rate = None
        else:
            self.kind, number = value
            self.available = True
            if self.kind == KIND_RATE:
                self._rate = number
            else:
                self._rate = None
                if self._reading is not None and number >= self._reading:
                    self.cumulative += number - self._reading
                self._reading = number
        self._last = now

    def take(self, now: datetime | None = None) -> tuple[float, bool]:
        """Litri dall'ultimo take(); il secondo valore è False se nel frattempo il sensore non ha risposto."""
        self.update(now)
        liters = max(0.0, self.cumulative - self._taken)
        self._taken = self.cumulative
        ok = not self._gap and self.available
        self._gap = not self.available
        return liters, ok

    def mark(self, now: datetime | None = None) -> None:
        """Da qui si ricomincia a contare (apertura della valvola)."""
        self.update(now)
        self._taken = self.cumulative
        self._gap = not self.available
