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
