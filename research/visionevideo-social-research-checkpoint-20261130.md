# VisioneVideo / ArtVision — memoria centrale ricerche social (30 novembre 2026)

## Punto di ingresso obbligatorio per pianificare nuove ricerche
Leggere [indice dei dati e dei 38 run](visionevideo-social-research-index-v1.json), poi consultare le fonti puntuali prima di chiedere nuove estrazioni ad Apify o Bright Data. Indice verificato mediante rilettura dei cinque archivi: 329 ID Facebook e 25 shortcode Instagram riconoscibili, non necessariamente tutti con gli stessi campi. Non equivale a 354 video analizzati integralmente né a tutti i 450 Reel del benchmark musicale. L'indice è inventario di presenza, non validazione automatica delle misure.

## Archivi conservati
- [Originale normalizzato 158 Reel](visionevideo-apify-historical-evidence-20261127.json), invariato.
- [38 run, indice e ID/campi](visionevideo-social-research-index-v1.json).
- [Dati individuali, post, confronti, copertine](visionevideo-apify-log-recovery-20261130.json): 158 Reel + 57 schede post, 5 profili corrispondenti e benchmark, 9 coppie, 10 post associati, 64 caption aggregate, 225 metadati miniature (158+35+16+16), 40 confronti per ID e 8 gruppi. 52 corrispondenze Reel/post secondo precedenti riepiloghi; usare ID esatti. Non sommare campioni sovrapposti.
- [Musica e giovani creator](visionevideo-apify-music-young-creators-recovery-20261130.json): 14 pagine, 450 Reel nel benchmark musicale, 214 con nome traccia, 150 solo etichetta original audio, 86 mancanti, 85 etichette musicali distinte, 50 righe di classifica recuperate; 8 controlli distribuzione, 6 sequenze iniziali osservate, 5 audit volume, 47 post e 4 gruppi Reel.
- [Scoperta, pagine deboli e AV](visionevideo-apify-discovery-av-recovery-20261130.json): 7 gruppi low-sample (uno è comparatore forte; uno privo di risultati), 5 coorti, 47 candidati scoperti/67 record profili/16 verificati sopra 1.000 follower, 2 benchmark aggiuntivi, 6 misure visive/movimento e 5 audio/speech da campione Instagram.
- [Cross-platform, sottotitoli, engagement](visionevideo-apify-crossplatform-engagement-recovery-20261130.json): 25 Reel Instagram, 6 misure AV sul medesimo campione, 16 tracce sottotitoli e 6 riepiloghi accesso, 12 vincitori engagement, 3 coorti musica, stato annunci alla data osservata.
- [Diagnostica e recuperi residui](visionevideo-apify-diagnostics-recovery-20261130.json): errori 402/403, nomi omonimi, accessi media, tentativi speech, 21 metadati formato, 12 letture vincitori; log senza output strutturato solo referenziato. Nessuna aggiramento DRM o limitazioni.
- [Analisi per età e durata](visionevideo-apify-age-stratified-20261130.md).
- [Catalogo 40 candidati musica](artvision-music-candidate-registry-v2-20261130.json), separato: non è una lista di tracce autorizzate né una copia della classifica Apify.
- [Regole e registro V3](../docs/FACEBOOK_REELS_LEARNING_V3_20261130.md): applicare separazione legacy/nuove produzioni, gate artistici e diritti.

## Risultati verificati
ExplicandoPinturas (ID 61590894236437): 158 Reel, 58.788.357 play cumulativi pubblici, mediana 106.500, 84 >=100k, 21 >=1M, durata mediana 66,714s, mediana dei milionari 81,464s; 394.393 follower alla rilevazione del 27/11. Instagram stesso brand: 289.460 follower, 25 Reel nel campione. Il dato pubblicitario "not currently running ads" vale solo alla data osservata; nessuna stima verificata di spesa storica o follower acquistati.

| Durata | n | Mediana play |
|---|---:|---:|
| <=30s | 1 | 39.000 |
| 31–60s | 58 | 35.000 |
| 61–90s | 73 | 185.000 |
| 91–120s | 24 | 157.000 |
| >120s | 2 | 604.650 |

L'analisi per età mostra un vantaggio 61–90s nelle coorti più vecchie, non costante nei recenti; nessuna durata obbligatoria. Cinque coppie con stessa etichetta audio differiscono ~28–136x: musica da sola non spiega il successo.

| Pagina | Follower | Mediana play | Max |
|---|---:|---:|---:|
| Old History01 | 66.679 | 37.000 | 13.000.000 |
| Art Beyond Time | 3.293 | 3.100 | 873.000 |
| Antiche Leggende | 52.192 | 60.000 | 320.000 |
| Tell me Everything | 1.653 | 432 | 423.000 |
| Don Filósofo | 896.564 | 29.000 | 1.000.000 |
| Más Allá del Lienzo | 71.682 | 6.900 | 580.000 |
| Masseria Saccente | 1.611 | 973 | 16.000 |
| History of Art Washington | 724 | 85,5 | 973 |
| Hidden ART Explained | 18 | 196 | 868 |
| Stories Through Paintings | 9 | 2 | 1.000 |
| Art History Explained (campione low) | 22 | 58,5 | 168 |
| Art Explained Arabic | 197.918 | 299.500 | 1.000.000 |

Campioni disomogenei per età, formato, dimensione e nicchia; confronti descrittivi. Nessun zero per campione senza osservazioni.

Musica: La Maritza 80 Reel / mediana 251.500 nel campione aggregato; The World We Knew 18 / 180.000; Adagio 13 / 86.000. Non inferire causalità o licenze. 35 etichette oltre le prime 50 non dettagliate nei log recuperati; non cercarle di nuovo se recuperabili da fonti storiche autorizzate.

Caption ExplicandoPinturas: 52 recenti, mediana 815,5 caratteri / 124 parole / 5 hashtag, mediana play 15.000; 12 storiche selezionate, mediana 791 caratteri / 129,5 parole / 5 hashtag, mediana play 1.550.000. Campioni selezionati: niente prescrizione fissa di lunghezza o hashtag. Copertine: 9/10 vicine al primo frame nel sottocampione ExplicandoPinturas; non imporre luminanza o saturazione universali. AV: campione Instagram 6 video 720x1280; non generalizzare a Facebook o simulare ascolto umano, e non inferire assenza audio online da stream non ottenuto.

## Lacune e prossime priorità (non esecuzioni)
P0: riconciliare indice con registri e dataset storici autorizzati, identificare le informazioni mancanti per ID/campo. Nessuna nuova ricerca a pagamento.
P1: studio reale dei primi 3–7s e finale dei migliori/peggiori già individuati, con accesso consentito; distinguere hook visivo, soggetto, narrazione, regia, ritmo, voce, musica, testo, sottotitoli, cover, caption, hashtag e finale. I log non certificano la visione/ascolto integrale.
P2: campione comparabile di pagine giovani, mediocri, inattive e forti; evitare confondere pagine omonime, primi Reel osservati con data creazione, e assenza di dati con fallimento. Obiettivo 20 forti/20 deboli ancora non completato; pilot 5x20 solo dopo costi e autorizzazioni verificati.
P3: nuove osservazioni longitudinali a età comparabile, follower growth reale da più snapshot, contatori a 7/30 giorni. Storico pubblicitario o sponsorizzazioni solo con evidenza; non inferire retention privata.
P4: musica: 35 etichette mancanti, analisi BPM/beat/dinamica, fonti/diritti esatto master, piattaforma/territori e QA. Non copiare le registrazioni concorrenti. Quarantena e gate invariati.

## Protocollo nuovo provider
1. Leggere indice per ID canonico e piattaforma. Distinguere campi presenti ma storici, campi mancanti, metrica diversa, aggiornamento motivato. Un dato storico non soddisfa una richiesta di dato attuale.
2. Riusare i risultati esistenti, archiviare nuovi snapshot separati con fonte, data osservazione, campo/unità, ID canonico, costi e stato; preservare dati originali. Duplicati per (piattaforma, ID, campo, osservazione); mai sommare aggregati e righe sovrapposte.
3. Prima di ogni raccolta esterna verificare autorizzazione, effettiva eleggibilità del servizio free tier, quota, budget 0 EUR e blocco preventivo. Bright Data handshake e inventario 12 strumenti PASS (46529810355), quattro letture fatturazione HTTP 403 PERMISSIONS: HOLD su nuove estrazioni. Nessun nuovo cron, spesa, o raccolta automatica. Rispetto condizioni delle piattaforme.
4. Dopo ogni ricerca aggiornare indice/registro e indicare dati mancanti, costi effettivi e conclusioni non causali. Nessun cambio automatico alle regole artistiche o pubblicazione. I Reel propri legacy non entrano nel campione di apprendimento strategico.

## Limiti del recupero
Riletti 38 log pertinenti del branch diagnostico (27–30/11); 37 con record strutturati selezionati, uno con sola fonte. Alcuni run riusciti tecnicamente hanno risultati nulli, errori o campioni ripetuti. Le copie strutturate omettono testo creativo di terzi, profili non verificati, raw media, liste di reazioni individuali e dati di autenticazione; rimandano ai log originali. Non sono l'export integrale dei dataset Apify. Il primo test Enfermedad cromática (20 post/16 Reel, costo 0,101 USD) risulta in precedenti conversazioni, da riconciliare con ricevuta/log originale; non trattarlo come dato per-ID verificato. Nessun nuovo costo o chiamata ad Apify/Bright Data durante questo recupero.
