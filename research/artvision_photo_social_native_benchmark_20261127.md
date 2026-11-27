# ArtVision Photo Editorial — benchmark social-native: evidenza storica 01

Data di ricerca: 2026-11-27. Beta 0.5. Solo ricerca, nessuna pubblicazione o modifica alla produzione video.

## Fonte primaria e limiti
Francesca Carabini, Università di Urbino, L'arte nei media digitali: comunità, linguaggi e pratiche nel panorama italiano, a.a. 2017/2018, cap. 5.4 e 5.5. https://ora.uniurb.it/retrieve/e18b865c-b99c-1ee6-e053-3a05fe0ae544/phd_uniurb_274830.pdf . Lo studio censisce 49 community e presenta 28 pagine blogger; analizza gli ultimi 10 post per pagina. Sono dati storici, non metriche attuali, non panel di crescita, non reach e non prova causale. Le altre categorie (musei, TV ecc.) non sono incluse nel confronto. Esclusi nomi ambigui e righe duplicate quando rilevate. I trattini della fonte rimangono mancanti, non zero. Le coppie illustrative sono selezionate per affinità tematica e dimensione relativa, non un campione casuale o una validazione indipendente. La metrica calcolata è condivisioni medie riportate / follower riportati * 1000; non mediana per post, non copertura, non tasso di follower acquisiti.

| Coppia | Pagina A | Follower A | Condivisioni A | Per 1000 A | Pagina B | Follower B | Condivisioni B | Per 1000 B |
|---|---|---:|---:|---:|---|---:|---:|---:|
| 1 | Dal Rinascimento ai pittori macchiaioli e oltre | 34599 | 201 | 5.809 | The Macchiaioli Painter 1856 | 36033 | 5 | 0.139 |
| 2 | Impressionismo Luce & colore | 87583 | 47 | 0.537 | Victorian Style | 82567 | 18 | 0.218 |
| 3 | Caravaggio pictor Praestantissimum | 9626 | 31 | 3.220 | Caravaggio pittore maledetto | 18931 | 16 | 0.845 |
| 4 | Pittori italiani - italian painters | 27264 | 20 | 0.734 | Storia dell'arte | 28015 | 5 | 0.178 |
| 5 | Arte moderna | 189330 | 59 | 0.312 | Pittori italiani dell'ottocento | 190830 | 28 | 0.147 |
| 6 | Due minuti d'Arte | 7765 | 10 | 1.288 | Emozione Arte | 9759 | 7 | 0.717 |
| 7 | Il profumo dei limoni by Art | 15484 | 28 | 1.808 | I biancospini di Antonia Bread Gallery Art | 10290 | 10 | 0.972 |
| 8 | Russian Gallery Painters | 142594 | 60 | 0.421 | Chinese painters | 102892 | 22 | 0.214 |

Questi 16 casi storici non sono 16 pagine attuali verificate. Il confronto esemplificativo non autorizza classificazioni definitive. La fonte ha incongruenze di trascrizione in altre righe, che non sono state usate.

## Candidati social-first con fonte web indipendente
- Artesplorando: https://www.artesplorando.it/2025/12/buone-feste-e-uno-splendido-inizio-2026.html ; link Facebook dichiarato dal progetto: https://www.facebook.com/Artesplorando/ . Tentativo di apertura diretta non riuscito; metriche correnti non raccolte.
- Daily Dose of Art: https://www.myddoa.com/about/ ; progetto nato come pagina Facebook nel 2012, storie e opere. Attività e metriche Facebook correnti da verificare.
- Classic Art Archive: https://www.classicartarchive.com/about ; progetto digitale con riproduzioni HD e contesto, link Facebook sul sito. Media kit auto-dichiarato Instagram, non utilizzare come statistica Facebook.
- DailyArt Magazine: https://www.dailyartmagazine.com/about-dailyart-magazine/ ; divulgazione e narrazioni, modello anche web/app, da verificare quota di contenuti social originali.
- Arte Svelata: https://www.artesvelata.it/ ; divulgazione, verificare peso didattico e dati Facebook prima dell'inclusione.
- Didatticarte: https://www.didatticarte.it/Blog/?page_id=89 ; divulgazione con taglio didattico, verificare comparabilità e attività Facebook.

## Lezioni e ipotesi
La dimensione della pagina non basta a spiegare le condivisioni; confrontare normalizzando e separando temi e formati. Valutare immagini originali e leggibili, narrazioni accessibili e selezioni coerenti senza imporre didascalia fissa. Il lavoro non dimostra quale singolo ritaglio o rubrica sia migliore. Un'analisi editoriale contemporanea utile come contesto, non come dataset: https://www.finestresullarte.info/en/opinions/how-art-communication-on-social-media-has-changed-and-where-it-is-going .

## Accesso ai dati attuali e prossimi passi
Accesso diretto alla pagina Artesplorando via ricerca web fallito. L'API ufficiale documenta Page Public Content Access come possibile requisito per pagine altrui: https://developers.facebook.com/docs/graph-api/reference/page/published_posts/ . Il controllo del codice tools/meta_page_auth_v3.py mostra scope richiesti per la propria pagina, non prova dell'accesso ai concorrenti. Nessuna chiamata API Meta è stata eseguita in questa sessione. Strumenti esterni da verificare senza acquisti o account nuovi: https://contentstudio.io/tools/free-facebook-competitor-analytics-tool e https://intercom.help/measurestudio/en/articles/12759065-what-data-can-i-see-using-the-public-data-feature-for-facebook . Non sono stati usati per ricavare numeri. Se accesso autorizzato disponibile: raccogliere 50 post consecutivi per pagina, verificare le 20 coppie in finestre comparabili, registrare permalink/data/formato/metriche e separare Instagram. Campione attuale 0/40 classificato; nessun dato post-level corrente acquisito. Lavorare nel frattempo su preparazioni private, senza pubblicare. Nessuna spesa nuova.
