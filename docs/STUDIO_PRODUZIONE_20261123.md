# Studio di produzione — consegna del 23 novembre 2026

**Aggiornamento successivo:** è ora implementato anche il collegamento
[Cloudflare + GitHub Actions V2](STUDIO_CLOUD_ACTIONS_V2_20261123.md), collaudato
localmente. Risolve la necessità di un host FFmpeg permanente del primo
backend; non è ancora stato distribuito online. Le note sul server permanente
sotto descrivono il percorso Python originario, ancora disponibile.

Il centro ora ha una superficie di produzione reale, oltre al pannello di
consultazione già esistente. È implementata e collaudata nell'ambiente Codex.
**Non è ancora attiva sul sito pubblico.** Nessun deploy, merge, pubblicazione
video, acquisto o chiamata generativa è stato eseguito.

Ramo: `feature/artvision-curated-agent-skills-20261112`. Alla prima consegna locale, le modifiche della
sessione e quelle pregresse erano conservate ma non ancora caricate su GitHub.
Per il passaggio successivo consultare il rapporto Cloud V2 collegato sopra.

## Cosa puoi fare da Android

1. Aprire **Crea** e scegliere Monet, Redon, Morisot oppure un nuovo artista.
2. Per un nuovo artista, caricare JPG/PNG, indicare titolo, fonte e licenza di
   ogni opera, scegliere ordine con **Su/Giù**, tempi e musica già disponibile.
3. Guardare lo storyboard, scorrere le inquadrature ed esportare il progetto
   completo degli originali. Lo storyboard mostra immagini fisse e tempi
   proposti: non simula un'anteprima del movimento o dell'audio finale.
4. Premere **Crea il video**. Il servizio esegue il renderer esistente, mostra
   le fasi effettive e conta soltanto le inquadrature davvero completate.
5. Riprodurre l'MP4 finito e scaricare MP4, copertina, poster 4:5 e ZIP di
   consegna. Nel kit: MP4, copertina, quattro bozze social, fonti, ricetta e
   dossier tecnico. Il poster è disponibile anche come file separato.
6. Ritrovare progetti e produzioni; dopo un'interruzione, riavviare il
   montaggio conservando progetto e originali. Non è implementato il recupero
   automatico a metà di una clip.

Grafica verde scuro, oro discreto, titoli editoriali, opere autentiche già
presenti, nessun font/CDN esterno. Navigazione inferiore a cinque voci,
controlli touch e campi leggibili. Nessuna percentuale o ETA inventata.

## Perimetro effettivamente collegato

| Percorso | Stato verificato |
| --- | --- |
| Ritratti musicali d'artista, ricette già presenti | Creazione progetto, snapshot, storyboard e motore collegati |
| Nuovo artista con immagini caricate | Percorso browser completo fino a MP4 e ZIP collaudato |
| Libri, Critico narrato, Museum, Storia Rivive, WOW LAB | Restano nel centro/nei motori esistenti; nessun nuovo pulsante promette un render diretto non integrato |
| Voce, generazione AI, pubblicazione | Non avviate da questa nuova interfaccia |
| Sito pubblico `/studio` | Collegamento preparato, attivazione ancora necessaria |

Il percorso di caricamento usa opere intere su un fondo derivato dalla stessa
immagine, musica conservata e tempi scelti dall'utente. La descrizione della
regia è memorizzata nella ricetta; non viene spacciata per comprensione
automatica del significato o per garanzia di emozione. Non sostituisce le
regie specialistiche e non modifica i master precedenti.

Limiti: JPG/PNG, 1–24 immagini, almeno 720 px per lato, massimo 65 megapixel per
immagine; 2–20 secondi per immagine e film complessivo **oltre 7,5 e fino a 90
secondi**. Output attuale 720×1280, 30 fps, H264/AAC: **non 4K**. Upload massimo
del backend 256 MiB; il limite effettivo online dipenderà anche dal proxy/piano
di hosting. Le licenze dei nuovi upload sono dichiarazioni dell'utente, non
certificazioni automatiche. Il QA tecnico non attribuisce approvazione artistica.

## Implementazione

- `site/production-studio.html`, `.css`, `.js`: applicazione Android/desktop.
- `src/studio_production_server.py`: API privata, progetti, SQLite, eventi,
  coda singola, cancellazione, preview e download con HTTP Range.
- `config/studio_production_v1.json`: ricette e materiali esistenti.
- `src/artist_portrait_v1.py`: aggiunto il solo layout `whole_artwork`, coerente
  con il reveal intero già presente; nessun provider aggiunto.
- `site/control-center-preview.worker.js`: bridge opzionale in streaming verso
  il backend HTTPS; dashboard e API di consultazione precedenti conservate.
- `site/control-center-preview.html`, `docs/index.html`: accesso alla produzione
  distinto dal vecchio percorso che prepara un brief.
- `integrations/studio-production/`: Dockerfile e due dipendenze Python.
- Il workflow offline esistente include i nuovi test; nessun nuovo cron.

Ogni progetto copia i byte originali e valida gli hash. Ogni render usa una
cartella distinta e un processo figlio isolato, senza cambiare il renderer
globale durante le richieste web. Richieste duplicate non accodano due lavori
attivi per lo stesso progetto. Al riavvio i lavori in corso diventano
`interrupted`, non completati. Il backend non pubblica né importa video sul
sito. I testi social generati qui sono bozze, non testi editorialmente approvati.

## Prove effettivamente eseguite

| Prova | Risultato |
| --- | --- |
| `python -m unittest tests.test_studio_production_server -v` | **12/12 PASS** sulla versione finale del backend |
| `node --test tests/studio-production-bridge.test.mjs tests/control-center-preview.test.mjs` | **39/39 PASS**: 6 bridge, 33 centro preesistente |
| Build Worker `node scripts/build-control-center-preview.mjs` | Bundle generato e sintassi verificata; nessun deploy |
| Browser Chromium, viewport Android 390×844 | Upload → progetto → storyboard → render → MP4 → ZIP completati |
| MP4 prodotto dal collaudo browser | **8,6 s, 720×1280**, decodifica integrale V55 superata |
| Download ZIP effettuato dal browser | CRC superato, MP4 presente |
| Interfaccia a larghezza 360/390/412/768 px | Nessun overflow orizzontale |
| Progetto Monet pronto | 18 opere, 89,7 s: snapshot, anteprima e riapertura verificati senza rifare il film |
| Riordino upload | Immagini, titoli, fonti e tempi restano associati |
| Player archivio | MP4 reale 720×1280 caricato; ricerca e chiusura funzionanti |
| Export sorgenti per trasferimento | 3 percorsi, 44 file copiati, hash sorgenti verificati |
| Sintassi Python/JavaScript e YAML del workflow | Verificate |

Il primo test aveva individuato un numero errato di placeholder SQL
nell'inserimento della coda: corretto, verificati i due casi coinvolti e
rieseguito con successo il percorso browser completo. Gli archivi video
precedenti non sono stati renderizzati né sottoposti di nuovo a QA invariato.
Le prove browser usano una directory separata da quella di produzione.

MP4 del collaudo:
`19c855af292a9a24e34a306c0893fd8def51e612ed6f01fb6fbea66fcbd27e3f`.
È una **prova tecnica di 8,6 secondi**, non una nuova proposta artistica.
Risultati grezzi: `reports/studio-production-20261123/`.
Riproduzione manuale: `tests/studio_production_browser.py --base
http://127.0.0.1:8766 --sources /percorso/fonti-monet --output /percorso/evidenze`.
Richiede Playwright/Chromium e un server con stato di prova dedicato; non viene
aggiunto come render obbligatorio a ogni CI.

Sono stati verificati anche il blocco di una durata troppo corta **prima**
dell'upload, i download separati di copertina/poster e un'anteprima HTML
autonoma del design. Questa anteprima incorpora il vero filmato tecnico e lo
storyboard salvato, funziona senza richieste di rete e non può creare video.
Il contenuto HTML è stato provato nel browser offline; l'apertura diretta
`file://` è vietata dalla policy del Chromium gestito. Non è stato usato un
telefono Android fisico: le prove mobile sono eseguite in Chromium con
viewport e touch Android. Non si dichiara già verificato l'accesso pubblico.

## Attivazione online: prerequisito reale

Il 23/11 sono stati letti tramite connettore Cloudflare soltanto i nomi dei
Worker e dei binding. `artvision-control-preview` esiste e ha il binding
`VIDEO_LIBRARY`; **non ha `STUDIO_PRODUCTION_ORIGIN`**. Il bridge MCP esistente
ha `MEMORY_DB`, non un servizio FFmpeg collegato. L'API Containers ha rifiutato
l'accesso dichiarando che richiede **Workers Paid**. Non è stato acquistato o
attivato alcun piano. Questo non dimostra l'assenza di eventuali server esterni
non visibili al connettore; nessuno è stato identificato o configurato qui.

Il Worker da solo non esegue il renderer FFmpeg. Per creare video dal sito
pubblico serve un host persistente esistente, con HTTPS e disco persistente,
che esegua il backend. Non basta pubblicare i file HTML. Questa macchina Codex
è sufficiente al collaudo, non è stata dichiarata hosting permanente. Il
Dockerfile è preparato ma **non è stata costruita o distribuita un'immagine**.

Configurazione predisposta, da applicare solo all'attivazione autorizzata:

1. Esportare i materiali con `python scripts/export-studio-production-sources.py
   /destinazione/nuova` e conservare il risultato come volume `/sources`.
   L'export già verificato si trova in `/workspace/studio-production-sources`.
2. Costruire il Dockerfile dalla radice del repository. Collegare `/sources`
   in sola lettura e `/data` su disco persistente scrivibile dall'UID 10001.
3. Impostare una password robusta tramite secret `STUDIO_ACCESS_PASSWORD`;
   non salvarla nel repository. Impostare
   `STUDIO_PUBLIC_ORIGIN=https://artvision-control-preview.600led.workers.dev`.
4. Esporre il backend dietro HTTPS, con proxy che consenta upload lunghi,
   streaming e Range. Adeguare limiti di upload, disco e RAM all'host scelto:
   il Worker trasferisce stream, ma il backend analizza l'upload in memoria.
5. Impostare sul Worker `STUDIO_PRODUCTION_ORIGIN=https://host-del-renderer` e
   distribuire il bundle del centro, preservando il binding `VIDEO_LIBRARY`.
6. Verificare da Android accesso, upload, riproduzione e download sul vero URL
   pubblico `/studio`, prima di considerare completata l'attivazione.

Per sviluppo locale: `python src/studio_production_server.py --port 8765`.
Il bind esterno richiede la password. Sessioni HttpOnly/SameSite Strict,
cookie Secure se configurato l'origin pubblico HTTPS, controllo Origin sulle
scritture, file privati, nessun token GitHub/API spedito al browser. Le sessioni
scadono in 24 ore e vengono revocate al riavvio. Occorre una sola istanza del
coordinatore: SQLite e la coda attuale non costituiscono un servizio distribuito.

## Prossimo intervento consigliato

Identificare un esecutore persistente già disponibile e senza acquisti,
oppure valutare un adattatore manuale GitHub Actions dopo verifica della quota
gratuita. Collegare e verificare l'URL pubblico. Solo successivamente estendere
il contratto di produzione agli altri format, con i loro gate e le voci
approvate: nessun fallback indiscriminato o pulsante universale fittizio.
