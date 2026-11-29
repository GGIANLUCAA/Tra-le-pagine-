# Facebook Reels API — procedura verificata 29/11/2026
Pagina VisioneVideo 1510949542095441. Solo API ufficiali, nessun browser remoto.
## Evidenze
- Tissot The Lovers V3: master SHA256 56b4e7a446a68c51728a59e0522e0af167f977512c0d7fc604e816602aba9955; approvazione editoriale e ascolto owner 29/11.
- Draft 1455760273355138: scan NO_MATCH e copertina verificata; secondo finish della stessa bozza rifiutato HTTP 400 code 6000 (run 46293213934). Tentativo feed alternativo code 10 (46293617640).
- Sessione nuova 2083312795719758: upload completo, 18686291 byte. Prima di FINISH processing_phase e publishing_phase not_started, video_status upload_complete. Raw published=true non equivale a Reel pubblico in questa specifica fase; riconciliazione read-only 46294304712 confermò assenza nelle liste pubblicati, programmati e Reels, proprietà corretta.
- Run 46294371280: verificati hash/byte, proprietà, lifecycle, copyright NO_MATCH, assenza duplicati, cover preferita; FINISH SCHEDULED una volta sola. Calendario Meta confermato 29/11 19:45 Europe/Rome. Post 1510949542095441_122106026085557976.
- Readback post pubblicati live tramite Zernio 29/11 20:50 Europe/Rome: esattamente un post Tissot, createdTime 18:45 UTC, descrizione completa, permalink https://www.facebook.com/reel/2083312795719758/. Playback pubblico e audio dopo transcodifica non ascoltati; non garantire zero reclami.
- Precedenti due pubblicazioni confermate 27/11 con sessione fresca: Forest Fire, Garden of Death (commit 833e38e12fb1702af550a4db124b4b4e4ed488d2).
## Regola operativa per prossimi Reel
1. Gate editoriali, diritti, QA, autorizzazione, hash immutabile, scan nativo privato. Verificare calendario e pubblicati/reels.
2. Non rifinalizzare la sessione già conclusa in DRAFT. Una sola sessione nuova per MP4 identico a quello verificato; salvare ID e ricevute.
3. Controllare upload completo, byte trasferiti, proprietario, lifecycle e copyright. Non richiedere processing complete prima del primo FINISH: può essere not_started. Se raw published=true, non ignorarlo genericamente: richiedere upload_complete, publishing not_started, processing not_started e assenza verificata del contenuto/ID da tutte le liste native prima di continuare. Ogni altro caso incerto HOLD.
4. Copertina preferita verificata, descrizione e crediti; unico FINISH SCHEDULED con orario futuro esplicito, timezone Europe/Rome; nessun retry cieco.
5. Conferma calendario con timestamp UTC normalizzato, post ID. Dopo orario, conferma post pubblico tramite API e permalink, poi verifiche playback/copertina/audio/territori e metriche. Separare sempre scheduling, pubblicazione e riproducibilità.
6. Conservare bozza privata originaria come prova; nessuna cancellazione automatica o ulteriore upload. Ogni nuova pubblicazione richiede autorizzazione e gate.
Questo documento formalizza il caso verificato e le regole raccomandate: non dichiara che tutti i workflow generici siano già aggiornati o testati.
