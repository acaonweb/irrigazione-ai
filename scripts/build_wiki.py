"""Costruisce le pagine della Wiki di GitHub dai README e dai testi del wizard.

Uso:  python3 scripts/build_wiki.py <cartella di uscita>

La Wiki non si scrive a mano: si genera da qui, così resta sempre allineata.
- Le pagine "guida" prendono le sezioni dei README (inglese e italiano).
- La pagina del wizard elenca OGNI campo, dai testi veri dell'integrazione
  (translations/en.json e it.json).
- Le pagine scritte apposta per la Wiki sono in wiki/<lingua>/*.md.
Il workflow .github/workflows/wiki.yml la pubblica a ogni modifica su main.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/acaonweb/irrigazione-ai"
BLOB = f"{REPO}/blob/main"
RAW = "https://raw.githubusercontent.com/acaonweb/irrigazione-ai/main"
TRANSLATIONS = ROOT / "custom_components" / "irrigazione_ai" / "translations"

# Pagina -> sezioni del README (titoli esatti). Un "##" porta con sé i suoi "###".
PAGES: dict[str, list[tuple[str, str, list[str]]]] = {
    "en": [
        ("Overview", "Overview", ["## ✨ What it does", "## 🔄 How a cycle comes about"]),
        ("Installation", "Installation and updates", ["## 📦 Installation", "### 1. What you need before you start", "@updates"]),
        ("Setup-wizard", "The setup wizard, field by field", ["## 🧭 The wizard, step by step", "@wizard"]),
        ("Zones", "Zones", ["### 2. A zone's data, explained"]),
        ("Scheduling", "Scheduling", ["### 3. When to water: time and days", "### 3c. Time and date format", "### 6b. The manual timer (the 15, 30, 60 buttons)"]),
        ("Weather-and-rain", "Weather, rain, frost and wind", ["@sensors", "### 3b. Rain: weather or your own sensor"]),
        ("Formula", "The duration formula", ["### 6. Writing your own formula", "## 🧪 The formula in detail"]),
        ("AI-analysis", "AI analysis", ["### 7. Setting up the AI", "## 🤖 The AI in detail"]),
        ("Self-learning-and-dry-soil", "Self-learning and dry soil alarm", ["### 8b. Self-learning: each zone finds its own dose", "### 8. Dry soil alarm"]),
        ("Flow-sensor", "Flow sensor and water by liters", ["### 8c. Flow sensor: measured liters and water alerts"]),
        ("Pump", "Pump or main valve", ["### 8d. Pump or main valve"]),
        ("Notifications", "Notifications", ["### 4. Notifications: how to get them"]),
        ("Live-Activities", "Live Activities", ["### 5. Live Activities: requirements and setup"]),
        ("Cards", "Cards", ["## 🎛️ Cards"]),
        ("Entities-and-actions", "Entities, actions and automations", ["## 🧩 Entities", "## 🛠️ Actions", "### 9. Using the integration in your automations"]),
        ("History-and-water-use", "History and water use", ["## 📒 History and water use"]),
        ("Migrating-from-automations", "Migrating from your own automations", ["### 10. If you already had irrigation automations"]),
        ("Troubleshooting-and-FAQ", "Troubleshooting and FAQ", ["### 11. Common problems", "## ❓ FAQ"]),
        ("Development", "Development", ["@development"]),
    ],
    "it": [
        ("Panoramica", "Panoramica", ["## ✨ Cosa sa fare", "## 🔄 Come nasce un ciclo"]),
        ("Installazione", "Installazione e aggiornamenti", ["## 📦 Installazione", "### 1. Cosa ti serve prima di iniziare", "@updates"]),
        ("Wizard", "Il wizard, campo per campo", ["## 🧭 Il wizard, passo per passo", "@wizard"]),
        ("Zone", "Zone", ["### 2. I dati di una zona, spiegati"]),
        ("Programmazione", "Programmazione", ["### 3. Quando irrigare: orario e giorni", "### 3 ter. Formato di orari e date", "### 6 bis. Il timer manuale (i pulsanti 15, 30, 60)"]),
        ("Meteo-e-pioggia", "Meteo, pioggia, gelo e vento", ["@sensors", "### 3 bis. Pioggia: meteo o sensore tuo"]),
        ("Formula-della-durata", "La formula della durata", ["### 6. Scrivere una formula tua", "## 🧪 La formula nel dettaglio"]),
        ("Analisi-AI", "Analisi AI", ["### 7. Configurare l'AI", "## 🤖 L'AI nel dettaglio"]),
        ("Autoapprendimento-e-terriccio-secco", "Autoapprendimento e allarme terriccio secco", ["### 8 bis. Autoapprendimento: ogni zona trova la sua dose", "### 8. Allarme terriccio secco"]),
        ("Sensore-di-portata", "Sensore di portata e dose a litri", ["### 8 ter. Sensore di portata: litri misurati e avvisi sull'acqua"]),
        ("Pompa", "Pompa o valvola principale", ["### 8 quater. Pompa o valvola principale"]),
        ("Notifiche", "Notifiche", ["### 4. Notifiche: come riceverle"]),
        ("Live-Activity", "Live Activity", ["### 5. Live Activity: requisiti e impostazione"]),
        ("Card", "Card", ["## 🎛️ Card"]),
        ("Entita-e-servizi", "Entità, servizi e automazioni", ["## 🧩 Entità", "## 🛠️ Servizi", "### 9. Usare l'integrazione nelle tue automazioni"]),
        ("Storico-e-consumi", "Storico e consumi", ["## 📒 Storico e consumi"]),
        ("Migrare-dalle-automazioni", "Migrare dalle tue automazioni", ["### 10. Se avevi già automazioni di irrigazione"]),
        ("Problemi-e-domande-frequenti", "Problemi e domande frequenti", ["### 11. Problemi comuni", "## ❓ Domande frequenti"]),
        ("Sviluppo", "Sviluppo", ["@development"]),
    ],
}
README = {"en": ROOT / "README.md", "it": ROOT / "README.it.md"}
LABELS = {
    "en": {"guide": "Guide", "reference": "Reference", "other": "Italiano", "other_page": "Home#italiano",
           "edit": "This wiki is generated from the README and the wizard texts: to change it, edit them in the repository.",
           "field": "Field", "what": "What it is", "options": "Choices", "section": "Optional section",
           "step": "Step", "options_flow": "Configure (options)", "zone_flow": "Add zone / Reconfigure"},
    "it": {"guide": "Guida", "reference": "Riferimento", "other": "English", "other_page": "Home#english",
           "edit": "Questa wiki è generata dal README e dai testi del wizard: per cambiarla si modificano quelli nel repository.",
           "field": "Campo", "what": "Cos'è", "options": "Scelte", "section": "Sezione facoltativa",
           "step": "Passo", "options_flow": "Configura (opzioni)", "zone_flow": "Aggiungi zona / Riconfigura"},
}
REFERENCE = {"Setup-wizard", "Entities-and-actions", "Development", "Wizard", "Entita-e-servizi", "Sviluppo"}


def slug(title: str) -> str:
    """Ancora di GitHub per un titolo."""
    text = title.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def sections(text: str) -> list[tuple[int, str, int, int]]:
    """(livello, titolo, riga inizio, riga fine) per i titoli ## e ###, fuori dai blocchi di codice."""
    lines = text.split("\n")
    heads: list[tuple[int, str, int]] = []
    fence = False
    for i, line in enumerate(lines):
        if line.startswith("```"):
            fence = not fence
        if fence:
            continue
        m = re.match(r"^(#{2,4}) (.+)$", line)
        if m:
            heads.append((len(m.group(1)), m.group(0), i))
    out = []
    for n, (level, title, start) in enumerate(heads):
        end = len(lines)
        for level2, _t, start2 in heads[n + 1:]:
            if level2 <= level:
                end = start2
                break
        out.append((level, title, start, end))
    return out


def take(text: str, title: str) -> str:
    lines = text.split("\n")
    for level, head, start, end in sections(text):
        if head == title:
            chunk = lines[start:end]
            # Il titolo diventa sempre "##"; i sottotitoli scalano di conseguenza
            shift = level - 2
            fixed = []
            fence = False
            for line in chunk:
                if line.startswith("```"):
                    fence = not fence
                if not fence and (m := re.match(r"^(#{2,6}) (.+)$", line)):
                    line = "#" * max(2, len(m.group(1)) - shift) + " " + m.group(2)
                fixed.append(line)
            return "\n".join(fixed).strip() + "\n"
    raise SystemExit(f"Sezione non trovata: {title!r}")


def anchor_map(lang: str, text: str) -> dict[str, str]:
    """Ancora del README -> pagina della wiki che la contiene."""
    owner: dict[str, str] = {}
    secs = sections(text)
    for page, _title, parts in PAGES[lang]:
        for part in parts:
            if part.startswith("@"):
                continue
            for level, head, start, end in secs:
                if head == part:
                    for level2, head2, start2, _e in secs:
                        if start <= start2 < end:
                            owner[slug(head2.lstrip("#").strip())] = page
    return owner


def fix_links(md: str, owner: dict[str, str], page: str) -> str:
    def anchor(m: re.Match) -> str:
        target = m.group(1)
        dest = owner.get(target)
        if dest is None:
            return m.group(0)
        return f"]({'' if dest == page else dest}#{target})"

    md = re.sub(r"\]\(#([^)]+)\)", anchor, md)
    md = re.sub(r'(src|srcset)="(?!https?:)([^"]+)"', lambda m: f'{m.group(1)}="{RAW}/{m.group(2)}"', md)
    md = re.sub(r"!\[([^\]]*)\]\((?!https?:)([^)]+)\)", lambda m: f"![{m.group(1)}]({RAW}/{m.group(2)})", md)
    md = re.sub(r"\]\((?!https?:|#|mailto:)([^)]+\.(?:md|py|json|yaml|yml|js|png))\)", lambda m: f"]({BLOB}/{m.group(1)})", md)
    return md


def table(rows: list[tuple[str, str]], lang: str) -> str:
    lab = LABELS[lang]
    out = [f"| {lab['field']} | {lab['what']} |", "| --- | --- |"]
    for name, desc in rows:
        text = desc.replace("|", "/").replace(chr(10), " ").strip() or "—"
        out.append(f"| **{name}** | {text} |")
    return "\n".join(out) + "\n"


def key_urls() -> dict[str, str]:
    """Pagine dove prendere le chiavi AI, lette da const.py (senza importare Home Assistant)."""
    const = (ROOT / "custom_components" / "irrigazione_ai" / "const.py").read_text(encoding="utf-8")
    block = const[const.index("AI_KEY_URLS"):]
    block = block[: block.index("}")]
    return dict(re.findall(r'"([a-z_]+)":\s*"(https?://[^"]+)"', block))


def describe(text: str) -> str:
    """Sostituisce i segnaposto dei testi del wizard con i valori veri (o li toglie)."""
    urls = key_urls()
    every = " · ".join(f"[{u.split('://')[-1].removeprefix('www.')}]({u})" for u in urls.values())
    text = text.replace("[{key_label}]({key_url})", every)
    for name, url in urls.items():
        text = text.replace("{" + name + "_url}", url)
    return re.sub(r"\{[a-z_]+\}", "…", text)


def step_md(step: dict, lang: str, selectors: dict) -> str:
    lab = LABELS[lang]
    parts = []
    if step.get("description"):
        parts.append(describe(step["description"]).strip() + "\n")
    data = step.get("data", {})
    if data:
        descs = step.get("data_description", {})
        parts.append(table([(label, descs.get(key, "")) for key, label in data.items()], lang))
        for key in data:
            options = selectors.get(key, {}).get("options")
            if options:
                parts.append(f"*{data[key]}* — {lab['options']}: " + ", ".join(options.values()) + "\n")
    for sec in step.get("sections", {}).values():
        parts.append(f"**{lab['section']}: {sec.get('name', '')}.** {sec.get('description', '')}\n")
        rows = [(label, sec.get("data_description", {}).get(key, "")) for key, label in sec.get("data", {}).items()]
        parts.append(table(rows, lang))
        for key, label in sec.get("data", {}).items():
            options = selectors.get(key, {}).get("options")
            if options:
                parts.append(f"*{label}* — {lab['options']}: " + ", ".join(options.values()) + "\n")
    return "\n".join(parts)


def wizard(lang: str) -> str:
    tr = json.loads((TRANSLATIONS / f"{lang}.json").read_text(encoding="utf-8"))
    lab = LABELS[lang]
    sel = tr.get("selector", {})
    # Le chiavi dei selettori coincidono quasi sempre con quelle dei campi
    by_field = {
        "weekday": "weekday", "days": "weekday", "schedule": "schedule", "time_format": "time_format",
        "date_format": "date_format", "run_mode": "run_mode", "start_mode": "start_mode",
        "start2_mode": "start2_mode", "exposure": "exposure", "provider": "ai_provider",
        "ai_provider": "ai_provider", "on_error": "ai_on_error", "ai_on_error": "ai_on_error",
    }
    selectors = {field: sel[key] for field, key in by_field.items() if key in sel}
    steps = tr["config"]["step"]
    out = ["## " + ("Every field" if lang == "en" else "Tutti i campi") + "\n"]
    order = ["user", "zone", "schedule", "formula", "ai", "ai_details", "ai_model"]
    for n, key in enumerate(order, 1):
        step = steps[key]
        title = re.sub(r"\s*\{[a-z_]+\}", "", step.get("title", key))
        out.append(f"### {lab['step']} {n}. {title}\n")
        out.append(step_md(step, lang, selectors))
    zone = tr["config_subentries"]["zone"]["step"]["user"]
    out.append(f"### {lab['zone_flow']}\n")
    out.append(
        ("Zones are added and changed later from the integration page, with the same fields as step 2.\n")
        if lang == "en"
        else ("Le zone si aggiungono e si modificano dopo dalla pagina dell'integrazione, con gli stessi campi del passo 2.\n")
    )
    del zone
    out.append(f"### {lab['options_flow']}\n")
    out.append(
        ("*Configure* asks again everything in steps 1 and 3 (system and scheduling), then the formula and the AI.\n")
        if lang == "en"
        else ("*Configura* ripropone tutto quello dei passi 1 e 3 (sistema e programmazione), poi la formula e l'AI.\n")
    )
    return "\n".join(out)


def static(lang: str, name: str) -> str:
    path = ROOT / "wiki" / lang / f"{name}.md"
    return path.read_text(encoding="utf-8").strip() + "\n"


def build(out_dir: Path) -> None:
    if out_dir.exists():
        for item in out_dir.iterdir():
            if item.name != ".git":
                shutil.rmtree(item) if item.is_dir() else item.unlink()
    out_dir.mkdir(parents=True, exist_ok=True)
    sidebar = ["**[📚 Irrigazione AI · Docs](Home)**\n"]
    for lang in ("en", "it"):
        text = README[lang].read_text(encoding="utf-8")
        owner = anchor_map(lang, text)
        lab = LABELS[lang]
        guide, reference = [], []
        for page, title, parts in PAGES[lang]:
            body = [f"# {title}\n"]
            for part in parts:
                if part == "@wizard":
                    body.append(wizard(lang))
                elif part.startswith("@"):
                    body.append(static(lang, part[1:]))
                else:
                    body.append(take(text, part))
            md = fix_links("\n".join(body), owner, page)
            (out_dir / f"{page}.md").write_text(md, encoding="utf-8")
            (reference if page in REFERENCE else guide).append(f"- [{title}]({page})")
        flag = "🇬🇧 English" if lang == "en" else "🇮🇹 Italiano"
        sidebar.append(f"\n**{flag}**\n\n*{lab['guide']}*\n" + "\n".join(guide))
        sidebar.append(f"\n*{lab['reference']}*\n" + "\n".join(reference) + "\n")
    (out_dir / "_Sidebar.md").write_text("\n".join(sidebar), encoding="utf-8")
    (out_dir / "Home.md").write_text(static("common", "Home"), encoding="utf-8")
    (out_dir / "_Footer.md").write_text(static("common", "_Footer"), encoding="utf-8")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "build" / "wiki"))
