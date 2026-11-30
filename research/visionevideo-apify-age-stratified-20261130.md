# Apify: analisi stratificata per età dei Reel — 30 novembre 2026

Fonte immutata: [archivio storico](visionevideo-apify-historical-evidence-20261127.json), osservazione 2026-11-27T16:21:59.781Z; Apify run HAfCx8rru84hMerus. 158 Reel distinti. Nessun nuovo actor o spesa. Analisi aggiuntiva, non modifica alle regole.

## Metodo
Età = (timestamp osservazione - published_at) / 86400000, in giorni. Intervalli età [min,max), durata (min,max]. Mediana dei contatori pubblici cumulativi; n riportato in ogni cella. Esclusi 7 Reel con età <7 giorni dalla tabella. Non sono metriche di reach, retention, crescita a età fissa né causalità. Età e periodo di pubblicazione sono confusi in una sola rilevazione.

| Età (giorni) | Tutti n / mediana | 31–60s n / mediana | 61–90s n / mediana | 91–120s n / mediana |
|---|---:|---:|---:|---:|
| 7–29 | 25 / 12000 | 9 / 15000 | 12 / 9250 | 4 / 23000 |
| 30–59 | 28 / 23500 | 10 / 20000 | 12 / 26000 | 4 / 32500 |
| 60–89 | 27 / 179000 | 12 / 41500 | 12 / 214000 | 3 / 1200000 |
| 90–179 | 71 / 395000 | 21 / 229000 | 36 / 526500 | 13 / 383000 |

Nei gruppi di 7–29 e 30–59 giorni: zero Reel >=1M. Nei gruppi 60–89: 4; 90–179: 17. I dati non dimostrano che un video recente crescerà col tempo: periodo, soggetto, distribuzione e promozioni non controllati.

## Coppie stessa etichetta audio
| Pagina | ID high | ID low | Play high/low | Rapporto | Distanza giorni |
|---|---|---|---:|---:|---:|
| Art Beyond Time | 2620158768433604 | 4498782107103899 | 873000 / 6400 | 136.4 | 6.68 |
| Mas Alla del Lienzo | 1485372150145111 | 1503583894990932 | 580000 / 5200 | 111.5 | 1.06 |
| ExplicandoPinturas | 1038931015870136 | 1733969867901978 | 761000 / 9600 | 79.3 | 7 |
| Mas Alla del Lienzo | 1644046310363739 | 1097433553111177 | 101000 / 3300 | 30.6 | 0.85 |
| ExplicandoPinturas | 1504188668242479 | 1140605122165465 | 142000 / 5100 | 27.8 | 7 |

Coppie selezionate storicamente, non casuali; etichetta audio uguale non garantisce identico mix o registrazione. Priorità per futura visione reale: le due coppie Mas Alla del Lienzo (gap < 2 giorni), confrontare soggetto, primi 3–7s, promessa/payoff, progressione, voce, testo, musica, finale e cover. Non inventare osservazioni AV.

## Decisioni
- 61–90s resta ipotesi per Critico d'Arte; rispettare le durate attive e la regia per opera, senza accorciare artificialmente.
- Cinema breve separato; nessun cambio obbligatorio ai gate editoriali o licenze.
- Prossimo nuovo campione: pilot 5 pagine x 20 Reel, poi espansione fino a 40 pagine, separando coorti per formato ed età. Preferire ripetizione contatori per misure a 7/30 giorni. Nessuna inferenza su promozione o retention privata.
- Ultimo refresh storico 403 documentato nel registro V3; non ripetere chiamate a pagamento o ricaricare per aggirarlo. Nessun nuovo dato acquisito da Apify in questo ciclo.
