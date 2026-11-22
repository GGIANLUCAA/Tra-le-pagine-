# ArtVision · Preflight incrociato ricerca/produzione — 22 novembre 2026, 12:36 CET

## Evidenza verificata nel repository main
- Registro `data/archivio-generale/opere.json` letto: generato 2026-11-22T11:20:20Z, **102 opere**, **153 slot render documentati**, 590 elementi sito, 11 non disponibili. Numeri da snapshot, non prova che ogni video sia scaricabile o online.
- Selezione owner `research/artvision_owner_selected_30_future_20261109.json` letta: 30 FUTURE, selezione non equivale a diritti o autorizzazione individuale.
- Dossier esistenti già presenti per Richard Dadd *Fairy Feller* e Ilya Repin *Sadko*: `research/artvision_owner_30_dadd_repin_primary_research_20261116.md`, `research/artvision_owner_30_repin_sadko_hd_candidate_addendum_20261117.md`. **Non duplicarli.**
- **DUPLICATO DI VERSIONE DA EVITARE**: *The Reverse of a Framed Painting* — Cornelius Gijsbrechts, KMS1989, **Cinema Standard già prodotto e owner approved**, checkpoint `queue/artvision_gijsbrechts_reverse_cinema_v353_checkpoint.json`. GitHub run 45011541584, consegna artifact 14749824144 nel run 45011863977, MP4 SHA256 `84f893e9e4d262b7b754d33406e5fc1b832157c3c62b07b2523786a9082f2b5d`, ZIP SHA256 `b161385d63560c9df0fbd082737005584e48ef5c4825e81d87e530707a22061b`. **Non rifare Cinema Standard, non contare come nuova opera.** Diritti commerciali PENDING, published=false; eventuale Critico è variante distinta e richiede gate voce/diritti.
- The Sin Berlin c.1912 ha Cinema Standard e Museum preesistenti nel checkpoint `queue/artvision_new_series_checkpoint_20261116_stuck_berlin_existing_artifacts.json`; nessuna nuova opera da contare.
- *Sadko* identificato in fonte ufficiale Russian Museum https://rusmuseumvrm.ru/data/collections/painting/19_20/zh_4002/index.php?lang=en — inv. **Ж-4002**, 1876, olio su tela, 322,5 × 230 cm; fonte museale narrativa https://rmgallery.rusmuseumvrm.ru/en/660 . Candidato Commons HD https://commons.wikimedia.org/wiki/File:Ilya_Repin_-_Sadko_-_Google_Art_Project.jpg già documentato nell'addendum del 17/11; **nessun nuovo download SHA256/pixel** in questo ciclo; licenza commerciale file NON chiarita; NON READY.

## Conflitto istruzioni voce
`docs/REGOLE_ATTIVE.md` V345/V349 menziona ElevenLabs Marco Romeo per Critico, ma la direttiva owner fornita a questo ciclo impone **solo Gacrux italiana** e vieta TTS alternativi. Non lanciare Critico finché la configurazione non è coerente con l'ultima direttiva esplicita; Cinema senza voce resta possibile. Non modificare master né impostazioni voce automaticamente.

## Gate produzione / risultato
Nessun dispatch: non risulta in questa verifica una nuova opera con file immagine realmente scaricato e verificato (SHA256/pixel), licenza esatta commerciale, musica V330 materializzata e dedup completo. **Nuovi MP4 in questo ciclo: 0.** Stato: RESEARCH_PREFLIGHT_ONLY; non TECH PASS, non pubblicato, nessun Gold. La verifica diretta live GitHub Actions e il readback dei link download non sono stati completati; non presentare artifact storico come nuova consegna.

## Passaggio successivo
Riconciliare il checkpoint Gijsbrechts con la lista futura 29; eseguire controllo su slot distinti e file master per nuova opera pronta, preferendo strategie gratuite. Per Sadko e Dadd non reiterare ricerche già completate; concentrare la verifica su bytes/diritti o passare a un altro soggetto. Zero spese, nessuna pubblicazione e nessuna modifica alle automazioni.
