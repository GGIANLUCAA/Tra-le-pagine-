# VisioneVideo V4 — fase 8: triage delle correzioni
Stato: proposta software in shadow. Nessuna modifica a main, master, catalogo, pubblicazione o automazioni.
## Riuso delle fonti
- docs/FACEBOOK_REELS_PUBLICATION_GATE_V3_20261129.md, blob main 664895d5fdb73c51d6d59abe3ed037e4b7ffbaa3: correzioni proporzionate, preserve engagement, nessun remake per anomalie minori, gate nuovi export.
- docs/AUDIO_SOCIAL_QUALITY_RIGHTS_20261126.md, blob 8ae015ffccaee775a2180d57428d2acd6d8b769f: conservazione master/stem, quarantena e diritti, stream-copy video quando compatibile, riuso voce.
- docs/ARTVISION_REBEL_V330_V331_AUTOCORREZIONE_20261112.md, blob 92694f1849d35949cbeadbb573ac16fd5e1c5264: prova del difetto, confronto A/B, una classe di errori per volta.
## Implementazione e prova
src/repair_triage_v1.py, blob a801b1c957093049ef24655e24ac4a1046c40131; tests/test_repair_triage_v1.py, blob 407ad8217d633162bd48d011bded0f1a893c7f6f.
Test locali realmente eseguiti: iniziali 14/14 PASS, aggiunta protezione per quarantena/diritti non verificati anche con input incoerente, 15/15 PASS. Hash git blob del codice e test locali uguali ai blob riletti da GitHub. Non CI, non suite V4 completa. Il modulo non verifica autenticità delle prove, non certifica diritti, non esegue riparazioni, non seleziona master. Il flag new_export_hold è raccomandazione shadow, non gate operativo; false non significa autorizzazione. L'originale è sempre preservato.
## Replay documentale locale
Quattro scenari codificati manualmente a partire dai fascicoli storici già letti, nessuna nuova verifica MP4:
- Tissot V3 pubblicato: audio_metric_alert, rights unknown per nuovo export, REVIEW_ONLY_NO_REMAKE + verifica diritti.
- Church V348 approvato: feedback artistico, quarantena musica per nuovo export, preservare approvato + verifica diritti.
- Cot V343 privato: feedback artistico, rights unknown, review senza remake automatico; la revisione esplicitamente richiesta in passato resta documentata, non revocata dal nuovo selettore.
- Simberg V225 provino: weak_hook documentato, rights unknown, review senza remake automatico; V226 resta revisione distinta.
In tutti e quattro il codice ha restituito preserve_original=True, repair_executed=False, publication_authorized=False, new_export_hold=True. Il replay verifica la classificazione fornita, non la capacità di leggere autonomamente documenti, né l'effettiva qualità del film.
## Prossimi gate
1. Legare triage a ID/versione/SHA verificati dal catalogo e alle prove QA reali (non accettare etichette liberamente inventate).
2. Collegare un entrypoint esistente in shadow; nessuna duplicazione dei controlli V17, V3, V55, V28. Riconciliare indice V4 con main prima di integrazione.
3. Separare proposta, autorizzazione, esecuzione e verifica; per correzioni autorizzate usare metadati in situ, remix con stem esistenti o correzione di scena mirata quando appropriato. Nuovo file versionato, regressione A/B, full decode, ascolto e verifica diritti. Nessuna cancellazione, reupload o sostituzione automatica.
4. Rieseguire suite completa V4 e prova su MP4 fisico. Nessun credito Apify/TTS consumato.
