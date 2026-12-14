<p align="center">
  <b>🇮🇹 Italiano</b> · <a href="README.md">🇬🇧 English</a>
</p>

<p align="center">
  <img src="docs/card.png" alt="Le quattro card di Irrigazione AI: comandi durante un ciclo con AI e programmazione per zona; consumi, meteo e umidità delle zone; umidità di piante a scelta e registro delle irrigazioni" width="900">
</p>

<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/irrigazione_ai/brand/dark_logo@2x.png">
    <img src="custom_components/irrigazione_ai/brand/logo@2x.png" alt="Irrigazione AI" height="96">
  </picture>
</h1>

<p align="center">
  <b>L'impianto di irrigazione che decide da solo quanta acqua dare, zona per zona.</b><br>
  Un wizard, nessuna automazione da scrivere. Formula tua o agronomo AI, Live Activity sul telefono, registro dei litri.<br><br>
  🌐 <a href="https://irrigazioneai.acaonweb.it/?lang=it"><b>irrigazioneai.acaonweb.it</b></a> — il sito, con tutte le funzioni a colpo d'occhio<br>
  📚 <a href="https://github.com/acaonweb/irrigazione-ai/wiki/Home#italiano"><b>Wiki</b></a> — il riferimento completo, pagina per pagina
</p>

<p align="center">
  <a href="https://github.com/acaonweb/irrigazione-ai/actions/workflows/validate.yml"><img src="https://github.com/acaonweb/irrigazione-ai/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <img src="https://img.shields.io/badge/Home%20Assistant-2025.8%2B-41BDF5?logo=home-assistant&logoColor=white" alt="Home Assistant 2025.8+">
  <img src="https://img.shields.io/badge/Marketplace%20%2F%20HACS-default-41BDF5" alt="Marketplace / HACS">
  <img src="https://img.shields.io/badge/lingue-IT%20%7C%20EN-blue" alt="Italiano e inglese">
  <img src="https://img.shields.io/badge/licenza-MIT-green" alt="MIT">
  <a href="https://irrigazioneai.acaonweb.it/?lang=it"><img src="https://img.shields.io/badge/sito-irrigazioneai.acaonweb.it-2f8cff" alt="Sito"></a>
  <a href="https://buymeacoffee.com/acaonweb"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-acaonweb-FFDD00?logo=buymeacoffee&logoColor=black" alt="Buy me a coffee"></a>
</p>

---

Di solito un impianto di irrigazione in Home Assistant è un groviglio di helper, sensori template e automazioni che solo chi le ha scritte capisce. **Irrigazione AI** lo sostituisce con un'unica integrazione. Le valvole, i sensori di umidità e il meteo li scegli da un wizard. Lei decide quando partire e quanto irrigare ogni zona, ti avvisa sul telefono e tiene il conto dell'acqua.

<p align="center">
  <sub>Irrigazione AI è gratuita e open source, con tutte le funzioni incluse, e resterà così.<br>
  Se ti fa risparmiare acqua (e automazioni), puoi offrirmi un caffè: è gradito, mai richiesto.</sub><br>
  <a href="https://buymeacoffee.com/acaonweb"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy me a coffee" height="36"></a>
</p>

## ✨ Cosa sa fare

### 🧭 Un wizard al posto delle automazioni
Impianto, zone, programmazione, formula, AI e notifiche si configurano in pochi passi guidati, con descrizioni chiare per ogni campo. Le zone si aggiungono e si modificano quando vuoi dalla pagina dell'integrazione. Nessun file YAML, nessun riavvio.

### 🌱 Ogni zona è diversa
Una zona è una valvola (`switch` o `valve`) con i suoi dati:
- sensore di umidità del terriccio;
- portata in L/min;
- durata minima e massima;
- coefficiente;
- volume del terriccio;
- esposizione;
- **piante** che ci crescono, scritte con parole tue (per esempio "rosmarino e lavanda" o "pomodori").

Le zone partono in parallelo o una dopo l'altra, utile se la pressione dell'acqua è bassa.

### 📅 Ogni zona ha i suoi giorni
Per ogni zona scegli quando irrigare, anche direttamente dalla card:
- **spenta**;
- **un giorno sì e uno no**, a partire dal giorno in cui lo scegli;
- **giorni scelti**, quanti ne vuoi (per esempio lunedì, mercoledì, sabato e domenica);
- **tutti i giorni**.

All'orario programmato partono solo le zone in programma quel giorno. *Avvia ora* irriga tutte le zone tranne quelle spente. Cambiare i giorni non ricarica l'integrazione e non interrompe un ciclo in corso.

D'estate puoi aggiungere una **seconda partenza** nello stesso giorno, per esempio all'alba oltre che al tramonto, anche **solo quando fa caldo** (massima prevista sopra una soglia a tua scelta). È facoltativa: se non la accendi, l'orario resta uno solo.

### 🧪 La formula la scrivi tu
La durata si calcola con un **template Jinja** nello stesso editor di Home Assistant. Hai a disposizione umidità, temperatura, meteo, portata, volume, esposizione e qualsiasi `states('sensor.xxx')`. Prima di salvare vedi **in anteprima quanti minuti darebbe a ogni zona** con i valori di adesso. Vuoi solo un timer fisso? `{{ 20 }}` e hai finito.

### 🤖 Un agronomo AI, senza server esterni
Accendi *Analisi AI* e prima di ogni ciclo un modello decide **se irrigare e quanti litri dare a ogni zona**. Tiene conto di:
- evapotraspirazione;
- pioggia caduta nelle ultime 12 ore (dallo storico di Home Assistant);
- previsioni orarie;
- esposizione e volume del terriccio;
- le **piante** di ogni zona: rosmarino, lavanda e succulente vogliono poca acqua, ortaggi e piante giovani di più.

Funziona con un'**entità AI Task** già configurata in Home Assistant oppure con la **tua API key** (OpenAI, Anthropic Claude, Google Gemini), o con **Ollama in locale**. Prima di salvare la chiave viene verificata con una richiesta di prova. Il pulsante *Analizza ora* ti fa vedere cosa farebbe l'AI senza aprire una valvola.

E il **prompt è tuo**: si modifica nelle opzioni come template Jinja, con tutti i dati a disposizione. Il formato della risposta lo aggiunge sempre l'integrazione, quindi nessuna modifica può rompere il calcolo dei litri.

### 🌵 Allarme terriccio secco
Se l'umidità del terriccio di una zona resta **sotto la soglia per 5 minuti** (25% di default, si cambia nelle opzioni; 0 = spento) arriva una notifica sui servizi di *Altre notifiche*, per esempio Pushover. Una sola per episodio: la zona torna "normale" quando risale di almeno 3 punti sopra la soglia. Ogni zona con sensore ha il sensore binario *Terriccio secco*, utile per la dashboard o per le tue automazioni, e la card colora di rosso la zona con la stessa soglia.

### 🧠 Ogni zona impara la sua dose
Accendi l'**autoapprendimento** su una zona (nel form della zona o direttamente dalla card) e la zona corregge da sola la sua dose. Dopo ogni irrigazione guarda fin dove sale l'umidità del terriccio nelle 3 ore successive. Se il picco resta sotto l'obiettivo (60% di default), la volta dopo la zona riceve un po' più d'acqua; se lo supera, un po' meno. La correzione è un fattore che moltiplica i minuti della formula o dell'AI, al massimo del 15% per ciclo e tra ×0,5 e ×2, sempre entro minimo e massimo della zona. Serve un sensore di umidità del terriccio; un campione si scarta se nel frattempo piove, e i cicli a durata fissa non contano. Scegli tu zona per zona: sul balcone sì, in mansarda no.

### ☔ Pioggia in arrivo, gelo e vento
Oltre alla pioggia in corso, un ciclo si salta quando:
- è **prevista pioggia** nelle prossime ore (2 di default), dalle previsioni orarie dell'entità meteo;
- c'è **rischio gelo**: temperatura sotto i 3 °C adesso o nelle prossime 3 ore;
- c'è **vento forte**: sopra i 30 km/h, dal tuo sensore vento o dall'entità meteo.

Ogni soglia si cambia o si spegne, e **ogni controllo usa solo i dati che ci sono**: se il tuo servizio meteo non dà le previsioni orarie o il vento, quel controllo si salta e l'irrigazione va avanti. Un dato mancante non blocca mai l'impianto.

### 📏 Sensore di portata facoltativo per zona
Hai un sensore di portata o un contatore d'acqua smart sulla linea di una zona? Aggiungilo alla zona e:
- i litri sono **misurati** invece che stimati, nel registro, nei contatori e nella dashboard Energia;
- la portata della zona **si tara da sola** con le misure;
- arrivano gli **avvisi**: acqua che passa a valvola chiusa (perdita), poca o niente acqua a valvola aperta (rubinetto chiuso, gocciolatori intasati), molta più acqua del solito (tubo rotto; la zona si chiude subito);
- se vuoi, la zona **irriga a litri**: la valvola si chiude quando sono passati i litri decisi da formula o AI, qualunque sia la pressione.

Funziona con i sensori di portata (L/min, L/h, m³/h, gal/min…) e con i contatori che salgono sempre (L, m³, gal, ft³…), riconosciuti dall'unità di misura. Senza sensore, o se smette di rispondere, i litri si contano come prima: minuti × portata.

### 📱 Live Activity su iPhone e Android
Durante l'irrigazione il telefono mostra una **Live Activity** (schermata di blocco e Dynamic Island su iPhone) o un **Live Update** (Android 16+):

```
💧 Irrigazione in corso · AI                                   17:41
1️⃣ Secondo piano · fine 17:41
2️⃣ Sottotetto · fine 17:30
```

> Serve l'**app Home Assistant (Companion)** sul telefono e un **accesso remoto funzionante** a Home Assistant (Home Assistant Cloud / Nabu Casa o un tuo indirizzo esterno). Dettagli nella [guida, punto 5](#5-live-activity-requisiti-e-impostazione).

Gli aggiornamenti sono silenziosi, il suono arriva solo all'avvio e alla fine. Alla fine compare il riepilogo dei litri (`☑️ Secondo piano · 30 min · 21,8 L`) e dopo 5 minuti l'attività sparisce da sola. Funziona anche per le valvole aperte a mano, con l'ora della chiusura di sicurezza. Un tocco apre la dashboard che scegli.

### 📒 Registro e consumi d'acqua
Un **calendario** registra:
- ogni ciclo, con minuti e litri reali per zona e da dove è partito;
- le aperture manuali;
- i cicli saltati, con il motivo (pioggia, decisione dell'AI);
- la **prossima irrigazione prevista**.

I sensori *Acqua oggi / questo mese / totale*, per l'impianto e per ogni zona, si possono aggiungere alla **dashboard Energia**.

### 🌊 Più passate, per la terra che non beve
Terriccio argilloso, pendii o vasi che drenano in fretta: invece di dare tutta l'acqua in una volta, la zona la divide in **più passate con una pausa in mezzo**, così l'acqua penetra invece di scorrere via. In sequenza, durante la pausa irrigano le altre zone. È facoltativo, zona per zona: con una passata sola non cambia niente.

### 🔌 Pompa o valvola principale, se ce l'hai
Se l'acqua arriva da una pompa (pozzo, cisterna, autoclave) o passa da una valvola generale, l'integrazione la accende e la spegne insieme alle zone, nell'ordine giusto: prima la valvola, poi la pompa; alla fine prima la pompa, poi la valvola. È una sezione facoltativa del wizard: chi non ha la pompa non vede cambiare niente.

### 🛡️ Pensato per non allagare niente
- **Blocco pioggia** collegato al meteo o, meglio, a un **tuo sensore pioggia**, più **pioggia prevista**, **gelo** e **vento forte**.
- **Chiusura di sicurezza** per le valvole aperte a mano.
- **Chiusura automatica** delle valvole rimaste aperte se Home Assistant si riavvia a metà ciclo.
- **Tre tentativi** di chiusura per ogni valvola, con avviso se non si chiude.
- Con una **pompa**, mai pompa accesa con tutte le valvole chiuse: si accende dopo la valvola e si spegne prima.
- Se l'AI non risponde scegli tu se irrigare con la formula, spegnere l'AI o saltare il ciclo. In ogni caso ricevi una notifica.

### 🎛️ Quattro card pronte all'uso
Si registrano da sole all'installazione e non richiedono mushroom, button-card o apexcharts.

- **`custom:irrigazione-ai-card`, i comandi:**
  - il riquadro *Irrigazione Generale*, con lo stato (attiva, inattiva con la prossima irrigazione, saltata per pioggia, pioggia prevista, gelo, vento o dall'AI);
  - i pulsanti gialli *AI* e *Pioggia*;
  - una scheda per zona, con umidità (🔴 secco, 🟢 ottimale, 💧 umido), minuti previsti e AI, litri, ora di fine e batteria della valvola. Si illumina di blu con l'irrigatore che oscilla mentre irriga, e di rosso se il terriccio è secco;
  - la riga del timer manuale: il primo pulsante lascia decidere formula o AI, 15/30/60 fissano i minuti di ogni zona ([dettagli](#6-bis-il-timer-manuale-i-pulsanti-15-30-60));
  - la **programmazione di ogni zona**: Off, 1 sì 1 no, Giorni, 7/7 e i giorni della settimana da toccare (oggi ha un puntino sotto il nome), con la prossima irrigazione, più l'interruttore dell'**autoapprendimento** con il fattore appreso;
  - le durate previste o quelle dell'AI, la decisione dell'AI con il pulsante *Analizza* e il tempo rimanente.
- **`custom:irrigazione-ai-log-card`, il registro delle irrigazioni:** compatto, una riga per evento (cicli, aperture manuali, cicli saltati con il motivo) con giorno, ora e litri, più la prossima irrigazione prevista. Tocca una riga per vedere minuti e litri di ogni zona; "Mostra tutti" espande la lista.
- **`custom:irrigazione-ai-moisture-card`, umidità del terriccio di sensori a scelta:** lo stesso grafico con le fasce rosso, verde e blu, per piante che non sono zone dell'impianto (vasi annaffiati a mano, aromatiche…).
- **`custom:irrigazione-ai-charts-card`, i grafici:** litri di oggi, del mese e totali; consumo d'acqua degli ultimi 7 giorni a colonne; meteo esterno delle ultime 24 ore; umidità del terriccio di ogni zona negli ultimi 5 giorni, con le fasce rosso, verde e blu.

## 🔄 Come nasce un ciclo

```mermaid
flowchart LR
    A[Alba, tramonto o orario fisso<br/>giorno previsto] --> B{Piove, pioggia prevista,<br/>gelo o vento forte?}
    M[Avvia ora / servizio] --> B
    B -- sì --> X[Saltato<br/>registrato nel calendario]
    B -- no --> C{Timer manuale<br/>o durata data?}
    C -- sì --> F[Minuti fissi]
    C -- no --> D{Analisi AI<br/>accesa?}
    D -- sì --> E[L'AI decide<br/>litri per zona] --> G[litri ÷ portata = minuti]
    D -- no --> H[Formula Jinja<br/>per zona]
    E -. non risponde .-> H
    E -- non irrigare --> X
    G --> L[× fattore appreso<br/>zone con autoapprendimento]
    H --> L
    F --> R[Valvole aperte<br/>Live Activity]
    L --> R
    R --> Z[Riepilogo litri<br/>calendario + consumi]
    R -. 3 ore dopo .-> K[Picco di umidità<br/>aggiorna il fattore]
```

## 📦 Installazione

[![Open in Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=acaonweb&repository=irrigazione-ai&category=integration)

Il pulsante apre la pagina di Irrigazione AI direttamente nel tuo Home Assistant. In alternativa:

1. In Home Assistant apri **Impostazioni → Marketplace** (prima della 2026.11: **HACS**) e cerca **Irrigazione AI**.
2. Installa **Irrigazione AI** e riavvia Home Assistant.
3. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Irrigazione AI.**
4. Segui il wizard (sotto trovi la guida campo per campo), poi aggiungi le card a una dashboard.

## 📖 Guida pratica

Questa sezione spiega con calma tutto quello che il wizard ti chiede. Se è la prima volta, leggila una volta dall'inizio alla fine: ti evita le sorprese più comuni.

### 1. Cosa ti serve prima di iniziare

| Cosa | Obbligatorio? | Come trovarlo |
| --- | --- | --- |
| Una **valvola** per zona, vista da Home Assistant come entità `switch.…` o `valve.…` | Sì | *Impostazioni → Dispositivi e servizi → Entità*, cerca il nome della valvola. Accendendola e spegnendola deve aprirsi e chiudersi l'acqua |
| Un **sensore di umidità del terriccio** per zona (`sensor.…` in %) | No | Senza sensore la formula considera il 50%, l'AI riceve "sconosciuto" e l'allarme terriccio secco non c'è |
| Un'**entità meteo** (`weather.…`), per esempio quella di Met.no che Home Assistant installa da sola | No, ma consigliata | Serve al blocco pioggia, alla formula (`weather_factor`) e all'AI (previsioni) |
| Sensori di **temperatura e umidità esterna** | No | Se mancano si usano quelli dell'entità meteo |
| Un **sensore pioggia** tuo (pluviometro, sensore di pioggia, stazione meteo) | No | Più affidabile del meteo per il blocco pioggia: vedi il punto 3 bis |
| Un **sensore vento** (`sensor.…` in km/h, m/s, mph o nodi) | No | Solo se la tua entità meteo non dà il vento, o se hai una stazione meteo: vedi il punto 3 bis |
| Un **sensore di portata** o contatore d'acqua per zona | No | Per litri misurati e avvisi di perdita: vedi il punto 8 ter |
| Una **pompa** o una **valvola generale** (`switch.…` o `valve.…`) | No | Solo se l'acqua arriva da pozzo, cisterna o autoclave, o passa da una valvola principale: vedi il punto 8 quater |
| L'**app Home Assistant** (Companion) sul telefono | Solo per Live Activity e notifiche sul telefono | App Store o Google Play, accedendo al tuo Home Assistant |
| **Accesso remoto** a Home Assistant | Solo per la Live Activity | Home Assistant Cloud (Nabu Casa) oppure un tuo indirizzo esterno con HTTPS, inserito anche nell'app |

### 2. I dati di una zona, spiegati

**Portata (L/min).** Quanta acqua esce dalla zona in un minuto. Serve a trasformare minuti in litri e viceversa. Due modi per ricavarla:
- *dai gocciolatori*: numero di gocciolatori × litri/ora di ciascuno ÷ 60. Per esempio 22 gocciolatori da 2 L/h danno 22 × 2 ÷ 60 = **0,73 L/min**;
- *misurandola*: metti un gocciolatore (o l'uscita della linea) in un contenitore graduato per 5 minuti, dividi i litri per 5 e, se hai misurato un solo gocciolatore, moltiplica per il numero di gocciolatori.

**Durata minima e massima.** Qualunque calcolo (formula o AI) viene tenuto dentro questi limiti. La minima evita irrigazioni inutili da 1 minuto, la massima ti protegge da un valore sbagliato. Fa eccezione l'AI quando decide 0 litri per una zona: in quel caso la zona resta chiusa.

**Coefficiente.** Un moltiplicatore della formula predefinita: 1 = invariata, 1,2 = 20% di acqua in più, 0,8 = 20% in meno. Comodo per una zona che si asciuga prima delle altre.

**Volume del terriccio (L).** Quanta terra c'è da bagnare. L'AI lo usa per dosare i litri: più terra, più acqua per arrivare alla stessa umidità. Per stimarlo:
- fioriera rettangolare: lunghezza × larghezza × altezza della terra, in cm, ÷ 1000. Per esempio 100 × 20 × 18 cm = **36 L**;
- vaso tondo: 3,14 × raggio × raggio × altezza, in cm, ÷ 1000;
- più vasi sulla stessa linea: somma i volumi.

**Esposizione.** Da che parte prende il sole la zona (nord, sud, est, ovest). Sud e ovest asciugano di più, nord di meno. La usa l'AI; nella formula è disponibile come variabile `exposure`.

**Piante.** Scrivi con parole tue cosa cresce nella zona, il più precise possibile: "rosmarino, lavanda e timo in fioriera", "pomodori e basilico", "limone in vaso da 50 cm", "gerani appena trapiantati". L'AI conosce il fabbisogno d'acqua delle piante comuni e dosa di conseguenza: le mediterranee ne vogliono poca, ortaggi, fiori e piante giovani di più. Puoi usarle anche nella formula con la variabile `plants`.

**Formula della zona.** Facoltativa: se la scrivi, vale solo per questa zona e sostituisce quella dell'impianto (vedi il punto 6).

**Più passate (facoltativo).** In fondo al form della zona c'è la sezione **Più passate (facoltativo)**, chiusa finché la zona fa una passata sola. Serve quando l'acqua scorre via invece di penetrare: terriccio argilloso o compatto, pendii, vasi piccoli che drenano subito dal fondo.
- **Passate:** in quante parti dividere la dose (da 1 a 6). Con 1 la zona irriga tutta in una volta, come sempre.
- **Pausa fra le passate:** minuti a valvola chiusa fra una passata e l'altra (15 di default), il tempo che serve all'acqua per scendere.

La dose totale non cambia: 24 minuti in 3 passate sono 3 aperture da 8 minuti. Con la dose a litri, ogni passata eroga la sua parte di litri. In parallelo ogni zona fa le sue passate con le sue pause. In sequenza si fa prima la prima passata di tutte le zone, poi la seconda e così via: la pausa di una zona serve a irrigare le altre, e si aspetta solo se le altre finiscono prima che la pausa sia passata. Durante la pausa la card mostra *⏸ pausa · passata 1/3* e la fine prevista, che conta anche le pause. L'autoapprendimento osserva l'umidità dopo l'ultima passata.

### 3. Quando irrigare: orario e giorni

**L'orario** vale per tutto l'impianto e si sceglie in *Programmazione*:
- **tramonto** o **alba**, più uno scostamento in minuti. Positivo = dopo, negativo = prima: `-30` con l'alba vuol dire mezz'ora prima che sorga il sole;
- **orario fisso**, per esempio 21:00. Lo scostamento in questo caso non conta.

Irrigare la sera o all'alba riduce l'evaporazione: è la scelta migliore d'estate.

**Seconda partenza (facoltativa).** In *Programmazione* c'è la sezione **Seconda partenza (facoltativa)**, chiusa finché è spenta. Aprendola scegli una seconda partenza nello stesso giorno: all'alba, al tramonto (con il suo scostamento) o a un orario fisso. La combinazione tipica d'estate è tramonto + alba.

- **Ogni partenza è un ciclo completo** per le zone in programma quel giorno. Formula e AI ricalcolano tutto con i dati del momento: se al mattino il terriccio è ancora umido per l'irrigazione della sera, la dose viene più bassa da sola. L'AI riceve anche quanta acqua ha già avuto ogni zona nelle ultime 24 ore. Solo una formula fissa come `{{ 20 }}` dà davvero il doppio dell'acqua.
- **Solo se fa caldo: sopra.** Facoltativo: la seconda partenza si fa solo se la temperatura massima prevista nelle prossime 12 ore (o quella attuale) arriva alla soglia, per esempio 28 °C. Così in primavera irriga una volta al giorno e in piena estate due, senza toccare niente. Senza dati di temperatura si fa sempre. Una seconda partenza saltata per il fresco non finisce nel calendario e non manda notifiche.
- Valgono gli stessi blocchi meteo della partenza principale. Se all'orario della seconda è ancora in corso il ciclo della prima, la seconda non parte.
- La *Prossima irrigazione* mostra la più vicina delle due.

**I giorni** si scelgono per ogni zona, nel form della zona o dalla card (sezione 📅 Programmazione):

| Scelta | Cosa succede | Esempio |
| --- | --- | --- |
| Spenta | La zona non irriga mai, neanche con *Avvia ora* | D'inverno, o una zona temporaneamente vuota |
| Un giorno sì e uno no | Irriga il giorno in cui lo scegli, poi a giorni alterni, senza guardare la settimana | Scelto martedì: mar, gio, sab, lun, mer… |
| Giorni scelti | Irriga nei giorni della settimana che indichi | Lun, mer, sab e dom |
| Tutti i giorni | Ogni giorno | Piena estate, vasi piccoli |

Nel form, il campo *Giorni* conta **solo** con "Giorni scelti" e viene ignorato con le altre scelte. Dalla card basta toccare i giorni: la riga si accende in blu e la modifica vale subito.

All'orario partono solo le zone in programma quel giorno. *Avvia ora* (o l'interruttore *Irrigazione*) avvia invece tutte le zone che non sono spente.

### 3 bis. Pioggia: meteo o sensore tuo

Il **blocco pioggia** (interruttore *Blocco pioggia*, pulsante giallo *Pioggia* della card) impedisce l'avvio se sta piovendo. Per saperlo l'integrazione usa:

1. il **sensore pioggia**, se l'hai indicato nel primo passo del wizard (o in *Configura*);
2. altrimenti l'**entità meteo**, che però è una previsione per la tua zona e non sa se piove proprio sul tuo balcone.

Il sensore pioggia può essere:

| Tipo | Esempi | Quando dice "piove" |
| --- | --- | --- |
| Sensore binario | Sensore di pioggia Zigbee, contatto bagnato, `binary_sensor.rain` di una stazione meteo | Quando è **acceso** |
| Sensore numerico | Intensità di pioggia (mm/h) o pioggia caduta (mm) di Ecowitt, Netatmo, pluviometro | Quando il valore è **maggiore di 0** |
| Sensore di testo | Stato "rain"/"raining"/"wet" (anche in italiano: "pioggia", "bagnato") | Quando il testo indica pioggia |

Per il blocco conviene un sensore di **intensità** (mm/h) o un sensore binario: un contatore della pioggia caduta *oggi* resta sopra 0 fino a mezzanotte e bloccherebbe anche le irrigazioni della sera dopo un acquazzone del mattino. Se ti serve proprio quel comportamento, va bene così.

Se il sensore smette di rispondere (non disponibile), l'integrazione torna a usare il meteo: non resti senza blocco. Il sensore viene usato anche dall'**AI** (se piove adesso e quante ore ha piovuto nelle ultime 12) e nella **formula**, con la variabile `raining` (vero o falso).

**Pioggia prevista, gelo e vento.** Nelle opzioni (*Programmazione*) ci sono altri tre controlli, fatti al momento di partire:

| Controllo | Default | Dati usati | Per spegnerlo |
| --- | --- | --- | --- |
| **Pioggia prevista entro** | 2 ore | Previsioni orarie dell'entità meteo: un'ora conta come piovosa con condizione di pioggia, almeno 0,5 mm o probabilità dal 70% in su | 0 ore (o spegni il blocco pioggia) |
| **Gelo: non irrigare sotto** | 3 °C | Temperatura esterna (sensore o meteo) e le prossime 3 ore di previsione | Campo vuoto |
| **Vento forte: non irrigare sopra** | 30 km/h | Sensore vento, oppure il vento dell'entità meteo se il sensore manca o non risponde | 0 km/h |

La pioggia prevista segue l'interruttore *Blocco pioggia*, come la pioggia in corso; gelo e vento sono sempre attivi finché hanno una soglia. Se un dato manca (niente previsioni orarie, niente vento, niente temperatura) quel controllo **si salta** e l'irrigazione va avanti. Ogni ciclo saltato finisce nel calendario con il motivo e arriva una notifica.

#### Irrigare lo stesso, nonostante un blocco

Avviando dalla card (riquadro principale o interruttore *Irrigazione*), o all'orario programmato, i blocchi attivi valgono sempre. Se hai deciso che stavolta vuoi irrigare comunque, hai quattro strade.

**1. Un ciclo intero, ignorando i blocchi.** L'azione `irrigazione_ai.start` ha l'opzione `force`: con `force: true` il ciclo parte anche se piove, se è prevista pioggia, se gela o se c'è vento forte. Vale solo per quella partenza; le soglie restano come sono.

- Dal menu: **Strumenti → Azioni** (prima della 2026.8: *Strumenti per sviluppatori → Azioni*), scegli **Irrigazione AI: Avvia irrigazione**, attiva **Ignora i blocchi meteo** e premi **Esegui azione**. Puoi anche indicare una **Durata** in minuti per tutte le zone; se la lasci vuota decidono formula o AI.
- In YAML, in un'automazione o in uno script:

```yaml
action: irrigazione_ai.start
data:
  force: true
  duration: 15   # facoltativo: minuti per ogni zona
```

- **Un pulsante nella dashboard:** crea uno script con l'azione qui sopra (*Impostazioni → Automazioni e scene → Script → Aggiungi script*, poi *Modifica in YAML*), quindi aggiungi alla dashboard una card *Pulsante* che lo esegue.

**2. Una sola zona, subito.** Tocca il riquadro della zona nella card: la valvola si apre senza controlli meteo e si richiude da sola dopo i minuti della *chiusura di sicurezza*. Toccala di nuovo per chiuderla prima. È l'ideale per una bagnata veloce a un vaso.

**3. Solo per la pioggia: spegni il pulsante *Pioggia*.** Con il pulsante giallo *Pioggia* della card spento (interruttore *Blocco pioggia*), pioggia in corso e pioggia prevista non fermano più niente: partono sia i cicli programmati sia quelli avviati dalla card. Gelo e vento restano attivi. Ricordati di riaccenderlo, perché resta spento anche dopo un riavvio.

**4. Se il blocco scatta troppo spesso,** non forzarlo ogni volta: cambia le soglie in *Impostazioni → Dispositivi e servizi → Irrigazione AI → Configura*, passo *Programmazione*. Un campo del gelo vuoto, vento a 0 o pioggia prevista a 0 ore spengono il controllo corrispondente.

### 3 ter. Formato di orari e date

Nelle opzioni (*Programmazione*) scegli:
- **Formato orario**: automatico, 24 ore (15:30) o 12 ore (3:30 PM). Vale per le card e per la Live Activity;
- **Formato data**: automatico, giorno/mese (24/11), mese/giorno (11/24) o anno-mese-giorno. Vale per le card.

*Automatico* nelle card segue il formato scelto nel **profilo** di ogni utente di Home Assistant (*Profilo → Generale → Formato orario / Formato data*): in casa ognuno può vedere il suo. Nella Live Activity, che viene generata da Home Assistant e non dal telefono, *automatico* vuol dire 12 ore se il paese impostato in Home Assistant sono gli Stati Uniti, altrimenti 24 ore.

Una singola card può anche forzare il suo formato con `time_format: "12"` / `"24"` e `date_format: dmy` / `mdy` / `ymd`.

### 4. Notifiche: come riceverle

L'integrazione invia notifiche per: avvio (con i minuti di ogni zona), fine, interruzione, ciclo saltato (pioggia, pioggia prevista, gelo, vento o AI), errore dell'AI, valvola chiusa dalla sicurezza, valvola che non si chiude, terriccio secco.

Le manda ai servizi che scrivi nel campo *Altre notifiche* (passo *Programmazione*). Puoi metterne più di uno: ogni messaggio arriva a tutti.

**Prima di tutto il servizio va aggiunto a Home Assistant.** Irrigazione AI non si collega da sola a Telegram, Pushover o alla posta: usa i servizi di notifica che Home Assistant ha già. Quasi tutti si aggiungono da *Impostazioni → Dispositivi e servizi → Aggiungi integrazione*, cercando il nome del servizio; pochi si configurano ancora in `configuration.yaml`. Ognuno ha la sua guida ufficiale, con i passaggi e cosa ti serve (account, chiave, bot…).

Nel campo puoi scrivere due tipi di nomi, e vanno bene tutti e due:
- un'**azione di notifica**, come `notify.pushover` o `notify.mobile_app_mio_telefono`;
- un'**entità di notifica**, come `notify.telegram_bot_chat`: le integrazioni più recenti (Telegram, ntfy, email…) creano entità invece di azioni, e l'integrazione le usa con `notify.send_message`.

I servizi più usati:

| Servizio | Cosa scrivere | Come aggiungerlo a Home Assistant |
| --- | --- | --- |
| **App Home Assistant** (iPhone, Android) | `notify.mobile_app_<nome_telefono>` | Installa l'app e collegala: [guida alle notifiche dell'app](https://companion.home-assistant.io/docs/notifications/notifications-basic/) |
| **Telegram** | l'entità del chat, es. `notify.telegram_bot_chat` | Crei un bot con BotFather, poi l'integrazione [Telegram bot](https://www.home-assistant.io/integrations/telegram_bot/) |
| **Pushover** | `notify.pushover` | App a pagamento una tantum, poi l'integrazione [Pushover](https://www.home-assistant.io/integrations/pushover/) |
| **ntfy** | l'entità del topic, es. `notify.mio_topic` | Gratuito, anche self-hosted: integrazione [ntfy](https://www.home-assistant.io/integrations/ntfy/) |
| **Email** | l'entità del destinatario, es. `notify.mario` | Un account di posta con SMTP: integrazione [SMTP](https://www.home-assistant.io/integrations/smtp/) |
| **Discord** | l'entità del canale, oppure l'azione col nome della tua app | Un bot Discord: integrazione [Discord](https://www.home-assistant.io/integrations/discord/) |
| **Slack** | `notify.<nome_del_team>` | Un'app Slack: integrazione [Slack](https://www.home-assistant.io/integrations/slack/) |
| **Signal** | `notify.signal` (il nome che scegli tu) | Serve il servizio Signal REST API e un numero dedicato; si configura in YAML: [Signal Messenger](https://www.home-assistant.io/integrations/signal_messenger/) |
| **Notifiche di Home Assistant** (la campanella) | `notify.persistent_notification` | Niente, c'è sempre |

Ce ne sono molti altri (Pushbullet, Matrix, SMS, Alexa…): l'elenco completo è nella pagina delle [integrazioni di notifica](https://www.home-assistant.io/integrations/#notifications), e come funzionano le notifiche in generale è spiegato nella guida [Notifications](https://www.home-assistant.io/integrations/notify/).

**Come trovare il nome esatto:**
- per un'**azione**: apri *Strumenti → Azioni* (prima della 2026.8 *Strumenti per sviluppatori*), scrivi `notify.` nella ricerca e copia il nome;
- per un'**entità**: apri *Impostazioni → Dispositivi e servizi → Entità*, cerca `notify.` e copia l'ID entità.

Per provare un servizio prima di metterlo nell'integrazione, da *Strumenti → Azioni* manda un messaggio di prova: se arriva lì, arriva anche da Irrigazione AI.

Le notifiche e la Live Activity sono due cose diverse e si possono usare insieme: le notifiche sono messaggi singoli, la Live Activity è un riquadro che resta sullo schermo e si aggiorna durante l'irrigazione.

### 5. Live Activity: requisiti e impostazione

La Live Activity funziona solo se ci sono **tutte** queste condizioni:

- **App Home Assistant (Companion)** installata, aggiornata e collegata al tuo Home Assistant, con le **notifiche consentite**. Su iPhone controlla anche *Impostazioni iOS → Home Assistant → Live Activity* attivo.
- **Accesso remoto funzionante.** L'app deve raggiungere Home Assistant anche fuori casa: con **Home Assistant Cloud (Nabu Casa)** oppure con un tuo indirizzo esterno (HTTPS, port forwarding, reverse proxy, Cloudflare Tunnel…). L'indirizzo va inserito nell'app in *Impostazioni → Companion app → server → URL esterno*. Per provarlo, spegni il Wi-Fi del telefono e apri l'app: se vedi la dashboard, ci sei. Senza accesso remoto la Live Activity può non comparire o non aggiornarsi, e toccandola fuori casa la dashboard non si apre.
- **iPhone e iPad:** iOS/iPadOS 17.2 o successivo. Compare nella schermata di blocco e nella Dynamic Island.
- **Android:** Android 16 o successivo per il *Live Update*; sulle versioni precedenti arriva come notifica normale che si aggiorna al suo posto.

Se il telefono non compare nell'elenco dei dispositivi qui sotto, l'app non è collegata a questo Home Assistant: aprila ed effettua l'accesso.

Nel passo *Programmazione*, in **Dispositivi per la Live Activity**, l'elenco propone da solo i telefoni e tablet con l'app. Selezionali tutti quelli su cui la vuoi.

**Pagina da aprire** è la dashboard che si apre toccando la Live Activity. Si scrive come percorso, senza l'indirizzo del server: apri la dashboard dal browser e copia la parte dell'indirizzo dopo il nome del server. Per esempio da `http://homeassistant.local:8123/lovelace/irrigazione` scrivi `/lovelace/irrigazione`.

### 6. Scrivere una formula tua

La formula è un **template Jinja**, lo stesso linguaggio dei modelli di Home Assistant. Deve restituire **un numero: i minuti di irrigazione** della zona. Il risultato viene comunque tenuto tra durata minima e massima.

**Passo 1, prova sul sicuro.** Apri *Strumenti → Modello* (prima della 2026.8: *Strumenti per sviluppatori → Modello*) e incolla, per esempio:

```jinja
{% set moisture = states('sensor.umidita_terriccio') | float(50) %}
{{ 40 - moisture / 2 }}
```

A destra vedi il risultato con i valori di adesso. Le variabili dell'integrazione (`moisture`, `temperature`…) lì non esistono, per questo le definisci tu con `{% set %}` per provare.

**Passo 2, mettila nell'integrazione.** *Configura → Formula*: incolla la formula **senza** le righe `{% set %}` delle variabili che l'integrazione ti fornisce già (vedi la tabella in *La formula nel dettaglio*). Prima di salvare compare l'**anteprima** con i minuti che darebbe a ogni zona: se un numero non ti convince, torna indietro e correggi.

**Passo 3, se serve, una formula per zona.** Nel form della zona, il campo *Formula della zona* sostituisce quella dell'impianto solo per quella zona.

Esempi, dal più semplice:

```jinja
{# Sempre 20 minuti #}
{{ 20 }}

{# Più secco = più minuti: 15 min al 70% di umidità, 35 min al 30% #}
{{ 50 - moisture / 2 }}

{# Come sopra, ma più acqua col caldo (oltre 25 °C) e meno se il meteo è nuvoloso o piovoso #}
{{ (50 - moisture / 2) * (1.3 if temperature > 25 else 1) * weather_factor }}

{# Metà dei minuti se piove adesso (per non irrigare affatto usa il blocco pioggia) #}
{{ (50 - moisture / 2) * (0.5 if raining else 1) }}

{# Litri necessari a riportare il terriccio al 60%, trasformati in minuti #}
{{ soil_volume * (60 - moisture) / 100 / flow_rate }}

{# Metà acqua se nella zona ci sono piante mediterranee #}
{{ (50 - moisture / 2) * (0.5 if 'rosmarino' in plants | lower or 'lavanda' in plants | lower else 1) }}

{# Minuti decisi da un tuo helper (input_number) #}
{{ states('input_number.minuti_irrigazione') | float(20) }}
```

Se una formula personale smette di funzionare (per esempio un sensore diventa *non disponibile*), l'integrazione usa quella predefinita e scrive l'errore nell'attributo `formula_error` del sensore *Durata prevista* della zona. Così non resti mai senza irrigazione.

### 6 bis. Il timer manuale (i pulsanti 15, 30, 60)

Nella card, sotto le zone, c'è una riga di quattro pulsanti. Scelgono **quanti minuti dura ogni zona** nei prossimi cicli:

| Pulsante | Cosa succede |
| --- | --- |
| ⏱ con la spunta (il primo) | Timer spento: i minuti li decidono la formula o l'AI, zona per zona. È la scelta normale |
| 15, 30, 60 | Ogni zona irriga esattamente 15, 30 o 60 minuti, al posto di formula e AI |

Quello acceso è evidenziato in blu. Alcune cose da sapere:
- **Non fa partire l'irrigazione.** Cambia solo la durata dei cicli successivi: quelli programmati e quelli avviati con *Avvia ora* o con il riquadro principale.
- **Resta attivo finché non lo cambi**, anche dopo un riavvio. Quando hai finito, ricordati di tornare sul primo pulsante, altrimenti tutti i cicli successivi useranno quei minuti fissi.
- Con il timer acceso **l'AI non viene consultata** e l'**autoapprendimento non impara** da quei cicli, perché la dose non l'hanno decisa loro.
- I blocchi meteo valgono lo stesso.

Serve per esempio dopo un trapianto, quando vuoi dare per qualche giorno una dose precisa, o per provare l'impianto. Corrisponde al selettore *Timer manuale*, che puoi usare anche nelle tue automazioni.

### 7. Configurare l'AI

1. **Scegli il servizio** nel passo *Analisi AI*:
   - **AI Task**: usa un'integrazione AI già configurata in Home Assistant (OpenAI, Google Gemini, Anthropic, Ollama…). È la scelta più semplice se ne hai già una;
   - **OpenAI, Anthropic, Gemini**: serve una **API key** del servizio. Il wizard mostra il link alla pagina dove crearla. Attenzione a copiare la **chiave segreta** (per OpenAI inizia con `sk-`, per Anthropic con `sk-ant-`, per Gemini con `AIza`) e non l'identificativo della chiave. Su OpenAI e Anthropic l'account deve avere un po' di credito prepagato (bastano pochi euro, vedi la FAQ sui costi);
   - **Ollama**: un modello che gira gratis su un computer della tua rete. Indica l'indirizzo (per esempio `http://192.168.1.20:11434`).
2. **Scegli il modello dalla tendina.** Con la chiave (o l'indirizzo di Ollama) l'integrazione scarica, gratis, l'elenco dei modelli che puoi usare: solo quelli che scrivono testo, in cima quello consigliato e poi i più recenti. Per Ollama vedi i modelli che hai scaricato. Se un modello non è nell'elenco (per esempio uno appena uscito) puoi scriverne il nome; se l'elenco non si riesce a scaricare, il campo diventa una casella di testo. Con AI Task non c'è niente da scegliere: il modello è quello dell'entità AI Task.
3. Prima di salvare viene inviata **una richiesta di prova**: se qualcosa non va, l'errore del servizio compare nel form. Una chiave sbagliata viene scoperta già scaricando l'elenco.
4. Scegli **cosa fare se l'AI non risponde**: irrigare con la formula (consigliato), irrigare con la formula e spegnere l'AI, oppure saltare il ciclo.
5. **Note per l'AI** (facoltative): tutto quello che non sta nei campi, per esempio "terrazzo molto ventoso", "vasi in terracotta che asciugano in fretta".
6. Accendi l'interruttore **Analisi AI** (o il pulsante giallo *AI* della card) e premi **Analizza ora**: vedi cosa deciderebbe adesso, zona per zona, senza aprire le valvole.

L'AI viene interpellata **all'inizio di ogni ciclo**, programmato o avviato a mano, dopo il controllo della pioggia. Non viene interpellata se il timer manuale è attivo o se avvii con una durata fissa.

### 8. Allarme terriccio secco

Nel passo *Programmazione* imposta la **soglia** (25% di default; 0 = spento). Se una zona con sensore resta sotto la soglia per 5 minuti ricevi **una notifica** sulle *Altre notifiche* (punto 4) e si accende il sensore binario *Terriccio secco* della zona. Non ricevi altre notifiche finché l'umidità non risale almeno 3 punti sopra la soglia: un valore che oscilla intorno al 25% non ti tempesta di messaggi.

### 8 bis. Autoapprendimento: ogni zona trova la sua dose

La formula (o l'AI) dà una dose di partenza ragionevole, ma ogni vaso si comporta a modo suo: terriccio, drenaggio, sole, quanto sono grandi le radici. L'autoapprendimento corregge la dose sui risultati veri.

**Come si accende.** Nel form della zona (*Riconfigura*) spunta **Autoapprendimento**, oppure usa l'interruttore nel riquadro *Programmazione* della zona, sulla card. È spento di default e si sceglie **zona per zona**. La zona deve avere un sensore di umidità del terriccio; senza, l'interruttore non ha effetto.

**Cosa fa dopo ogni irrigazione.**
1. Annota l'umidità prima di aprire la valvola.
2. Dopo la chiusura segue il sensore per **3 ore** e tiene il valore più alto (il picco: l'acqua ci mette un po' a scendere).
3. Confronta il picco con l'**obiettivo** (60% di default, *Obiettivo dell'autoapprendimento* nelle opzioni):
   - entro ±5 punti: va bene, non cambia nulla;
   - sotto: la volta dopo più acqua, fino al 15% in più;
   - sopra: la volta dopo meno acqua, fino al 15% in meno.
4. Il nuovo fattore moltiplica i minuti della formula o dell'AI dei cicli successivi. Resta tra ×0,5 e ×2, e i minuti restano sempre tra minimo e massimo della zona.

**Quando un ciclo non conta:** se piove durante le 3 ore, se il sensore non manda valori, se il ciclo è stato fermato prima della fine della zona, oppure se era un ciclo a durata fissa (timer manuale o `duration`), perché lì il fattore non si applica.

**Dove si vede.** Sulla card, sotto l'interruttore: fattore, numero di cicli appresi e ultimo picco confrontato con l'obiettivo (per esempio `×1,12 · 6 cicli · 52% → 60%`). Il sensore *Fattore appreso* di ogni zona ne conserva lo storico. Per ricominciare da capo usa l'azione `irrigazione_ai.reset_learning` sull'interruttore *Autoapprendimento* della zona. Spegnere l'autoapprendimento conserva il fattore ma smette di applicarlo.

**Che obiettivo scegliere.** Il 60% va bene per la maggior parte delle piante in vaso con un sensore capacitivo. Abbassalo (50–55%) per piante mediterranee e grasse, alzalo (65–70%) per ortaggi e piante assetate. Se vuoi obiettivi diversi per zona, usa due impianti.

### 8 ter. Sensore di portata: litri misurati e avvisi sull'acqua

Senza sensore l'integrazione **stima** i litri: minuti di apertura × portata della zona. Funziona bene finché la portata che hai scritto è giusta e la pressione non cambia. Un sensore sulla linea della zona invece li **misura**.

**Quali sensori vanno bene.** Due tipi, riconosciuti da soli dall'unità di misura:

| Tipo | Unità di esempio | Come si calcolano i litri | Dispositivi tipici |
| --- | --- | --- | --- |
| **Portata** (quanta ne passa adesso) | L/min, L/h, m³/h, gal/min, gal/h, ft³/min | Portata × tempo | Flussimetri a turbina letti da ESPHome o da uno Shelly |
| **Contatore** (quanta ne è passata in tutto, sale sempre) | L, m³, gal, ft³ | Differenza fra due letture | Contatori d'acqua smart Zigbee o Wi-Fi |

Dentro l'integrazione tutto viene convertito in litri, qualunque sia l'unità. Il form rifiuta un sensore che non misura acqua (per esempio una temperatura). Un sensore **per zona**, sulla linea di quella zona: un unico contatore sull'ingresso principale conterebbe insieme l'acqua di tutte le zone.

**Come si aggiunge.** *Riconfigura* la zona e scegli il sensore in *Sensore di portata*. L'integrazione si ricarica.

**Cosa cambia.**
- **Litri misurati** nel registro, nei contatori *Acqua* e nella dashboard Energia. Se il sensore smette di rispondere per un tratto, quel tratto si conta con la stima, così i totali non restano mai vuoti. Un contatore che si aggiorna in ritardo viene aspettato per 2 minuti dopo la chiusura della valvola.
- **Portata tarata da sola.** Dopo ogni apertura di almeno 2 minuti la portata misurata aggiorna una media, che poi si usa al posto di quella scritta nel form: per trasformare in minuti i litri dell'AI, nella formula (`flow_rate`) e per le stime. Le trovi tutte e due negli attributi del sensore *Acqua totale* della zona (`configured_flow_rate`, `measured_flow_rate`, `flow_rate_used`). `irrigazione_ai.reset_learning` riparte da zero.
- **Avvisi**, con una notifica sui servizi di *Altre notifiche* e sul sensore binario *Problema acqua* della zona (l'attributo `problem` dice quale); nella card la zona diventa rossa:

| Avviso | Quando | Cosa succede |
| --- | --- | --- |
| **Perdita** | Passa almeno 1 L con la valvola chiusa | Notifica; si spegne dopo un'ora senz'acqua o alla prossima apertura |
| **Poca o niente acqua** | Meno del 20% dell'acqua attesa (dopo 3 minuti con un sensore di portata, a fine apertura con un contatore) | Notifica: controlla rubinetto, filtro, gocciolatori |
| **Troppa acqua** | Più di 2,5 volte l'acqua attesa dopo il primo minuto (5 volte finché la portata non è tarata, nel caso quella del form sia molto lontana dal vero) | **La valvola si chiude** e arriva una notifica: controlla che un tubo non sia rotto o staccato |

Un'apertura con un avviso non cambia la portata tarata: un guasto non è la portata vera della zona.

**Irrigare a litri.** Accendi *Dose a litri* nel form della zona (serve il sensore di portata) e la valvola non si chiude più dopo un certo numero di minuti, ma quando sono passati i litri giusti. Utile se la pressione cambia durante il giorno o fra le stagioni.
- **Quanti litri.** L'AI decide già in litri: si usano quelli, moltiplicati per il fattore dell'autoapprendimento se è acceso. Con la formula, che dà minuti, i litri sono minuti × portata tarata (20 min × 0,7 L/min = 14 L). In ogni caso mai meno di quanto darebbe la durata minima né più della massima.
- **Il tempo resta.** L'ora di fine diventa una stima (litri mancanti ÷ portata), e la **durata massima** resta come limite di sicurezza: a quel punto la valvola si chiude anche se i litri non sono arrivati.
- **Se qualcosa non va** la zona finisce **a tempo**, con i minuti previsti, come se non avesse il sensore: quando il sensore smette di rispondere durante l'irrigazione, o quando vede poca o niente acqua (così un sensore guasto non tiene aperta la valvola fino al massimo).
- **Quando non si usa:** con il timer manuale o con una durata data a `irrigazione_ai.start` valgono i minuti scelti.
- **Nella card** la zona mostra la dose (`🎯 14 L · ~20 min`) e, durante l'irrigazione, l'avanzamento (`💧 9 / 14 L`) con l'ora di fine preceduta da `~`. Anche la Live Activity mostra i litri e l'ora di fine stimata.

### 8 quater. Pompa o valvola principale

Solo se l'acqua delle zone arriva da una **pompa** (pozzo, cisterna, autoclave) o passa da una **valvola generale** da aprire prima delle altre. Se non ce l'hai, salta questo punto: senza pompa non cambia niente.

La imposti in *Impostazioni → Dispositivi e servizi → Irrigazione AI → Configura*, nella sezione **Pompa o valvola principale (facoltativa)** in fondo al passo *Programmazione*: è chiusa finché non la apri. Ti chiede l'entità (`switch.…` o `valve.…`, non una delle valvole delle zone) e un **ritardo** in secondi (5 di default).

Cosa fa:

- **Segue le zone.** La pompa è accesa ogni volta che almeno una zona è aperta, qualunque sia il motivo: ciclo programmato, avvio dalla card, tocco su una zona, valvola aperta a mano o da un'altra automazione. Quando l'ultima zona si chiude, la pompa si spegne.
- **Ordine sicuro.** All'avvio si apre prima la valvola della zona e, dopo il ritardo, si accende la pompa. Alla fine si spegne prima la pompa e, dopo il ritardo, si chiude l'ultima valvola. Così la pompa non spinge mai contro valvole tutte chiuse, che per molte pompe è dannoso. Con una semplice valvola generale questo ordine non fa differenza.
- **Zone in sequenza.** La zona successiva si apre un attimo prima che la precedente si chiuda, così la pompa resta accesa per tutto il ciclo invece di fermarsi e ripartire a ogni zona.
- **Stop, errori e riavvii.** Fermando il ciclo o in caso di errore si spegne prima la pompa e poi si chiudono le valvole. Con *Chiudi le valvole all'avvio* attivo, una pompa rimasta accesa senza zone aperte dopo un riavvio si spegne. Per spegnerla si fanno gli stessi tre tentativi delle valvole, con avviso se non si spegne.

Se accendi la pompa tu, a mano, con le zone chiuse, l'integrazione non la tocca: la spegne solo quando si chiude l'ultima zona.

### 9. Usare l'integrazione nelle tue automazioni

Tutto quello che vedi nella card è un'entità o un'azione, quindi puoi usarlo nelle automazioni. Alcuni esempi:

```yaml
# Spegne una zona da novembre a marzo e la riaccende in primavera
triggers:
  - trigger: time
    at: "08:00:00"
actions:
  - action: irrigazione_ai.set_schedule
    target:
      entity_id: select.balcone_programmazione
    data:
      mode: "{{ 'off' if now().month in [11, 12, 1, 2, 3] else 'days' }}"
```

```yaml
# Avvia un ciclo extra di 10 minuti se fa molto caldo
triggers:
  - trigger: numeric_state
    entity_id: sensor.temperatura_esterna
    above: 35
actions:
  - action: irrigazione_ai.start
    data:
      duration: 10
```

```yaml
# Notifica speciale quando l'AI decide di non irrigare
triggers:
  - trigger: state
    entity_id: sensor.irrigazione_decisione_ai
    to: skip
actions:
  - action: notify.mobile_app_mio_telefono
    data:
      message: "Oggi niente acqua: {{ state_attr('sensor.irrigazione_decisione_ai', 'reason') }}"
```

I nomi delle entità dipendono dal nome che hai dato all'impianto e alle zone: li trovi in *Impostazioni → Dispositivi e servizi → Irrigazione AI*.

### 10. Se avevi già automazioni di irrigazione

Puoi provare l'integrazione senza toccare quello che hai: non modifica automazioni, helper, `configuration.yaml` o dashboard, usa solo le valvole e le notifiche che le assegni.

Finché convivono:
- metti **Chiusura di sicurezza = 0** e spegni **Chiudi le valvole all'avvio**, altrimenti l'integrazione chiuderebbe anche le valvole aperte dalle tue automazioni;
- scegli giorni o orari diversi da quelli delle tue automazioni, per non irrigare due volte;
- tieni presente che litri e calendario dell'integrazione conteranno anche le irrigazioni delle tue automazioni, come aperture manuali.

Quando sei pronto: **spegni** (non cancellare) le tue automazioni, riattiva le due sicurezze e sistema i giorni. Se cambi idea, riaccendi le automazioni e rimuovi l'integrazione: si porta via le sue entità e i suoi dati e non lascia altro, a parte lo storico nel database e le eventuali card nelle dashboard.

### 11. Problemi comuni

| Problema | Soluzione |
| --- | --- |
| Non vedo le card nuove, o vedo quelle vecchie | Ricarica la pagina svuotando la cache (Ctrl+Shift+R nel browser; nell'app chiudila del tutto e riaprila) |
| "La API key è stata rifiutata" | Hai copiato la chiave segreta e non il suo ID? È ancora attiva? Il progetto può usare il modello scelto? Il messaggio d'errore del servizio è riportato tra parentesi |
| Le *Durate AI* sono vuote | L'AI non ha ancora analizzato nulla: premi *Analizza ora* |
| Il blocco pioggia non scatta mai | Serve un sensore pioggia o un'entità meteo, e al momento dell'avvio devono indicare pioggia (sensore acceso o > 0; meteo `rainy`, `pouring`…). Il motivo di ogni blocco è nel calendario |
| Il blocco pioggia scatta anche quando non piove | Il meteo è una previsione per la zona: aggiungi un tuo sensore pioggia, che ha la precedenza. Se il motivo è "pioggia prevista", abbassa *Pioggia prevista entro* o mettila a 0 |
| Saltata per pioggia, gelo o vento ma voglio irrigare | Avvia con `force: true` da *Strumenti → Azioni*, oppure tocca il riquadro della zona per aprirla subito: vedi [Irrigare lo stesso](#irrigare-lo-stesso-nonostante-un-blocco) |
| L'autoapprendimento non cambia il fattore | Servono un sensore di umidità, un ciclo con formula o AI (non un timer fisso) e 3 ore senza pioggia dopo l'irrigazione. La card mostra cosa sta facendo |
| "Poca o niente acqua" ma l'acqua passa | Probabilmente il sensore misura un'altra linea, o ha l'unità sbagliata: confronta il suo valore con l'acqua usata davvero. Con un contatore, controlla che si aggiorni durante l'irrigazione |
| Il form rifiuta il sensore di portata | Non ha un'unità da acqua: deve essere una portata (L/min, m³/h, gal/min…) o un volume (L, m³, gal…) |
| I litri restano a 0 | Controlla la portata della zona: con 0 L/min i litri sono sempre 0 |
| "Impossibile configurare" dopo un aggiornamento | *Impostazioni → Sistema → Registri*, cerca `irrigazione_ai` e apri una [issue](https://github.com/acaonweb/irrigazione-ai/issues) con il messaggio |
| Una valvola non si chiude | L'integrazione riprova tre volte e ti avvisa: controlla la batteria e la copertura radio della valvola |
| Ho cambiato le opzioni durante un ciclo e non succede niente | È voluto: le modifiche si applicano alla fine del ciclo, per non interrompere l'irrigazione |
| La Live Activity non compare o non si aggiorna | Manca uno dei requisiti: vedi il punto 5 |


## 🧭 Il wizard, passo per passo

| Passo | Cosa chiede |
| --- | --- |
| 1. Impianto | Nome; entità meteo, sensori di temperatura e umidità esterna, sensore pioggia, sensore vento: tutti facoltativi (senza meteo né sensore pioggia il blocco pioggia resta inattivo) |
| 2. Zone | Una o più zone: valvola, sensore del terriccio, portata, durata minima e massima, coefficiente, volume, esposizione, piante, quando irrigarla (spenta, un giorno sì e uno no, giorni scelti, tutti i giorni), autoapprendimento, sensore di portata e dose a litri facoltativi, formula propria facoltativa; in una sezione facoltativa, chiusa, più passate con la pausa fra l'una e l'altra |
| 3. Programmazione | Formato di orari e date; partenza riferita al tramonto, all'alba (con scostamento in minuti, anche negativo) o a un orario fisso; in una sezione facoltativa, chiusa, una seconda partenza con la soglia "solo se fa caldo"; zone in parallelo o in sequenza, chiusura di sicurezza, chiusura al riavvio, dispositivi per la Live Activity, pagina da aprire, altre notifiche (per esempio Pushover), soglia dell'allarme terriccio secco, soglie di pioggia prevista, gelo e vento, obiettivo dell'autoapprendimento; in una sezione facoltativa, chiusa, pompa o valvola principale con il suo ritardo |
| 4. Formula | Editor Jinja con anteprima dei minuti per zona |
| 5. Analisi AI | Nessuna, AI Task, OpenAI, Anthropic, Gemini od Ollama; API key o indirizzo, poi il modello da una tendina con quelli che puoi usare; comportamento se l'AI non risponde; note per l'AI (piante, vasi, clima); editor del prompt |

Tutto si può cambiare dopo da **Configura** (opzioni) e da **Aggiungi zona / Riconfigura** sulle singole zone.

## 🎛️ Card

Le trovi in *Aggiungi scheda* cercando **"Irrigazione AI"**, oppure in YAML:

```yaml
type: custom:irrigazione-ai-card          # comandi
title: Irrigazione Generale               # facoltativo
entity: sensor.irrigazione_stato          # facoltativo, se hai più impianti
time_format: "24"                         # facoltativo: "24" o "12" (default: opzioni dell'integrazione o profilo)
date_format: dmy                          # facoltativo: dmy, mdy o ymd
```

```yaml
type: custom:irrigazione-ai-charts-card   # grafici
title: Consumo 7 giorni                   # facoltativo: titolo del grafico a colonne
```

```yaml
type: custom:irrigazione-ai-log-card      # registro
log_rows: 3                               # facoltativo: righe prima di "Mostra tutti"
log_items: 8                              # facoltativo: eventi massimi
```

```yaml
type: custom:irrigazione-ai-moisture-card  # umidità del terriccio di sensori a scelta
entities:
  - entity: sensor.prezzemolo_umidita
    name: Prezzemolo
  - entity: sensor.rosmarino_umidita
    name: Rosmarino
hours: 120                                 # facoltativo: ore mostrate (default 5 giorni)
threshold: 25                              # facoltativo: soglia "secco" (default quella dell'impianto)
```

Le colonne dei 7 giorni usano le statistiche di Home Assistant, calcolate alla fine di ogni ora: su un'installazione nuova compaiono dopo il primo ciclo e la prima ora completa.

**Vista pronta**, due colonne: comandi e registro a sinistra, grafici a destra (modifica dashboard → ⋮ → *Editor di configurazione*, oppure una nuova vista in YAML):

```yaml
title: Irrigazione
path: irrigazione
icon: mdi:sprinkler
type: sections
max_columns: 2
sections:
  - type: grid
    cards:
      - type: custom:irrigazione-ai-card
        grid_options: { columns: full }
  - type: grid
    cards:
      - type: custom:irrigazione-ai-log-card
        grid_options: { columns: full }
  - type: grid
    cards:
      - type: custom:irrigazione-ai-charts-card
        grid_options: { columns: full }
```

Toccando una zona apri o chiudi la sua valvola (vale la chiusura di sicurezza). Toccando una durata si aprono i dettagli del sensore. La batteria della valvola viene trovata da sola, se il dispositivo della valvola ha un sensore batteria. I grafici si aggiornano ogni 10 minuti.

## 🧩 Entità

| Entità | A cosa serve |
| --- | --- |
| Interruttore *Irrigazione* | Acceso = ciclo in corso. Accenderlo avvia, spegnerlo ferma e chiude le valvole |
| Interruttore *Blocco pioggia* | Se piove, o è prevista pioggia entro le ore impostate, il ciclo non parte |
| Interruttore *Analisi AI* | A ogni ciclo l'AI decide se e quanto irrigare |
| Selettore *Timer manuale* | Spento, oppure 15/30/60 minuti per ogni zona al posto di formula e AI; resta finché non lo cambi |
| Pulsanti *Avvia ora*, *Ferma*, *Analizza ora* | Comandi immediati |
| Sensori *Stato*, *Tempo rimanente*, *Prossima irrigazione*, *Ultima irrigazione*, *Ultimo blocco* | Stato dell'impianto |
| Sensore *Decisione AI* | Irrigare / Saltare / Errore, con motivo e litri per zona |
| Sensori *Acqua oggi*, *Acqua questo mese*, *Acqua totale* | Litri di tutte le zone |
| Calendario *Registro irrigazioni* | Cicli, aperture manuali, cicli saltati, prossima irrigazione |
| Per zona: sensore binario *Terriccio secco* | Acceso dopo 5 minuti sotto la soglia; attributi `moisture` e `threshold` |
| Per zona: selettore *Programmazione* | Spenta, un giorno sì e uno no, giorni scelti, tutti i giorni; negli attributi i giorni (`days`) e la prossima irrigazione della zona (`next_run`) |
| Per zona: interruttore *Autoapprendimento* | Accende o spegne l'autoapprendimento della zona; negli attributi fattore, cicli appresi, ultimo picco e obiettivo |
| Per zona: sensore *Fattore appreso* | Il fattore di correzione della zona (1 = nessuna), con il suo storico |
| Per zona: sensore binario *Problema acqua* | Solo con un sensore di portata: acceso con perdita, poca o niente acqua, o troppa acqua (attributo `problem`: `leak`, `no_flow`, `high_flow`) |
| Per zona: *Durata prevista*, *Durata AI*, *Fine prevista*, *Acqua oggi*, *Acqua totale* | Minuti, litri e orari della zona; nella durata prevista ci sono anche formula usata ed eventuale errore; con la dose a litri *Fine prevista* è una stima e contiene `liters_target` e `liters_done` |

## 🛠️ Servizi

| Servizio | Cosa fa |
| --- | --- |
| `irrigazione_ai.start` | Avvia un ciclo. Facoltativi: `config_entry_id`, `duration` (minuti per tutte le zone), `force` (ignora pioggia, pioggia prevista, gelo e vento) |
| `irrigazione_ai.stop` | Ferma il ciclo e chiude le valvole |
| `irrigazione_ai.set_schedule` | Cambia la programmazione di una zona (destinazione: il suo selettore *Programmazione*). `mode`: `off`, `alternate`, `days`, `daily`; `days`: per esempio `[mon, wed, sat, sun]`. Solo i giorni impostano anche "giorni scelti"; una lista vuota spegne la zona |
| `irrigazione_ai.analyze` | Chiede all'AI una valutazione senza irrigare e restituisce decisione, motivo, litri e minuti per zona |
| `irrigazione_ai.reset_learning` | Riporta a 1 il fattore appreso di una zona (destinazione: il suo interruttore *Autoapprendimento*) |

## 🧪 La formula nel dettaglio

Formula predefinita:

```jinja
{{ (20 + 20 * (100 - moisture) / moisture + 20 * temperature / 25) * 0.9 * weather_factor * coefficient }}
```

| Variabile | Significato |
| --- | --- |
| `moisture` | Umidità del terriccio della zona in % (minimo 10; 50 senza sensore) |
| `moisture_raw` | Umidità del terriccio così com'è (`none` se manca) |
| `temperature` | Temperatura esterna in °C (20 se manca) |
| `humidity` | Umidità esterna in % (`none` se manca) |
| `weather` | Stato dell'entità meteo (`sunny`, `cloudy`, `rainy`…) |
| `raining` | Vero se piove adesso (sensore pioggia o, se manca, meteo) |
| `weather_factor` | Sereno 1,1 · poco nuvoloso 0,8 · nuvoloso 0,5 · nebbia 0,6 · pioggia 0,2 · altro 1 |
| `coefficient`, `flow_rate`, `soil_volume`, `exposure` | Dati della zona (portata in L/min, volume in L, `north`/`south`/`east`/`west`) |
| `min_duration`, `max_duration` | Limiti della zona in minuti |
| `plants` | Piante della zona, come le hai scritte (testo vuoto se non indicate) |

Il risultato resta sempre tra durata minima e massima. Se una formula personalizzata smette di funzionare, per esempio perché un sensore diventa non disponibile, si usa quella predefinita e l'errore compare nell'attributo `formula_error`.

```jinja
{# Litri in base al volume del terriccio, convertiti in minuti #}
{{ soil_volume * (60 - moisture) / 100 / flow_rate }}

{# Più acqua con l'esposizione a sud #}
{{ (40 - moisture / 2) * (1.3 if exposure == 'south' else 1) * weather_factor }}

{# Meno acqua alle piante mediterranee #}
{{ (40 - moisture / 2) * (0.6 if 'rosmarino' in plants | lower else 1) * weather_factor }}

{# Tempo fisso deciso da un helper #}
{{ states('input_number.minuti_irrigazione') | float(20) }}
```

## 🤖 L'AI nel dettaglio

**Cosa riceve:**
- data e ora;
- posizione approssimata (un solo decimale);
- meteo attuale, vento compreso;
- se piove adesso, e ore e percentuale di pioggia nelle ultime 12 ore (dal sensore pioggia se c'è, altrimenti dal meteo);
- previsioni orarie delle prossime 12 ore;
- per ogni zona: piante, umidità del terriccio, volume, esposizione, portata, limiti, minuti della formula e acqua già data nelle ultime 24 ore;
- le tue note.

**Le regole che segue:**
- stima l'evapotraspirazione del substrato;
- sottrae la pioggia caduta e quella prevista;
- dimensiona i litri sul **volume del terriccio** di ogni zona: più substrato, più acqua per arrivare alla stessa umidità;
- non irriga se ha piovuto per più di metà delle ore recenti o se è attesa pioggia significativa;
- dà 0 litri sopra il 70% di umidità del terriccio;
- dà un minimo di mantenimento tra 50% e 65%, anche con volumi grandi (oltre 1000 L);
- se ha piovuto meno di metà delle ore, riduce i litri in proporzione;
- dosa l'acqua sulle **piante**: poca per quelle resistenti alla siccità (succulente, cactus, rosmarino, lavanda, olivo, aromatiche mediterranee), di più per ortaggi, piante da fiore o a foglia larga, agrumi in vaso e piante giovani, tenendo conto della stagione;
- con l'esposizione a sud aumenta l'acqua, a nord la riduce.

**Il prompt è modificabile.** Nelle opzioni AI c'è l'editor (template Jinja), già compilato con il prompt predefinito. Variabili:

| Variabile | Contenuto |
| --- | --- |
| `data_json` | Tutti i dati qui sopra in JSON (se il tuo prompt non usa i dati, vengono aggiunti in fondo da soli) |
| `data` | Gli stessi dati come oggetto, per esempio `data.weather_now.temperature_c` |
| `zones`, `weather_now`, `rain_last_hours`, `forecast_next_hours` | Le singole parti dei dati |
| `notes` | Le tue note per l'AI |
| `language` | La lingua in cui l'AI deve rispondere |

In fondo l'integrazione aggiunge sempre le istruzioni sul formato della risposta (chiavi JSON e lingua dei motivi), perché è da lì che ricava i litri. Un prompt che non funziona viene rifiutato prima di salvare. Svuotando il campo torni al prompt predefinito, che riceve i miglioramenti delle nuove versioni.

```jinja
Sei un agronomo esperto di piante in vaso su un terrazzo ventoso.
{% for z in zones %}- {{ z.name }}: {{ z.soil_moisture_percent }}% di umidità, {{ z.soil_volume_liters }} L
{% endfor %}
Oggi ci sono {{ weather_now.temperature_c }} °C. Dati completi: {{ data_json }}
```

**Cosa restituisce:** se irrigare, un motivo breve (nella lingua di Home Assistant) e, per ogni zona, i litri e un breve riassunto tecnico ("ha piovuto a sufficienza" quando i litri sono 0 per la pioggia). I litri diventano minuti con la portata della zona, arrotondati per eccesso e limitati tra minimo e massimo. Con l'autoapprendimento acceso, quei minuti vengono poi moltiplicati per il fattore appreso della zona. Una zona con 0 litri resta chiusa.

**Se qualcosa va storto:**
- *irriga con la formula* (predefinito);
- *irriga con la formula e spegni l'analisi AI*;
- *salta il ciclo*.

In ogni caso arriva una notifica. Con il timer manuale, o con una durata passata a `irrigazione_ai.start`, l'AI non viene interpellata.

## 📒 Storico e consumi

I litri si calcolano come tempo di apertura per portata, oppure si misurano se la zona ha un sensore di portata, per ogni apertura (cicli e manuali), e si aggiornano ogni 30 secondi mentre una valvola è aperta. "Oggi" si azzera a mezzanotte, "questo mese" il primo del mese. Storico e contatori restano dopo i riavvii (sono salvati in `.storage`) e vengono cancellati se rimuovi l'integrazione. Il registro conserva gli ultimi 1000 eventi.

### Nella dashboard Energia

Home Assistant ha una dashboard già pronta per i consumi di casa, **Energia**, con grafici per giorno, settimana, mese e anno. Non compare nella dashboard Panoramica: è una voce a parte nella barra laterale, e appare solo dopo che le hai dato almeno una fonte. I sensori *Acqua* dell'integrazione sono già nel formato giusto (litri, contatore che sale), quindi puoi usarli lì.

1. **Impostazioni → Dashboard → Energia** (oppure apri direttamente `/config/energy`).
2. Nella sezione **Consumo d'acqua** premi **Aggiungi fonte d'acqua**.
3. Scegli **Acqua totale** dell'impianto, per il consumo complessivo dell'irrigazione, oppure **Acqua totale** di ogni zona, aggiungendole una per una, per vedere i consumi separati. Non mettere sia il totale dell'impianto sia quelli delle zone, altrimenti i litri si contano due volte.
4. Salva. Nella barra laterale compare **Energia**; i grafici si riempiono dalla prima ora completa dopo l'aggiunta (lo storico precedente non viene ricostruito).

## ❓ Domande frequenti

**Posso usarla senza sensori?** Sì. Meteo e sensori sono tutti facoltativi. Con la formula `{{ 20 }}` hai un timer fisso con programmazione, sicurezza e registro.

**Aggiorno dalla 0.9: cosa succede ai giorni?** Ogni zona eredita la frequenza che avevi (per esempio "una volta a settimana, lunedì" diventa "giorni scelti: lunedì"), quindi l'impianto continua a irrigare negli stessi giorni. Il vecchio selettore *Frequenza* sparisce.

**Aggiorno alla 0.16: cambia qualcosa da solo?** Due cose: i controlli di pioggia prevista (2 ore), gelo (3 °C) e vento forte (30 km/h) partono con le soglie di default, quindi in una sera di gelo o di vento il ciclo si salta e arriva una notifica. Le cambi o le spegni nelle opzioni. L'autoapprendimento invece parte spento in tutte le zone.

**In che lingua sono i testi?** Form, entità e card seguono la lingua del tuo profilo. Notifiche, Live Activity, eventi del calendario e motivazioni dell'AI seguono la lingua di sistema (Impostazioni → Sistema → Generale): oggi italiano e inglese, le altre lingue usano l'inglese.

**Quanto costa l'AI?** Una richiesta per ciclo, più quelle che lanci con *Analizza ora*. Con modelli piccoli (per esempio `gpt-4.1-mini` o `gemini-2.5-flash`) ogni richiesta costa una frazione di centesimo: con 2–3 cicli a settimana, 5 € di credito durano ben più di un anno. Con Ollama in locale, o con AI Task su un modello locale, è gratis.

**La Live Activity funziona su Android?** Sì, come Live Update da Android 16. Sulle versioni precedenti arriva come notifica normale, che si aggiorna al suo posto.

**La Live Activity non compare o resta ferma: perché?** Quasi sempre manca uno dei requisiti: app Companion non collegata o con le notifiche disattivate, Live Activity disattivate nelle impostazioni iOS dell'app, oppure accesso remoto assente o non inserito nell'app. Prova con il Wi-Fi spento: se l'app non apre Home Assistant, sistema prima l'accesso remoto (vedi [guida, punto 5](#5-live-activity-requisiti-e-impostazione)).

**Posso avere più impianti?** Sì: aggiungi l'integrazione più volte, una per impianto (per esempio terrazzo e giardino). Un solo impianto basta per zone con esposizione, piante o formule diverse; ne serve un secondo solo per un orario di partenza diverso, un altro meteo o sensore pioggia, un'altra configurazione AI o un luogo separato.

## ☕ Ti piace?

Se Irrigazione AI ti fa risparmiare acqua (e automazioni), puoi offrirmi un caffè:

<a href="https://buymeacoffee.com/acaonweb"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy me a coffee" height="45"></a>

Segnalazioni e idee sono benvenute nelle [issue](https://github.com/acaonweb/irrigazione-ai/issues).

---

## English

The full English documentation is in **[README.md](README.md)**.

## Novità

Cosa cambia in ogni versione: [CHANGELOG.md](CHANGELOG.md) (in inglese). Le stesse note compaiono nel Marketplace quando c'è un aggiornamento.

## Licenza

MIT
