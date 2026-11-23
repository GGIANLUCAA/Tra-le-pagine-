# Video Library Studio — verifica categorie basata su evidenze (23 novembre 2026)

## Correzione archivio reale
Il registro `catalog/manage.json` in Cloudflare R2 è stato verificato e aggiornato senza toccare MP4, copertine, privacy o diritti.
- Inventario di lavoro: 817 chiavi uniche tra `catalog/manage.json` e `catalog/info.json`; 814 JSON editoriali in `catalog/editorial/` (conteggi differenti perché si riferiscono ad archivi differenti).
- 607 classificazioni ricavate da nomi espliciti e prefissi di serie; 86 ulteriori associate a formati chiaramente identificabili; 32 categorie Musica e visual recuperate dal registro storico `data/archivio-generale/catalogo_sito.csv`; 18 etichette legacy `Libri raccontati` normalizzate in `Libri narrati`.
- 6 nomi troppo vaghi sono **Da classificare**, senza simulare certezza.
- 22 versioni ArtVision protette sono rimaste **invariate** come da indicazione del proprietario.
- Ogni scrittura ha avuto backup R2, verifica pre-scrittura, rilettura e audit; zero differenze rilevate nel confronto dei campi classificati.

## Tracciabilità interna R2
- `catalog/audits/category-evidence-20261123-1909.json`
- `catalog/audits/category-evidence-second-pass-20261123-1909.json`
- `catalog/audits/category-music-historical-pass-20261123-1909.json`
- `catalog/audits/books-category-unification-20261123.json`
I backup correlati sono sotto `catalog/backups/manage-before-*`.

## Rischi e limiti
La classificazione da nome file e i generi del vecchio CSV sono **indizi**, non visione completa dei filmati, non QA o prova di licenza. Le 814 schede non sono tutte complete: la modifica delle categorie NON produce automaticamente copione, fonti, crediti, musica o quattro post pertinenti. I campi non conosciuti rimangono vuoti o da verificare. Le approvazioni e i diritti non sono stati modificati.

## Fix codice proposto in questa PR
La pagina del catalogo inserisce `Da classificare` come categoria predefinita per i video futuri, evitando che i video non identificati appaiano sotto `Altri progetti` come se quella fosse una certezza. Le frasi boilerplate dell'importer non vengono più usate come descrizioni fattuali. Le descrizioni curate e categorie salvate conservano priorità.

**Rilascio:** la modifica al sorgente è indipendente dall'aggiornamento R2 già effettuato. La Worker live comprende più moduli: il solo HTML di questo ramo non è un deployment Cloudflare. Non sovrascrivere i moduli live per applicare questa PR.


## Checkpoint successivo — riscontri e recupero documenti (23/11/2026)
- 6 categorie preesistenti incoerenti corrette con riferimento esplicito: cinque versioni restaurate SANDOW/ARROSEUR/CARMENCITA ora **Restauri storici / La Storia Rivive**; `GIULIANO_ANTICITERA_CINEMA_HD.mp4` ora **Documentari e curiosità / Documentari**. `catalog/audits/crosscategory-fix-20261123.json`, backup `catalog/backups/manage-before-crosscategory-correction-20261123.json`.
- 14 fascicoli privati realmente arricchiti con **45 campi** recuperati dagli allegati *già presenti* in `production/files/<video>/`: sette pacchetti Klimt/Hokusai/Turner/Wright con source e ricetta; altri sette con fonti, copioni, storyboard o regie (John Martin, Controluce, Bosch, Ofelia e Thomas Cole). Ogni scrittura ha backup e rilettura; nessuna dichiarazione di diritti verificati, QA artistico o pubblicazione. Audit `catalog/audits/original-evidence-seven-videos-20261123.json` e `catalog/audits/original-evidence-second-seven-videos-20261123.json`; backup `catalog/backups/editorial-before-original-source-recovery-20261123.json` e `catalog/backups/editorial-before-second-original-evidence-pass-20261123.json`.
- Totale interventi categoria: **725 assegnazioni + 18 normalizzazioni Libri narrati + 6 correzioni preesistenti = 749**. Il registro contiene 817 chiavi, inclusi 6 `Da classificare`, mentre 22 video non sono stati toccati come da istruzione owner. Tutti i dati nei gruppi espliciti sono stati riletti senza errori, ma la classificazione può ancora richiedere visione del filmato.
- **Non è ancora un catalogo editorialmente completo**: il controllo delle dimensioni mostra 814 fascicoli editoriali e 769 JSON sotto 500 byte, quindi molte informazioni autentiche restano da recuperare o ricercare. La grandezza non equivale di per sé a qualità/completamento.
- La PR #392 è stata integrata in `main` dopo sette workflow CI conclusi con successo. La pagina sorgente ora segnala `Da classificare` anziché attribuire automaticamente `Altri progetti`; il Worker live resta alla versione V41 con deploy datato 23/11/2026 ore 17:55 UTC: questa modifica di codice **non è stata pubblicata sul Worker** e richiede pipeline sicura multi-modulo, non copia HTML isolata.
- L'automazione esistente `Video Library · Sorveglianza e miglioramenti` è attiva ogni quattro ore, senza automazioni duplicate; i successivi cicli dovranno consultare gli audit e non ripetere scritture già verificate.

## Secondo checkpoint operativo — recupero fascicoli e sicurezza (23/11/2026)

### Interventi R2 verificati con backup e rilettura
- **Van Gogh Cinema V6:** `ArtVision_CINEMA_V6_FINALE_150s.mp4` non è sconosciuto. Il riferimento approvato `modules/artvision/VERSIONE_APPROVATA_CINEMA_V6.md` identifica con precisione il file di consegna; corretto in `catalog/manage.json` il titolo **Vincent van Gogh — Cinema V6 · 150 secondi**. Recuperati nel fascicolo storyboard di regia, riferimenti a 19 opere, documentazione del master e crediti musicali (Dreams Become Real — Kevin MacLeod, licenza indicata CC BY 4.0). Quattro **nuove bozze social** differenziate, non vecchi post originali.
- **La novella degli scacchi:** il video `la_novella_degli_scacchi_montaggio_rivisto.mp4` ha ora titolo **La novella degli scacchi — Stefan Zweig**, descrizione visibile e fascicolo con copione originale, storyboard e guida CapCut già negli allegati; creati quattro testi social distinti **in bozza** basati sul copione. Una guida storica parla di 2:00–2:20, mentre il video nel catalogo dura 160 secondi: non confondere i piani con QA finale.
- **Thomas Cole:** `ARTVISION_THOMAS_COLE_CINEMA_V6.mp4` arricchito con altri 16 campi estratti dal vero `PROJECT_V13.json` e dal `QUALITY_REPORT_V17.json`: sei asset dichiarati con fonti, autore e licenza musicale del piano, regia e stato QA. **21 avvisi** di inquadrature consecutive troppo simili, stato `needs_review_with_warnings`; `published=false`. Non promuovere il film a “QA completo”.
- **Tre quadri con fonti ufficiali:** `ARTVISION_BOTTICELLI_PRIMAVERA.mp4`, `ARTVISION_HOKUSAI_GRANDE_ONDA.mp4`, `ARTVISION_RAFFAELLO_SCUOLA_ATENE.mp4`. Salvati descrizioni specifiche e quattro post social ciascuno, con fonti rispettive `https://www.uffizi.it/opere/botticelli-primavera`, `https://www.metmuseum.org/art/collection/search/45434` e `https://www.museivaticani.va/content/museivaticani/en/collezioni/musei/stanze-di-raffaello/stanza-della-segnatura/scuola-di-atene.html`. Sono **testi editoriali nuovi basati su musei**, non certificazioni degli asset del video né prove dei diritti.
- **25 file tecnici/non approvati/non finali** precedentemente non nascosti, fra cui `SOURCE_24S_*NOT_FINAL` e `BRUEGEL_*NOT_APPROVED`, ora `hidden:true` in gestione. Nessun file cancellato, operazione reversibile, backup conservato. Questo nasconde dalla navigazione normale; **non certifica che eventuali endpoint pubblici espongano correttamente le protezioni**, tema della PR sicurezza dedicata.

### Audit R2 e indice progressi
- `catalog/audits/van-gogh-scacchi-originals-20261123.json`
- `catalog/audits/cole-project-qa-sourcebackfill-20261123.json`
- `catalog/audits/museum-sourced-editorial-three-20261123.json`
- `catalog/audits/guest-catalog-not-final-exclusion-20261123.json`
- `catalog/audits/editorial-backlog-index-20261123.json` — **80 video prioritari** con titolo/cover/durata presenti ma fascicoli scarni, da revisionare senza duplicare i recuperi.
- Backup R2 per ciascun intervento in `catalog/backups/`.

### Stato ancora incompleto, misurato dopo gli interventi
Su **814 fascicoli editoriali R2**, **764** JSON restano inferiori a 500 byte (indicatore di scheda scarna, non prova di contenuto errato). **507** di questi corrispondono a schede non nascoste con informazioni tecniche sul video nel catalogo. **183** delle schede scarne visibili appartengono a `Artisti e pittura` o `Critica d’arte`; oltre a queste vanno affrontati documentari, restauri e libri. L'audit sopra contiene priorità e chiavi precise.

**Divieti/gate invariati:** non inventare credits, titoli, scene o stato diritti; non modificare master, non cancellare, nessuna pubblicazione automatica. Nuovi post social sono bozze e richiedono verifica contro il video e l'audio. Il controllo HTTP/Android del Worker live non è stato dimostrato dal browser disponibile, pertanto **la presenza dei dati in R2 non è una prova di render live pubblico**. Le modifiche alla UI PR #392 sono integrate nel sorgente ma il deploy live va verificato separatamente. Il task quadrorario esistente deve proseguire partendo dall'indice senza creare un cron nuovo.

## Terzo checkpoint — 13 fascicoli arricchiti in archivio, 23/11/2026

### Conferme effettive Cloudflare R2
- **8 opere puntuali** con nuovo testo specifico verificato contro **schede di musei o fondazioni** e 4 bozze social dedicate ciascuna: `ARTVISION_BOTTICELLI_VENERE.mp4`, `ARTVISION_LEONARDO_GIOCONDA.mp4`, `ARTVISION_KLIMT_BACIO.mp4`, `ARTVISION_PICASSO_GUERNICA_CRITICO_V1.mp4`, `ARTVISION_MUNCH_L_URLO_CRITICO_BREVE_V1.mp4`, `ARTVISION_VERMEER_PERLA_CRITICO_BREVE_V1.mp4`, `ARTVISION_CRITICO_GERICAULT_LA_ZATTERA_V23.mp4`, `ARTVISION_CRITICO_GOYA_IL_3_MAGGIO_V23.mp4`.
- **Caravaggio Cinema V6**: `ARTVISION_CARAVAGGIO_CINEMA_V6.mp4` arricchito da storyboard e regia originali verificati in `modules/artvision/director_caravaggio_v6.py`: 57 inquadrature base e inserti, 18 titoli d'opera nel piano, cinque atti. Nei documenti del codice musica prevista **Darkest Child — Kevin MacLeod (CC BY 4.0)**, ma **verifica della colonna sonora del master non eseguita**. Salvati quattro post in bozza e non sono stati modificati MP4 e copertine.
- **4 opere meno comuni** con fonti museali e social specifici: `isle_of_the_dead_museum.mp4` (Böcklin), `the_wounded_angel_museum.mp4` (Simberg), `the_ghost_of_a_flea_museum.mp4` (Blake), `WATERHOUSE_THE_LADY_OF_SHALOTT_CINEMA_V155_REVIEW.mp4` (Waterhouse). Le varianti Museum/Review restano tali.
- **Totale terzo checkpoint: 13 video, 52 testi social, 13 descrizioni di catalogo** effettivamente salvati e verificati in R2, con backup separati; nessuna pubblicazione social, nessun master/cover sostituito, nessuna licenza commerciale certificata. Questi numeri NON si sommano come nuovi MP4 prodotti.

### Nuovi audit e backup
- `catalog/audits/editorial-four-museum-sources-20261123.json`
- `catalog/audits/editorial-four-critic-museum-sources-20261123.json`
- `catalog/audits/caravaggio-director-recovery-20261123.json`
- `catalog/audits/editorial-rare-four-20261123.json`
- **Nuovo indice di coda:** `catalog/audits/editorial-backlog-index-20261123-pass2.json` — priorità per **100 schede** con titolo documentato e file tecnico presente, escludendo prove anonime o bloccate. Contiene anche un prompt di recupero fonte per fonte, non un permesso di generare metadati falsi. Nessun cron nuovo.
- Backup individuali in `catalog/backups/editorial-four-primary-museum-sources-20261123.json`, `catalog/backups/editorial-four-critic-museum-sources-20261123.json`, `catalog/backups/caravaggio-original-director-captions-20261123.json` e `catalog/backups/editorial-four-rare-artworks-20261123.json`.

### Conteggio finale verificato dopo le scritture
- **814** fascicoli editoriali; **752** con JSON sotto 500 byte (indicatore di scheda scarna), contro **764** al checkpoint precedente: miglioramento netto **12**, poiché una delle 13 schede aggiornate era già oltre soglia.
- **512 schede scarne non nascoste** in tutte le categorie; **495** di queste hanno anche un record tecnico in catalog/info.json (definizione più restrittiva usata nel check precedente). Molte sono provini e non vanno presentate come film social pubblicabili.
- `Artisti e pittura`: 152 scarne, 140 visibili; `Critica d’arte`: 31 scarne, 31 visibili; `Documentari e curiosità`: 29 scarne/visibili; `Libri narrati`: 53 scarne, 52 visibili.

### Avvertenze
Le descrizioni derivano dal **soggetto verificato dell'opera**, non dall'analisi diretta del filmato; il catalogo include i campi e le nuove caption in bozza, ma **l'endpoint HTTP live e la visualizzazione Android non sono stati controllati con successo dal tool web**. Non dichiarare complete le licenze audio, le licenze delle riproduzioni o il QA tecnico/artistico a partire da questi contenuti. Le modifiche UX nel repository richiedono un deployment Worker verificato a parte.

## Quarto checkpoint — sette Critico d'Arte recuperati (23/11/2026, ore 22:12 CET)

### Modifiche R2 confermate, senza toccare file video
- `BLAKE_THE_GHOST_OF_A_FLEA_CRITICO_STANDARD_V159_REVIEW.mp4` — Il fantasma di una pulce, William Blake. Fonte: Tate N05889.
- `BOSCH_GIARDINO_DELLE_DELIZIE_CRITICO_V21.mp4` — Il giardino delle delizie, Hieronymus Bosch. Fonte: Museo Nacional del Prado, trittico.
- `BRUEGEL_THE_TRIUMPH_OF_DEATH_CRITICO_STANDARD_V151_REVIEW.mp4` — Il trionfo della morte, Pieter Bruegel il Vecchio. Fonte: Museo Nacional del Prado.
- `WATERHOUSE_THE_MAGIC_CIRCLE_CRITICO_STANDARD_V159_REVIEW.mp4` — Il cerchio magico, J. W. Waterhouse. Fonte: Tate N01572.
- `REMBRANDT_THE_NIGHT_WATCH_CRITICO_STANDARD_V149_REVIEW.mp4` — La ronda di notte, Rembrandt van Rijn. Fonte: Rijksmuseum.
- `DELACROIX_THE_DEATH_OF_SARDANAPALUS_CRITICO_MUSEUM_V171_REVIEW.mp4` — La morte di Sardanapalo, Eugène Delacroix. Fonte: Louvre; particolare attenzione a nudità artistica/violenza nella copertina e nei ritagli social.
- `SIMBERG_THE_GARDEN_OF_DEATH_CRITICO_STANDARD_V146_REVIEW.mp4` — Il giardino della morte, Hugo Simberg. Fonte: Finnish National Gallery/Ateneum.

In ciascuna scheda: una descrizione dell'opera specifica, un hook, quattro **bozze nuove** per Facebook/Instagram/TikTok/YouTube con copy diverso, fonte della scheda storico-artistica, annotazioni sulle lacune e prompt puntuale per recuperare i dati effettivamente mancanti. Le descrizioni pubbliche del `catalog/manage.json` sono state aggiornate; gli originali `catalog/editorial/*.json` erano privi di testi social e sono stati rispettati. Scritture R2 lette dopo la PUT; nessuna modifica dei MP4, della cover, dei diritti, della pubblicazione o del QA.

**Backup verificati**: `catalog/backups/editorial-critic-source-pass3-20261123.json` e `catalog/backups/editorial-critic-source-pass4-20261123.json`.
**Audit**: `catalog/audits/editorial-critic-source-pass3-20261123.json`, `catalog/audits/editorial-critic-source-pass4-20261123.json`.

### Misura finale e coda
Il censimento Cloudflare dopo questi interventi conferma **814** dossier editoriali, **745** JSON ancora inferiori a 500 B (prima 752). Sono **505** i JSON scarni non nascosti tra tutte le categorie; non significa che siano 505 video pubblicabili, dato che numerosi appartengono a `Provini e backstage`. Nell'area `Critica d’arte` sono 41 fascicoli, di cui **24** scarni, rispetto a 31 prima.

La prossima coda di 100 candidati è salvata in `catalog/audits/editorial-backlog-index-20261123-pass3.json`; evitare di ripetere i sette recuperati. Tra i successivi: Bruegel (Angeli ribelli, Torre di Babele), Waterhouse (Dama di Shalott), Böcklin (Isola dei morti); saltare titoli/identità ambigui, video non autorizzati o schede già curate.

### Verifica struttura del sito (sorgente GitHub, non collaudo live)
`integrations/video_library_laboratorio/workspace-base.mjs` contiene la rotta `/watch/<chiave-mp4>`, che presenta copertina, video, download, metadati, sezione **Materiali e dossier di questo video** e il prompt GPT specifico. La sezione dossier tenta `GET /api/editorial?key=<chiave-mp4>` con token proprietario; pertanto senza accesso non sono visibili i campi completi. `site/video-library-v2.html` apre gli stessi dossier dallo Studio con autenticazione. La sola lettura del sorgente **non prova che il Worker live mostri già il codice aggiornato**, né la corretta visione Android: collaudo live ancora necessario. Le nuove caption sono bozze documentate, non trascrizioni del filmato né verifiche dei diritti.

## Quinto checkpoint — recupero 12 fascicoli per opera e singola variante (23/11/2026)

### Modifiche realmente completate su Cloudflare R2
Sono state individuate, archiviate e rilettte le schede esatte dei **12 MP4**, senza modificare video o copertine:
1. *La caduta degli angeli ribelli* — Bruegel: Critico Standard V144, V330 e V331. Tre angolazioni editoriali differenti (caduta, creature, luce); 12 post social **nuovi in bozza**. Nel fascicolo V331 riportata una fonte di pipeline `src/artvision_rebel_critico_regia_v331.py`, con regia e musica sintetica previste e ricetta `modules/artvision_critico/production_series/bruegel_rebel_angels_v144.json`. I dati della pipeline NON attestano che la musica e la voce effettive nell'MP4 siano state ora ascoltate.
2. *La torre di Babele* — Bruegel: Critico Standard V138 e Critico Museum V138. Focus differenti su operai/attività costruttiva e scala architettonica, 8 post nuovi. Fonte KHM Vienna (opera del 1563), attenzione a non confondere con la versione di Rotterdam.
3. *La dama di Shalott* — John William Waterhouse: Critico Standard V156 e Critico Museum V164. Fonti vere `src/artvision_waterhouse_shalott_critico_v156.py` e `src/artvision_lady_shalott_critico_museum_v164.py`; audio Gacrux e AAC riutilizzato secondo il rapporto del renderer, foto incorniciata Sailko CC BY 3.0 per Museum (non filmato originale Tate). 8 post nuovi, dati tecnici riportati con provenienza storica e specifica nota "hash attuale R2 non verificato".
4. *L'isola dei morti* — Arnold Böcklin, **terza versione del 1883** NG 2/80: Critico Standard e Museum V102. Relazione `docs/productions/2026-10-31-artvision-bocklin-v103-quattro-mp4-completi-verificati.md` con durata 110,65 s, SHA storici, full FFmpeg storico PASS, voce Gacrux condivisa e SALA DIGITALE ricostruita, non museo reale. 8 post nuovi. In R2 fisico i due MP4 misurano **5.554.975 e 6.222.614 byte**, esattamente come il rapporto, ma SHA non ricalcolato oggi.
5. **Socrate Critico Standard e Museum V67**: risolto titolo errato "opera da verificare" → **La morte di Socrate — Jacques-Louis David (1787)**, corrispondenza garantita dai due file esatti `docs/productions/2026-10-29-socrates-critico-{standard,museum}-v67/ARCHIVE_STAGING_V55.json` e scheda MET 436105. Sono stati **recuperati e salvati senza riscriverli gli otto post ORIGINALI**, non generati di nuovo. Recuperati licenza musicale dichiarata **Water Lily — Kevin MacLeod, CC BY 4.0**, voce unica Google Gacrux, fonti Met Open Access PD, foto incorniciata e sala composita Museum **CC BY-SA 4.0** con obblighi da verificare, SHA e rapporti QA storici. Il progetto dichiara album, ZIP e full decode storici, NON approvazione V25: originali `review_state=rendered_needs_review`. In R2 gli MP4 + poster sono fisici e le dimensioni sono identiche ai manifest: **15.575.097** e **53.582.121** byte; SHA dei due MP4 attualmente in R2 non ricalcolato. Gli originali V67 Museum e la successiva revisione V90R3 restano opere/varianti distinte e non vanno confusi o sostituiti automaticamente.
6. *La lotta tra Carnevale e Quaresima* — Pieter Bruegel il Vecchio, versione Critico Comico: nuove descrizione e quattro post dal tema e dalla fonte KHM; non era disponibile un pacchetto originale di caption esatte, quindi i testi sono esplicitamente **bozze nuove** e non recuperi falsamente etichettati.

**Totale di questa esecuzione:** **12 dossier**, 40 post social **nuovi in bozza**, più **8 POST ORIGINALI recuperati** per Socrate. Tutti e nove i primi video Bruegel/Waterhouse/Böcklin hanno esistenza fisica MP4 + poster verificata su R2, i due Socrate originali idem; i dati non sono una garanzia della decodifica nel player attuale, delle licenze attuali o dell'integrità bit a bit senza SHA.

### Audit e backup, con rilettura dopo le PUT
- `catalog/audits/five-bruegel-critico-dossiers-20261123.json` + backup `catalog/backups/five-bruegel-critic-dossiers-before-20261123.json`.
- `catalog/audits/waterhouse-bocklin-originals-20261123.json` + backup `catalog/backups/waterhouse-bocklin-four-before-20261123.json`.
- `catalog/audits/socrates-original-V55-posts-restored-20261123.json` + backup `catalog/backups/socrates-original-V55-posts-before-20261123.json`.
- `catalog/audits/bruegel-carnival-critic-social-20261123.json` + backup `catalog/backups/bruegel-carnival-critic-before-20261123.json`.
- **Coda prioritaria v5:** `catalog/audits/editorial-backlog-index-20261123-pass5.json`, generata dopo le modifiche ed escludendo gli interventi già completati.

### Conteggi finali ricavati dall'inventario R2
- Totale **814** fascicoli; **733** JSON sotto 500 B, contro 745 del precedente checkpoint e 769 del primo inventario.
- **493** schede scarne non nascoste, incluso molto materiale tecnico da non trasformare in pubblicabile.
- **Critica d'arte**: 41 fascicoli, **12** JSON ancora scarni, contro 24 nel checkpoint precedente.
- **89** candidati nella nuova coda con titolo, categoria, poster e riferimento tecnico sufficienti per il passaggio successivo. Tra le prossime priorità: *L'ultimo giorno di Pompei* di Bryullov e *L'incubo* di Füssli; tutti i nomi vaghi, duplicati e varianti rifiutate richiedono un controllo di identità individuale.

### Integrità e prudenza
Non sono stati modificati MP4, JPEG, badge V25, `hidden`, approvazioni, Worker o permessi di pubblicazione. `/watch/<chiave-mp4>` è la rotta di dettaglio documentata nel codice della Worker e mostra per l'owner autenticato i campi di `/api/editorial`, ma **non è stato eseguito un test HTTP/browser conclusivo del Worker live e della resa su Android**; l'apertura tramite web tool è risultata inaccessibile. Ogni post nuovo non verificato sul video resta **bozza**. L'attestazione da metadati R2 non prova i diritti né il playback.


## Sesto checkpoint — CORREZIONE REALE: descrizioni e testi social invisibili (23 novembre 2026)

**Segnalazione del proprietario:** la maggioranza delle pagine video presenta campi social vuoti e descrizioni generiche, nonostante i precedenti tentativi di recupero.

### Due cause distinte, verificate
1. La pagina pubblica `/watch/<file>.mp4` legge il testo pubblico da `catalog/manage.json.description`, **non** da `catalog/editorial/<file>.json.shortDescription`. È stato riscontrato che 40 video dettagliati avevano il secondo campo compilato ma il primo vuoto. Il proprietario vede un dossier con quattro post soltanto dopo l'accesso con token admin sullo stesso dominio/browser: `GET /api/editorial?key=<file>`. Un visitatore senza autenticazione non deve vedere i materiali editoriali privati. Il sito già distribuito comprende moduli `worker.js`, `studio-api.mjs`, `workspace-api.mjs`: **non** sostituire isolatamente `workspace-base.mjs`.
2. La maggioranza dei dossier è **realmente incompleta**: inventario R2 dopo questa correzione: **814** fascicoli JSON, **81** con quattro caption social e **728** sotto 500 byte (indicatore di record scarno). Non affermare più “tutto completato” o “tutti i testi caricati”. Molti materiali sono tecnici, nascosti o senza prove utilizzabili.

### Interventi effettuati su R2 reale, con backup e readback
- **21 descrizioni** esistenti, specifiche e corredate da quattro post/fonti, copiate senza riscrittura da `catalog/editorial` a `catalog/manage.json.description`. Tra queste: `01_ARBO_WILD_HUNT_ARTVISION_REEL.mp4`, `01_TITANS_GOBLET_ARTVISION_REEL.mp4`, quattro varianti Klimt, Hokusai V55 e Thomas Cole.
- **Altre 15 descrizioni** già salvate e legate a post originali / script identificati trasferite nel catalogo pubblico per Reel d'arte e restauri storici: tra questi `ARTVISION_CARAVAGGIO_VOCAZIONE_MATTEO.mp4`, Bruegel Proverbi, Raffaello Scuola di Atene, Krøyer, Arroseur 1895, Carmencita, Sandow, Great Train Robbery, Venezia e Parigi.
- **58 dossier** con testi reali già presenti e fonti associate erroneamente marcati `authoring='autogenerated'` corretti a `source_backed_recovered`, senza modificare il testo, stato diritti o pubblicazione: la pagina proprietario smette di chiamarli “semplice bozza automatica”.
- **Cinque dossier critico/cinema** prima davvero vuoti compilati con **20 testi social nuovi e specifici**, titoli/hooks, fonti, note musicali e regia dove documentate: tre versioni distinte de *L'incubo* di Füssli, *L'ultimo giorno di Pompei* Critico V23 (ricetta esatta `brjullov_director_cut_v23.json`), John Martin Cinema V6 (crediti originali `CREDITI_FONTI_JOHN_MARTIN.txt`). Video e foto non alterati; pubblicazione e diritti restano da verificare.
- **TOTALE DI QUESTO CHECKPOINT: 41 descrizioni pubbliche riparate e 20 nuovi post social**, più 58 etichette archivistiche corrette. Sono unità di intervento, non 41 nuovi video né 41 quadri diversi.

### Verifiche HTTP reali dall'esterno
La navigazione web ha verificato che le pagine **mostrano ora la descrizione vera** invece della formula generica per:
- `https://video-library-studio.600led.workers.dev/watch/01_ARBO_WILD_HUNT_ARTVISION_REEL.mp4`
- `https://video-library-studio.600led.workers.dev/watch/01_TITANS_GOBLET_ARTVISION_REEL.mp4`
- `https://video-library-studio.600led.workers.dev/watch/ARTVISION_CRITICO_FUSSLI_L_INCUBO_V22.mp4`
- `https://video-library-studio.600led.workers.dev/watch/ARTVISION_CRITICO_BRJULLOV_POMPEI_V23.mp4`
- `https://video-library-studio.600led.workers.dev/watch/ARTVISION_CARAVAGGIO_VOCAZIONE_MATTEO.mp4`
- `https://video-library-studio.600led.workers.dev/watch/ARROSEUR_1895_CINEMA_RESTORED.mp4`

**Limite:** il browser esterno non possiede la sessione amministratore e non può aprire il dossier privato con i post Facebook/Instagram/TikTok/YouTube; ne è verificata la presenza in R2 ed è confermato che il Worker live tenta il recupero solo con Bearer owner. Per verificarne la resa su Android, aprire Studio sullo stesso dominio/browser, autenticarsi e poi tornare alla scheda: senza questa sessione i campi privati restano nascosti (non sono stati cancellati).

### Tracciabilità R2 e prossima priorità
- `catalog/audits/social-descriptions-public-visibility-fix-20261123.json`
- `catalog/audits/fix-remaining-source-backed-public-descriptions-20261123.json`
- `catalog/audits/source-backed-authoring-fix-20261123.json`
- `catalog/audits/critic-fuseli-pompeii-social-20261123.json`
- `catalog/audits/john-martin-v6-social-20261123.json`
Tutti con backup `catalog/backups/*` e letture post-scrittura. Automazione **esistente** `Video Library · Sorveglianza e miglioramenti` aggiornata, frequenza 4 ore invariata: i passaggi futuri devono verificare i **due campi** (scheda privata + descrizione pubblica) e, quando le caption mancano davvero, recuperare prima gli originali o costruire bozze personalizzate dai fatti documentati, non generiche. **Nessun rilascio di dati riservati ai guest** e nessun deploy del Worker effettuato in questo intervento.

## Sesto checkpoint — 9 dossier reali con 36 post, 23/11/2026 (sito R2 LIVE)

L'owner ha chiesto di continuare a eliminare sezioni fittizie e testi social vuoti. In questa sessione sono state effettuate **scritture dirette R2** a nove dossier `catalog/editorial/*.json` con backup prima delle modifiche, rilettura per ogni JSON e aggiornamento delle descrizioni in `catalog/manage.json`.

### 4×1 MALCZEWSKI — recupero originale accurato
- **Opera vera:** Jacek Malczewski, *Błędne koło / Il circolo vizioso* (1895–1897), Museo Nazionale di Poznań, MNP FR 56. **Fonte originale privata:** file `/ArtVision/Malczewski/V111_QUATTRO_VIDEO_REVIEW/SOCIAL_BOZZE.txt` letto direttamente: 16 **brevi appunti originali** (4 per variante), **NON** 16 post pubblicabili completi. Altri originali `LEGGIMI_V111.md`, `QA_V111.json` e rapporto GitHub `docs/productions/2026-11-01-artvision-malczewski-v111-quattro-mp4-android-library-readback.md`.
- **Quattro MP4 in R2 fisicamente presenti con JPG**, byte uguali ai manifest: Critico Standard V111 (9.292.892), Critico Museum V111 (9.252.608), Cinema Standard V111 (5.456.682), Cinema Museum V111 (6.047.307). Hash storici conservati in dossier, ma hash correnti non ricalcolati. Nessuna risintesi Gacrux: stessa voce e AAC bit-identico tra Critico storici. Cinema senza narrazione. Musica originale sintetizzata dal renderer; per Museum la sala è digitale, non il museo autentico. Gold V25 e revisione integrale restano PENDING.
- **Scritti 16 testi social completi NUOVI**, differenti per Facebook/Instagram/TikTok/YouTube e varianti, ricavati dalle 16 note originali. Le note sono salvate separatamente in `legacyNotes` e provenienza segnata `RICREATO`; non scambiare gli appunti per i nuovi post.
- **Quattro titoli pubblici corretti**: tutti indicano *Il circolo vizioso — Jacek Malczewski*, evitando la precedente categoria generica `Jacek Malczewski — video d'arte`. Testo descrittivo specifico visibile per ogni video.
- Audit `catalog/audits/malczewski-v111-editorial-four-20261123.json`; backup `catalog/backups/malczewski-v111-four-editorial-before-20261123.json` e `catalog/backups/malczewski-v111-before-title-fix-20261123.json`.

### Cinque film Cinema V134–V158 — stessi originali precisi
- **William Blake, *The Ghost of a Flea*** — `BLAKE_THE_GHOST_OF_A_FLEA_CINEMA_V158_REVIEW.mp4`, fonte `src/artvision_blake_ghost_flea_cinema_v158.py`, Tate N05889, IMG Wikimedia originale, audio ambientale sintetizzato.
- **Pieter Bruegel, *The Tower of Babel* (Vienna 1563)** — `BRUEGEL_THE_TOWER_OF_BABEL_CINEMA_V136_REVIEW.mp4`, fonte `src/artvision_babel_v136.py`, Kunsthistorisches Museum inv. GG 1026, versione non confusa con Rotterdam.
- **Pieter Bruegel, *The Triumph of Death*** — `BRUEGEL_THE_TRIUMPH_OF_DEATH_CINEMA_V150_REVIEW.mp4`, fonte `src/artvision_bruegel_triumph_cinema_v150.py`, Prado P001393.
- **Hugo Simberg, *The Garden of Death*** — `SIMBERG_THE_GARDEN_OF_DEATH_CINEMA_V134_REVIEW.mp4`, `src/artvision_garden_v134.py`, Ateneum A II 968:16.
- **J. W. Waterhouse, *The Magic Circle*** — `WATERHOUSE_THE_MAGIC_CIRCLE_CINEMA_V158_REVIEW.mp4`, fonte `src/artvision_waterhouse_magic_circle_cinema_v158.py`, Tate N01572.
- Per i cinque renderer sono stati verificati i riferimenti esatti nel codice GitHub, fonte Commons/museo e musica originale sintetizzata senza campioni esterni **dichiarata nel codice**, non la registrazione dell'MP4 corrente. **20 nuovi testi social in bozza**, cinque descrizioni visibili, dati source-backed e status diritti `da_verificare` mantenuto. Audit `catalog/audits/five-cinema-dossiers-20261123.json`, backup `catalog/backups/five-cinema-original-renderers-before-20261123.json`.

### Risultato inventario e HTTPS
- **814** JSON editoriali, **720** ancora sotto 500 byte (prima 729): **9 schede** migliorate sopra soglia. Per il formato **Critico d'Arte: 6 scarni su 41** (prima 8). Per **Artisti e pittura: 145 scarni su 188** (133 visibili con record tecnico, parte sono provini/varianti).
- Dall'endpoint HTTPS in produzione testata visualizzazione effettiva di titolo+descrizione su `/watch/MALCZEWSKI_CRITICO_STANDARD_V111_ANDROID_REVIEW.mp4`, `/watch/MALCZEWSKI_CINEMA_MUSEUM_V111_ANDROID_REVIEW.mp4`, `/watch/BLAKE_THE_GHOST_OF_A_FLEA_CINEMA_V158_REVIEW.mp4`, `/watch/BRUEGEL_THE_TOWER_OF_BABEL_CINEMA_V136_REVIEW.mp4` e `/watch/WATERHOUSE_THE_MAGIC_CIRCLE_CINEMA_V158_REVIEW.mp4`.
- I quattro testi per le piattaforme SONO nel dossier R2 ma restano **visibili solo all'owner autenticato**, tramite `/api/editorial`. Il test da browser esterno anonimo non può dimostrare la visibilità delle sezioni protette con token su Android; non dichiararle collaudate.
- Audit cumulativo `catalog/audits/editorial-backlog-20261123-after-malczewski-and-cinema.json`. Nessun video o copertina cambiato, nessuna approvazione, nessuna pubblicazione, licenze/diritti commerciali ancora da verificare.

### Prossimi passi operativi
Continuare con video identificabili da opere specifiche e **renderer esatti**; non riempire nomi ambigui con dati arbitrari. Dare priorità ai 6 Critico d'Arte ancora scarni quando identità esatta provata, poi alle nuove opere/serie Cinema. Cercare prima le bozze e i post originali in Library, `production/files/<key>/`, GitHub e archivio fonti; mantenere origine breve vs nuovo testo ben distinta. Per ogni variazione: backup prima, stato corrente non mutato, scrittura minima, readback, audit, verifica HTTPS che la descrizione appaia, test owner autenticato quando disponibile. Non confondere presenza del JSON con diritti/autorizzazione o approvazione Gold V25.

## Settimo checkpoint — 24/11/2026: altri 3 Cinema, 12 testi social, 3 descrizioni LIVE

Tre fascicoli R2 `catalog/editorial/*.json` precedentemente scarni sono stati aggiornati dopo recupero dei rapporti/renderer originali:

1. `Boecklin_1883_cinema_standard_V100_REVIEW.mp4` — *L'isola dei morti*, Arnold Böcklin, **terza versione 1883**, Alte Nationalgalerie Berlin NG 2/80, Cinema Standard V100 44 s. Fonte di produzione: `docs/productions/2026-10-31-artvision-bocklin-v101-two-cinema-real-mp4-readback.md`.
2. `Boecklin_1883_cinema_museum_V101_CONTINUOUS_ENTRY_REVIEW.mp4` — **stessa opera autentica**, Cinema Museum V101 52 s, sala/cornice digitali dichiarate e ingresso continuo. Non confondere con V100 Museum **bocciato** per discontinuità; non attribuire la sala al museo reale. Stesso rapporto originale.
3. `DELACROIX_THE_DEATH_OF_SARDANAPALUS_CINEMA_V168_REVIEW.mp4` — *La morte di Sardanapalo*, Eugène Delacroix, 1827, Louvre RF 2346, 48 s. Renderer `src/artvision_delacroix_sardanapalus_cinema_v168.py`, fonte museo https://collections.louvre.fr/ark:/53355/cl010065757 e fotografia **Wilfredor 29/01/2024 CC0** su Wikimedia Commons (6875×5358, 25.369.869 byte nel controllo storico). La riutilizzazione commerciale territoriale e la legislazione sul patrimonio culturale francese richiedono revisione.

Per ciascuno: **quattro nuovi post social specifici** (Facebook, Instagram, TikTok, YouTube), descrizione `manage.description` visibile senza login, metadata/fonti, `socialTextProvenance=RICREATO`, `rightsStatus=da_verificare`, `publicationStatus=bozza`. Nessun master, poster, visibilità o stato Gold modificato. Backup prima di scrivere `catalog/backups/boecklin-delacroix-cinema-three-before-20261124.json`, readback 3 JSON e `manage.json`, audit `catalog/audits/boecklin-delacroix-three-editorial-20261124.json`. Test HTTPS esterno riuscito su tutte e tre le pagine `/watch/<key>`: titolo e descrizione specifica mostrati. Il test esterno **non** dimostra accesso ai post privati dell'owner su Android.

**Cumulativo ultimi due checkpoint:** 12 schede video aggiornate, 48 testi social completi e 12 descrizioni pubbliche specifiche. I 6 Critico d'Arte ancora scarni sono `ARTVISION_DALI_CRITICO_V1_1_CON_MUSICA.mp4`, `BOSCH_CRITICO_GACRUX_REGIA_V4_CONFRONTO.mp4`, `BRUEGEL_1559_CRITICO_IMMERSIVO_V2.mp4`, `BRUEGEL_1559_CRITICO_QWEN_V3.mp4`, `BRUEGEL_GOOGLE_ITALIANO_CRITICO_V4.mp4`, `BRUEGEL_GOOGLE_ITALIANO_CRITICO_V4__11442053.mp4`. Ricerca GitHub e Library non ha identificato con certezza il dipinto preciso per Bosch V4 e Bruegel 1559/V4: **non inventare attribuzione o post specifici**; prima cercare sorgenti/scene/voce originali. Dalí: distinguere contenuto esatto ed esclusione owner di *Temptation of Saint Anthony* dal piano, non cancellare file storico senza prova. Proseguire sul resto dei 188 video Artisti e pittura usando solo opera e variante verificate.
