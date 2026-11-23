# Video Library Studio — schede video con link e poster per ChatGPT

Direttiva owner 23 novembre 2026: ogni consegna di video **già disponibile sul sito** deve contenere titolo leggibile, piccolo poster autentico del video e collegamento diretto alla pagina di riproduzione. Usare il medesimo modello per ArtVision, La Storia Rivive, documentari Giuliano e tutte le varianti, senza sostituire il video con una foto generica.

## Link canonici

Per la chiave reale R2 `NOME.mp4` (verificata, non nascosta, non tombstoned):
- Pagina mobile/Android: `https://video-library-studio.600led.workers.dev/watch/NOME.mp4`
- Poster originale in formato JPEG: `https://video-library-studio.600led.workers.dev/cover/NOME`
- MP4 diretto: `https://video-library-studio.600led.workers.dev/media/NOME.mp4`
- Download MP4: `https://video-library-studio.600led.workers.dev/download/NOME.mp4`

Codificare **una sola volta** il nome del file nell'URL con `encodeURIComponent`. Non inventare chiavi, nomi, poster, autori o URL. Se una copertina è archiviata con un nome differente, usare esattamente l'URL `cover` restituito dal catalogo e verificare la corrispondenza. Non affermare disponibilità pubblica basandosi soltanto sulla presenza R2: fare prima controllo diritti, hidden/tombstone, catalogo e prova effettiva, quando possibile. I file `LIBRARY_ONLY`, `PRIVATE_REVIEW`, rifiutati e non autorizzati non hanno link pubblico da distribuire.

## Implementazione nel sito

Il frontend canonico `site/video-library-v2.html` aggiunge su ogni scheda condivisibile **«↗ Apri link»** e **«⧉ Copia link e poster»**. Il bottone di intestazione **«Per ChatGPT»** copia un JSON con `watch_url`, `poster_url`, `download_url`, titolo, categoria, progetto e durata di tutti i video pubblici che corrispondono ai filtri correnti. Non include quelli nascosti o solo Library. Nessun nuovo cron, Worker, database o API a pagamento.

L'export è un mezzo semplice per trasportare i metadati esistenti verso ChatGPT dal telefono senza fornire permessi aggiuntivi: la persona può incollare il JSON in chat; se sono disponibili connettori diretti Cloudflare/GitHub, ChatGPT può interrogare invece le fonti autorizzate, evitando questa operazione manuale. Il JSON non contiene token né URL di master privati.

## Contratto risposta

Quando si consegna o segnala un filmato reale già sul sito, mostrare una **miniatura del suo JPEG effettivo**, un **link cliccabile** `/watch/<key>` e una breve riga contenente artista, titolo e variante; fornire download solo se veramente consentito. Se la chat non consente di incorporare il JPEG esatto, dare il link alla copertina originale anziché mostrare immagini di fantasia scambiandole per quella ufficiale. Limitare le schede alla selezione richiesta, non inviare centinaia di video senza necessità.

## Qualità e sicurezza

I conteggi R2 non certificano il player. Prima di segnare `SITE_VISIBLE_RANGE_206_VERIFIED` confermare guest catalog/HTML, cover JPEG e Range del video con un controllo leggero (massimo 1024 byte), non scaricare master completi per provarne la disponibilità. La correzione dei leak pubblici è tracciata in PR #384; non dipendere da una sua distribuzione inesistente. L'accettazione artistica predefinita non sostituisce verifiche di licenza, diritti e permesso di pubblicazione.

Test frontend: `tests/video-library-editorial-ui.test.cjs` eseguito nella suite GitHub già esistente, senza aggiungere automazioni.

## Estensione owner 23 novembre — pagina completa /watch/

Il link canonico `/watch/<NOME.mp4>` deve aprire **la pagina unica del video**, non soltanto il player. La pagina presenta video, JPEG originale, descrizione pubblica, durata/dimensione/risoluzione registrate, collegamenti MP4 e download. Se il visitatore è il proprietario autenticato (stessa sessione locale dello Studio), recupera i dati già presenti da `GET /api/editorial?key=<NOME.mp4>` con `Authorization: Bearer` e mostra i testi Facebook, Instagram, TikTok e YouTube, le fonti, crediti, musica, licenze, copione, scaletta, note di regia, materiali e allegati effettivamente censiti. La generazione automatica di una bozza non prova che il testo sia il contenuto originale recuperato: segnalarlo esplicitamente.

Ogni campo mancante o dichiarato incompleto dall'API deve comparire nell'elenco e rientrare nel prompt specifico del video. Il prompt per ChatGPT deve ordinare: **prima recuperare** materiali autentici delle fonti e degli artifact accessibili; **poi ricreare ex novo** descrizioni e post social di qualità se gli originali non si trovano; **mai inventare** diritti, provenienza, autore musicale, crediti, licenze, hash, QA o approvazioni. Distinguere `RECUPERATO`, `RICREATO`, `DA VERIFICARE`. I testi rigenerati richiedono revisione e salvataggio nello Studio originale, NON vengono pubblicati automaticamente dal pulsante.

Il pulsante `Copia prompt GPT` copia quanto è disponibile (senza chiavi private); `Copia e apri ChatGPT` apre ChatGPT dopo la copia, senza inviare automaticamente testi privati a servizi esterni. `Apri e modifica il dossier nello Studio` usa `/?dossier=<chiave>` e apre automaticamente la scheda del video dopo login. Lo ZIP leggero dei materiali usa il meccanismo esistente di URL temporanei firmati `/api/social-package-link`, solo quando autenticato; non crea una seconda banca dati né download di massa.

La pagina deve sempre **rifiutare in modo fail-closed** master nascosti, tombstone e MP4 non registrati in `catalog/info.json`; le informazioni riservate non compaiono nell'HTML guest. La correzione generale di sicurezza degli endpoint nella PR #384 resta separata; NON distribuire il Worker dalla sola PR di feature prima di riconciliare la sicurezza, verificare preview, backup e rollback.
