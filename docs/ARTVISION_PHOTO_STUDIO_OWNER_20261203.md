# ArtVision Photo Studio — piano approvato owner, 03/12/2026

Stato: concept approvato in chat dall'owner il 3 dicembre 2026; implementazione e collaudo ancora da completare. Estende, senza sostituire, ARTVISION_PHOTO_EXTRACTION_EDITORIAL_RULE_20261202.md e il pilot del 2 dicembre. Restano valide AGENTS.md, VIRAL FIRST, privacy, diritti e pubblicazione solo su richiesta esplicita. Nessun nuovo costo, cron o invio autorizzato implicitamente.

## Architettura e continuità
- Non modificare la selezione, i parametri, i workflow o la cadenza dell'estrattore per servire la galleria. Obiettivo di riferimento 35 foto/12 min, non quota obbligatoria né minimo per opera. Qualità e varietà prima del conteggio.
- Leggere manifest già scritti e verificati da R2 privato artvision-studio-private, prefissi image-studio/v1/index/ e details-index/. Indicizzazione incrementale idempotente per SHA256, paginata, indipendente, con cache e limiti di risorse. Non riestrarre JPG, non riscrivere manifest immutabili. Eventuale catalogo editoriale in sidecar separato, con versione e provenienza. Se titolo/attribuzione o manifest mancano, HOLD e riconciliazione separata.
- Galleria accessibile soltanto all'owner autenticato (anche download e thumbnail, cache privata; nessun URL pubblico o token nei link). Preservare tutti i moduli/binding del Worker live e usare preview + test prima di promozione. Consultare docs/VIDEO_LIBRARY_RELEASE_20261123_V40.md.
- Galleria e analisi devono poter fallire senza fermare l'estrazione. Misurare throughput a parità di sorgente/carico prima e dopo (foto/min e durata job), distinguendo stima e dato osservato; verificare assenza di regressione sostanziale. Nessuna dichiarazione di prestazioni garantite senza misure.

## Scheda e viste
Ogni foto: SHA, sorgente video e timestamp, opera, autore, anno solo se verificato, breve descrizione di ciò che si vede, risoluzione, stato editoriale e diritti, categorie multiple, giudizi con motivazione, versione analisi, link originale autenticato, storico utilizzi. Distinguere opera originale da fotogramma tratto da una sua elaborazione video. Non inventare titolo, anno o attribuzione. Viste: archivio, ultime estratte, migliori per categoria/opera/artista, ricerca, anteprima, download originale, contenuti social, calendario proposto e risultati reali. Lazy loading e paginazione su mobile.

## Valutazione artistica
Categorie: volti/espressioni, paesaggi/natura, emozioni/romanticismo, dettagli nascosti, WOW, composizione artistica, scene narrative; estendibili. Più categorie per SHA, senza copie. Separare punteggio tecnico già disponibile da analisi visiva multimodale effettiva: bellezza, emozione, potenziale social, qualità fotografica, originalità, fedeltà (0–100 con motivazione e confidenza; null se non valutato). Non usare il technical_rank come surrogato dell'estetica. Confrontare scatti simili e mantenere anche gli originali non scelti. Nessun ranking inventato. Validare contro campione umano cieco e verificare attribuzione, ritagli, scritte, difetti, fedeltà e licenze. Stato candidato, rivedere, escluso, approvato; pubblicazione separata e fail-closed.

## Riutilizzo social
Rubriche: L'emozione di un dipinto; Il dettaglio che nessuno nota; Dentro il dipinto (sequenze 3–6); Che cosa ti trasmette?; Arte da contemplare. Preparare bozze IT/EN con titolo/autore, descrizione umana, crediti/fonti verificati, hashtag pertinenti, alt text, formato originale e derivati 4:5 / 9:16 soltanto se valorizzano il soggetto, senza alterare master. Proporre inizialmente fino a 2 post foto e 1 sequenza al giorno insieme ai 3–4 video previsti, senza abbassare qualità o cannibalizzare i video; è un esperimento di calendario, non autorizzazione a pubblicare. Rivedere dopo una settimana sui dati reali disponibili: copertura, condivisioni, salvataggi e commenti normalizzati per esposizione; non confrontare metriche incompatibili tra formati e non garantire viralità. Verificare diritti dell'opera, riproduzione, derivato, disclosure pertinente, duplicati e autorizzazione owner prima di qualsiasi invio. Non applicare le procedure tecniche specifiche Reels agli upload fotografici.

## Ordine di implementazione
1. Inventario incrementale in sola lettura + pagina privata Foto estratte, attribuzione e descrizioni esistenti, ricerca/download.
2. Sidecar categorie e valutazioni, pilota sulle 128 JPG/18 gruppi storicamente rilevati più nuove foto, senza ripetere estrazione; contatori reali aggiornati.
3. Bozze social e selezione delle migliori per rubrica, QA e diritti.
4. Calendario proposto, deduplica cross-format e Insights solo dopo dati e pubblicazioni autorizzate.
5. Test di privacy anonima, integrità, paginazione, idempotenza, error isolation, confronto prestazioni estrattore, rollback e verifica HTTPS autenticata prima di dichiarare live.

Non confondere piano, codice, test, deploy e risultato verificato. Riutilizzare attività già esistenti, evitare automazioni duplicate.
