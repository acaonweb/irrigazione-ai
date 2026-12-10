## Servizio meteo e sensori tuoi

Il primo passo del wizard ha un'**entità meteo** (qualsiasi servizio meteo di Home Assistant, per esempio Met.no) e alcuni sensori facoltativi. Si possono combinare: i sensori danno i valori di *adesso* misurati a casa tua, l'entità meteo dà le *previsioni*, che un sensore non può dare.

| Dato | Da dove arriva | A cosa serve |
| --- | --- | --- |
| Temperatura adesso | Sensore temperatura esterna, altrimenti l'entità meteo | Formula (`temperature`), AI, gelo adesso, "solo se fa caldo" |
| Umidità adesso | Sensore umidità esterna, altrimenti l'entità meteo | Formula (`humidity`), AI |
| Piove adesso | Sensore di pioggia, altrimenti l'entità meteo | Blocco pioggia |
| Vento adesso | Anemometro, altrimenti l'entità meteo | Blocco vento |
| Pioggia prevista, gelo previsto, massima prevista, prossime 12 ore | Entità meteo (previsione oraria) | Blocco pioggia prevista, blocco gelo, seconda partenza, AI |

Se un sensore smette di rispondere, il suo valore si prende dall'entità meteo; se manca anche quello, il controllo che lo usa si salta e l'irrigazione va avanti.
