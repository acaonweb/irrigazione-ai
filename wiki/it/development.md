## Com'è organizzato il progetto

Irrigazione AI è un'integrazione personalizzata in puro Python più un file JavaScript per le card. Non ha dipendenze esterne: i fornitori AI si chiamano con il client HTTP di Home Assistant.

| Percorso | Cosa contiene |
| --- | --- |
| `custom_components/irrigazione_ai/__init__.py` | Avvio, registrazione delle card, servizi (`start`, `stop`, `analyze`, `set_schedule`, `reset_learning`) |
| `controller.py` | Il cuore: programmazione, cicli, passate, valvole e pompa, blocchi meteo, litri, apprendimento, notifiche |
| `config_flow.py` | Wizard, opzioni (*Configura*) e zone come sotto-voci |
| `const.py` | Tutte le chiavi delle opzioni e i valori predefiniti |
| `calc.py`, `formula.py` | Formula predefinita e formula Jinja con le sue variabili |
| `ai.py` | Prompt, fornitori AI (AI Task, OpenAI, Anthropic, Gemini, Ollama) e lettura della risposta |
| `weather_guard.py` | Pioggia prevista, gelo e vento: legge la previsione oraria e salta quello che manca |
| `learning.py` | Fattore appreso per zona, salvato in `.storage` |
| `flow.py` | Sensori di portata: portata o contatore, conversione delle unità, conteggio dei litri |
| `history.py`, `calendar.py` | Registro di cicli, aperture manuali e cicli saltati; l'entità calendario |
| `live.py` | Live Activity (iOS) e Live Update (Android) |
| `messages.py` | Testi di notifiche, Live Activity e calendario, in italiano e inglese |
| `sensor.py`, `binary_sensor.py`, `switch.py`, `select.py`, `button.py` | Le entità |
| `frontend/irrigazione-ai-card.js` | Le quattro card Lovelace |
| `strings.json`, `translations/` | Testi del wizard e delle entità, **generati** da `scripts/gen_strings.py` |
| `tests/` | I test (pytest) |
| `scripts/` | Generatore dei testi, note delle release, questa wiki |

## Eseguire i test

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt
pytest -q
```

I test usano `pytest-homeassistant-custom-component` con valvole, orologio e sensori finti: cicli, passate, pompa, litri, meteo, AI e Live Activity sono tutti coperti. GitHub li esegue a ogni push, insieme a *hassfest* e al controllo del Marketplace (`.github/workflows/validate.yml`).

## Testi del wizard e delle entità

Non si modificano a mano `strings.json` e `translations/*.json`: sono generati. I testi si cambiano in `scripts/gen_strings.py` (italiano e inglese affiancati), poi lo si esegue dalla cartella dell'integrazione:

```bash
cd custom_components/irrigazione_ai && python3 ../../scripts/gen_strings.py
```

## Documentazione

Ogni nuova funzione aggiorna **tutti e due** i README (`README.md` in inglese e `README.it.md` in italiano) e la sezione `## [Unreleased]` di `CHANGELOG.md`. Questa wiki è generata dai README e dai testi del wizard da `scripts/build_wiki.py` e pubblicata da `.github/workflows/wiki.yml` a ogni push su `main`: non va mai modificata a mano. Le pagine scritte solo per la wiki sono in `wiki/`.

## Release

1. Si spostano le voci di `[Unreleased]` sotto il titolo della nuova versione in `CHANGELOG.md`, e si mette la stessa versione in `manifest.json` e in `CARD_VERSION` (in `__init__.py` e nella card).
2. Su GitHub si crea una release con il tag `vX.Y.Z` su `main`.
3. Il workflow *Release notes* riempie le note dal changelog, e il Marketplace le mostra agli utenti qualche ora dopo.

Le versioni seguono `MAGGIORE.MINORE.CORREZIONE`: una funzione nuova alza MINORE, una correzione alza CORREZIONE. Le modifiche alla sola documentazione aspettano la funzione successiva.

## Segnalare problemi e contribuire

Apri una [issue](https://github.com/acaonweb/irrigazione-ai/issues) con la versione di Home Assistant, quella dell'integrazione e, se puoi, le righe del log di `custom_components.irrigazione_ai` (*Impostazioni → Sistema → Log*). Le pull request sono benvenute: le funzioni nuove devono essere facoltative e invisibili a chi non le usa, con i test, e con tutti e due i README aggiornati.
