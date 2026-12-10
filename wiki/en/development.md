## How the project is organized

Irrigazione AI is a custom integration in pure Python plus one JavaScript file for the cards. It has no external dependencies: the AI providers are called with Home Assistant's own HTTP client.

| Path | What it holds |
| --- | --- |
| `custom_components/irrigazione_ai/__init__.py` | Setup, card registration, actions (`start`, `stop`, `analyze`, `set_schedule`, `reset_learning`) |
| `controller.py` | The heart: scheduling, cycles, passes, valves and pump, weather blocks, liters, learning, notifications |
| `config_flow.py` | Wizard, options (*Configure*) and zone subentries |
| `const.py` | Every option key and default value |
| `calc.py`, `formula.py` | Default formula and the Jinja formula with its variables |
| `ai.py` | Prompt, the AI providers (AI Task, OpenAI, Anthropic, Gemini, Ollama) and the reading of the answer |
| `weather_guard.py` | Rain expected, frost and wind: reads the hourly forecast and skips what's missing |
| `learning.py` | Per-zone learned factor, stored in `.storage` |
| `flow.py` | Flow sensors: rate or total, unit conversion, counting liters |
| `history.py`, `calendar.py` | Log of cycles, manual openings and skipped cycles; the calendar entity |
| `live.py` | Live Activities (iOS) and Live Updates (Android) |
| `messages.py` | Notification, Live Activity and calendar texts, in Italian and English |
| `sensor.py`, `binary_sensor.py`, `switch.py`, `select.py`, `button.py` | The entities |
| `frontend/irrigazione-ai-card.js` | The four Lovelace cards |
| `strings.json`, `translations/` | Wizard and entity texts, **generated** by `scripts/gen_strings.py` |
| `tests/` | The tests (pytest) |
| `scripts/` | Texts generator, release notes, this wiki |

## Running the tests

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt
pytest -q
```

The tests use `pytest-homeassistant-custom-component` with fake valves, a fake clock and fake sensors: cycles, passes, pump, liters, weather, AI and Live Activities are all covered. GitHub runs them on every push, together with *hassfest* and the Marketplace check (`.github/workflows/validate.yml`).

## Wizard and entity texts

Don't edit `strings.json` or `translations/*.json` by hand: they are generated. Change the texts in `scripts/gen_strings.py` (Italian and English side by side), then run it from the integration folder:

```bash
cd custom_components/irrigazione_ai && python3 ../../scripts/gen_strings.py
```

## Documentation

Every new feature updates **both** READMEs (`README.md` in English and `README.it.md` in Italian) and the `## [Unreleased]` section of `CHANGELOG.md`. This wiki is generated from the READMEs and the wizard texts by `scripts/build_wiki.py` and published by `.github/workflows/wiki.yml` on every push to `main`: it never needs editing by hand. Pages written only for the wiki are in `wiki/`.

## Releases

1. Move the `[Unreleased]` entries under a new version heading in `CHANGELOG.md`, and set the same version in `manifest.json` and in `CARD_VERSION` (in `__init__.py` and in the card).
2. On GitHub, create a release with the tag `vX.Y.Z` on `main`.
3. The *Release notes* workflow fills the release notes from the changelog, and the Marketplace shows them to users a few hours later.

Versions follow `MAJOR.MINOR.PATCH`: a new feature raises MINOR, a fix raises PATCH. Documentation-only changes wait for the next feature.

## Reporting problems and contributing

Open an [issue](https://github.com/acaonweb/irrigazione-ai/issues) with the Home Assistant version, the integration version and, if you can, the log lines for `custom_components.irrigazione_ai` (*Settings → System → Logs*). Pull requests are welcome: keep new features optional and invisible to those who don't use them, add tests, and update both READMEs.
