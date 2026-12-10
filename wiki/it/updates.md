## Aggiornare

Quando esce una nuova versione, Home Assistant la mostra tra gli aggiornamenti (*Impostazioni → Aggiornamenti*) e nel Marketplace, di solito qualche ora dopo la release su GitHub. Ogni release ha le sue note, prese dal [changelog](https://github.com/acaonweb/irrigazione-ai/blob/main/CHANGELOG.md).

1. Lascia spuntato **Crea backup**: è la tua rete di sicurezza.
2. Installa l'aggiornamento e riavvia Home Assistant.
3. Se le card sembrano quelle vecchie, ricarica la pagina nel browser o chiudi e riapri l'app.

Impostazioni, zone, registro e fattori appresi restano come sono.

## Tornare a una versione precedente

1. Apri **Irrigazione AI** nel Marketplace.
2. Menu con i tre puntini → **Scarica di nuovo**, scegli la versione (per esempio `v0.20.0`) e conferma.
3. Riavvia Home Assistant.

Le impostazioni fatte con una versione più nuova (per esempio la pompa) una versione vecchia le ignora, e tornano quando aggiorni di nuovo. Se qualcosa è andato storto davvero, ripristina il backup fatto prima dell'aggiornamento. Ogni versione resta disponibile su GitHub, in [Releases](https://github.com/acaonweb/irrigazione-ai/releases).

## Togliere l'integrazione

*Impostazioni → Dispositivi e servizi → Irrigazione AI → menu con i tre puntini → Elimina*, poi toglila dal Marketplace. Valvole, sensori e le altre tue automazioni non vengono toccati; le card vanno tolte a mano dalle dashboard. Se la usavi al posto di vecchie automazioni, riaccendi quelle.
